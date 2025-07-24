#!/usr/bin/env python3
"""
Test script for ATTOM API to see all available data fields
"""

import requests
import json
from datetime import datetime

# ATTOM API Configuration
API_KEY = "5cca9c8ab0556847ef60310d61f7868d"
BASE_URL = "https://api.gateway.attomdata.com/propertyapi/v1.0.0"

# Test address
TEST_ADDRESS = "1013 La Vega St, Waco, TX 76705"

def test_attom_property_search():
    """Test ATTOM Property Search API"""
    print("🔍 Testing ATTOM Property Search API...")
    print(f"📍 Address: {TEST_ADDRESS}")
    print(f"🔑 API Key: {API_KEY[:8]}...")
    print("=" * 80)
    
    # Property Search endpoint
    endpoint = f"{BASE_URL}/property/search"
    
    headers = {
        "apikey": API_KEY,
        "accept": "application/json"
    }
    
    params = {
        "address1": "1013 La Vega St",
        "address2": "Waco, TX 76705"
    }
    
    try:
        print("📡 Making API request...")
        response = requests.get(endpoint, headers=headers, params=params)
        
        print(f"📊 Response Status: {response.status_code}")
        print(f"📊 Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ API call successful!")
            print("\n📋 FULL RESPONSE DATA:")
            print("=" * 80)
            print(json.dumps(data, indent=2, default=str))
            
            # Extract and display property details
            if 'property' in data and data['property']:
                property_data = data['property'][0]
                print("\n🏠 PROPERTY DETAILS SUMMARY:")
                print("=" * 80)
                
                # Display all top-level keys
                print("📋 All available data fields:")
                for key in property_data.keys():
                    print(f"  • {key}")
                
                # Show detailed breakdown of key sections
                print("\n📊 DETAILED BREAKDOWN:")
                print("=" * 80)
                
                for key, value in property_data.items():
                    print(f"\n🔹 {key.upper()}:")
                    if isinstance(value, dict):
                        for subkey, subvalue in value.items():
                            print(f"  • {subkey}: {subvalue}")
                    elif isinstance(value, list):
                        for i, item in enumerate(value):
                            print(f"  • [{i}]: {item}")
                    else:
                        print(f"  • {value}")
                        
        else:
            print(f"❌ API call failed with status {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error making API call: {e}")

def test_attom_property_details():
    """Test ATTOM Property Details API"""
    print("\n" + "=" * 80)
    print("🔍 Testing ATTOM Property Details API...")
    print("=" * 80)
    
    # First get the property ID from search
    search_endpoint = f"{BASE_URL}/property/search"
    
    headers = {
        "apikey": API_KEY,
        "accept": "application/json"
    }
    
    params = {
        "address1": "1013 La Vega St",
        "address2": "Waco, TX 76705"
    }
    
    try:
        response = requests.get(search_endpoint, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            
            if 'property' in data and data['property']:
                property_id = data['property'][0].get('identifier', {}).get('obPropId')
                
                if property_id:
                    print(f"🏠 Found Property ID: {property_id}")
                    
                    # Property Details endpoint
                    details_endpoint = f"{BASE_URL}/property/detail"
                    details_params = {"attomid": property_id}
                    
                    print("📡 Making Property Details API request...")
                    details_response = requests.get(details_endpoint, headers=headers, params=details_params)
                    
                    print(f"📊 Details Response Status: {details_response.status_code}")
                    
                    if details_response.status_code == 200:
                        details_data = details_response.json()
                        print("✅ Property Details API call successful!")
                        print("\n📋 FULL PROPERTY DETAILS DATA:")
                        print("=" * 80)
                        print(json.dumps(details_data, indent=2, default=str))
                        
                        if 'property' in details_data and details_data['property']:
                            prop_details = details_data['property'][0]
                            print("\n🏠 PROPERTY DETAILS SUMMARY:")
                            print("=" * 80)
                            
                            # Display all top-level keys
                            print("📋 All available data fields in Property Details:")
                            for key in prop_details.keys():
                                print(f"  • {key}")
                                
                    else:
                        print(f"❌ Property Details API call failed: {details_response.text}")
                else:
                    print("❌ Could not find property ID from search results")
            else:
                print("❌ No property found in search results")
        else:
            print(f"❌ Search API call failed: {response.text}")
            
    except Exception as e:
        print(f"❌ Error in Property Details API call: {e}")

def test_attom_avm():
    """Test ATTOM AVM (Automated Valuation Model) API"""
    print("\n" + "=" * 80)
    print("🔍 Testing ATTOM AVM API...")
    print("=" * 80)
    
    avm_endpoint = f"{BASE_URL}/avm/detail"
    
    headers = {
        "apikey": API_KEY,
        "accept": "application/json"
    }
    
    params = {
        "address1": "1013 La Vega St",
        "address2": "Waco, TX 76705"
    }
    
    try:
        print("📡 Making AVM API request...")
        response = requests.get(avm_endpoint, headers=headers, params=params)
        
        print(f"📊 AVM Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ AVM API call successful!")
            print("\n📋 FULL AVM DATA:")
            print("=" * 80)
            print(json.dumps(data, indent=2, default=str))
            
        else:
            print(f"❌ AVM API call failed: {response.text}")
            
    except Exception as e:
        print(f"❌ Error in AVM API call: {e}")

if __name__ == "__main__":
    print("🚀 ATTOM API Comprehensive Test")
    print("=" * 80)
    print(f"⏰ Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Test all available endpoints
    test_attom_property_search()
    test_attom_property_details()
    test_attom_avm()
    
    print("\n" + "=" * 80)
    print("✅ ATTOM API Test Complete!")
    print("=" * 80) 