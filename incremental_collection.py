#!/usr/bin/env python3
"""
Incremental Data Collection
============================
Downloads missing daily pickle files for MEL_MIL, FPN, BOD, and DSP datasets.
Designed to run every 2-3 days via launchd so that by month-end, most data
is already collected and the full benchmark pipeline only needs a quick catch-up.

All downloads are idempotent — existing files are skipped.

Usage:
    # Collect current month (default):
    python3 incremental_collection.py

    # Collect a specific month:
    python3 incremental_collection.py --year 2026 --month 3

    # Dry run (show what's missing, don't download):
    python3 incremental_collection.py --dry-run

    # Only collect specific datasets:
    python3 incremental_collection.py --datasets MEL_MIL DSP
"""

import argparse
import calendar
import logging
import os
import sys
import time as timer
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent

GDRIVE_BASE = Path.home() / "Library" / "CloudStorage" / "GoogleDrive-zach@modoenergy.com"
SHARED_DRIVE = GDRIVE_BASE / "Shared drives" / "Modo Energy Shared Drive"
RESEARCH_BASE = SHARED_DRIVE / "01 - Product" / "10 - Research" / "01 - General Resources"
BM_DATASETS = RESEARCH_BASE / "BM Datasets"

# API tokens from environment variables
MODO_API_TOKEN_MEL = os.environ.get("MODO_API_TOKEN_MEL", "")
MODO_API_TOKEN = os.environ.get("MODO_API_TOKEN", "")

# Dataset definitions: folder, file prefix, API endpoint, API token, extra endpoints
DATASETS = {
    "MEL_MIL": {
        "folder": BM_DATASETS / "MEL_MIL" / "Modo - Insights",
        "prefix": "All_MEL_MIL_",
        "token": MODO_API_TOKEN_MEL,
        "endpoints": [
            "https://api.modoenergy.com/pub/v1/gb/elexon/physical/mels",
            "https://api.modoenergy.com/pub/v1/gb/elexon/physical/mils",
        ],
    },
    "FPN": {
        "folder": BM_DATASETS / "FPN" / "Modo API - Insights",
        "prefix": "FPN_all_",
        "token": MODO_API_TOKEN,
        "endpoints": [
            "https://api.modoenergy.com/pub/v1/gb/elexon/physical/pn",
        ],
    },
    "BOD": {
        "folder": BM_DATASETS / "BOD" / "Modo - Insights",
        "prefix": "BOD_All_",
        "token": MODO_API_TOKEN,
        "endpoints": [
            "https://api.modoenergy.com/pub/v1/gb/elexon/physical/bod",
        ],
    },
    "DSP": {
        "folder": BM_DATASETS / "DSP" / "Modo API - Insights",
        "prefix": "DSP_",
        "token": MODO_API_TOKEN,
        "endpoints": [
            "https://api.modoenergy.com/pub/v1/gb/elexon/settlement/ispstack",
        ],
    },
}

MAX_WORKERS = 4  # Parallel downloads per dataset
MAX_RETRIES = 2  # Retry failed downloads

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(SCRIPT_DIR / "incremental_collection.log"),
    ],
)
log = logging.getLogger("incremental-collection")


# ---------------------------------------------------------------------------
# Date helpers
# ---------------------------------------------------------------------------

def get_target_month(year: int | None = None, month: int | None = None) -> tuple[int, int]:
    """Return (year, month) for the target period. Default: current month."""
    if year and month:
        return year, month
    today = date.today()
    return today.year, today.month


def get_collection_range(year: int, month: int) -> tuple[date, date]:
    """
    Return (start, end) for collection.
    Start: 1st of the target month.
    End: yesterday (or last day of month if target month is in the past).
    """
    first = date(year, month, 1)
    last_day_of_month = date(year, month, calendar.monthrange(year, month)[1])
    yesterday = date.today() - timedelta(days=1)
    end = min(last_day_of_month, yesterday)
    if end < first:
        return first, first  # Month hasn't started yet
    return first, end


# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------

def fetch_all_pages(url: str, token: str) -> list[dict]:
    """Fetch all pages from a paginated Modo Energy API endpoint."""
    headers = {"X-Token": token}
    results = []
    while url is not None:
        response = requests.get(url, headers=headers, timeout=120)
        response.raise_for_status()
        data = response.json()
        results.extend(data["results"])
        url = data.get("next")
    return results


def download_day(dataset_name: str, date_str: str, config: dict) -> tuple[str, bool, str, float]:
    """
    Download one day's data for a dataset.
    Returns (date_str, success, message, elapsed_seconds).
    """
    filename = f"{config['prefix']}{date_str}.pkl"
    filepath = config["folder"] / filename

    start = timer.time()
    try:
        all_results = []
        for base_url in config["endpoints"]:
            url = f"{base_url}?date_from={date_str}T00%3A00%3A00&date_to={date_str}T23%3A59%3A59"
            results = fetch_all_pages(url, config["token"])
            all_results.extend(results)

        df = pd.DataFrame(all_results)
        df.to_pickle(filepath)

        elapsed = timer.time() - start
        return (date_str, True, f"saved {len(all_results)} rows", elapsed)
    except Exception as e:
        elapsed = timer.time() - start
        return (date_str, False, str(e), elapsed)


# ---------------------------------------------------------------------------
# Collection logic
# ---------------------------------------------------------------------------

def find_missing_dates(config: dict, start: date, end: date) -> list[date]:
    """Return list of dates that don't have a pickle file yet."""
    missing = []
    folder = config["folder"]
    prefix = config["prefix"]
    for d in pd.date_range(start, end):
        date_str = d.strftime("%Y-%m-%d")
        filepath = folder / f"{prefix}{date_str}.pkl"
        if not filepath.exists():
            missing.append(d.date())
    return missing


def collect_dataset(
    dataset_name: str,
    config: dict,
    start: date,
    end: date,
    dry_run: bool = False,
) -> dict:
    """
    Collect missing daily pickles for one dataset.
    Returns summary dict with counts.
    """
    log.info(f"\n--- {dataset_name} ---")

    # Check folder exists
    if not config["folder"].exists():
        log.error(f"  Folder not found: {config['folder']}")
        return {"dataset": dataset_name, "missing": -1, "downloaded": 0, "failed": 0}

    # Find missing dates
    missing = find_missing_dates(config, start, end)
    total_days = (end - start).days + 1

    log.info(f"  {total_days - len(missing)}/{total_days} days already collected")
    log.info(f"  {len(missing)} days to download")

    if not missing:
        return {"dataset": dataset_name, "missing": 0, "downloaded": 0, "failed": 0}

    if dry_run:
        for d in missing:
            log.info(f"  [DRY RUN] Would download: {config['prefix']}{d}.pkl")
        return {"dataset": dataset_name, "missing": len(missing), "downloaded": 0, "failed": 0}

    # Download missing dates in parallel
    downloaded = 0
    failed = 0
    failed_dates = []

    log.info(f"  Downloading with {MAX_WORKERS} parallel workers...")

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {
            executor.submit(download_day, dataset_name, d.strftime("%Y-%m-%d"), config): d
            for d in missing
        }
        completed = 0
        for future in as_completed(futures):
            completed += 1
            date_str, success, msg, elapsed = future.result()
            if success:
                downloaded += 1
                log.info(f"  [{completed}/{len(missing)}] OK {date_str}: {msg} ({elapsed:.1f}s)")
            else:
                failed += 1
                failed_dates.append((date_str, msg))
                log.warning(f"  [{completed}/{len(missing)}] FAIL {date_str}: {msg} ({elapsed:.1f}s)")

    # Retry failed downloads sequentially
    if failed_dates and MAX_RETRIES > 0:
        log.info(f"  Retrying {len(failed_dates)} failed downloads...")
        still_failed = []
        for date_str, original_error in failed_dates:
            for attempt in range(MAX_RETRIES):
                timer.sleep(5)  # Brief pause before retry
                date_str_result, success, msg, elapsed = download_day(dataset_name, date_str, config)
                if success:
                    downloaded += 1
                    failed -= 1
                    log.info(f"  RETRY OK {date_str}: {msg} ({elapsed:.1f}s)")
                    break
                elif attempt == MAX_RETRIES - 1:
                    still_failed.append(date_str)
                    log.warning(f"  RETRY FAIL {date_str} (gave up after {MAX_RETRIES} retries)")

    return {"dataset": dataset_name, "missing": len(missing), "downloaded": downloaded, "failed": failed}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Incremental daily pickle collection")
    parser.add_argument("--year", type=int, help="Target year (default: current year)")
    parser.add_argument("--month", type=int, help="Target month (default: current month)")
    parser.add_argument("--dry-run", action="store_true", help="Show missing files without downloading")
    parser.add_argument(
        "--datasets",
        nargs="+",
        choices=list(DATASETS.keys()),
        default=list(DATASETS.keys()),
        help="Which datasets to collect (default: all)",
    )
    args = parser.parse_args()

    year, month = get_target_month(args.year, args.month)
    start, end = get_collection_range(year, month)

    log.info("=" * 60)
    log.info(f"INCREMENTAL COLLECTION: {calendar.month_name[month]} {year}")
    log.info(f"Date range: {start} to {end}")
    log.info(f"Datasets: {', '.join(args.datasets)}")
    if args.dry_run:
        log.info("MODE: DRY RUN")
    log.info("=" * 60)

    # Pre-flight: check Google Drive
    if not GDRIVE_BASE.exists():
        log.error(f"Google Drive not found at {GDRIVE_BASE}")
        log.error("Make sure Google Drive for Desktop is running.")
        sys.exit(1)

    # Collect each dataset
    results = []
    for name in args.datasets:
        config = DATASETS[name]
        result = collect_dataset(name, config, start, end, dry_run=args.dry_run)
        results.append(result)

    # Summary
    log.info("\n" + "=" * 60)
    log.info("SUMMARY")
    log.info("=" * 60)
    total_downloaded = 0
    total_failed = 0
    for r in results:
        status = "OK" if r["failed"] == 0 else "INCOMPLETE"
        log.info(f"  {r['dataset']}: {r['downloaded']} downloaded, {r['failed']} failed [{status}]")
        total_downloaded += r["downloaded"]
        total_failed += r["failed"]

    log.info(f"\n  Total: {total_downloaded} files downloaded, {total_failed} failures")
    log.info("=" * 60)

    sys.exit(1 if total_failed > 0 else 0)


if __name__ == "__main__":
    main()
