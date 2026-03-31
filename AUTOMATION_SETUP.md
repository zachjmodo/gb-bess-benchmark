# Monthly Benchmark Automation Setup Guide

## How it works

The automation has three parts that work together:

**Part 1 — Incremental data collection (runs every 3 days on your Mac)**
A Python script (`incremental_collection.py`) that downloads missing daily pickle files for MEL_MIL, FPN, BOD, and DSP throughout the month. This front-loads the slow API downloads so that by month-end, most data is already collected. All downloads are idempotent — existing files are skipped.

**Part 2 — Monthly pipeline (runs on the 1st on your Mac)**
A Python script (`run_benchmark_pipeline.py`) that runs all 6 Jupyter notebooks in sequence. Because incremental collection has already downloaded most daily pickles, the data collection phase (Phase 1) only needs to grab the last 1-2 days. It then runs in-merit dispatch processing, benchmark aggregation, and chart building. The final notebook (benchmark_numbers) pushes all data to the "Live CSVs Master" Google Sheet and exports CSVs.

**Part 3 — Scheduled article writer (runs in Claude)**
A scheduled task that fires on the 2nd of each month. It reads the benchmark CSVs from Google Drive, writes the benchmark article using the gb-benchmark-writer skill, publishes to Notion, and notifies you on Slack.

## One-time setup steps

### 1. Install Python dependencies

Open Terminal and run:

```bash
pip3 install jupyter nbconvert pandas gspread gspread-dataframe polars requests dateutil tqdm
```

### 2. Verify gspread service account

The benchmark_numbers notebook uses gspread to write to Google Sheets. It looks for credentials at:
`~/.config/gspread/service_account.json`

If this file already exists (it should — you've been running the notebook manually), you're good. If not, follow the gspread docs to set up a service account.

### 3. Install the launchd jobs (optional — for fully automatic runs)

**Incremental collection (every 3 days):**

```bash
# Copy and load the incremental collection job
cp "com.modoenergy.incremental-collection.plist" ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.modoenergy.incremental-collection.plist

# Verify it's loaded
launchctl list | grep incremental
```

**Monthly pipeline (1st of each month at 8am):**

```bash
# Copy and load the pipeline job
cp "com.modoenergy.benchmark-pipeline.plist" ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.modoenergy.benchmark-pipeline.plist

# Verify it's loaded
launchctl list | grep benchmark
```

To remove either: `launchctl unload ~/Library/LaunchAgents/<plist-filename>`

### 4. Pre-approve Cowork task permissions

The scheduled Cowork task needs permission to use Google Drive, Notion, Slack, and browser tools the first time. To set this up:

1. Open the Claude desktop app
2. Go to "Scheduled" in the sidebar
3. Find "monthly-gb-benchmark"
4. Click "Run now" to trigger a test run
5. Approve the tool permissions when prompted — these are saved for future runs

### 5. Quick Reserve CSV

This is the one manual step each month. Before the pipeline runs, download the Quick Reserve data from the NESO portal and save it in ~/Downloads. The script auto-detects it by looking for CSVs containing "Quick Reserve" in the serviceType column.

If you forget, the local script will warn you, and the Cowork task will Slack you.

## Running manually

### Incremental collection (run anytime to pre-download data):

```bash
cd "/path/to/Benchmark automation 2"

# Collect current month's missing pickles:
python3 incremental_collection.py

# Collect a specific month:
python3 incremental_collection.py --year 2026 --month 3

# Only collect specific datasets:
python3 incremental_collection.py --datasets MEL_MIL DSP

# Dry run (show what's missing):
python3 incremental_collection.py --dry-run
```

### Full pipeline (runs notebooks + pushes to Google Sheets):

```bash
# Auto-detect previous month:
python3 run_benchmark_pipeline.py

# Specify a month:
python3 run_benchmark_pipeline.py --year 2026 --month 3

# Preview what would change (no execution):
python3 run_benchmark_pipeline.py --dry-run

# Skip data collection, just re-run benchmark_numbers:
python3 run_benchmark_pipeline.py --skip-collection
```

### From your phone (triggers the article-writing step only):

Open the Claude app, go to Scheduled tasks, and hit "Run now" on the monthly-gb-benchmark task. This will check Google Sheets and write the article — but only if the notebooks have already been run and the data is fresh.

## Timeline each month

| When | What | Where |
|------|------|-------|
| Throughout month | Incremental collection runs every 3 days | Your Mac (launchd) |
| ~30th of prev month | Download Quick Reserve CSV from NESO | Manual |
| 1st, 8:00am | Full pipeline runs (quick catch-up + processing + charts) | Your Mac (launchd) |
| 2nd, 10:00am | Scheduled task reads CSVs, writes article, publishes to Notion | Claude scheduled agent |
| 2nd, ~10:30am | You get a Slack message with the result | Slack |

## Troubleshooting

**"Google Drive NOT found"** — Make sure Google Drive for Desktop is running before the pipeline starts. launchd will try to run it even if Drive isn't mounted yet. If this is a recurring issue, change the plist Hour to 9 or 10 to give Drive time to mount after login.

**"Quick Reserve CSV not found"** — Download it from the NESO portal. The script looks in ~/Downloads for the most recent CSV containing Quick Reserve data.

**"DSP pickle not found"** — DSP2.ipynb didn't produce the expected output. Check the pipeline.log file in this folder for details.

**Stale data in Google Sheets** — The Cowork task will Slack you. Run the local pipeline manually: `python3 run_benchmark_pipeline.py`

**Notebook execution fails** — Check pipeline.log for the full error. Common issues: API rate limits (wait and retry), missing reference CSVs (check Google Drive), or Python package updates needed.
