"""
National Park Brochure Scraper
Scrapes park brochure links from NPS website, downloads PDFs, extracts information,
and writes results to Google Sheets.

Designed to run in Google Colab environment.
"""

import re
import time
import requests
from bs4 import BeautifulSoup
from io import BytesIO
import PyPDF2
from typing import Dict, List, Optional
import gspread
from google.colab import auth
from google.auth import default
import pandas as pd

# Configuration
NPS_BROCHURES_URL = "https://www.nps.gov/subjects/hfc/brochures.htm"
PDF_LIMIT = 20
REQUEST_DELAY = 10  # seconds between requests
TIMEOUT = 30  # request timeout in seconds


class NPSBrochureScraper:
    """Scraper for National Park Service brochures."""

    def __init__(self, max_pdfs: int = PDF_LIMIT, delay: int = REQUEST_DELAY):
        """
        Initialize the scraper.

        Args:
            max_pdfs: Maximum number of PDFs to download
            delay: Delay in seconds between requests
        """
        self.max_pdfs = max_pdfs
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def scrape_brochure_links(self) -> List[str]:
        """
        Scrape PDF brochure links from the NPS website.

        Returns:
            List of PDF URLs
        """
        print(f"Scraping brochure links from {NPS_BROCHURES_URL}...")

        try:
            response = self.session.get(NPS_BROCHURES_URL, timeout=TIMEOUT)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Find all PDF links
            pdf_links = []
            for link in soup.find_all('a', href=True):
                href = link['href']
                if href.endswith('.pdf'):
                    # Make absolute URL if relative
                    if href.startswith('http'):
                        pdf_url = href
                    elif href.startswith('/'):
                        pdf_url = f"https://www.nps.gov{href}"
                    else:
                        pdf_url = f"https://www.nps.gov/subjects/hfc/{href}"

                    pdf_links.append(pdf_url)

            print(f"Found {len(pdf_links)} PDF links")
            return pdf_links[:self.max_pdfs]

        except Exception as e:
            print(f"Error scraping brochure links: {e}")
            return []

    def download_pdf(self, url: str) -> Optional[bytes]:
        """
        Download PDF from URL.

        Args:
            url: PDF URL

        Returns:
            PDF content as bytes or None if failed
        """
        try:
            print(f"Downloading: {url}")
            response = self.session.get(url, timeout=TIMEOUT)
            response.raise_for_status()
            return response.content
        except Exception as e:
            print(f"Error downloading {url}: {e}")
            return None

    def extract_text_from_pdf(self, pdf_content: bytes) -> str:
        """
        Extract text from PDF content.

        Args:
            pdf_content: PDF file content as bytes

        Returns:
            Extracted text
        """
        try:
            pdf_file = BytesIO(pdf_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)

            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"

            return text
        except Exception as e:
            print(f"Error extracting text from PDF: {e}")
            return ""

    def parse_park_info(self, text: str, url: str) -> Dict[str, str]:
        """
        Parse park information from PDF text.

        Args:
            text: Extracted PDF text
            url: PDF URL for reference

        Returns:
            Dictionary with park information
        """
        info = {
            'url': url,
            'park_name': '',
            'state': '',
            'established_year': '',
            'size': ''
        }

        try:
            # Extract park name from URL or text
            # Try to get from URL first (e.g., /yose/... -> Yosemite)
            url_match = re.search(r'/([a-z]{4})/', url.lower())
            if url_match:
                park_code = url_match.group(1)
                info['park_name'] = park_code.upper()

            # Look for "National Park" in text
            park_name_pattern = r'([A-Z][A-Za-z\s&]+(?:National Park|National Monument|National Historic Site|National Memorial))'
            park_matches = re.findall(park_name_pattern, text)
            if park_matches:
                info['park_name'] = park_matches[0].strip()

            # Extract state - look for state names or abbreviations
            states_pattern = r'\b([A-Z]{2})\b|\b(Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming)\b'
            state_matches = re.findall(states_pattern, text)
            if state_matches:
                # Get first non-empty match
                for match in state_matches:
                    state = match[0] if match[0] else match[1]
                    if state and len(state) >= 2:
                        info['state'] = state
                        break

            # Extract established year - look for "established" or "designated" followed by year
            year_pattern = r'(?:established|designated|founded|created).*?(\d{4})|(\d{4}).*?(?:established|designated|founded|created)'
            year_matches = re.findall(year_pattern, text, re.IGNORECASE)
            if year_matches:
                for match in year_matches:
                    year = match[0] if match[0] else match[1]
                    if year and 1800 <= int(year) <= 2024:
                        info['established_year'] = year
                        break

            # Extract size - look for acres, square miles, hectares
            size_pattern = r'([\d,]+)\s*(acres?|square miles?|sq\.?\s*mi\.?|hectares?)'
            size_matches = re.findall(size_pattern, text, re.IGNORECASE)
            if size_matches:
                info['size'] = f"{size_matches[0][0]} {size_matches[0][1]}"

        except Exception as e:
            print(f"Error parsing park info: {e}")

        return info

    def scrape_parks(self) -> List[Dict[str, str]]:
        """
        Main scraping function that orchestrates the entire process.

        Returns:
            List of dictionaries with park information
        """
        print("Starting National Park brochure scraping...")
        print(f"Limit: {self.max_pdfs} PDFs")
        print(f"Delay: {self.delay} seconds between requests\n")

        # Get PDF links
        pdf_links = self.scrape_brochure_links()

        if not pdf_links:
            print("No PDF links found!")
            return []

        # Process each PDF
        parks_data = []
        for i, url in enumerate(pdf_links, 1):
            print(f"\nProcessing {i}/{len(pdf_links)}")

            # Download PDF
            pdf_content = self.download_pdf(url)
            if not pdf_content:
                continue

            # Extract text
            text = self.extract_text_from_pdf(pdf_content)
            if not text:
                print("No text extracted from PDF")
                continue

            # Parse information
            park_info = self.parse_park_info(text, url)
            parks_data.append(park_info)

            print(f"  Park: {park_info['park_name']}")
            print(f"  State: {park_info['state']}")
            print(f"  Established: {park_info['established_year']}")
            print(f"  Size: {park_info['size']}")

            # Rate limiting - wait before next request
            if i < len(pdf_links):
                print(f"Waiting {self.delay} seconds before next request...")
                time.sleep(self.delay)

        print(f"\n\nSuccessfully scraped {len(parks_data)} parks")
        return parks_data


def write_to_google_sheets(data: List[Dict[str, str]], sheet_name: str = "National Parks Data"):
    """
    Write scraped data to Google Sheets.

    Args:
        data: List of park information dictionaries
        sheet_name: Name for the Google Sheet
    """
    try:
        print("\nAuthenticating with Google...")
        # Authenticate with Google
        auth.authenticate_user()
        creds, _ = default()

        # Initialize gspread
        gc = gspread.authorize(creds)

        # Create a new spreadsheet
        print(f"Creating Google Sheet: {sheet_name}")
        spreadsheet = gc.create(sheet_name)

        # Get the first worksheet
        worksheet = spreadsheet.sheet1

        # Prepare data
        if not data:
            print("No data to write!")
            return

        # Convert to DataFrame for easier handling
        df = pd.DataFrame(data)

        # Reorder columns
        columns = ['park_name', 'state', 'established_year', 'size', 'url']
        df = df[columns]

        # Write headers
        worksheet.update('A1', [df.columns.tolist()])

        # Write data
        worksheet.update('A2', df.values.tolist())

        # Format headers
        worksheet.format('A1:E1', {
            'textFormat': {'bold': True},
            'backgroundColor': {'red': 0.8, 'green': 0.8, 'blue': 0.8}
        })

        print(f"\nData written to Google Sheet successfully!")
        print(f"Spreadsheet URL: {spreadsheet.url}")
        print(f"Total rows: {len(data)}")

        return spreadsheet.url

    except Exception as e:
        print(f"Error writing to Google Sheets: {e}")
        print("\nFalling back to CSV export...")

        # Fallback to CSV
        df = pd.DataFrame(data)
        csv_filename = "national_parks_data.csv"
        df.to_csv(csv_filename, index=False)
        print(f"Data saved to {csv_filename}")


def main():
    """Main execution function."""
    print("=" * 60)
    print("National Park Service Brochure Scraper")
    print("=" * 60)
    print()

    # Initialize scraper
    scraper = NPSBrochureScraper(max_pdfs=PDF_LIMIT, delay=REQUEST_DELAY)

    # Scrape parks
    parks_data = scraper.scrape_parks()

    if not parks_data:
        print("\nNo data collected. Exiting.")
        return

    # Write to Google Sheets
    write_to_google_sheets(parks_data)

    print("\n" + "=" * 60)
    print("Scraping completed!")
    print("=" * 60)


if __name__ == "__main__":
    # Check if running in Colab
    try:
        import google.colab
        print("Running in Google Colab environment ✓\n")
    except ImportError:
        print("Warning: Not running in Google Colab. Some features may not work.\n")

    main()
