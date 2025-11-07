"""
National Parks Data Collector using NPS API
Collects National Parks data from the NPS API and writes to Google Sheets.

Designed to run in Google Colab environment.
"""

import requests
import gspread
from google.colab import auth
from google.auth import default
import pandas as pd
from typing import List, Dict

# ============================================================================
# CONFIGURATION - PASTE YOUR VALUES HERE
# ============================================================================

# PASTE YOUR NPS API KEY HERE (get one at https://www.nps.gov/subjects/developer/get-started.htm)
API_KEY = "RU5W4P4pIdUk8l2f5nbK6NlzhSOQTEkLjqYn5g1a"

# PASTE YOUR GOOGLE SHEET URL HERE (the full URL of your Google Sheet)
SHEET_URL = "https://docs.google.com/spreadsheets/d/1JrFYN60Ac3T08d3ReKn6W24q1Ooa-2-52dyNR7K7OBA/edit?usp=sharing"

# ============================================================================
# END CONFIGURATION
# ============================================================================

# API Configuration
NPS_API_BASE_URL = "https://developer.nps.gov/api/v1/parks"
PARK_LIMIT = 50  # Maximum number of parks to collect
REQUEST_TIMEOUT = 30  # Request timeout in seconds


def fetch_parks_data(api_key: str, limit: int = PARK_LIMIT) -> List[Dict]:
    """
    Fetch National Parks data from the NPS API.

    Args:
        api_key: NPS API key
        limit: Maximum number of parks to fetch

    Returns:
        List of park data dictionaries
    """
    print(f"Fetching National Parks data from NPS API...")
    print(f"Limit: {limit} parks\n")

    try:
        # Make API request
        params = {
            'api_key': api_key,
            'limit': limit
        }

        response = requests.get(NPS_API_BASE_URL, params=params, timeout=REQUEST_TIMEOUT)

        # Check if request was successful
        if response.status_code == 200:
            data = response.json()
            parks = data.get('data', [])
            print(f"✓ Successfully retrieved {len(parks)} parks from the API\n")
            return parks
        else:
            print(f"✗ API request failed with status code: {response.status_code}")
            print(f"Response: {response.text}")
            return []

    except requests.exceptions.Timeout:
        print(f"✗ Request timed out after {REQUEST_TIMEOUT} seconds")
        return []
    except requests.exceptions.RequestException as e:
        print(f"✗ Error making API request: {e}")
        return []
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return []


def extract_park_info(parks: List[Dict]) -> List[Dict]:
    """
    Extract relevant information from parks data.

    Args:
        parks: List of park data from API

    Returns:
        List of dictionaries with extracted park information
    """
    print("Extracting park information...")

    extracted_data = []

    for i, park in enumerate(parks, 1):
        try:
            # Extract fields with graceful handling of missing data
            park_info = {
                'fullName': park.get('fullName', 'N/A'),
                'states': park.get('states', 'N/A'),
                'description': park.get('description', 'N/A'),
                'acres': park.get('acres', 'N/A'),
                'designation': park.get('designation', 'N/A')
            }

            extracted_data.append(park_info)

            # Print progress every 10 parks
            if i % 10 == 0 or i == len(parks):
                print(f"  Processed {i}/{len(parks)} parks...")

        except Exception as e:
            print(f"  Warning: Error extracting data for park {i}: {e}")
            continue

    print(f"✓ Successfully extracted data for {len(extracted_data)} parks\n")
    return extracted_data


def write_to_google_sheets(data: List[Dict], sheet_url: str):
    """
    Write parks data to Google Sheets.

    Args:
        data: List of park information dictionaries
        sheet_url: URL of the Google Sheet to write to
    """
    try:
        print("Authenticating with Google...")

        # Authenticate with Google
        auth.authenticate_user()
        creds, _ = default()

        # Initialize gspread
        gc = gspread.authorize(creds)

        print("✓ Authentication successful\n")

        # Open the spreadsheet by URL
        print("Opening Google Sheet...")
        spreadsheet = gc.open_by_url(sheet_url)

        # Get the first worksheet
        worksheet = spreadsheet.sheet1

        print("✓ Sheet opened successfully\n")

        # Prepare data
        if not data:
            print("✗ No data to write!")
            return

        # Convert to DataFrame
        print("Preparing data for export...")
        df = pd.DataFrame(data)

        # Ensure columns are in the correct order
        columns = ['fullName', 'states', 'description', 'acres', 'designation']
        df = df[columns]

        print(f"  Rows to write: {len(df)}")
        print(f"  Columns: {', '.join(columns)}\n")

        # Clear existing data
        print("Clearing existing data...")
        worksheet.clear()

        # Write headers
        print("Writing headers...")
        worksheet.update('A1', [df.columns.tolist()])

        # Write data
        print("Writing data rows...")
        worksheet.update('A2', df.values.tolist())

        # Format headers
        print("Formatting headers...")
        worksheet.format('A1:E1', {
            'textFormat': {'bold': True},
            'backgroundColor': {'red': 0.2, 'green': 0.6, 'blue': 0.9},
            'horizontalAlignment': 'CENTER'
        })

        # Auto-resize columns
        print("Adjusting column widths...")
        worksheet.columns_auto_resize(0, len(columns) - 1)

        print("\n" + "=" * 60)
        print("✓ SUCCESS! Data written to Google Sheet")
        print("=" * 60)
        print(f"Spreadsheet URL: {spreadsheet.url}")
        print(f"Total parks written: {len(data)}")
        print("=" * 60)

    except Exception as e:
        print(f"\n✗ Error writing to Google Sheets: {e}")
        print("\nFalling back to CSV export...")

        # Fallback to CSV
        try:
            df = pd.DataFrame(data)
            csv_filename = "national_parks_data.csv"
            df.to_csv(csv_filename, index=False)
            print(f"✓ Data saved to {csv_filename}")
        except Exception as csv_error:
            print(f"✗ CSV export also failed: {csv_error}")


def main():
    """Main execution function."""
    print("=" * 60)
    print("National Parks Data Collector (NPS API)")
    print("=" * 60)
    print()

    # Validate configuration
    if API_KEY == "YOUR_API_KEY_HERE":
        print("✗ ERROR: Please paste your NPS API key in the API_KEY variable")
        print("  Get an API key at: https://www.nps.gov/subjects/developer/get-started.htm")
        return

    if SHEET_URL == "YOUR_GOOGLE_SHEET_URL_HERE":
        print("✗ ERROR: Please paste your Google Sheet URL in the SHEET_URL variable")
        print("  Create a new Google Sheet and copy its URL")
        return

    print("✓ Configuration validated\n")

    # Fetch parks data from API
    parks = fetch_parks_data(API_KEY, PARK_LIMIT)

    if not parks:
        print("\n✗ No data retrieved from API. Please check:")
        print("  1. Your API key is valid")
        print("  2. You have internet connectivity")
        print("  3. The NPS API is operational")
        return

    # Extract relevant information
    parks_data = extract_park_info(parks)

    if not parks_data:
        print("\n✗ No data extracted. Exiting.")
        return

    # Write to Google Sheets
    write_to_google_sheets(parks_data, SHEET_URL)

    print("\n" + "=" * 60)
    print("Collection completed!")
    print("=" * 60)


if __name__ == "__main__":
    # Check if running in Colab
    try:
        import google.colab
        print("Running in Google Colab environment ✓\n")
    except ImportError:
        print("✗ WARNING: Not running in Google Colab")
        print("  This script requires Google Colab for authentication\n")

    main()
