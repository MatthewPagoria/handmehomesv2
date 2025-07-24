#!/usr/bin/env python3
"""
Comprehensive ATTOM API test to find all available data
"""

import requests
import json
from datetime import datetime

# ATTOM API Configuration
API_KEY = "5cca9c8ab0556847ef60310d61f7868d"
BASE_URL = "https://api.gateway.attomdata.com/propertyapi/v1.0.0"

# Test address
TEST_ADDRESS = "1013 La Vega St, Waco, TX 76705"

def test_avm_with_different_params():
    """Test AVM API with different parameter combinations"""
    print("🔍 Testing AVM API with different parameters...")
    print("=" * 80)
    
    avm_endpoint = f"{BASE_URL}/avm/detail"
    
    headers = {
        "apikey": API_KEY,
        "accept": "application/json"
    }
    
    # Test different parameter combinations
    test_params = [
        {
            "address1": "1013 La Vega St",
            "address2": "Waco, TX 76705"
        },
        {
            "address1": "1013 LA VEGA ST",
            "address2": "WACO, TX 76705"
        },
        {
            "address1": "1013 La Vega St",
            "address2": "Waco, TX 76705",
            "format": "json"
        }
    ]
    
    for i, params in enumerate(test_params, 1):
        print(f"\n📡 Test {i}: AVM with params {params}")
        try:
            response = requests.get(avm_endpoint, headers=headers, params=params)
            print(f"📊 Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Success!")
                
                if 'property' in data and data['property']:
                    prop = data['property'][0]
                    print(f"🏠 Property ID: {prop.get('identifier', {}).get('attomId')}")
                    print(f"💰 AVM Value: ${prop.get('avm', {}).get('amount', {}).get('value', 'N/A'):,}")
                    
                    # Show all available sections
                    print("\n📋 Available data sections:")
                    for key in prop.keys():
                        print(f"  • {key}")
                        
                    return data  # Return the successful data
                    
            else:
                print(f"❌ Failed: {response.text}")
                
        except Exception as e:
            print(f"❌ Error: {e}")
    
    return None

def test_property_search_with_different_auth():
    """Test Property Search with different authentication methods"""
    print("\n" + "=" * 80)
    print("🔍 Testing Property Search with different auth methods...")
    print("=" * 80)
    
    search_endpoint = f"{BASE_URL}/property/search"
    
    # Test different header combinations
    test_headers = [
        {
            "apikey": API_KEY,
            "accept": "application/json"
        },
        {
            "apikey": API_KEY,
            "accept": "application/json",
            "Content-Type": "application/json"
        },
        {
            "apikey": API_KEY,
            "accept": "application/json",
            "User-Agent": "HandMeHomes/1.0"
        }
    ]
    
    params = {
        "address1": "1013 La Vega St",
        "address2": "Waco, TX 76705"
    }
    
    for i, headers in enumerate(test_headers, 1):
        print(f"\n📡 Test {i}: Property Search with headers {list(headers.keys())}")
        try:
            response = requests.get(search_endpoint, headers=headers, params=params)
            print(f"📊 Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Success!")
                return data
            else:
                print(f"❌ Failed: {response.text}")
                
        except Exception as e:
            print(f"❌ Error: {e}")
    
    return None

def test_other_endpoints():
    """Test other available ATTOM endpoints"""
    print("\n" + "=" * 80)
    print("🔍 Testing other ATTOM endpoints...")
    print("=" * 80)
    
    headers = {
        "apikey": API_KEY,
        "accept": "application/json"
    }
    
    # Test different endpoints
    endpoints = [
        f"{BASE_URL}/property/detail",
        f"{BASE_URL}/property/expandedprofile",
        f"{BASE_URL}/property/saleshistory",
        f"{BASE_URL}/property/taxhistory",
        f"{BASE_URL}/property/owner",
        f"{BASE_URL}/property/assessment",
        f"{BASE_URL}/property/comp",
        f"{BASE_URL}/property/compsearch"
    ]
    
    # First get the property ID from AVM
    avm_data = test_avm_with_different_params()
    if avm_data and 'property' in avm_data and avm_data['property']:
        property_id = avm_data['property'][0].get('identifier', {}).get('attomId')
        
        if property_id:
            print(f"🏠 Using Property ID: {property_id}")
            
            for endpoint in endpoints:
                print(f"\n📡 Testing endpoint: {endpoint.split('/')[-1]}")
                try:
                    params = {"attomid": property_id}
                    response = requests.get(endpoint, headers=headers, params=params)
                    print(f"📊 Status: {response.status_code}")
                    
                    if response.status_code == 200:
                        data = response.json()
                        print("✅ Success!")
                        print(f"📋 Data keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
                        
                        # Show sample data
                        if isinstance(data, dict) and 'property' in data and data['property']:
                            prop = data['property'][0]
                            print(f"📊 Property sections: {list(prop.keys())}")
                    else:
                        print(f"❌ Failed: {response.text[:200]}...")
                        
                except Exception as e:
                    print(f"❌ Error: {e}")

def analyze_avm_data(data):
    """Analyze the AVM data in detail"""
    if not data or 'property' not in data or not data['property']:
        return
    
    print("\n" + "=" * 80)
    print("📊 DETAILED AVM DATA ANALYSIS")
    print("=" * 80)
    
    prop = data['property'][0]
    
    print("🏠 PROPERTY IDENTIFIERS:")
    print(f"  • ATTOM ID: {prop.get('identifier', {}).get('attomId')}")
    print(f"  • FIPS: {prop.get('identifier', {}).get('fips')}")
    print(f"  • APN: {prop.get('identifier', {}).get('apn')}")
    
    print("\n📍 ADDRESS INFORMATION:")
    addr = prop.get('address', {})
    print(f"  • Line 1: {addr.get('line1')}")
    print(f"  • Line 2: {addr.get('line2')}")
    print(f"  • One Line: {addr.get('oneLine')}")
    print(f"  • Locality: {addr.get('locality')}")
    print(f"  • Postal Code: {addr.get('postal1')}")
    print(f"  • County: {addr.get('countrySubd')}")
    
    print("\n🗺️ LOCATION DATA:")
    loc = prop.get('location', {})
    print(f"  • Latitude: {loc.get('latitude')}")
    print(f"  • Longitude: {loc.get('longitude')}")
    print(f"  • Accuracy: {loc.get('accuracy')}")
    print(f"  • Distance: {loc.get('distance')}")
    
    print("\n🏗️ BUILDING INFORMATION:")
    bldg = prop.get('building', {})
    size = bldg.get('size', {})
    print(f"  • Building Size: {size.get('bldgsize')} sq ft")
    print(f"  • Living Size: {size.get('livingsize')} sq ft")
    print(f"  • Gross Size: {size.get('grosssize')} sq ft")
    
    rooms = bldg.get('rooms', {})
    print(f"  • Bedrooms: {rooms.get('beds')}")
    print(f"  • Bathrooms: {rooms.get('bathstotal')}")
    print(f"  • Total Rooms: {rooms.get('roomsTotal')}")
    
    construction = bldg.get('construction', {})
    print(f"  • Construction Type: {construction.get('constructiontype')}")
    print(f"  • Foundation: {construction.get('foundationtype')}")
    print(f"  • Roof Cover: {construction.get('roofcover')}")
    print(f"  • Wall Type: {construction.get('wallType')}")
    
    parking = bldg.get('parking', {})
    print(f"  • Garage Type: {parking.get('garagetype')}")
    print(f"  • Parking Spaces: {parking.get('prkgSpaces')}")
    print(f"  • Parking Size: {parking.get('prkgSize')} sq ft")
    
    print("\n💰 VALUATION DATA:")
    avm = prop.get('avm', {})
    amount = avm.get('amount', {})
    print(f"  • Current Value: ${amount.get('value', 'N/A'):,}")
    print(f"  • High Value: ${amount.get('high', 'N/A'):,}")
    print(f"  • Low Value: ${amount.get('low', 'N/A'):,}")
    print(f"  • Value Range: ${amount.get('valueRange', 'N/A'):,}")
    print(f"  • Confidence Score: {amount.get('scr', 'N/A')}")
    
    calculations = avm.get('calculations', {})
    print(f"  • Price per Sq Ft: ${calculations.get('perSizeUnit', 'N/A')}")
    print(f"  • Tax Ratio: {calculations.get('ratioTaxValue', 'N/A')}")
    
    avm_change = avm.get('AVMChange', {})
    print(f"  • Last Month Value: ${avm_change.get('avmlastmonthvalue', 'N/A'):,}")
    print(f"  • Amount Change: ${avm_change.get('avmamountchange', 'N/A'):,}")
    print(f"  • Percent Change: {avm_change.get('avmpercentchange', 'N/A')}%")
    
    print("\n🏞️ LOT INFORMATION:")
    lot = prop.get('lot', {})
    print(f"  • Lot Size (acres): {lot.get('lotsize1', 'N/A')}")
    print(f"  • Lot Size (sq ft): {lot.get('lotsize2', 'N/A')}")
    print(f"  • Frontage: {lot.get('frontage', 'N/A')} ft")
    print(f"  • Depth: {lot.get('depth', 'N/A')} ft")
    print(f"  • Pool Type: {lot.get('pooltype', 'N/A')}")
    
    print("\n📋 SUMMARY:")
    summary = prop.get('summary', {})
    print(f"  • Property Type: {summary.get('propertyType', 'N/A')}")
    print(f"  • Year Built: {summary.get('yearbuilt', 'N/A')}")
    print(f"  • Property Class: {summary.get('propclass', 'N/A')}")
    print(f"  • Legal Description: {summary.get('legal1', 'N/A')}")
    
    print("\n🔧 UTILITIES:")
    utilities = prop.get('utilities', {})
    print(f"  • Heating: {utilities.get('heatingtype', 'N/A')}")
    print(f"  • Cooling: {utilities.get('coolingtype', 'N/A')}")
    
    print("\n📅 VINTAGE:")
    vintage = prop.get('vintage', {})
    print(f"  • Last Modified: {vintage.get('lastModified', 'N/A')}")
    print(f"  • Publication Date: {vintage.get('pubDate', 'N/A')}")

if __name__ == "__main__":
    print("🚀 ATTOM API Comprehensive Analysis")
    print("=" * 80)
    print(f"⏰ Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Test AVM first (this works)
    avm_data = test_avm_with_different_params()
    
    # Analyze the AVM data in detail
    if avm_data:
        analyze_avm_data(avm_data)
    
    # Test other endpoints
    test_other_endpoints()
    
    # Test property search with different auth
    search_data = test_property_search_with_different_auth()
    
    print("\n" + "=" * 80)
    print("✅ ATTOM API Analysis Complete!")
    print("=" * 80) 