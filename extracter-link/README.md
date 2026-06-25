# MP Police FIR Scraper - Playwright Python

A Playwright-based Python scraper for extracting FIR (First Information Report) data from the Madhya Pradesh Police citizen portal (`citizen.mppolice.gov.in`).

## Features

✅ **Manual OTP Login** - Supports interactive OTP-based authentication  
✅ **Chrome Profile Reuse** - Launches installed Google Chrome with either `.chrome-profile` or your existing Chrome profile  
✅ **District Workflow** - Select one district and process all police stations automatically  
✅ **Date Range Search** - Loop through every date automatically  
✅ **FIR Extraction** - Click and capture all FIR URLs  
✅ **Duplicate Prevention** - Avoids saving duplicate URLs  
✅ **Progress Resume** - Saves progress after every station/date search  
✅ **Pagination Support** - Handles multi-page results  
✅ **Progress Logging** - Clear scraping status and resume information  
✅ **Synchronous API** - Uses Playwright sync API for simplicity

## Installation

### 1. Clone/Navigate to Repository

```bash
cd extracter-link
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Install Google Chrome

Install Google Chrome on this machine. The scraper uses the installed Chrome browser and does not use Playwright's bundled Chromium.

## Configuration

Edit `config.json` to customize your search parameters:

```json
{
  "start_date": "2024-01-01",
  "end_date": "2024-01-31",
  "district": "Indore"
}
```

**Parameters:**

- `start_date`: Start date in `YYYY-MM-DD` format
- `end_date`: End date in `YYYY-MM-DD` format
- `district`: Optional default district. The scraper asks for district selection at runtime.

## Usage

### Run the Scraper

```bash
python scraper.py
```

To use the same Chrome profile where OTP already works:

```bash
python scraper.py --use-existing-profile --chrome-profile-name Default
```

Use the Chrome profile folder name from `chrome://version` > `Profile Path`. Common values are `Default`, `Profile 1`, `Profile 2`, etc.

If Chrome's user data folder is not detected automatically:

```bash
python scraper.py --use-existing-profile --chrome-user-data-dir "C:\Users\Dell\AppData\Local\Google\Chrome\User Data" --chrome-profile-name Default
```

Close normal Chrome windows for that profile before running the scraper. Chrome locks active profiles.

### ⚠️ Correct Login Workflow

**Important:** Scraper opens the **homepage**, NOT a `/login` endpoint.

**First Run:**

1. Browser opens to `https://citizen.mppolice.gov.in/`
2. **Manually complete in browser:**
   - Enter your mobile number
   - Enter OTP when prompted
   - Verify login
3. Scraper detects completion and reuses the selected Chrome profile for future runs
4. Select one district in the terminal
5. Scraper loads all police stations for that district
6. Enter Start Date and End Date

**Session Expired?**

```bash
Remove-Item -Recurse -Force .chrome-profile
python scraper.py
```

(Scraper will request manual login again)

## Output Files

### `links.txt`

Contains all extracted FIR URLs (one per line). URLs are automatically checked for duplicates.

Example:

```
https://citizen.mppolice.gov.in/fir/view/ABC123
https://citizen.mppolice.gov.in/fir/view/ABC124
https://citizen.mppolice.gov.in/fir/view/ABC125
```

### `.chrome-profile/`

Persistent Google Chrome profile with portal cookies, local storage, and browser state. Delete this directory to force re-login on next run.

### `config.json`

Configuration file with search parameters.

## Logging

The scraper provides detailed logging output:

- **INFO**: Major operations and progress
- **ERROR**: Failed operations with details

Logs are printed to console with timestamps.

## How It Works

1. **Session Management**: Reuses the persistent Chrome profile when available, otherwise prompts for manual login
2. **Navigation**: Opens FIR search page
3. **District Selection**: User selects only the district
4. **Station Discovery**: Loads every police station in that district
5. **Date Loop**: Iterates through each police station and date
6. **Search**: Performs FIR search for each station/date
7. **Extraction**: Extracts all FIR numbers from results
8. **Pagination**: Handles multi-page results
9. **URL Capture**: Clicks each FIR and captures its URL
10. **Deduplication**: Checks against existing URLs in `links.txt`
11. **Storage**: Appends new URLs to `links.txt`

## Troubleshooting

- Delete `.chrome-profile/` and retry
- Ensure you complete OTP verification before pressing Enter in the terminal
- Check internet connection
- Verify date range has data
- Check the selected district has police stations loaded
- Try manually on the website first

## Performance Tips

- Start with a smaller date range to test
- Use smaller date ranges to reduce result volume
- Run during off-peak hours

## Resume

Progress is saved to `scraper_progress.json` after every station/date task. If the scraper is interrupted, run it again with the same district and date range to skip completed tasks.

## Requirements Met

✅ Login manually with OTP  
✅ Reuse persistent local Chrome profile  
✅ Open FIR search page  
✅ Select district and automatically load all police stations  
✅ Loop through dates from start_date to end_date  
✅ Search FIRs for each station/date  
✅ Click every FIR number found  
✅ Capture the opened page URL  
✅ Append URLs to links.txt  
✅ Avoid duplicate URLs  
✅ Handle pagination if present  
✅ Use Playwright sync API

## License

Use responsibly and comply with the website's terms of service.

## Support

For issues or improvements, check the logs and review the code comments.
