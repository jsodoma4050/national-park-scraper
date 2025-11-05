# National Park Brochure Scraper

A Python script that scrapes National Park Service brochures, extracts information, and writes results to Google Sheets.

## Features

- Scrapes park brochure links from https://www.nps.gov/subjects/hfc/brochures.htm
- Downloads PDF brochures (configurable limit, default: 20 for testing)
- Extracts text from PDFs
- Parses park information:
  - Park name
  - State
  - Established year
  - Size (acres, square miles, etc.)
- Exports data to Google Sheets
- Respects 10-second delay between requests
- Comprehensive error handling
- Designed for Google Colab

## Usage in Google Colab

1. **Upload the script to Colab:**
   ```python
   # In a Colab cell
   !git clone https://github.com/jsodoma4050/national-park-scraper.git
   %cd national-park-scraper
   ```

2. **Install required dependencies:**
   ```python
   !pip install requests beautifulsoup4 PyPDF2 gspread pandas
   ```

3. **Run the script:**
   ```python
   !python scrape_parks.py
   ```

4. **Authenticate with Google:**
   - The script will prompt you to authenticate with Google
   - Follow the authentication flow to grant access to Google Sheets

## Configuration

You can modify these constants in `scrape_parks.py`:

- `PDF_LIMIT`: Number of PDFs to download (default: 20)
- `REQUEST_DELAY`: Delay in seconds between requests (default: 10)
- `TIMEOUT`: Request timeout in seconds (default: 30)

## Output

The script creates a Google Sheet with the following columns:
- `park_name`: Name of the national park
- `state`: State where the park is located
- `established_year`: Year the park was established
- `size`: Size of the park (with units)
- `url`: Link to the original PDF brochure

If Google Sheets authentication fails, the script falls back to creating a CSV file: `national_parks_data.csv`

## Example Usage

```python
from scrape_parks import NPSBrochureScraper, write_to_google_sheets

# Create scraper with custom settings
scraper = NPSBrochureScraper(max_pdfs=50, delay=5)

# Scrape parks
parks_data = scraper.scrape_parks()

# Write to Google Sheets
write_to_google_sheets(parks_data, sheet_name="My National Parks Data")
```

## Error Handling

The script includes comprehensive error handling for:
- Network failures during web scraping
- Failed PDF downloads
- PDF text extraction errors
- Data parsing issues
- Google Sheets API errors (with CSV fallback)

## Rate Limiting

The script respects a 10-second delay between requests by default to avoid overwhelming the NPS servers. This can be adjusted via the `REQUEST_DELAY` constant.

## Requirements

- Python 3.7+
- requests
- beautifulsoup4
- PyPDF2
- gspread
- pandas
- google-colab (for authentication)

## License

MIT License

## Contributing

Feel free to open issues or submit pull requests for improvements!
