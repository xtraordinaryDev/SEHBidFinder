# SEHBidFinder

Monitors Florida government procurement pages for new bid listings that SEH
could bid on. Scrapes each source, uses an Azure OpenAI model to extract
structured listings, stores them in SQLite with deduplication, and presents
everything in a Streamlit dashboard.

## Monitored sources

| Source | Method |
| --- | --- |
| Jefferson County | HTML |
| Okaloosa County | HTML |
| Gulf County | HTML |
| City of Mexico Beach | HTML |
| City of Crestview | HTML |
| Liberty County | HTML |
| Panama City | RSS (CivicEngage, HTML fallback) |
| Bay County | RSS (CivicEngage, HTML fallback) |
| City of Tallahassee (Bonfire) | Playwright (JS-rendered) |
| City of Cedar Key (DemandStar) | Playwright (JS-rendered) |

## Setup

1. **Configure Azure OpenAI credentials**

   Copy `.env.example` to `.env` and fill in your Azure OpenAI values:

   ```bash
   copy .env.example .env    # Windows
   # cp .env.example .env    # macOS/Linux
   ```

   - `AZURE_OPENAI_ENDPOINT` — your resource endpoint, e.g. `https://my-resource.openai.azure.com/`
   - `AZURE_OPENAI_API_KEY` — an API key for the resource
   - `AZURE_OPENAI_DEPLOYMENT` — the model deployment name, e.g. `gpt-4o`
   - `AZURE_OPENAI_API_VERSION` — e.g. `2024-10-21`

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

3. **Run the first check**

   ```bash
   python run.py
   ```

   The first run seeds the database, so *every* listing will show as new —
   this is expected. Subsequent runs only report listings that weren't seen
   before.

4. **Launch the dashboard**

   ```bash
   streamlit run app.py
   ```

   Use the time-period slider ("Past day" / "Past week" / "Past month") and
   the per-site filter to narrow results. Listings first seen in the last 24
   hours get a **NEW** badge. The **Run check now** button runs the pipeline
   on demand.

## Scheduling daily checks

### Windows Task Scheduler

1. Open **Task Scheduler** → **Create Basic Task**.
2. Name it `SEH Bid Watcher`, set the trigger to **Daily** at a time of your
   choosing (e.g. 7:00 AM).
3. Action: **Start a program**.
   - Program/script: the full path to your `python.exe`
     (find it with `where python`), e.g.
     `C:\Users\you\AppData\Local\Programs\Python\Python312\python.exe`
   - Add arguments: `run.py`
   - Start in: the full path to this project folder, e.g.
     `C:\Users\you\source\repos\SEH-WebScraper`
4. Finish. Right-click the task → **Run** to verify it works.

### cron (macOS/Linux)

Edit your crontab with `crontab -e` and add a line like:

```cron
0 7 * * * cd /path/to/SEH-WebScraper && /usr/bin/python3 run.py >> bidwatcher.log 2>&1
```

This runs the check every day at 7:00 AM and appends output to
`bidwatcher.log`.

## Notes

- Listings are deduplicated by a SHA-256 hash of `site + title`, so a
  listing only counts as "new" the first time it appears.
- If a site returns zero listings, `run.py` logs a **WARNING** — this often
  means the page layout changed and the scraper needs attention, so failures
  are never silent.
- The database is a local `bids.db` SQLite file created automatically on
  first run.
