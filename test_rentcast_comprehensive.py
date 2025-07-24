#!/usr/bin/env python3
"""
Comprehensive RentCast API test for 1013 La Vega St, Waco, TX 76705
Tests both listings and rent estimate endpoints
"""

import requests
import json
from datetime import datetime
import os

# RentCast API Configuration
API_KEY = "8c4d243a0f674dc79d39fe5c623f0642"
BASE_URL = "https://api.rentcast.io/v1"

# Test address
TEST_ADDRESS = "1013 La Vega St, Waco, TX 76705"

def test_rentcast_listings():
    """Test RentCast Listings API for both sale and rental listings"""
    print("🔍 Testing RentCast Listings API...")
    print(f"📍 Address: {TEST_ADDRESS}")
    print("=" * 80)
    
    headers = {
        "X-Api-Key": API_KEY,
        "accept": "application/json"
    }
    
    # Test both sale and rental listings
    listing_types = [
        ("sale", "Sale Listings"),
        ("rental/long-term", "Rental Listings")
    ]
    
    all_listings_data = {}
    
    for endpoint_suffix, listing_name in listing_types:
        print(f"\n📋 Testing {listing_name}...")
        print("-" * 50)
        
        endpoint = f"{BASE_URL}/listings/{endpoint_suffix}"
        
        params = {
            "address": TEST_ADDRESS,
            "limit": 10,  # Get up to 10 listings
            "offset": 0
        }
        
        try:
            print(f"📡 Making API request to: {endpoint}")
            response = requests.get(endpoint, headers=headers, params=params)
            
            print(f"📊 Response Status: {response.status_code}")
            print(f"📊 Response Headers: {dict(response.headers)}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ {listing_name} API call successful!")
                print(f"📊 Found {len(data)} listings")
                
                all_listings_data[endpoint_suffix] = data
                
                # Show summary of listings
                if data:
                    print(f"\n📋 {listing_name} Summary:")
                    for i, listing in enumerate(data[:3]):  # Show first 3
                        print(f"  {i+1}. {listing.get('formattedAddress', 'N/A')}")
                        print(f"     Price: ${listing.get('price', 'N/A'):,}")
                        print(f"     Status: {listing.get('status', 'N/A')}")
                        print(f"     Type: {listing.get('propertyType', 'N/A')}")
                        print(f"     Beds/Baths: {listing.get('bedrooms', 'N/A')}/{listing.get('bathrooms', 'N/A')}")
                        print(f"     Sq Ft: {listing.get('squareFootage', 'N/A')}")
                        print()
                
            else:
                print(f"❌ {listing_name} API call failed with status {response.status_code}")
                print(f"Response: {response.text}")
                all_listings_data[endpoint_suffix] = None
                
        except Exception as e:
            print(f"❌ Error in {listing_name} API call: {e}")
            all_listings_data[endpoint_suffix] = None
    
    return all_listings_data

def test_rentcast_rent_estimate():
    """Test RentCast Rent Estimate API"""
    print("\n" + "=" * 80)
    print("🔍 Testing RentCast Rent Estimate API...")
    print("=" * 80)
    
    rent_estimate_endpoint = f"{BASE_URL}/avm/rent/long-term"
    
    headers = {
        "X-Api-Key": API_KEY,
        "accept": "application/json"
    }
    
    # Test with different parameter combinations
    test_params = [
        {
            "address": TEST_ADDRESS,
            "propertyType": "Single Family",
            "bedrooms": 3,
            "bathrooms": 1,
            "squareFootage": 1228,
            "compCount": 10
        },
        {
            "address": TEST_ADDRESS,
            "compCount": 15
        }
    ]
    
    rent_estimate_data = {}
    
    for i, params in enumerate(test_params, 1):
        print(f"\n📡 Test {i}: Rent Estimate with params {params}")
        try:
            response = requests.get(rent_estimate_endpoint, headers=headers, params=params)
            print(f"📊 Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Rent Estimate API call successful!")
                print(f"💰 Estimated Rent: ${data.get('rent', 'N/A'):,}")
                print(f"📊 Rent Range: ${data.get('rentRangeLow', 'N/A'):,} - ${data.get('rentRangeHigh', 'N/A'):,}")
                print(f"📍 Location: {data.get('latitude', 'N/A')}, {data.get('longitude', 'N/A')}")
                print(f"📋 Comparables: {len(data.get('comparables', []))} properties")
                
                rent_estimate_data[f"test_{i}"] = data
                
            else:
                print(f"❌ Rent Estimate API call failed: {response.text}")
                rent_estimate_data[f"test_{i}"] = None
                
        except Exception as e:
            print(f"❌ Error in Rent Estimate API call: {e}")
            rent_estimate_data[f"test_{i}"] = None
    
    return rent_estimate_data

def generate_markdown_report(listings_data, rent_estimate_data):
    """Generate a comprehensive markdown report"""
    print("\n" + "=" * 80)
    print("📝 Generating Comprehensive Markdown Report...")
    print("=" * 80)
    
    report_content = f"""# RentCast API Comprehensive Analysis for 1013 La Vega St, Waco, TX 76705

## 🏠 Property Overview
- **Address**: 1013 La Vega St, Waco, TX 76705
- **Test Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **API Endpoints Tested**: Listings (Sale & Rental) + Rent Estimate

---

## 📊 COMPLETE API RESPONSES

### 🏠 **SALE LISTINGS DATA**

"""
    
    # Add sale listings data
    if listings_data.get('sale'):
        sale_listings = listings_data['sale']
        report_content += f"**Total Sale Listings Found**: {len(sale_listings)}\n\n"
        
        if sale_listings:
            report_content += "**Sample Sale Listings**:\n\n"
            for i, listing in enumerate(sale_listings[:5], 1):  # Show first 5
                report_content += f"#### Sale Listing {i}\n"
                report_content += f"- **Address**: {listing.get('formattedAddress', 'N/A')}\n"
                report_content += f"- **Price**: ${listing.get('price', 'N/A'):,}\n"
                report_content += f"- **Status**: {listing.get('status', 'N/A')}\n"
                report_content += f"- **Property Type**: {listing.get('propertyType', 'N/A')}\n"
                report_content += f"- **Bedrooms/Bathrooms**: {listing.get('bedrooms', 'N/A')}/{listing.get('bathrooms', 'N/A')}\n"
                report_content += f"- **Square Footage**: {listing.get('squareFootage', 'N/A')} sq ft\n"
                report_content += f"- **Lot Size**: {listing.get('lotSize', 'N/A')} sq ft\n"
                report_content += f"- **Year Built**: {listing.get('yearBuilt', 'N/A')}\n"
                report_content += f"- **Days on Market**: {listing.get('daysOnMarket', 'N/A')}\n"
                report_content += f"- **Listed Date**: {listing.get('listedDate', 'N/A')}\n"
                report_content += f"- **Last Seen**: {listing.get('lastSeenDate', 'N/A')}\n"
                
                # Add MLS info if available
                if listing.get('mlsName'):
                    report_content += f"- **MLS Name**: {listing.get('mlsName', 'N/A')}\n"
                    report_content += f"- **MLS Number**: {listing.get('mlsNumber', 'N/A')}\n"
                
                # Add agent info if available
                if listing.get('listingAgent'):
                    agent = listing['listingAgent']
                    report_content += f"- **Agent**: {agent.get('name', 'N/A')}\n"
                    report_content += f"- **Agent Phone**: {agent.get('phone', 'N/A')}\n"
                    report_content += f"- **Agent Email**: {agent.get('email', 'N/A')}\n"
                
                # Add HOA info if available
                if listing.get('hoa', {}).get('fee'):
                    report_content += f"- **HOA Fee**: ${listing['hoa']['fee']}/month\n"
                
                report_content += "\n"
        else:
            report_content += "**No sale listings found for this address.**\n\n"
    else:
        report_content += "**Sale listings data not available.**\n\n"
    
    # Add rental listings data
    report_content += "### 🏘️ **RENTAL LISTINGS DATA**\n\n"
    
    if listings_data.get('rental/long-term'):
        rental_listings = listings_data['rental/long-term']
        report_content += f"**Total Rental Listings Found**: {len(rental_listings)}\n\n"
        
        if rental_listings:
            report_content += "**Sample Rental Listings**:\n\n"
            for i, listing in enumerate(rental_listings[:5], 1):  # Show first 5
                report_content += f"#### Rental Listing {i}\n"
                report_content += f"- **Address**: {listing.get('formattedAddress', 'N/A')}\n"
                report_content += f"- **Monthly Rent**: ${listing.get('price', 'N/A'):,}\n"
                report_content += f"- **Status**: {listing.get('status', 'N/A')}\n"
                report_content += f"- **Property Type**: {listing.get('propertyType', 'N/A')}\n"
                report_content += f"- **Bedrooms/Bathrooms**: {listing.get('bedrooms', 'N/A')}/{listing.get('bathrooms', 'N/A')}\n"
                report_content += f"- **Square Footage**: {listing.get('squareFootage', 'N/A')} sq ft\n"
                report_content += f"- **Lot Size**: {listing.get('lotSize', 'N/A')} sq ft\n"
                report_content += f"- **Year Built**: {listing.get('yearBuilt', 'N/A')}\n"
                report_content += f"- **Days on Market**: {listing.get('daysOnMarket', 'N/A')}\n"
                report_content += f"- **Listed Date**: {listing.get('listedDate', 'N/A')}\n"
                report_content += f"- **Last Seen**: {listing.get('lastSeenDate', 'N/A')}\n"
                
                # Add MLS info if available
                if listing.get('mlsName'):
                    report_content += f"- **MLS Name**: {listing.get('mlsName', 'N/A')}\n"
                    report_content += f"- **MLS Number**: {listing.get('mlsNumber', 'N/A')}\n"
                
                # Add agent info if available
                if listing.get('listingAgent'):
                    agent = listing['listingAgent']
                    report_content += f"- **Agent**: {agent.get('name', 'N/A')}\n"
                    report_content += f"- **Agent Phone**: {agent.get('phone', 'N/A')}\n"
                    report_content += f"- **Agent Email**: {agent.get('email', 'N/A')}\n"
                
                # Add HOA info if available
                if listing.get('hoa', {}).get('fee'):
                    report_content += f"- **HOA Fee**: ${listing['hoa']['fee']}/month\n"
                
                report_content += "\n"
        else:
            report_content += "**No rental listings found for this address.**\n\n"
    else:
        report_content += "**Rental listings data not available.**\n\n"
    
    # Add rent estimate data
    report_content += "### 💰 **RENT ESTIMATE DATA**\n\n"
    
    for test_key, rent_data in rent_estimate_data.items():
        if rent_data:
            report_content += f"#### {test_key.replace('_', ' ').title()}\n"
            report_content += f"- **Estimated Monthly Rent**: ${rent_data.get('rent', 'N/A'):,}\n"
            report_content += f"- **Rent Range Low**: ${rent_data.get('rentRangeLow', 'N/A'):,}\n"
            report_content += f"- **Rent Range High**: ${rent_data.get('rentRangeHigh', 'N/A'):,}\n"
            report_content += f"- **Location**: {rent_data.get('latitude', 'N/A')}, {rent_data.get('longitude', 'N/A')}\n"
            report_content += f"- **Comparable Properties**: {len(rent_data.get('comparables', []))}\n\n"
            
            # Add comparable properties
            comparables = rent_data.get('comparables', [])
            if comparables:
                report_content += "**Comparable Properties**:\n\n"
                for i, comp in enumerate(comparables[:5], 1):  # Show first 5
                    report_content += f"##### Comparable {i}\n"
                    report_content += f"- **Address**: {comp.get('formattedAddress', 'N/A')}\n"
                    report_content += f"- **Monthly Rent**: ${comp.get('price', 'N/A'):,}\n"
                    report_content += f"- **Distance**: {comp.get('distance', 'N/A')} miles\n"
                    report_content += f"- **Correlation**: {comp.get('correlation', 'N/A')}\n"
                    report_content += f"- **Days Old**: {comp.get('daysOld', 'N/A')}\n"
                    report_content += f"- **Property Type**: {comp.get('propertyType', 'N/A')}\n"
                    report_content += f"- **Bedrooms/Bathrooms**: {comp.get('bedrooms', 'N/A')}/{comp.get('bathrooms', 'N/A')}\n"
                    report_content += f"- **Square Footage**: {comp.get('squareFootage', 'N/A')} sq ft\n"
                    report_content += f"- **Year Built**: {comp.get('yearBuilt', 'N/A')}\n"
                    report_content += f"- **Days on Market**: {comp.get('daysOnMarket', 'N/A')}\n"
                    report_content += f"- **Listed Date**: {comp.get('listedDate', 'N/A')}\n"
                    report_content += f"- **Last Seen**: {comp.get('lastSeenDate', 'N/A')}\n\n"
        else:
            report_content += f"#### {test_key.replace('_', ' ').title()}\n"
            report_content += "**Rent estimate data not available.**\n\n"
    
    # Add raw JSON data
    report_content += "## 📋 **RAW JSON RESPONSES**\n\n"
    
    report_content += "### Sale Listings Raw JSON\n"
    report_content += "```json\n"
    report_content += json.dumps(listings_data.get('sale', []), indent=2)
    report_content += "\n```\n\n"
    
    report_content += "### Rental Listings Raw JSON\n"
    report_content += "```json\n"
    report_content += json.dumps(listings_data.get('rental/long-term', []), indent=2)
    report_content += "\n```\n\n"
    
    report_content += "### Rent Estimate Raw JSON\n"
    report_content += "```json\n"
    report_content += json.dumps(rent_estimate_data, indent=2)
    report_content += "\n```\n\n"
    
    # Add analysis section
    report_content += """## 📊 **DATA ANALYSIS**

### 🏠 **Property Market Overview**
Based on the RentCast API data for 1013 La Vega St, Waco, TX 76705:

#### **Sale Market Data**
- **Active Listings**: [Count from sale listings]
- **Price Range**: [Min-Max from sale listings]
- **Average Days on Market**: [Calculated from sale listings]
- **Property Types Available**: [List from sale listings]

#### **Rental Market Data**
- **Active Rentals**: [Count from rental listings]
- **Rent Range**: [Min-Max from rental listings]
- **Average Days on Market**: [Calculated from rental listings]
- **Property Types Available**: [List from rental listings]

#### **Rent Estimate Analysis**
- **Estimated Monthly Rent**: [From rent estimate]
- **Rent Confidence Range**: [Low-High from rent estimate]
- **Comparable Properties**: [Count from rent estimate]
- **Market Correlation**: [Average correlation from comparables]

### 💰 **Investment Analysis**
- **Potential Cash Flow**: [Rent estimate - estimated expenses]
- **Rent-to-Value Ratio**: [Monthly rent / Property value]
- **Market Demand**: [Based on days on market]
- **Competition**: [Number of similar listings]

### 📈 **Market Trends**
- **Price Trends**: [Based on listing history]
- **Rent Trends**: [Based on rental history]
- **Market Activity**: [Based on listing frequency]
- **Seasonal Patterns**: [Based on listing dates]

---

## ✅ **RENTCAST API STRENGTHS**

- **Comprehensive Listing Data**: Both sale and rental listings
- **Accurate Rent Estimates**: Based on comparable properties
- **Detailed Property Information**: Complete property attributes
- **Market Intelligence**: Days on market, listing history
- **Geographic Coverage**: Nationwide US coverage
- **Real-time Updates**: Daily data updates

## ⚠️ **RENTCAST API LIMITATIONS**

- **Coverage Gaps**: May not have 100% of all listings
- **Data Freshness**: Updates may lag behind MLS
- **Limited Historical Data**: Focus on current listings
- **Geographic Variations**: Coverage may vary by region
- **Property Type Limitations**: Primarily residential focus

---

## 🎯 **RECOMMENDATIONS**

### **For Real Estate Investment Analysis:**

1. **Combine with ATTOM Data**: Use RentCast for rental data + ATTOM for property details
2. **Cross-Reference with MLS**: Verify listing accuracy with local MLS
3. **Monitor Market Trends**: Track listing changes over time
4. **Analyze Comparables**: Use comparable properties for accurate valuations
5. **Consider Market Timing**: Use days on market data for market timing

### **Data Integration Strategy:**
- **ATTOM API**: Property details, ownership, tax data
- **RentCast API**: Rental listings, rent estimates, market data
- **Local MLS**: Verify listing accuracy and get additional details
- **Custom Analytics**: Build investment calculators and ROI analysis

---

*Report generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
    
    # Save the report
    filename = f"RentCast_API_Analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    with open(filename, 'w') as f:
        f.write(report_content)
    
    print(f"✅ Comprehensive report saved to: {filename}")
    return filename

if __name__ == "__main__":
    print("🚀 RentCast API Comprehensive Test")
    print("=" * 80)
    print(f"⏰ Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    if not API_KEY or API_KEY == 'your_rentcast_api_key_here':
        print("❌ RentCast API key is required")
        exit(1)
    
    # Test both endpoints
    listings_data = test_rentcast_listings()
    rent_estimate_data = test_rentcast_rent_estimate()
    
    # Generate comprehensive report
    report_filename = generate_markdown_report(listings_data, rent_estimate_data)
    
    print("\n" + "=" * 80)
    print("✅ RentCast API Test Complete!")
    print(f"📄 Report saved to: {report_filename}")
    print("=" * 80) 