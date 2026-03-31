#!/usr/bin/env python3
"""
Monthly Benchmark Pipeline Runner
==================================
Runs all 6 notebooks in sequence for the previous month's benchmark data,
then builds HTML charts directly from the exported CSVs.
Auto-calculates dates, patches notebook variables, validates outputs.

Usage:
    # Auto-detect previous month:
    python3 run_benchmark_pipeline.py

    # Specify month explicitly:
    python3 run_benchmark_pipeline.py --year 2026 --month 3

    # Dry run (show what would change, don't execute):
    python3 run_benchmark_pipeline.py --dry-run

    # Skip data collection (just run benchmark_numbers):
    python3 run_benchmark_pipeline.py --skip-collection
"""

import argparse
import calendar
import json
import logging
import os
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent

# Google Drive base path (adjust if your mount point differs)
GDRIVE_BASE = Path.home() / "Library" / "CloudStorage" / "GoogleDrive-zach@modoenergy.com"
SHARED_DRIVE = GDRIVE_BASE / "Shared drives" / "Modo Energy Shared Drive"
RESEARCH_BASE = SHARED_DRIVE / "01 - Product" / "10 - Research" / "01 - General Resources"
BM_DATASETS = RESEARCH_BASE / "BM Datasets"

# Notebook execution order
COLLECTION_NOTEBOOKS = [
    "MEL_MIL.ipynb",
    "FPN.ipynb",
    "BOD.ipynb",
    "DSP2.ipynb",
]
PROCESSING_NOTEBOOKS = [
    "in_merit_dispatch.ipynb",
]
AGGREGATION_NOTEBOOKS = [
    "benchmark_numbers.ipynb",
]

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(SCRIPT_DIR / "pipeline.log"),
    ],
)
log = logging.getLogger("benchmark-pipeline")


# ---------------------------------------------------------------------------
# Date calculation
# ---------------------------------------------------------------------------

def get_target_month(year: int | None = None, month: int | None = None) -> tuple[int, int]:
    """Return (year, month) for the target reporting period (default: previous month)."""
    if year and month:
        return year, month
    today = date.today()
    first_of_this_month = today.replace(day=1)
    last_month = first_of_this_month - timedelta(days=1)
    return last_month.year, last_month.month


def month_range(year: int, month: int) -> tuple[date, date]:
    """Return (first_day, last_day) for the given month."""
    first = date(year, month, 1)
    last_day = calendar.monthrange(year, month)[1]
    last = date(year, month, last_day)
    return first, last


# ---------------------------------------------------------------------------
# Notebook patching
# ---------------------------------------------------------------------------

def patch_notebook(nb_path: Path, replacements: dict[str, str], dry_run: bool = False) -> bool:
    """
    Patch code cells in a notebook by applying string replacements.
    Returns True if any changes were made.
    """
    with open(nb_path, "r") as f:
        nb = json.load(f)

    changed = False
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        new_source = source
        for old, new in replacements.items():
            if old in new_source:
                new_source = new_source.replace(old, new)
        if new_source != source:
            cell["source"] = [new_source]
            changed = True
            if dry_run:
                log.info(f"  [DRY RUN] Would patch {nb_path.name}")

    if changed and not dry_run:
        with open(nb_path, "w") as f:
            json.dump(nb, f, indent=1)
        log.info(f"  Patched {nb_path.name}")

    return changed


def read_current_config(nb_path: Path, config_keys: list[str]) -> dict[str, str]:
    """Read current config values from a notebook for logging."""
    with open(nb_path, "r") as f:
        nb = json.load(f)
    values = {}
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        for key in config_keys:
            for line in source.split("\n"):
                if line.strip().startswith(key) and "=" in line:
                    values[key] = line.strip()
    return values


# ---------------------------------------------------------------------------
# Notebook execution
# ---------------------------------------------------------------------------

def run_notebook(nb_path: Path, timeout: int = 1800) -> bool:
    """Execute a notebook in place using jupyter nbconvert. Returns True on success."""
    log.info(f"Running {nb_path.name}...")
    cmd = [
        sys.executable, "-m", "jupyter", "nbconvert",
        "--to", "notebook",
        "--execute",
        "--inplace",
        "--ExecutePreprocessor.timeout", str(timeout),
        str(nb_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 60)
        if result.returncode == 0:
            log.info(f"  {nb_path.name} completed successfully")
            return True
        else:
            log.error(f"  {nb_path.name} FAILED (exit code {result.returncode})")
            log.error(f"  stderr: {result.stderr[-2000:]}")
            return False
    except subprocess.TimeoutExpired:
        log.error(f"  {nb_path.name} TIMED OUT after {timeout}s")
        return False
    except Exception as e:
        log.error(f"  {nb_path.name} ERROR: {e}")
        return False


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_google_drive_mounted() -> bool:
    """Check that Google Drive is accessible."""
    if GDRIVE_BASE.exists():
        log.info("Google Drive mounted: OK")
        return True
    log.error(f"Google Drive NOT found at {GDRIVE_BASE}")
    log.error("Make sure Google Drive for Desktop is running.")
    return False


def validate_reference_csvs() -> bool:
    """Check that reference CSVs exist on Google Drive."""
    required = [
        BM_DATASETS / "Modo BMUIDs.csv",
        BM_DATASETS / "BMUFuelType.csv",
        RESEARCH_BASE / "Asset List" / "GSP_Assetlist_mapping.csv",
    ]
    all_ok = True
    for path in required:
        if path.exists():
            log.info(f"  Reference CSV found: {path.name}")
        else:
            log.error(f"  Reference CSV MISSING: {path}")
            all_ok = False
    return all_ok


def validate_quick_reserve_csv() -> Path | None:
    """Look for the Quick Reserve CSV in ~/Downloads. Returns path if found."""
    downloads = Path.home() / "Downloads"
    # Look for the typical QR CSV pattern (UUID-style filename)
    candidates = sorted(downloads.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    for c in candidates[:20]:  # Check 20 most recent CSVs
        try:
            import pandas as pd
            df = pd.read_csv(c, nrows=5)
            if "serviceType" in df.columns and "Quick Reserve" in df["serviceType"].values:
                log.info(f"  Quick Reserve CSV found: {c.name}")
                return c
        except Exception:
            continue
    log.warning("  Quick Reserve CSV not found in ~/Downloads")
    log.warning("  Download it from the NESO portal before running benchmark_numbers")
    return None


def validate_dsp_pickle(year: int, month: int) -> bool:
    """Check that the DSP pickle for the target month exists after DSP2 runs."""
    first, last = month_range(year, month)
    pkl_path = BM_DATASETS / "DSP" / "Modo API - Insights" / f"DSP_{first}_to_{last}.pkl"
    if pkl_path.exists():
        log.info(f"  DSP pickle found: {pkl_path.name}")
        return True
    log.warning(f"  DSP pickle not yet created: {pkl_path.name}")
    return False


def validate_daily_pickles(year: int, month: int) -> dict[str, int]:
    """Count how many daily pickle files exist for each dataset."""
    first, last = month_range(year, month)
    days_in_month = (last - first).days + 1

    datasets = {
        "DSP": BM_DATASETS / "DSP" / "Modo API - Insights",
        "MEL_MIL": BM_DATASETS / "MEL_MIL" / "Modo - Insights",
        "BOD": BM_DATASETS / "BOD" / "Modo - Insights",
        "FPN": BM_DATASETS / "FPN" / "Modo API - Insights",
    }

    prefixes = {
        "DSP": "DSP_",
        "MEL_MIL": "All_MEL_MIL_",
        "BOD": "BOD_All_",
        "FPN": "FPN_all_",
    }

    counts = {}
    for name, folder in datasets.items():
        if not folder.exists():
            counts[name] = 0
            continue
        count = 0
        for d in range(days_in_month):
            day = first + timedelta(days=d)
            pkl = folder / f"{prefixes[name]}{day}.pkl"
            if pkl.exists():
                count += 1
        counts[name] = count
        status = "OK" if count == days_in_month else f"INCOMPLETE ({count}/{days_in_month})"
        log.info(f"  {name} daily pickles: {status}")

    return counts


# ---------------------------------------------------------------------------
# Patching logic per notebook
# ---------------------------------------------------------------------------

def get_patches_for_collection(nb_name: str, year: int, month: int) -> dict[str, str]:
    """
    Build replacement dict for data collection notebooks.
    These notebooks have startdate variables that need updating.
    We set startdate to the 1st of the target month.
    """
    first, last = month_range(year, month)

    # Read the current notebook to find existing startdate
    nb_path = SCRIPT_DIR / nb_name
    with open(nb_path) as f:
        nb = json.load(f)

    replacements = {}
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        for line in source.split("\n"):
            stripped = line.strip()
            # Match: startdate = date(YYYY, M, D)
            if stripped.startswith("startdate") and "date(" in stripped:
                new_line = f"startdate = date({year}, {month}, 1)"
                replacements[stripped] = new_line

    return replacements


def get_patches_for_in_merit(year: int, month: int) -> dict[str, str]:
    """Patch YEAR and MONTH in in_merit_dispatch.ipynb."""
    nb_path = SCRIPT_DIR / "in_merit_dispatch.ipynb"
    with open(nb_path) as f:
        nb = json.load(f)

    replacements = {}
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        for line in source.split("\n"):
            stripped = line.strip()
            if stripped.startswith("YEAR") and "=" in stripped and "MONTH" not in stripped:
                replacements[stripped] = f"YEAR = {year}"
            elif stripped.startswith("MONTH") and "=" in stripped:
                replacements[stripped] = f"MONTH = {month}"

    return replacements


def get_patches_for_benchmark(year: int, month: int) -> dict[str, str]:
    """Patch benchmark_numbers.ipynb with correct date ranges."""
    first, last = month_range(year, month)

    # MASTERDATA range: ~13 months back to current month
    master_start = date(year - 1, month, 1)  # Same month previous year
    master_end = last

    nb_path = SCRIPT_DIR / "benchmark_numbers.ipynb"
    with open(nb_path) as f:
        nb = json.load(f)

    replacements = {}
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        for line in source.split("\n"):
            stripped = line.strip()
            if stripped.startswith("MASTERDATA_START") and "date(" in stripped:
                replacements[stripped] = f"MASTERDATA_START = date({master_start.year}, {master_start.month}, {master_start.day})"
            elif stripped.startswith("MASTERDATA_END") and "date(" in stripped:
                replacements[stripped] = f"MASTERDATA_END = date({master_end.year}, {master_end.month}, {master_end.day})"
            elif stripped.startswith("BM_DATA_START") and "date(" in stripped:
                replacements[stripped] = f"BM_DATA_START = date({first.year}, {first.month}, {first.day})"
            elif stripped.startswith("BM_DATA_END") and "date(" in stripped:
                replacements[stripped] = f"BM_DATA_END = date({last.year}, {last.month}, {last.day})"

    return replacements


# ---------------------------------------------------------------------------
# DSP2 special handling: update the consolidation cell
# ---------------------------------------------------------------------------

def get_patches_for_dsp2(year: int, month: int) -> dict[str, str]:
    """Patch DSP2.ipynb - startdate and the get_dataset_pkls call."""
    first, last = month_range(year, month)

    nb_path = SCRIPT_DIR / "DSP2.ipynb"
    with open(nb_path) as f:
        nb = json.load(f)

    replacements = {}
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        for line in source.split("\n"):
            stripped = line.strip()
            if stripped.startswith("startdate") and "date(" in stripped:
                replacements[stripped] = f"startdate = date({year}, {month}, 1)"

    return replacements


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def run_pipeline(year: int, month: int, dry_run: bool = False, skip_collection: bool = False):
    first, last = month_range(year, month)
    month_name = calendar.month_name[month]

    log.info("=" * 60)
    log.info(f"BENCHMARK PIPELINE: {month_name} {year}")
    log.info(f"Date range: {first} to {last}")
    log.info("=" * 60)

    # Pre-flight checks
    log.info("\n--- PRE-FLIGHT CHECKS ---")
    if not validate_google_drive_mounted():
        log.error("ABORTING: Google Drive not accessible")
        return False

    if not validate_reference_csvs():
        log.error("ABORTING: Missing reference CSVs")
        return False

    qr_path = validate_quick_reserve_csv()
    if not qr_path:
        log.warning("Quick Reserve CSV missing - benchmark_numbers will fail on that section")
        log.warning("Download from NESO portal and re-run, or proceed without QR data")

    # Phase 1: Data collection notebooks
    if not skip_collection:
        log.info("\n--- PHASE 1: DATA COLLECTION ---")
        for nb_name in COLLECTION_NOTEBOOKS:
            nb_path = SCRIPT_DIR / nb_name
            if nb_name == "DSP2.ipynb":
                patches = get_patches_for_dsp2(year, month)
            else:
                patches = get_patches_for_collection(nb_name, year, month)

            if patches:
                log.info(f"Patching {nb_name}:")
                for old, new in patches.items():
                    log.info(f"  {old} -> {new}")
                patch_notebook(nb_path, patches, dry_run=dry_run)

            if not dry_run:
                success = run_notebook(nb_path, timeout=3600)
                if not success:
                    log.error(f"ABORTING: {nb_name} failed")
                    return False

        # Validate daily pickles
        log.info("\nValidating daily pickle files...")
        counts = validate_daily_pickles(year, month)

    # Phase 2: In-merit dispatch
    log.info("\n--- PHASE 2: IN-MERIT DISPATCH ---")
    nb_name = "in_merit_dispatch.ipynb"
    patches = get_patches_for_in_merit(year, month)
    if patches:
        log.info(f"Patching {nb_name}:")
        for old, new in patches.items():
            log.info(f"  {old} -> {new}")
        patch_notebook(SCRIPT_DIR / nb_name, patches, dry_run=dry_run)

    if not dry_run:
        success = run_notebook(SCRIPT_DIR / nb_name, timeout=3600)
        if not success:
            log.error(f"ABORTING: {nb_name} failed")
            return False

    # Phase 3: Benchmark numbers (exports CSVs)
    log.info("\n--- PHASE 3: BENCHMARK NUMBERS ---")
    nb_name = "benchmark_numbers.ipynb"
    patches = get_patches_for_benchmark(year, month)
    if patches:
        log.info(f"Patching {nb_name}:")
        for old, new in patches.items():
            log.info(f"  {old} -> {new}")
        patch_notebook(SCRIPT_DIR / nb_name, patches, dry_run=dry_run)

    if not dry_run:
        success = run_notebook(SCRIPT_DIR / nb_name, timeout=1800)
        if not success:
            log.error(f"ABORTING: {nb_name} failed")
            return False

    # Phase 4: Build charts from CSVs
    log.info("\n--- PHASE 4: BUILD CHARTS ---")
    csv_dir = SCRIPT_DIR / "monthly_csvs" / f"{year}-{month:02d}"
    chart_script = SCRIPT_DIR / "chart_templates" / "build_charts.py"

    if not dry_run:
        if not csv_dir.is_dir():
            log.error(f"CSV directory not found: {csv_dir}")
            return False

        log.info(f"Building charts from {csv_dir}...")
        cmd = [
            sys.executable, str(chart_script),
            "--year", str(year),
            "--month", str(month),
            "--csv-dir", str(csv_dir),
            "--output-dir", str(SCRIPT_DIR / "chart_templates" / f"charts_{year}-{month:02d}"),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if result.returncode == 0:
                log.info("  Charts built successfully")
                if result.stdout:
                    log.info(result.stdout.strip())
            else:
                log.error(f"  Chart build FAILED (exit code {result.returncode})")
                log.error(f"  stderr: {result.stderr[-2000:]}")
                return False
        except Exception as e:
            log.error(f"  Chart build ERROR: {e}")
            return False
    else:
        log.info(f"[DRY RUN] Would build charts from {csv_dir}")

    # Phase 5: Push CSVs and charts to GitHub (for remote agent access)
    log.info("\n--- PHASE 5: PUSH TO GITHUB ---")
    repo_dir = SCRIPT_DIR  # Assumes pipeline runs from within the git repo
    if not dry_run:
        try:
            # Check if we're in a git repo
            result = subprocess.run(
                ["git", "rev-parse", "--is-inside-work-tree"],
                capture_output=True, text=True, cwd=repo_dir,
            )
            if result.returncode == 0:
                month_name = calendar.month_name[month]
                # Stage CSVs and charts
                subprocess.run(["git", "add", f"monthly_csvs/{year}-{month:02d}/"], cwd=repo_dir)
                charts_dir = f"chart_templates/charts_{year}-{month:02d}/"
                if (repo_dir / charts_dir).is_dir():
                    subprocess.run(["git", "add", charts_dir], cwd=repo_dir)
                # Commit and push
                commit_msg = f"Add {month_name} {year} benchmark data"
                result = subprocess.run(
                    ["git", "commit", "-m", commit_msg],
                    capture_output=True, text=True, cwd=repo_dir,
                )
                if result.returncode == 0:
                    push_result = subprocess.run(
                        ["git", "push"], capture_output=True, text=True, cwd=repo_dir,
                    )
                    if push_result.returncode == 0:
                        log.info("  Pushed to GitHub successfully")
                    else:
                        log.warning(f"  Git push failed: {push_result.stderr[:500]}")
                else:
                    log.info("  Nothing new to commit (data may already be pushed)")
            else:
                log.warning("  Not in a git repo — skipping push")
        except Exception as e:
            log.warning(f"  Git push error: {e}")
            log.warning("  Continuing — remote agent can still be triggered manually")
    else:
        log.info("[DRY RUN] Would commit and push CSVs/charts to GitHub")

    # Final validation
    log.info("\n--- FINAL VALIDATION ---")
    if not dry_run:
        validate_dsp_pickle(year, month)
        log.info("Pipeline complete. CSVs, charts, and Google Doc are ready.")
        log.info("The scheduled remote agent will pick this up and write the article.")
    else:
        log.info("[DRY RUN] No notebooks were executed.")
        log.info("[DRY RUN] Review the patches above and re-run without --dry-run.")

    log.info("\n" + "=" * 60)
    log.info("PIPELINE FINISHED")
    log.info("=" * 60)
    return True


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run monthly benchmark pipeline")
    parser.add_argument("--year", type=int, help="Target year (default: previous month's year)")
    parser.add_argument("--month", type=int, help="Target month (default: previous month)")
    parser.add_argument("--dry-run", action="store_true", help="Show patches without executing")
    parser.add_argument("--skip-collection", action="store_true",
                        help="Skip data collection notebooks (MEL_MIL, FPN, BOD, DSP2)")
    args = parser.parse_args()

    year, month = get_target_month(args.year, args.month)
    success = run_pipeline(year, month, dry_run=args.dry_run, skip_collection=args.skip_collection)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
