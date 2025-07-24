"""
DEPRECATED: HandMeHome.py

This script has been replaced by the new Flask web interface with API-based analysis.
All scraping functionality has been removed for legal compliance.

Use the Flask web app instead:
1. cd MYTOOL/webapp
2. python app.py
"""

import pandas as pd
from datetime import datetime
# DEPRECATED: from homeharvest import scrape_property
from homeharvester_user_input import perform_calculations

def get_user_input():
    zip_code = input("Enter the zip code: ").strip()
    min_price = float(input("Enter the minimum desired listing price ($): ").strip())
    max_price = float(input("Enter the maximum desired listing price ($): ").strip())
    min_beds = int(input("Enter the minimum desired number of beds: ").strip())
    max_beds = int(input("Enter the maximum desired number of beds: ").strip())
    min_baths = int(input("Enter the minimum desired number of baths: ").strip())
    max_baths = int(input("Enter the maximum desired number of baths: ").strip())
    min_gross_profit = float(input("Enter the minimum desired gross profit per year ($): ").strip())

    return zip_code, (min_price, max_price), (min_beds, max_beds), (min_baths, max_baths), min_gross_profit

def filter_and_analyze_properties(zip_code, price_range, bed_range, bath_range, min_gross_profit):
    # Scrape properties based on zip code
    # DEPRECATED: Scraping functionality removed
    print("🚫 DEPRECATED: This script has been replaced by the Flask web interface.")
    print("Use: cd MYTOOL/webapp && python app.py")
    return
    # Original call was:
    # properties = scrape_property(location=zip_code, listing_type="for_sale", past_days=365 * 5)

    if properties.empty:
        print("No properties found for the given address.")
        return

    current_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"HomeHarvest_{current_timestamp}.csv"
    properties.to_csv(filename, index=False)

    # Read the data back
    df = pd.read_csv(filename)

    # Log the retrieved properties
    print("\nRetrieved Properties:")
    print(df.head())  # Print the first few rows of the dataframe

    # Ensure numeric data types
    df['list_price'] = pd.to_numeric(df['list_price'], errors='coerce')
    df['beds'] = pd.to_numeric(df['beds'], errors='coerce')
    df['full_baths'] = pd.to_numeric(df['full_baths'], errors='coerce')
    df['half_baths'] = pd.to_numeric(df['half_baths'], errors='coerce')

    # Check the column names and filtering criteria
    print("\nColumns in the DataFrame:")
    print(df.columns)

    print("\nFiltering Criteria:")
    print(f"Price range: {price_range}")
    print(f"Bed range: {bed_range}")
    print(f"Bath range: {bath_range}")

    # Print sample data for inspection
    print("\nSample Data:")
    print(df[['list_price', 'beds', 'full_baths', 'half_baths']].head())

    # Filter properties based on the desired price range, bed range, and bath range
    filtered_df = df[
        (df['list_price'] >= price_range[0]) & (df['list_price'] <= price_range[1]) &
        (df['beds'] >= bed_range[0]) & (df['beds'] <= bed_range[1]) &
        (df['full_baths'] + df['half_baths'] >= bath_range[0]) & (df['full_baths'] + df['half_baths'] <= bath_range[1])
        ]

    # Log the filtered properties
    print("\nFiltered Properties:")
    print(filtered_df)

    results = []

    for _, property in filtered_df.iterrows():
        input_property = property.to_dict()
        list_price = input_property['list_price'] if not pd.isna(input_property['list_price']) else input_property[
            'estimated_value']

        # Perform calculations using the original script's function
        calculations = perform_calculations(input_property, list_price)

        # Extract the gross profit from the calculations
        gross_profit = calculations.get('gross_profit_per_year')

        # Log the gross profit calculation
        print(f"\nGross profit for property {input_property['full_street_line']}: {gross_profit}")

        if gross_profit is not None and gross_profit >= min_gross_profit:
            results.append((input_property, gross_profit))

    # Sort results by gross profit
    results.sort(key=lambda x: x[1], reverse=True)

    # Display the results
    print("\nProperties meeting the criteria, sorted by highest gross profit per year:")
    for property, profit in results:
        print(
            f"\nAddress: {property['full_street_line']}, {property['city']}, {property['state']} {property['zip_code']}")
        print(f"List Price: ${property['list_price']:.2f}")
        print(f"Beds: {property['beds']}")
        print(f"Baths: {property['full_baths'] + property['half_baths']}")
        print(f"Gross Profit per Year: ${profit:.2f}")


def main():
    zip_code, price_range, bed_range, bath_range, min_gross_profit = get_user_input()
    filter_and_analyze_properties(zip_code, price_range, bed_range, bath_range, min_gross_profit)


if __name__ == "__main__":
    main()