#!/usr/bin/env python3
"""
Test ATTOM Expanded Profile to see additional data
"""

import requests
import json

# ATTOM API Configuration
API_KEY = "5cca9c8ab0556847ef60310d61f7868d"
BASE_URL = "https://api.gateway.attomdata.com/propertyapi/v1.0.0"

def test_expanded_profile():
    """Test the expanded profile endpoint"""
    print("🔍 Testing ATTOM Expanded Profile...")
    print("=" * 80)
    
    # First get the property ID from AVM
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
        # Get property ID
        response = requests.get(avm_endpoint, headers=headers, params=params)
        if response.status_code == 200:
            avm_data = response.json()
            property_id = avm_data['property'][0]['identifier']['attomId']
            print(f"🏠 Property ID: {property_id}")
            
            # Now get expanded profile
            expanded_endpoint = f"{BASE_URL}/property/expandedprofile"
            expanded_params = {"attomid": property_id}
            
            print("📡 Making Expanded Profile API request...")
            expanded_response = requests.get(expanded_endpoint, headers=headers, params=expanded_params)
            
            print(f"📊 Status: {expanded_response.status_code}")
            
            if expanded_response.status_code == 200:
                data = expanded_response.json()
                print("✅ Expanded Profile API call successful!")
                
                if 'property' in data and data['property']:
                    prop = data['property'][0]
                    
                    print("\n📋 ALL AVAILABLE DATA SECTIONS:")
                    print("=" * 80)
                    for key in prop.keys():
                        print(f"  • {key}")
                    
                    print("\n📊 DETAILED BREAKDOWN OF EXPANDED DATA:")
                    print("=" * 80)
                    
                    # Show detailed breakdown of each section
                    for key, value in prop.items():
                        print(f"\n🔹 {key.upper()}:")
                        if isinstance(value, dict):
                            for subkey, subvalue in value.items():
                                if isinstance(subvalue, dict):
                                    print(f"  • {subkey}:")
                                    for subsubkey, subsubvalue in subvalue.items():
                                        print(f"    - {subsubkey}: {subsubvalue}")
                                elif isinstance(subvalue, list):
                                    print(f"  • {subkey}: {len(subvalue)} items")
                                    for i, item in enumerate(subvalue[:3]):  # Show first 3 items
                                        print(f"    [{i}]: {item}")
                                else:
                                    print(f"  • {subkey}: {subvalue}")
                        elif isinstance(value, list):
                            print(f"  • {len(value)} items")
                            for i, item in enumerate(value[:3]):  # Show first 3 items
                                print(f"    [{i}]: {item}")
                        else:
                            print(f"  • {value}")
                    
                    # Save full response to file for detailed analysis
                    with open('attom_expanded_profile.json', 'w') as f:
                        json.dump(data, f, indent=2, default=str)
                    print(f"\n💾 Full response saved to 'attom_expanded_profile.json'")
                    
            else:
                print(f"❌ Expanded Profile API call failed: {expanded_response.text}")
                
        else:
            print(f"❌ AVM API call failed: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_expanded_profile() 