# LinkedIn Hiring Scraper

Scaffold for a LinkedIn hiring and recruiting post scraper that collects raw HTML, parses structured records, and stores artifacts for downstream analysis.

## Project Layout

```
├── data
│   ├── processed
│   └── raw
├── logs
├── src
│   ├── __init__.py
│   ├── config.py
│   ├── parser.py
│   ├── scraper.py
│   └── storage.py
├── main.py
├── requirements.txt
└── .env
```

## Getting Started

1. **Create a virtual environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure credentials**
   - Copy `.env` and populate `LINKEDIN_EMAIL` and `LINKEDIN_PASSWORD` with a test account.

4. **Run the stub**
   ```bash
   python main.py
   ```
   Current implementation stops at the unimplemented Selenium/Playwright stages and prints a message. Extend `LinkedInScraper.authenticate` and `LinkedInScraper.fetch_posts` for full functionality.

## Next Steps

- Implement browser automation for login and feed navigation.
- Add query builder for flexible keyword lists and geographic filters.
- Introduce structured logging under `logs/` and centralized error handling.
- Harden storage layer with database integrations or cloud buckets if needed.
