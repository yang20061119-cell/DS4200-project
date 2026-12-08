# DS 4200 — Boston Bluebikes Usage Explorer

**Team:** Yonglin Yang, Amir Ablassanov, Neel  
**Goal:** Explore where trips start, when trips occur, and how member/casual usage differs using official public trip records.

## Quick start (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python download_data.py --month 202610
streamlit run app.py
```

On Windows, activate with `.venv\\Scripts\\activate`. If `data/` has no CSV yet, `streamlit run app.py` downloads October 2026 from the official public archive. You can still download ahead of time with `python download_data.py --month 202610`, or unzip an official file from https://bluebikes.com/system-data into `data/`.

**If the month's ZIP does not exist**, choose a different available month on the official website, or use the manual download method. The download script is not guaranteed to work for all publication months. The dashboard intentionally shows a missing-data notice instead of made-up numbers.

Paths are based on the project folder (`Path(__file__)`), not a machine-specific absolute path.

## Deploy on Streamlit Community Cloud

The entry point is `app.py` in the repository root. Dependencies are in `requirements.txt` (`streamlit`, `pandas`, `plotly`, `requests`, and `pytest`).

Do not commit the trip files. The October 2026 CSV is about 131 MB, above GitHub's 100 MB file limit. The matching ZIP is about 30 MB. Both are ignored. On Cloud, the first launch downloads

`https://s3.amazonaws.com/hubway-data/202610-bluebikes-tripdata.zip`

into the app's `data/` folder and then runs the same cleaning as the local app. No secrets are required.

Publishing steps are below. Do not push or deploy until the team agrees.

1. Create an empty public GitHub repository. Do not add a generated README or `.gitignore` there, so the first push does not conflict.
2. From this folder, confirm ignored files, then commit and push:

```bash
git init
git add .
git status
git commit -m "Prepare the Bluebikes dashboard for Streamlit Community Cloud."
git branch -M main
git remote add origin https://github.com/YOUR_USER/YOUR_REPO.git
git push -u origin main
```

`git status` must not list `.venv/`, `data/*.csv`, or `data/*.zip`.
3. Open https://share.streamlit.io and sign in with GitHub.
4. Choose **Create app**, then **Yup, I have an app**.
5. Select the repository, branch `main`, and main file path `app.py`.
6. Open **Advanced settings** and choose Python 3.12 or 3.13. Leave secrets empty.
7. Deploy. The first open can take a minute while the official ZIP downloads. After that, share the `*.streamlit.app` URL with teammates and test participants.

## Features

1. Top 12 starting stations (horizontal bar chart).
2. Weekday × hour heatmap of **average trips per day**. Each cell is the number of trip starts at that weekday and hour, divided by how many times that weekday occurs in the selected months. The busiest cell is chosen from the unrounded average. Only the selected day types are shown. Hour labels use 12am–9pm ticks.
3. Member vs casual trip counts, median duration, and an hourly comparison. The line chart is each group's share of its own trips, for all 24 hours, so the smaller casual group is not flattened.
4. Optional map where coordinates are included. Tap or hover a circle for the station name.
5. Station net flow: trips that ended at a station minus trips that started there. A table lists stations whose names contain Brigham or Longwood.
6. Sidebar filters for months, rider type, and weekday/weekend.
7. Clean-data audit and a CSV export of filtered daily totals.

## Parallel tasks

- **Yonglin:** data download/cleaning, top stations, Streamlit integration, run/test/export.
- **Amir:** review time heatmap and rider-comparison figures, add interpretations and limitations, improve visual encoding/annotations.
- **Neel:** design 6–8 presentation slides, prepare user test tasks, recruit users, record feedback, and document partner outreach accurately.

## User test — only after dashboard is ready

Ask 2–3 potential users to complete tasks without coaching:
1. Find the most frequent start station.
2. Identify the busiest weekday/hour cell in the selected month.
3. Compare member and casual trip volume.
4. Use a filter and explain what changed.

Record: participant code (no personal identifiers), task success, confusion, and requested improvement. Make an actual revision after testing; do **not** invent test results or claim feedback from an unresponsive organization.

## Claims / limitations

- Uses **public Bluebikes trip-history** data, not live station availability.
- A trip is one record, not a unique rider.
- Filtering out bad or extreme records can change the summary; review the audit.
- The heatmap average uses calendar dates in the selected months, not only dates that happen to have trips. A weekday with no rides still counts in the denominator. Rider-type filters change the numerator only.
- Net flow counts a trip only when both the start and end station names are present. Trips missing an end station are left out of both arrivals and departures. A negative value means more recorded trips left than arrived. It does not include bikes moved by rebalancing crews, and it is not the number of bikes at the dock.
- The hourly rider comparison is a share of each group's own trips. It does not show which group took more trips at that hour.
- Boston Bikes was contacted but no response was reported; no formal partnership claimed.
- Check current semester's official rubric and deadlines; this starter does not certify course compliance.

## Source

- https://bluebikes.com/system-data
