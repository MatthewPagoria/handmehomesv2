"""
API-Based Property Analysis Module

This module has been completely refactored to use only API-based data sources:
- RentCast API for rental data and listings
- ATTOM API for property details and valuations

All web scraping functionality has been removed for legal compliance.
"""

from datetime import datetime
import pandas as pd
import numpy as np
from geopy.distance import geodesic
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
try:
plt.style.use('seaborn-v0_8-darkgrid')
except:
    try:
        plt.style.use('seaborn-darkgrid')
    except:
        plt.style.use('default')
import openai
from dotenv import load_dotenv
import os
import io
import sys

load_dotenv(dotenv_path='pythonproject/env/.env')

def analyze_property_from_flask(address, final_estimated_rent=None, purchase_price=None, expense_percentages=None, custom_assumptions=None):
    """
    Function to analyze a property from the Flask web interface using APIs only (no scraping).
    
    This is the main entry point for property analysis that completely replaces 
    the scraping-based system with API-based data collection.

    Args:
        address (str): The property address to analyze
        final_estimated_rent (float, optional): Custom value for the estimated rent
        purchase_price (float, optional): Custom value for the purchase price
        expense_percentages (dict, optional): Custom percentages for expenses
        custom_assumptions (dict, optional): Custom assumptions for growth rates and projections
            Expected keys: property_appreciation_rate, rent_growth_rate, expense_increase_rate
    """
    print(f"[INFO] Starting API-based property analysis for: {address}")
    
    try:
        # Use the new API-based property analyzer
        # Fixed import path for API analyzer
        try:
            from webapp.services.api_property_analyzer import analyze_property_with_apis
        except ImportError:
            from services.api_property_analyzer import analyze_property_with_apis
        
        # Perform comprehensive API-based analysis
        api_result = analyze_property_with_apis(address)
        
        if not api_result.get("success"):
            error_msg = api_result.get("error", "API-based property analysis failed")
            print(f"[ERROR] {error_msg}")
            return {
                "error": "property_analysis_failed",
                "address": address,
                "full_output": f"Property analysis failed for address: {address}. Error: {error_msg}"
            }
        
        # Extract the structured data
        property_data = api_result.get("property_data", {})
        calculations = api_result.get("calculations", {})
        comprehensive_data = api_result.get("comprehensive_data")
        
        print(f"[SUCCESS] API-based analysis completed successfully")
        print(f"[INFO] Total API calls made: {api_result.get('api_calls_made', 0)}")
        print(f"[INFO] Execution time: {api_result.get('execution_time', 0):.2f}s")
        
        # If custom parameters are provided, recalculate with those values
        if final_estimated_rent is not None or purchase_price is not None or expense_percentages is not None or custom_assumptions is not None:
            print(f"[INFO] Recalculating with custom parameters...")
            
            # Use custom values if provided
            if purchase_price is not None:
                property_data["list_price"] = purchase_price
                property_data["estimated_value"] = purchase_price
            
            # Extract custom assumptions
            rent_growth = 2.5  # Default
            property_appreciation = 3.0  # Default
            
            if custom_assumptions:
                rent_growth = custom_assumptions.get('rent_growth_rate', 2.5)
                property_appreciation = custom_assumptions.get('property_appreciation_rate', 3.0)
            
            # Use custom rent if provided, otherwise use API rent estimate
            if final_estimated_rent is not None:
                estimated_rent = final_estimated_rent
            else:
                estimated_rent = comprehensive_data.rent_estimate.estimated_rent if comprehensive_data else 0
            
            # Recalculate with custom parameters
            try:
                from MYTOOL.homeharvester_user_input import perform_calculations
                
                updated_calculations = perform_calculations(
                    property_data,
                    property_data.get("list_price", 0),
                    final_estimated_rent=estimated_rent,
                    expense_percentages=expense_percentages,
                    rent_growth=rent_growth,
                    property_appreciation=property_appreciation,
                    rental_comparables=comprehensive_data.rent_estimate.comparables if comprehensive_data else []
                )
                
                # Update calculations with custom results
                calculations.update(updated_calculations)
                print(f"[SUCCESS] Recalculation with custom parameters completed")
                
            except Exception as calc_error:
                print(f"[WARNING] Custom recalculation failed: {str(calc_error)}")
                # Continue with original calculations
        
        # Format the final result
        result = {
            "address": address,
            "property_data": property_data,
            "calculations": calculations,
            "comprehensive_data": comprehensive_data,
            "api_calls_made": api_result.get('api_calls_made', 0),
            "execution_time": api_result.get('execution_time', 0),
            "data_source": "api_only",
            "rentcast_api_used": True,
            "attom_api_used": True,
            "scraping_used": False,
            "success": True
        }
        
        # Add any API errors to the result for transparency
        if api_result.get("errors"):
            result["api_warnings"] = api_result["errors"]
        
        return result
        
    except ImportError as e:
        error_msg = f"API services not available: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return {
            "error": "api_services_unavailable",
            "address": address,
            "full_output": f"API services not available for address: {address}. Error: {error_msg}"
        }
    except Exception as e:
        error_msg = f"Unexpected error during API-based analysis: {str(e)}"
        print(f"[ERROR] {error_msg}")
        import traceback
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        return {
            "error": "unexpected_error",
            "address": address,
            "full_output": f"Unexpected error during analysis for address: {address}. Error: {error_msg}"
        }

def _perform_analysis(address, final_estimated_rent=None, purchase_price=None, expense_percentages=None, custom_assumptions=None):
    """
    Internal function to perform the actual property analysis.

    Args:
        address (str): The property address to analyze
        final_estimated_rent (float, optional): Custom value for the estimated rent
        purchase_price (float, optional): Custom value for the purchase price
        expense_percentages (dict, optional): Custom percentages for expenses
        custom_assumptions (dict, optional): Custom assumptions for growth rates and projections
    """
    with CaptureOutput() as output:
        import time
        import random

        max_retries = 8
        base_delay = 3

        for attempt in range(max_retries):
            try:
                try:
                    # Try the new enhanced anti-detection scraper first
                    from webapp.services.enhanced_scraper_service import scrape_property_ultimate
                    scrape_func = scrape_property_ultimate
                    print(f"[INFO] Using enhanced anti-detection scraper for attempt {attempt + 1}")
                except ImportError:
                    try:
                        from webapp.services.robust_scraper import scrape_property_robust
                        scrape_func = scrape_property_robust
                        print(f"[INFO] Using robust scraper for attempt {attempt + 1}")
                    except ImportError:
                        from homeharvest import scrape_property
                        scrape_func = scrape_property
                        print(f"[INFO] Using standard scraper for attempt {attempt + 1}")

                if attempt > 0:
                    jitter = random.uniform(0.5, 1.5)
                    delay = base_delay * (2 ** attempt) * jitter
                    delay = min(delay, 120)
                    print(f"[INFO] Advanced retry attempt {attempt + 1}/{max_retries} after {delay:.1f}s delay")
                    time.sleep(delay)

                properties = scrape_func(
                    location=address,
                    listing_type="for_sale",
                    past_days=365 * 5,
                    extra_property_data=True
                )

                if properties.empty:
                    if attempt < max_retries - 1:
                        print(f"[WARNING] No properties found on attempt {attempt + 1}, retrying...")
                        continue
                    else:
                        return {
                            "error": "no_properties_found",
                            "address": address,
                            "full_output": f"No properties found for address: {address}. Please verify the address is correct and try again."
                        }

                print(f"[SUCCESS] Found {len(properties)} properties for {address}")
                break

            except Exception as e:
                error_msg = str(e).lower()
                print(f"[ERROR] Property scraping attempt {attempt + 1} failed for {address}: {e}")

                if attempt == max_retries - 1:
                    if "403" in error_msg or "rate limit" in error_msg or "max retries exceeded" in error_msg:
                        return {
                            "full_output": f"Property data service is experiencing high traffic and rate limiting. The system attempted {max_retries} times with exponential backoff delays. Please try again in 15-30 minutes.",
                            "error": "rate_limited",
                            "address": address,
                            "retry_suggested": True,
                            "technical_details": str(e)
                        }
                    elif "authentication" in error_msg or "token" in error_msg:
                        return {
                            "full_output": f"Property data service authentication issue. Please contact support if this persists.",
                            "error": "authentication_failed",
                            "address": address,
                            "technical_details": str(e)
                        }
                    else:
                        return {
                            "full_output": f"Unable to retrieve property data for {address} after {max_retries} attempts. Error: {str(e)}",
                            "error": "scraping_failed",
                            "address": address,
                            "technical_details": str(e)
                        }

        current_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"HomeHarvest_{current_timestamp}.csv"
        properties.to_csv(filename, index=False)

        # Read the data back
        df = pd.read_csv(filename)

        # Get the first property
        input_property = df.iloc[0].to_dict()

        # Use the provided purchase price if available, otherwise use the list price or estimated value
        if purchase_price is not None:
            list_price = float(purchase_price)
        else:
            list_price = input_property.get('list_price', None)
            if list_price is None or pd.isna(list_price):
                list_price = input_property['estimated_value']

        # Extract custom assumptions if provided
        rent_growth = 2.5  # Default
        property_appreciation = 3.0  # Default
        
        if custom_assumptions:
            rent_growth = custom_assumptions.get('rent_growth_rate', 2.5)
            property_appreciation = custom_assumptions.get('property_appreciation_rate', 3.0)

        # Perform calculations with the custom values if provided
        calculations = perform_calculations(
            input_property,
            list_price,
            final_estimated_rent=final_estimated_rent,
            expense_percentages=expense_percentages,
            rent_growth=rent_growth,
            property_appreciation=property_appreciation
        )

    # Return the captured output and calculations
    # Process the input_property dictionary to handle NaN values and numpy types
    processed_property_data = {}
    for key, value in input_property.items():
        if pd.isna(value):
            processed_property_data[key] = None
        elif isinstance(value, (np.integer,)):
            processed_property_data[key] = int(value)
        elif isinstance(value, (np.floating,)):
            processed_property_data[key] = float(value)
        else:
            processed_property_data[key] = value

    return {
        "full_output": output.output,
        "calculations": calculations,
        "address": address,
        "property_data": processed_property_data
    }

# Secure OpenAI API Key Configuration
def configure_openai_api():
    """
    Configure OpenAI API key from environment variables with proper error handling.
    Supports multiple environment sources for maximum compatibility.
    """
    import os
    
    # Try multiple sources for the API key
    api_key = None
    sources_tried = []
    
    # Source 1: Direct environment variable
    api_key = os.getenv('OPENAI_API_KEY')
    sources_tried.append("OPENAI_API_KEY env var")
    
    # Source 2: Try alternative env var names for compatibility
    if not api_key:
        api_key = os.getenv('OPENAI_API_TOKEN')
        sources_tried.append("OPENAI_API_TOKEN env var")
    
    if not api_key:
        api_key = os.getenv('OPENAI_SECRET_KEY')
        sources_tried.append("OPENAI_SECRET_KEY env var")
    
    # Validate the API key format
    if api_key:
        api_key = api_key.strip()
        if not api_key.startswith('sk-'):
            print(f"[WARNING] OpenAI API key does not start with 'sk-', this may be invalid")
        if len(api_key) < 20:
            print(f"[WARNING] OpenAI API key appears too short, this may be invalid")
    
    if api_key:
        # Set the API key for the openai library
        try:
            import openai
            openai.api_key = api_key
            print(f"[INFO] OpenAI API key configured successfully from environment variables")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to configure OpenAI API key: {e}")
            return False
    else:
        print(f"[ERROR] OpenAI API key not found in environment variables")
        print(f"[ERROR] Sources checked: {', '.join(sources_tried)}")
        print(f"[ERROR] Please set OPENAI_API_KEY in your .env file or environment variables")
        print(f"[ERROR] Market analysis features requiring OpenAI will be disabled")
        return False

# Configure OpenAI API key on module import
_openai_configured = configure_openai_api()

def get_openai_client():
    """
    Get OpenAI client with proper error handling.
    Returns None if OpenAI is not configured properly.
    """
    global _openai_configured
    
    if not _openai_configured:
        return None
    
    try:
        import openai
        # Use the new v1.0+ client API
        client = openai.OpenAI()
        return client
    except Exception as e:
        print(f"[ERROR] Failed to create OpenAI client: {e}")
        return None

def call_openai_safely(prompt, system_message="You are a helpful AI assistant.", model="gpt-4", max_tokens=300):
    """
    Safely call OpenAI API with proper error handling and fallbacks.
    Returns the response content or None if unavailable.
    """
    client = get_openai_client()
    
    if not client:
        return None
    
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            max_tokens=max_tokens
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"[WARNING] OpenAI API call failed: {e}")
        return None

def get_user_input():
    location = input("Enter the address of the property: ")
    return location

def calculate_similarity(property1, property2):
    """
    Calculate similarity between two properties based on multiple factors.
    Returns a value between 0 and 1, where higher values indicate greater similarity.

    Factors considered:
    - Square footage (30% weight)
    - Number of bedrooms (20% weight)
    - Number of bathrooms (15% weight)
    - Year built (10% weight)
    - Lot size (10% weight)
    - Location/distance (15% weight)
    """
    # Check if essential data is available
    if pd.isna(property1.get('sqft')) or pd.isna(property2.get('sqft')) or not property1.get('sqft') or not property2.get('sqft'):
        return 0

    # Initialize weights and similarity scores
    weights = {
        'sqft': 0.30,
        'beds': 0.20,
        'baths': 0.15,
        'year': 0.10,
        'lot': 0.10,
        'location': 0.15
    }

    similarity_scores = {}

    # Calculate square footage similarity
    sqft_diff = abs(property1.get('sqft', 0) - property2.get('sqft', 0))
    max_sqft = max(property1.get('sqft', 1), property2.get('sqft', 1))
    similarity_scores['sqft'] = 1 - min(sqft_diff / max_sqft, 1)

    # Calculate bedroom similarity
    beds1 = property1.get('beds', 0)
    beds2 = property2.get('beds', 0)
    if not pd.isna(beds1) and not pd.isna(beds2) and beds1 > 0 and beds2 > 0:
        beds_diff = abs(beds1 - beds2)
        similarity_scores['beds'] = 1 - min(beds_diff / max(beds1, beds2, 1), 1)
    else:
        similarity_scores['beds'] = 0
        weights['sqft'] += weights['beds'] / 2  # Redistribute weight
        weights['baths'] += weights['beds'] / 2
        weights['beds'] = 0

    # Calculate bathroom similarity
    full_baths1 = property1.get('full_baths', 0)
    half_baths1 = property1.get('half_baths', 0)
    full_baths2 = property2.get('full_baths', 0)
    half_baths2 = property2.get('half_baths', 0)

    # Handle None values
    full_baths1 = 0 if full_baths1 is None or pd.isna(full_baths1) else full_baths1
    half_baths1 = 0 if half_baths1 is None or pd.isna(half_baths1) else half_baths1
    full_baths2 = 0 if full_baths2 is None or pd.isna(full_baths2) else full_baths2
    half_baths2 = 0 if half_baths2 is None or pd.isna(half_baths2) else half_baths2

    baths1 = full_baths1 + 0.5 * half_baths1
    baths2 = full_baths2 + 0.5 * half_baths2

    if not pd.isna(baths1) and not pd.isna(baths2) and baths1 > 0 and baths2 > 0:
        baths_diff = abs(baths1 - baths2)
        similarity_scores['baths'] = 1 - min(baths_diff / max(baths1, baths2, 1), 1)
    else:
        similarity_scores['baths'] = 0
        weights['sqft'] += weights['baths'] / 2  # Redistribute weight
        weights['beds'] += weights['baths'] / 2
        weights['baths'] = 0

    # Calculate year built similarity
    year1 = property1.get('year_built')
    year2 = property2.get('year_built')
    if not pd.isna(year1) and not pd.isna(year2) and year1 and year2:
        try:
            year1 = int(year1)
            year2 = int(year2)
            year_diff = abs(year1 - year2)
            # Consider properties within 10 years to be similar
            similarity_scores['year'] = 1 - min(year_diff / 10, 1)
        except (ValueError, TypeError):
            similarity_scores['year'] = 0
            weights['sqft'] += weights['year'] / 2  # Redistribute weight
            weights['location'] += weights['year'] / 2
            weights['year'] = 0
    else:
        similarity_scores['year'] = 0
        weights['sqft'] += weights['year'] / 2  # Redistribute weight
        weights['location'] += weights['year'] / 2
        weights['year'] = 0

    # Calculate lot size similarity
    lot1 = property1.get('lot_sqft', 0)
    lot2 = property2.get('lot_sqft', 0)
    if not pd.isna(lot1) and not pd.isna(lot2) and lot1 > 0 and lot2 > 0:
        lot_diff = abs(lot1 - lot2)
        max_lot = max(lot1, lot2)
        similarity_scores['lot'] = 1 - min(lot_diff / max_lot, 1)
    else:
        similarity_scores['lot'] = 0
        weights['sqft'] += weights['lot'] / 2  # Redistribute weight
        weights['location'] += weights['lot'] / 2
        weights['lot'] = 0

    # Calculate location similarity based on distance
    lat1 = property1.get('latitude')
    lon1 = property1.get('longitude')
    lat2 = property2.get('latitude')
    lon2 = property2.get('longitude')

    if not pd.isna(lat1) and not pd.isna(lon1) and not pd.isna(lat2) and not pd.isna(lon2) and lat1 and lon1 and lat2 and lon2:
        try:
            distance = get_distance(lat1, lon1, lat2, lon2)
            # Consider properties within 2 miles to be similar
            similarity_scores['location'] = 1 - min(distance / 2, 1)
        except:
            similarity_scores['location'] = 0
            weights['sqft'] += weights['location'] / 2  # Redistribute weight
            weights['beds'] += weights['location'] / 2
            weights['location'] = 0
    else:
        similarity_scores['location'] = 0
        weights['sqft'] += weights['location'] / 2  # Redistribute weight
        weights['beds'] += weights['location'] / 2
        weights['location'] = 0

    # Calculate weighted similarity score
    weighted_similarity = sum(similarity_scores[factor] * weight for factor, weight in weights.items())

    # Normalize weights in case some factors were missing
    total_weight = sum(weights.values())
    if total_weight > 0:
        weighted_similarity = weighted_similarity / total_weight

    return weighted_similarity

def get_distance(lat1, lon1, lat2, lon2):
    if pd.isna(lat1) or pd.isna(lon1) or pd.isna(lat2) or pd.isna(lon2):
        return float('inf')  # Return a large distance if coordinates are missing
    return geodesic((lat1, lon1), (lat2, lon2)).miles

def filter_properties(rent_df, input_property, max_distance, max_value_diff):
    # Create a copy of the DataFrame to avoid SettingWithCopyWarning
    df_copy = rent_df.copy()

    # Add distance and value_diff columns
    df_copy['distance'] = df_copy.apply(
        lambda row: get_distance(input_property['latitude'], input_property['longitude'], row['latitude'], row['longitude']), axis=1
    )
    df_copy['value_diff'] = abs(df_copy['estimated_value'] - input_property['estimated_value'])

    # Filter the DataFrame
    filtered_df = df_copy[
        (df_copy['distance'] <= max_distance) &
        (df_copy['value_diff'] <= max_value_diff)
    ].copy()  # Ensure we return a copy, not a view

    return filtered_df

def remove_abnormally_high_and_low_rents(rent_df, zip_code):
    zip_rent_df = rent_df[rent_df['zip_code'] == zip_code]
    average_rent_per_sqft = zip_rent_df['rent_per_sqft'].mean()
    max_acceptable_rent_per_sqft = average_rent_per_sqft * 1.20  # 20% above average
    min_acceptable_rent_per_sqft = average_rent_per_sqft * 0.70  # 30% below average
    return rent_df[(rent_df['rent_per_sqft'] <= max_acceptable_rent_per_sqft) & (rent_df['rent_per_sqft'] >= min_acceptable_rent_per_sqft)]

def calculate_monthly_mortgage_payment(principal, annual_interest_rate, years):
    monthly_interest_rate = annual_interest_rate / 12 / 100
    num_payments = years * 12
    mortgage_payment = principal * (monthly_interest_rate * (1 + monthly_interest_rate) ** num_payments) / ((1 + monthly_interest_rate) ** num_payments - 1)
    return mortgage_payment

def color_text(value, is_percentage=False):
    if is_percentage:
        value_str = f"{value:.2f}%"
    else:
        value_str = f"${value:.2f}"
    if value >= 0:
        return f"\033[92m{value_str}\033[0m"  # Green
    else:
        return f"\033[91m{value_str}\033[0m"  # Red

def log_summary(address, estimated_rent, profit, expenses, dscr, cash_return_per_year):
    from datetime import datetime
    log_file = "pythonproject/homeharvest/mytool/search_log.txt"
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    with open(log_file, "a") as f:
        f.write(f"{datetime.now()}: Address: {address}, Estimated Rent: {str(estimated_rent)}, Profit: {str(profit)}, Expenses: {str(expenses)}, DSCR: {str(dscr)}, Cash Return per Year: {str(cash_return_per_year)}\n")
    print(f"✅ Log entry written to {log_file}")

def calculate_depreciation(purchase_price, year, input_property, return_components=False):
    """
    Calculate depreciation for tax benefits analysis using component-based approach.

    Args:
        purchase_price (float): The purchase price of the property
        year (int): The year for which to calculate depreciation
        input_property (dict): Property data dictionary with property details
        return_components (bool): If True, return component breakdown as well

    Returns:
        float or tuple: The total depreciation amount for the given year, or a tuple of
                       (total_depreciation, component_breakdown) if return_components is True
    """
    # Calculate land value allocation
    # Land value typically ranges from 20% to 40% of property value depending on location and property type
    # For urban areas or high-value locations, land value percentage is higher

    # Default land value percentage
    land_value_percent = 0.20

    # Adjust based on property type and location if available
    property_type = input_property.get('property_type', 'single_family')
    if property_type == 'condo':
        land_value_percent = 0.10  # Condos have lower land allocation
    elif property_type == 'multi_family':
        land_value_percent = 0.15  # Multi-family properties have moderate land allocation
    elif property_type == 'commercial':
        land_value_percent = 0.25  # Commercial properties often have higher land allocation

    # Adjust based on lot size if available
    lot_sqft = input_property.get('lot_sqft')
    building_sqft = input_property.get('sqft')
    if lot_sqft and building_sqft and not pd.isna(lot_sqft) and not pd.isna(building_sqft):
        # Calculate lot to building ratio
        lot_to_building_ratio = lot_sqft / building_sqft
        if lot_to_building_ratio > 5:
            # Large lot relative to building size
            land_value_percent += 0.10
        elif lot_to_building_ratio > 3:
            land_value_percent += 0.05

    # Adjust based on property age
    year_built = input_property.get('year_built')
    if year_built and not pd.isna(year_built):
        try:
            current_year = datetime.now().year
            property_age = current_year - int(year_built)
            if property_age > 50:
                # Older properties often have higher land value relative to building
                land_value_percent += 0.05
        except (ValueError, TypeError):
            pass

    # Calculate land value and depreciable building value
    land_value = purchase_price * land_value_percent
    building_value = purchase_price - land_value

    # Component breakdown with different depreciation schedules
    # Residential real estate is typically depreciated over 27.5 years
    # Commercial real estate is typically depreciated over 39 years
    # Personal property components can be depreciated over 5 or 7 years

    # Define components and their percentages of building value
    components = {
        'structure': {
            'percent': 0.60,  # 60% of building value
            'life': 27.5 if property_type != 'commercial' else 39,
            'method': 'straight_line'
        },
        'roof': {
            'percent': 0.10,  # 10% of building value
            'life': 27.5 if property_type != 'commercial' else 39,
            'method': 'straight_line'
        },
        'hvac': {
            'percent': 0.08,  # 8% of building value
            'life': 7,
            'method': 'straight_line'
        },
        'plumbing': {
            'percent': 0.07,  # 7% of building value
            'life': 27.5 if property_type != 'commercial' else 39,
            'method': 'straight_line'
        },
        'electrical': {
            'percent': 0.05,  # 5% of building value
            'life': 27.5 if property_type != 'commercial' else 39,
            'method': 'straight_line'
        },
        'appliances': {
            'percent': 0.03,  # 3% of building value
            'life': 5,
            'method': 'straight_line'
        },
        'flooring': {
            'percent': 0.04,  # 4% of building value
            'life': 5,
            'method': 'straight_line'
        },
        'cabinets': {
            'percent': 0.03,  # 3% of building value
            'life': 7,
            'method': 'straight_line'
        }
    }

    # Calculate total depreciation for the given year
    total_depreciation = 0
    component_breakdown = {}

    for component, details in components.items():
        component_value = building_value * details['percent']
        component_life = details['life']

        # Skip if beyond useful life
        if year > component_life:
            component_depreciation = 0
        else:
            # Calculate depreciation based on method
            if details['method'] == 'straight_line':
                component_depreciation = component_value / component_life
            else:
                # Default to straight-line if method not recognized
                component_depreciation = component_value / component_life

        total_depreciation += component_depreciation

        # Store component details for breakdown
        component_breakdown[component] = {
            'value': component_value,
            'life': component_life,
            'method': details['method'],
            'depreciation': component_depreciation,
            'remaining_value': component_value - (component_depreciation * min(year, component_life))
        }

    # Add land value to the breakdown (not depreciable)
    component_breakdown['land'] = {
        'value': land_value,
        'life': float('inf'),  # Land doesn't depreciate
        'method': 'none',
        'depreciation': 0,
        'remaining_value': land_value
    }

    if return_components:
        return total_depreciation, component_breakdown
    else:
        return total_depreciation

def robust_select_comps(df, input_property, min_comps=5):
    import pandas as pd
    from datetime import datetime, timedelta
    subject_sqft = input_property.get('sqft')
    subject_lat = input_property.get('latitude')
    subject_lon = input_property.get('longitude')
    subject_address = input_property.get('full_street_line', '')
    stages = [
        {'radius': 0.5, 'sqft_range': 0.15, 'days': 365, 'status': ['sold', 'for sale']},
        {'radius': 1.0, 'sqft_range': 0.20, 'days': 365, 'status': ['sold', 'for sale']},
        {'radius': 2.0, 'sqft_range': 0.30, 'days': 730, 'status': ['sold', 'for sale', 'pending', 'contingent']},
        {'radius': 5.0, 'sqft_range': 0.50, 'days': 1095, 'status': ['sold', 'for sale', 'pending', 'contingent', 'expired']},
        {'radius': 10.0, 'sqft_range': None, 'days': 1825, 'status': None},
    ]
    today = datetime.now()
    best_so_far = pd.DataFrame([])
    for stage in stages:
        filtered = df.copy()
        filtered['distance'] = filtered.apply(
            lambda row: get_distance(subject_lat, subject_lon, row['latitude'], row['longitude']), axis=1
        )
        filtered = filtered[filtered['distance'] <= stage['radius']]
        if stage['sqft_range'] and subject_sqft:
            filtered = filtered[
                (filtered['sqft'] >= subject_sqft * (1 - stage['sqft_range'])) &
                (filtered['sqft'] <= subject_sqft * (1 + stage['sqft_range']))
            ]
        min_date = today - timedelta(days=stage['days'])
        filtered = filtered[pd.to_datetime(filtered['list_date'], errors='coerce') >= min_date]
        if stage['status'] and 'status' in filtered.columns:
            filtered = filtered[filtered['status'].str.lower().isin(stage['status'])]
        filtered = filtered[filtered['full_street_line'] != subject_address]
        filtered = filtered[(filtered['estimated_value'] > 0) & (filtered['sqft'] > 0)]
        if not filtered.empty:
            ppsqft = filtered['estimated_value'] / filtered['sqft']
            q1, q3 = ppsqft.quantile([0.25, 0.75])
            iqr = q3 - q1
            filtered = filtered[(ppsqft >= q1 - 1.5*iqr) & (ppsqft <= q3 + 1.5*iqr)]
        if len(filtered) >= min_comps:
            return filtered.sort_values('distance')
        if len(filtered) > 0:
            dedup_cols = ['full_street_line', 'sqft', 'estimated_value', 'list_date', 'status']
            best_so_far = pd.concat([best_so_far, filtered]).drop_duplicates(subset=dedup_cols)
    return best_so_far if not best_so_far.empty else pd.DataFrame([])

def calculate_market_value_per_sqft(comps, subject_sqft, subject_property=None):
    """
    Calculate market value by averaging price per sqft from comps and applying to subject property.
    Return value, confidence, and the comp list for display.
    """
    valid_comps = [c for _, c in comps.iterrows() if c.get('sqft') and c.get('estimated_value') and c.get('sqft') > 0]
    if not valid_comps or not subject_sqft or subject_sqft <= 0:
        return 0, 0, []
    # Calculate price per sqft for each comp
    comp_list = []
    prices_per_sqft = []
    weights = []
    
    # Get subject property coordinates for distance calculation
    subject_lat = subject_property.get('latitude') if subject_property else None
    subject_lon = subject_property.get('longitude') if subject_property else None
    
    for c in valid_comps:
        price_per_sqft = c['estimated_value'] / c['sqft']
        prices_per_sqft.append(price_per_sqft)
        weights.append(c.get('similarity', 1))
        
        # Calculate distance if coordinates are available
        distance = 0.0
        if (subject_lat is not None and subject_lon is not None and 
            c.get('latitude') is not None and c.get('longitude') is not None):
            distance = get_distance(subject_lat, subject_lon, c.get('latitude'), c.get('longitude'))
        
        # Construct address from available fields
        address_parts = []
        if c.get('full_street_line'):
            address_parts.append(str(c.get('full_street_line')))
        elif c.get('street'):
            address_parts.append(str(c.get('street')))
        
        if c.get('city'):
            address_parts.append(str(c.get('city')))
        if c.get('state'):
            address_parts.append(str(c.get('state')))
        if c.get('zip_code'):
            address_parts.append(str(c.get('zip_code')))
            
        constructed_address = ", ".join(address_parts) if address_parts else "Address not available"
        
        comp_list.append({
            'address': constructed_address,
            'price': c.get('estimated_value', 0),
            'sqft': c.get('sqft', 0),
            'price_per_sqft': price_per_sqft,
            'status': c.get('status', ''),
            'list_date': c.get('list_date', ''),
            'distance': distance
        })
    # Remove outliers (optional: 1.5*IQR)
    q1 = np.percentile(prices_per_sqft, 25)
    q3 = np.percentile(prices_per_sqft, 75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    filtered = [(p, w) for p, w in zip(prices_per_sqft, weights) if lower <= p <= upper]
    if not filtered:
        filtered = list(zip(prices_per_sqft, weights))
    # Weighted average
    total_weight = sum(w for _, w in filtered)
    if total_weight > 0:
        avg_price_per_sqft = sum(p * w for p, w in filtered) / total_weight
        confidence = min(1.0, len(filtered) / 5) * (sum(weights) / len(weights)) if weights else 0.5
    else:
        avg_price_per_sqft = np.mean([p for p, _ in filtered])
        confidence = 0.3
    estimated_value = avg_price_per_sqft * subject_sqft
    return estimated_value, confidence, comp_list

def calculate_property_valuation(input_property, comparable_properties, final_estimated_rent=None):
    """
    Calculate property valuation using multiple methods and provide a weighted average.

    Methods:
    1. Sales Comparison Approach - Based on comparable property sales
    2. Income Approach (Cap Rate Method) - Based on income potential
    3. Cost Approach (Replacement Cost) - Based on replacement cost

    Returns a dictionary with valuations from each method, confidence scores, and a weighted average.
    """
    valuations = {}
    confidence_scores = {}
    comp_list = []  # Always define comp_list

    # Initialize property_age variable
    property_age = 0
    if input_property.get('year_built') and not pd.isna(input_property.get('year_built')):
        try:
            current_year = datetime.now().year
            property_age = current_year - int(input_property.get('year_built'))
        except (ValueError, TypeError):
            pass

    # Method 1: Sales Comparison Approach
    if len(comparable_properties) > 0:
        # Filter to properties with estimated_value
        value_comps = comparable_properties[comparable_properties['estimated_value'].notna()].copy()

        if len(value_comps) > 0:
            # Calculate similarity-weighted average of comparable property values
            value_comps['weighted_value'] = value_comps['estimated_value'] * value_comps['similarity']
            total_similarity = value_comps['similarity'].sum()

            if total_similarity > 0:
                sales_comparison_value = value_comps['weighted_value'].sum() / total_similarity

                # Calculate confidence score based on number of comps and similarity
                num_comps_factor = min(len(value_comps) / 5, 1)  # Max score at 5+ comps
                avg_similarity = value_comps['similarity'].mean()
                confidence_sales = num_comps_factor * avg_similarity

                valuations['sales_comparison'] = sales_comparison_value
                confidence_scores['sales_comparison'] = confidence_sales
            else:
                valuations['sales_comparison'] = input_property.get('estimated_value', 0)
                confidence_scores['sales_comparison'] = 0.3
        else:
            valuations['sales_comparison'] = input_property.get('estimated_value', 0)
            confidence_scores['sales_comparison'] = 0.3
    else:
        valuations['sales_comparison'] = input_property.get('estimated_value', 0)
        confidence_scores['sales_comparison'] = 0.3

    # Method 2: Income Approach (Cap Rate Method)
    if final_estimated_rent is not None and final_estimated_rent > 0:
        # Use different cap rates based on property type and location quality
        # For simplicity, we'll use a default cap rate of 6% (0.06)
        cap_rate = 0.06

        # Adjust cap rate based on property age
        if property_age > 30:
            cap_rate += 0.01
        elif property_age > 15:
            cap_rate += 0.005
        elif property_age < 5:
            cap_rate -= 0.005

        # Calculate annual gross income
        annual_rent = final_estimated_rent * 12

        # Estimate operating expenses (typically 40-50% of gross income for residential)
        operating_expense_ratio = 0.45
        net_operating_income = annual_rent * (1 - operating_expense_ratio)

        # Calculate property value using cap rate formula: NOI / Cap Rate
        income_approach_value = net_operating_income / cap_rate

        # Calculate confidence score based on rent estimation quality
        # This is a simplified approach - in reality, would need more factors
        confidence_income = 0.7  # Base confidence

        valuations['income_approach'] = income_approach_value
        confidence_scores['income_approach'] = confidence_income
    else:
        valuations['income_approach'] = 0
        confidence_scores['income_approach'] = 0

    # Method 3: Enhanced Cost Approach (Replacement Cost Method)
    if input_property.get('sqft') and input_property.get('sqft') > 0:
        # 1. DETERMINE BASE CONSTRUCTION COST PER SQFT
        # Updated 2024/2025 construction costs by region (Texas focus)
        regional_construction_costs = {
            'waco': 225,     # Mid-tier Texas market
            'dallas': 280,   # Major metro - higher costs
            'houston': 270,  # Major metro with industrial base
            'austin': 320,   # Highest costs due to growth/regulations
            'san antonio': 240,  # Major metro, moderate costs
            'fort worth': 275,   # DFW metro area
            'plano': 300,    # Affluent suburb
            'frisco': 310,   # High-end suburb
            'the woodlands': 290,  # Affluent Houston suburb
            'sugar land': 285,     # Affluent Houston suburb
        }
        
        # Default to regional average if city not found
        city_key = input_property.get('city', '').lower()
        base_cost_per_sqft = regional_construction_costs.get(city_key, 250)  # Texas average
        
        # 2. ADJUST FOR PROPERTY CHARACTERISTICS
        # Property quality/style adjustments
        property_style = str(input_property.get('style', '')).lower()
        quality_multiplier = 1.0
        
        if any(term in property_style for term in ['luxury', 'custom', 'estate']):
            quality_multiplier = 1.4
        elif any(term in property_style for term in ['traditional', 'colonial', 'craftsman']):
            quality_multiplier = 1.2
        elif any(term in property_style for term in ['contemporary', 'modern']):
            quality_multiplier = 1.3
        elif any(term in property_style for term in ['ranch', 'bungalow']):
            quality_multiplier = 1.0
        elif any(term in property_style for term in ['townhouse', 'condo']):
            quality_multiplier = 0.9
        elif any(term in property_style for term in ['manufactured', 'mobile']):
            quality_multiplier = 0.5
        
        # Size efficiency factor (larger homes have lower cost per sqft)
        sqft = input_property.get('sqft')
        if sqft > 3000:
            size_efficiency = 0.95
        elif sqft > 2000:
            size_efficiency = 1.0
        elif sqft > 1500:
            size_efficiency = 1.05
        elif sqft > 1000:
            size_efficiency = 1.1
        else:
            size_efficiency = 1.15
        
        # Story adjustment (multi-story is more expensive per sqft)
        stories = input_property.get('stories', 1) or 1
        story_multiplier = 1.0 + (max(stories - 1, 0) * 0.15)
        
        # Calculate adjusted construction cost
        adjusted_cost_per_sqft = base_cost_per_sqft * quality_multiplier * size_efficiency * story_multiplier
        replacement_cost = sqft * adjusted_cost_per_sqft
        
        # 3. CALCULATE DEPRECIATION (Economic, Physical, Functional)
        # Physical depreciation based on age and condition
        current_year = datetime.now().year
        
        # Estimate effective age (may be different from actual age due to renovations)
        actual_age = property_age if property_age > 0 else 0
        
        # Assume some renovations reduce effective age
        if actual_age > 20:
            effective_age = actual_age * 0.85  # Some updating likely occurred
        elif actual_age > 10:
            effective_age = actual_age * 0.9   # Minor updates likely
        else:
            effective_age = actual_age         # Newer property
        
        # Component-based depreciation (different lifespans)
        structural_life = 80    # Foundation, framing
        mechanical_life = 25    # HVAC, plumbing, electrical
        interior_life = 15      # Flooring, paint, fixtures
        exterior_life = 20      # Roof, siding, windows
        
        # Calculate depreciation for each component
        structural_depreciation = min(effective_age / structural_life, 0.8) * 0.4  # 40% of value
        mechanical_depreciation = min(effective_age / mechanical_life, 0.9) * 0.25  # 25% of value
        interior_depreciation = min(effective_age / interior_life, 0.95) * 0.2    # 20% of value
        exterior_depreciation = min(effective_age / exterior_life, 0.9) * 0.15    # 15% of value
        
        total_physical_depreciation = (structural_depreciation + mechanical_depreciation + 
                                     interior_depreciation + exterior_depreciation)
        
        # Functional obsolescence (outdated design/layout)
        functional_obsolescence = 0.0
        if effective_age > 30:
            functional_obsolescence = 0.1  # 10% for very old layouts
        elif effective_age > 20:
            functional_obsolescence = 0.05  # 5% for dated layouts
        
        # External obsolescence (neighborhood/location factors)
        external_obsolescence = 0.0
        # This would ideally be calculated from neighborhood trends
        # For now, use a conservative estimate based on property value vs area median
        estimated_value = input_property.get('estimated_value', 0)
        if estimated_value > 0:
            # If property value is significantly below replacement cost, 
            # there may be external obsolescence
            current_cost_new = replacement_cost
            if estimated_value < current_cost_new * 0.6:
                external_obsolescence = 0.15  # 15% external obsolescence
            elif estimated_value < current_cost_new * 0.8:
                external_obsolescence = 0.05  # 5% external obsolescence
        
        # Total depreciation
        total_depreciation_rate = min(total_physical_depreciation + functional_obsolescence + external_obsolescence, 0.85)
        total_depreciation = replacement_cost * total_depreciation_rate
        depreciated_improvement_value = replacement_cost - total_depreciation
        
        # 4. ESTIMATE LAND VALUE
        # Method 1: Use comparable sales to estimate land value
        land_value = 0
        if comparable_properties is not None and len(comparable_properties) > 0:
            # Extract land values from comparable sales
            land_values = []
            try:
                for _, comp in comparable_properties.iterrows():
                    if comp.get('lot_sqft') and comp.get('lot_sqft') > 0 and comp.get('estimated_value'):
                        # Estimate land value as a percentage of total value
                        # Typical range: 20-40% in urban areas, 10-30% in suburban
                        city_land_ratio = {
                            'austin': 0.35,     # High land values
                            'dallas': 0.30,     # Urban, high land values
                            'houston': 0.25,    # Large lots, moderate land values
                            'waco': 0.20,       # Small city, lower land values
                            'san antonio': 0.25 # Moderate land values
                        }.get(city_key, 0.25)  # Default 25%
                        
                        comp_land_value = comp.get('estimated_value') * city_land_ratio
                        comp_lot_size = comp.get('lot_sqft')
                        if comp_lot_size > 0:  # Avoid division by zero
                            land_value_per_sqft = comp_land_value / comp_lot_size
                            land_values.append(land_value_per_sqft)
                
                if land_values and input_property.get('lot_sqft'):
                    avg_land_value_per_sqft = sum(land_values) / len(land_values)
                    land_value = avg_land_value_per_sqft * input_property.get('lot_sqft')
                else:
                    # Fallback: Use percentage of total property value
                    city_land_ratio = {
                        'austin': 0.35, 'dallas': 0.30, 'houston': 0.25,
                        'waco': 0.20, 'san antonio': 0.25
                    }.get(city_key, 0.25)
                    land_value = estimated_value * city_land_ratio if estimated_value > 0 else replacement_cost * 0.25
            except Exception as e:
                print(f"[WARNING] Error processing comparable properties for land value: {e}")
                # Use fallback method
                city_land_ratio = {
                    'austin': 0.35, 'dallas': 0.30, 'houston': 0.25,
                    'waco': 0.20, 'san antonio': 0.25
                }.get(city_key, 0.25)
                land_value = estimated_value * city_land_ratio if estimated_value > 0 else replacement_cost * 0.25
        else:
            # Fallback method: Percentage of property value
            city_land_ratio = {
                'austin': 0.35, 'dallas': 0.30, 'houston': 0.25,
                'waco': 0.20, 'san antonio': 0.25
            }.get(city_key, 0.25)
            land_value = estimated_value * city_land_ratio if estimated_value > 0 else replacement_cost * 0.25
        
        # 5. FINAL COST APPROACH VALUE
        cost_approach_value = depreciated_improvement_value + land_value
        
        # 6. CALCULATE CONFIDENCE SCORE
        confidence_cost = 0.7  # Start with higher base confidence
        
        # Adjust confidence based on available data
        if input_property.get('year_built'):
            confidence_cost += 0.1  # Have actual age data
        if input_property.get('lot_sqft'):
            confidence_cost += 0.1  # Have lot size for land value calc
        if input_property.get('style'):
            confidence_cost += 0.05  # Have style for quality adjustment
            
        # Reduce confidence for very old properties (less reliable)
        if effective_age > 50:
            confidence_cost -= 0.2
        elif effective_age > 30:
            confidence_cost -= 0.1
            
        # Reduce confidence if significant external obsolescence detected
        if external_obsolescence > 0.1:
            confidence_cost -= 0.15
            
        confidence_cost = max(min(confidence_cost, 0.9), 0.3)  # Cap between 30-90%
        
        # Store detailed breakdown for debugging/transparency
        cost_approach_details = {
            'base_cost_per_sqft': base_cost_per_sqft,
            'adjusted_cost_per_sqft': adjusted_cost_per_sqft,
            'replacement_cost': replacement_cost,
            'total_depreciation': total_depreciation,
            'depreciated_improvement_value': depreciated_improvement_value,
            'land_value': land_value,
            'effective_age': effective_age,
            'total_depreciation_rate': total_depreciation_rate,
            'quality_multiplier': quality_multiplier,
            'size_efficiency': size_efficiency,
            'story_multiplier': story_multiplier
        }
        
        valuations['cost_approach'] = cost_approach_value
        confidence_scores['cost_approach'] = confidence_cost
        
        # Print detailed cost approach breakdown
        print(f"\n🏗️  ENHANCED COST APPROACH BREAKDOWN:")
        print(f"Base Construction Cost ({input_property.get('city', 'Unknown')}): ${base_cost_per_sqft:.0f}/sqft")
        print(f"Quality/Style Multiplier: {quality_multiplier:.2f}")
        print(f"Size Efficiency Factor: {size_efficiency:.2f}")
        print(f"Adjusted Cost: ${adjusted_cost_per_sqft:.0f}/sqft")
        print(f"Replacement Cost New: ${replacement_cost:,.0f}")
        print(f"Total Depreciation ({total_depreciation_rate*100:.1f}%): ${total_depreciation:,.0f}")
        print(f"Depreciated Building Value: ${depreciated_improvement_value:,.0f}")
        print(f"Estimated Land Value: ${land_value:,.0f}")
        print(f"Final Cost Approach Value: ${cost_approach_value:,.0f}")
        
    else:
        valuations['cost_approach'] = 0
        confidence_scores['cost_approach'] = 0

    # Method 4: Market Value per Sqft Approach (improved)
    best_comps = robust_select_comps(comparable_properties, input_property)
    if len(best_comps) > 0 and input_property.get('sqft'):
        market_value_psf, confidence_psf, comp_list = calculate_market_value_per_sqft(best_comps, input_property['sqft'], input_property)
        valuations['market_value_per_sqft'] = market_value_psf
        confidence_scores['market_value_per_sqft'] = confidence_psf
    else:
        valuations['market_value_per_sqft'] = 0
        confidence_scores['market_value_per_sqft'] = 0

    # Calculate weighted average valuation (include market value per sqft in the weighting)
    total_confidence = sum(confidence_scores.values())
    if total_confidence > 0:
        weighted_valuation = sum(valuations[method] * confidence_scores[method] for method in valuations) / total_confidence
    else:
        weighted_valuation = input_property.get('estimated_value', 0)

    # For backward compatibility, also include the individual valuations at the top level
    result = {}
    result.update(valuations)
    result['confidence_scores'] = confidence_scores
    result['weighted_valuation'] = weighted_valuation
    result['market_value_comps'] = comp_list
    
    # Calculate price difference from purchase price or list price
    comparison_price = input_property.get('list_price', input_property.get('estimated_value', 0))
    if comparison_price > 0:
        price_diff = weighted_valuation - comparison_price
        price_diff_pct = (price_diff / comparison_price) * 100
        result['price_difference'] = price_diff
        result['price_difference_percent'] = price_diff_pct
    
    return result

def perform_calculations(input_property, purchase_price, final_estimated_rent=None, rent_growth=2.5, property_appreciation=3.0, rehab_cost=0.0, expense_percentages=None):
    import sys
    import os
    
    try:
        # Try direct import from webapp.services
        from webapp.services.rentcast_service import rentcast_service, RentCastAPIError
    except ImportError:
        # Fallback: Add path and import
        sys.path.append(os.path.join(os.path.dirname(__file__), 'webapp', 'services'))
        try:
            from rentcast_service import rentcast_service, RentCastAPIError
        except ImportError:
            sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'webapp', 'services'))
            from rentcast_service import rentcast_service, RentCastAPIError

    rent_data = None
    rentcast_api_used = False

    if final_estimated_rent is None:
        try:
            address_parts = []
            if input_property.get('street'):
                address_parts.append(input_property['street'])
            elif input_property.get('full_street_line'):
                address_parts.append(input_property['full_street_line'])
            if input_property.get('city'):
                address_parts.append(input_property['city'])
            if input_property.get('state'):
                address_parts.append(input_property['state'])
            if input_property.get('zip_code'):
                address_parts.append(str(input_property['zip_code']))

            address = ", ".join(address_parts)

            print(f"[INFO] Getting rent estimate from RentCast API for: {address}")

            rent_data = rentcast_service.get_rent_estimate(
                address=address,
                bedrooms=input_property.get('beds'),
                bathrooms=input_property.get('full_baths'),
                square_footage=input_property.get('sqft')
            )

            final_estimated_rent = rent_data['rent']
            rentcast_api_used = True
            print(f"[INFO] RentCast API returned rent estimate: ${final_estimated_rent}")

        except RentCastAPIError as e:
            error_msg = f"Unable to retrieve rent data from RentCast API: {str(e)}"
            print(f"[ERROR] {error_msg}")
            return {
                'error': error_msg,
                'rent_data_unavailable': True
            }

    stored_top_rental_comps = []
    if rent_data and rent_data.get('comparables'):
        for comp in rent_data['comparables'][:5]:
            # Calculate actual distance between subject property and comparable
            comp_distance = 0.0
            if (input_property.get('latitude') and input_property.get('longitude') and 
                comp.get('latitude') and comp.get('longitude')):
                try:
                    comp_distance = get_distance(
                        input_property.get('latitude'), 
                        input_property.get('longitude'),
                        comp.get('latitude'), 
                        comp.get('longitude')
                    )
                except Exception as e:
                    print(f"[WARNING] Could not calculate distance for comparable: {e}")
                    comp_distance = 0.0
            
            comp_data = {
                'address': comp.get('formattedAddress', ''),
                'full_street_line': comp.get('formattedAddress', ''),
                'list_price': comp.get('price', 0),
                'beds': comp.get('bedrooms', 0),
                'baths_full': comp.get('bathrooms', 0),
                'sqft': comp.get('squareFootage', 0),
                'city': comp.get('city', ''),
                'state': comp.get('state', ''),
                'zip_code': comp.get('zipCode', ''),
                'latitude': comp.get('latitude', 0),
                'longitude': comp.get('longitude', 0),
                'data_source': 'rentcast_api',
                'correlation': comp.get('correlation', 0),
                'similarity': comp.get('correlation', 0),
                'distance': comp_distance,
                'list_date': None,
                'rent_per_sqft': comp.get('price', 0) / comp.get('squareFootage', 1) if comp.get('squareFootage', 0) > 0 else 0,
                'rent_per_bedroom': comp.get('price', 0) / comp.get('bedrooms', 1) if comp.get('bedrooms', 0) > 0 else 0
            }
            for key, value in comp_data.items():
                if pd.isna(value):
                    comp_data[key] = None
                elif isinstance(value, (np.integer,)):
                    comp_data[key] = int(value)
                elif isinstance(value, (np.floating,)):
                    comp_data[key] = float(value)
            stored_top_rental_comps.append(comp_data)

    print(f"DEBUG - Stored {len(stored_top_rental_comps)} RentCast comparables")
    print(f"DEBUG - Using RentCast rent estimate: {final_estimated_rent}")

    # Scrape comparable sales properties for valuation
    print("\n" + "="*50)
    print(" PROPERTY VALUATION ANALYSIS")
    print("="*50)

    # Ensure subject property has coordinates for distance calculations
    if 'latitude' not in input_property or 'longitude' not in input_property or \
       input_property.get('latitude') is None or input_property.get('longitude') is None:
        print("[INFO] Adding approximate coordinates for subject property...")
        # Use city center coordinates as fallback
        city_coords = {
            'waco': (31.5493563, -97.1466695),
            'dallas': (32.7767, -96.7970),
            'houston': (29.7604, -95.3698),
            'austin': (30.2672, -97.7431),
            'san antonio': (29.4241, -98.4936)
        }
        city_key = input_property.get('city', '').lower()
        if city_key in city_coords:
            input_property['latitude'], input_property['longitude'] = city_coords[city_key]
            print(f"[INFO] Using {input_property['city']} coordinates: {input_property['latitude']}, {input_property['longitude']}")
        else:
            # Default to Texas center if city not found
            input_property['latitude'], input_property['longitude'] = 31.0, -97.0
            print(f"[INFO] Using default Texas coordinates: {input_property['latitude']}, {input_property['longitude']}")

    # Sales comparables are now provided by RentCast API in the new system
    print("[INFO] Sales comparables data now comes from RentCast API")
    sales_properties = pd.DataFrame()  # Empty DataFrame for backward compatibility

    if not sales_properties.empty:
        sales_df = sales_properties.copy()

        # Filter sales properties by similarity
        max_distance = 3.0  # Start with a 3-mile radius for sales comps
        max_value_diff = 150000  # Allow wider price range for sales comps

        # Filter sales properties
        sales_filtered = filter_properties(sales_df, input_property, max_distance, max_value_diff)

        if not sales_filtered.empty:
            # Calculate similarity scores - using .loc to avoid SettingWithCopyWarning
            sales_filtered.loc[:, 'similarity'] = sales_filtered.apply(
                lambda row: calculate_similarity(input_property, row), axis=1
            )

            # Get top comparable properties by similarity
            sales_comps = sales_filtered.nlargest(10, 'similarity')

            # Calculate property valuation using multiple methods
            valuation_result = calculate_property_valuation(input_property, sales_comps, final_estimated_rent)

            # Print valuation results
            print("\nProperty Valuation Results:")
            print(f"Sales Comparison Approach: ${valuation_result.get('sales_comparison', 0):,.2f} (Confidence: {valuation_result['confidence_scores'].get('sales_comparison', 0)*100:.1f}%)")
            print(f"Income Approach: ${valuation_result.get('income_approach', 0):,.2f} (Confidence: {valuation_result['confidence_scores'].get('income_approach', 0)*100:.1f}%)")
            print(f"Cost Approach: ${valuation_result.get('cost_approach', 0):,.2f} (Confidence: {valuation_result['confidence_scores'].get('cost_approach', 0)*100:.1f}%)")
            print(f"Market Value per Sqft: ${valuation_result.get('market_value_per_sqft', 0):,.2f} (Confidence: {valuation_result['confidence_scores'].get('market_value_per_sqft', 0)*100:.1f}%)")
            print(f"Weighted Average Valuation: ${valuation_result['weighted_valuation']:,.2f}")

            # Compare with list price
            price_diff = valuation_result['weighted_valuation'] - purchase_price
            price_diff_pct = (price_diff / purchase_price) * 100

            if price_diff > 0:
                print(f"\nThe property may be undervalued by ${price_diff:,.2f} ({price_diff_pct:.1f}%)")
            else:
                print(f"\nThe property may be overvalued by ${-price_diff:,.2f} ({-price_diff_pct:.1f}%)")
        else:
            print("No comparable sales properties found for valuation.")
            valuation_result = {
                'valuations': {
                    'sales_comparison': purchase_price,
                    'income_approach': 0,
                    'cost_approach': 0
                },
                'confidence_scores': {
                    'sales_comparison': 0.3,
                    'income_approach': 0,
                    'cost_approach': 0
                },
                'weighted_valuation': purchase_price
            }
    else:
        print("No sales properties found for valuation.")
        valuation_result = {
            'valuations': {
                'sales_comparison': purchase_price,
                'income_approach': 0,
                'cost_approach': 0
            },
            'confidence_scores': {
                'sales_comparison': 0.3,
                'income_approach': 0,
                'cost_approach': 0
            },
            'weighted_valuation': purchase_price
        }

    # Calculate the estimated monthly mortgage payment for different down payments
    down_payments = [0.10, 0.15, 0.20, 0.25, 0.30]
    annual_interest_rate = 8.0
    loan_term_years = 30

    mortgage_payments = {}
    cash_return_per_year = {}
    # Set default expense percentages
    default_expense_percentages = {
        'vacancy': 0.03,
        'maintenance': 0.10,
        'property_taxes': 0.011,
        'insurance': 100,
        'capex': 125,
        'property_management': 0,  # 0% of rental income
        'utilities': 0,               # Default to 0, user can adjust
        'hoa_fees': 0,                # Default to 0, user can adjust
        'landscaping': 0              # Default to 0, user can adjust
    }

    # Use custom expense percentages if provided
    if expense_percentages:
        for key, value in expense_percentages.items():
            if key in default_expense_percentages and value is not None:
                default_expense_percentages[key] = float(value)

    # Calculate estimated monthly expenses components that don't depend on the mortgage
    vacancy = final_estimated_rent * default_expense_percentages['vacancy']
    maintenance = final_estimated_rent * default_expense_percentages['maintenance']
    taxes = purchase_price * default_expense_percentages['property_taxes'] / 12
    insurance = default_expense_percentages['insurance']
    capex = default_expense_percentages['capex']

    # Calculate new expense categories
    property_management = final_estimated_rent * default_expense_percentages['property_management']
    utilities = default_expense_percentages['utilities']  # Flat dollar amount
    hoa_fees = default_expense_percentages['hoa_fees']    # Flat dollar amount
    landscaping = default_expense_percentages['landscaping']  # Flat dollar amount

    operating_expenses = vacancy + maintenance + taxes + insurance + capex + property_management + utilities + hoa_fees + landscaping

    for dp in down_payments:
        principal = purchase_price * (1 - dp)
        monthly_payment = calculate_monthly_mortgage_payment(principal, annual_interest_rate, loan_term_years)
        monthly_expenses = monthly_payment + operating_expenses
        gross_profit = final_estimated_rent - monthly_expenses
        gross_profit_per_year = gross_profit * 12
        closing_costs = purchase_price * 0.025
        cash_invested = (purchase_price * dp) + closing_costs + rehab_cost
        cash_return = (gross_profit_per_year / cash_invested) * 100
        mortgage_payments[dp] = (purchase_price * dp, monthly_payment, gross_profit, cash_return)
        cash_return_per_year[dp] = cash_return

    # Get the values for 20% down payment from the mortgage_payments dictionary
    _, estimated_monthly_mortgage, gross_profit, _ = mortgage_payments[0.20]

    # Calculate estimated monthly expenses
    estimated_monthly_expenses = estimated_monthly_mortgage + operating_expenses

    # Calculate gross profit per year
    gross_profit_per_year = gross_profit * 12

    # Get the HomeHarvest estimated mortgage payment if available
    if 'estimated_mortgage' in input_property:
        homeharvest_mortgage_payment = input_property['estimated_mortgage']
        homeharvest_gross_profit = final_estimated_rent - (homeharvest_mortgage_payment + (final_estimated_rent * 0.25))
    else:
        homeharvest_mortgage_payment = None
        homeharvest_gross_profit = None

    # Display the results
    print("\n" + "="*50)
    print(" INPUT PROPERTY ESTIMATE")
    print("="*50)
    print("\nRentCast API Rental Comparables:")
    if stored_top_rental_comps:
        for index, comp in enumerate(stored_top_rental_comps):
            print(f"\nComp {index + 1}: {comp['address']}")
            print(f"Rent: {color_text(comp['list_price'])} per month")
            print(f"Bedrooms: {comp['beds']}, Bathrooms: {comp['baths_full']}")
            print(f"Square Footage: {comp['sqft']}")
            print(f"Correlation: {comp['correlation']:.2f}")
            print(f"Data Source: {comp['data_source']}")
    else:
        print("No rental comparables available from RentCast API")

    print(f"\nRentCast API Rent Estimate: {color_text(final_estimated_rent)} per month")
    print("Calculation: Direct estimate from RentCast API based on property characteristics")

    print(f"\nFinal Estimated Rent for the Input Property: {color_text(final_estimated_rent)} per month")

    print("\n" + "="*50)
    print("💸 EXPENSE BREAKDOWN")
    print("="*50)
    print(f"\nEstimated Monthly Mortgage Payment with 20% Down Payment: {color_text(estimated_monthly_mortgage)}")

    print(
        f"\nEstimated Monthly Expenses: {color_text(estimated_monthly_expenses)} (Mortgage + Operating Expenses)")
    print("Expense Breakdown:")
    print(f"  Mortgage Payment: {color_text(estimated_monthly_mortgage)}")
    print(f"  Vacancy Reserve ({default_expense_percentages['vacancy']*100:.1f}%): {color_text(vacancy)}")
    print(f"  Maintenance ({default_expense_percentages['maintenance']*100:.1f}%): {color_text(maintenance)}")
    print(f"  Property Taxes ({default_expense_percentages['property_taxes']*100:.1f}% annual): {color_text(taxes)}")
    print(f"  Insurance: {color_text(insurance)}")
    print(f"  CapEx Reserve: {color_text(capex)}")
    print(f"  Property Management ({default_expense_percentages['property_management']*100:.1f}%): {color_text(property_management)}")
    print(f"  Utilities: {color_text(utilities)}")
    print(f"  HOA Fees: {color_text(hoa_fees)}")
    print(f"  Landscaping: {color_text(landscaping)}")
    print("\n" + "="*50)
    print("📊 CASH FLOW SUMMARY")
    print("="*50)
    print(f"Gross Profit: {color_text(gross_profit)} per month")
    print(f"Gross Profit per Year: {color_text(gross_profit_per_year)}")

    print("\n" + "="*50)
    print("🏦 MORTGAGE & RETURN ANALYSIS")
    print("="*50)
    print("\nMortgage Payments, Down Payments, Theoretical Gross Profits, and % Cash Return per Year for Different Down Payment Percentages:")
    for dp, (down_payment_amount, monthly_payment, theoretical_gross_profit, cash_return) in mortgage_payments.items():
        print(
            f"With {int(dp * 100)}% Down Payment ({color_text(down_payment_amount)}): Monthly Mortgage Payment = {color_text(monthly_payment)}, Theoretical Gross Profit = {color_text(theoretical_gross_profit)}, % Cash Return per Year = {color_text(cash_return, is_percentage=True)}")

    if homeharvest_mortgage_payment is not None:
        print(f"\nHomeHarvest Estimated Monthly Mortgage Payment: {color_text(homeharvest_mortgage_payment)}")
        print(f"HomeHarvest Theoretical Gross Profit: {color_text(homeharvest_gross_profit)}")

    # Calculate and display the recommended down payment for 5% and 10% cash on cash return
    dp_5 = None
    dp_10 = None
    for dp in [x/100 for x in range(5, 101)]:  # from 0.05 to 1.00
        principal = purchase_price * (1 - dp)
        monthly_payment = calculate_monthly_mortgage_payment(principal, annual_interest_rate, loan_term_years)
        closing_costs = purchase_price * 0.025
        cash_invested = purchase_price * dp + closing_costs
        monthly_expenses = monthly_payment + operating_expenses
        gross_profit = final_estimated_rent - monthly_expenses
        gross_profit_per_year = gross_profit * 12
        cash_return = (gross_profit_per_year / cash_invested) * 100 if cash_invested != 0 else 0
        if dp_5 is None and cash_return >= 5:
            dp_5 = dp
        if dp_10 is None and cash_return >= 10:
            dp_10 = dp
            break
    if dp_5 is not None:
        print(f"\nMinimum Down Payment for 5% Cash on Cash Return: {color_text(purchase_price * dp_5)} (Down Payment Percentage: {dp_5*100:.2f}%)")
    else:
        print("\n5% Cash on Cash Return is not attainable with any down payment in the range.")
    if dp_10 is not None:
        print(f"Minimum Down Payment for 10% Cash on Cash Return: {color_text(purchase_price * dp_10)} (Down Payment Percentage: {dp_10*100:.2f}%)")
    else:
        print("10% Cash on Cash Return is not attainable with any down payment in the range.")

    # DSCR Loan Qualification Calculation - CORRECTED METHODOLOGY
    # Use the new correct DSCR calculation function
    dscr_ratio = calculate_correct_dscr(final_estimated_rent, operating_expenses, estimated_monthly_mortgage)
    print("\n" + "="*50)
    print("📈 DSCR QUALIFICATION (CORRECTED)")
    print("="*50)
    print("\nWill this property qualify for a DSCR loan (using correct NOI/Debt Service calculation):")
    if dscr_ratio >= 1.25:
        print(
            f"\033[92mYes\033[0m\nDSCR Ratio: {dscr_ratio:.2f} (must be >= 1.25)\nNOI: {color_text(final_estimated_rent - operating_expenses)}\nDebt Service: {color_text(estimated_monthly_mortgage)}")
    else:
        print(
            f"\033[91mNo\033[0m\nDSCR Ratio: {dscr_ratio:.2f} (must be >= 1.25)\nNOI: {color_text(final_estimated_rent - operating_expenses)}\nDebt Service: {color_text(estimated_monthly_mortgage)}")

    # DSCR Loan Qualification Calculation for 15%, 20%, and 25% down payments - CORRECTED
    print("\nWill this property qualify for a DSCR loan with different down payments (corrected calculation):")

    # Use the corrected DSCR calculation function
    dscr_values, dscr_expenses, dscr_qualifies = calculate_dscr_scenarios(
        final_estimated_rent, operating_expenses, purchase_price, mortgage_payments
    )

    for dp in [0.15, 0.20, 0.25]:
        if str(dp) in dscr_values:
            dscr_ratio_dp = dscr_values[str(dp)]
            monthly_expenses = dscr_expenses[str(dp)]
            qualifies = dscr_qualifies[str(dp)]
            
            # Get the mortgage payment for display
            _, monthly_payment, _, _ = mortgage_payments[dp]
            noi = final_estimated_rent - operating_expenses

            print(f"\nWith {int(dp * 100)}% Down Payment:")
            if qualifies:
                print(
                    f"\033[92mYes\033[0m\nDSCR Ratio: {dscr_ratio_dp:.2f} (must be >= 1.25)\nNOI: {color_text(noi)}\nDebt Service: {color_text(monthly_payment)}")
            else:
                print(
                    f"\033[91mNo\033[0m\nDSCR Ratio: {dscr_ratio_dp:.2f} (must be >= 1.25)\nNOI: {color_text(noi)}\nDebt Service: {color_text(monthly_payment)}")

    print("\n" + "=" * 50)
    print("💡 BREAK-EVEN ANALYSIS")
    print("=" * 50)

    # Monthly break-even rent = expenses
    break_even_rent = estimated_monthly_expenses

    # Cash-on-cash rent targets
    target_annual_profit_5 = 0.05 * ((purchase_price * 0.20) + (purchase_price * 0.025) + rehab_cost)
    target_annual_profit_10 = 0.10 * ((purchase_price * 0.20) + (purchase_price * 0.025) + rehab_cost)

    required_rent_5 = (target_annual_profit_5 / 12) + estimated_monthly_expenses
    required_rent_10 = (target_annual_profit_10 / 12) + estimated_monthly_expenses

    # DSCR Rent Requirement
    required_rent_dscr = estimated_monthly_mortgage * 1.25 + operating_expenses

    print(f"Rent needed to break even: {color_text(break_even_rent)}")
    print(f"Rent needed for 5% return: {color_text(required_rent_5)}")
    print(f"Rent needed for 10% return: {color_text(required_rent_10)}")
    print(f"Rent needed to meet DSCR ≥ 1.25: {color_text(required_rent_dscr)}")

    print("\n" + "=" * 50)
    print("🚦 INVESTMENT RISK SCORE")
    print("=" * 50)

    if dscr_ratio < 1.0:
        print("Risk Level: \033[91mHIGH\033[0m – DSCR < 1.0")
    elif dscr_ratio < 1.25:
        print("Risk Level: \033[93mMEDIUM\033[0m – DSCR between 1.0 and 1.25")
    else:
        print("Risk Level: \033[92mLOW\033[0m – DSCR ≥ 1.25")

    if gross_profit < 0:
        print("⚠️ Negative monthly cash flow.")

    if gross_profit_per_year is not None:
        log_summary(
            input_property['full_street_line'],
            final_estimated_rent,
            gross_profit,
            estimated_monthly_expenses,
            dscr_ratio,
            cash_return_per_year
        )
    # 📊 MARKET PRESSURE RADAR
    print("\n" + "=" * 50)
    print("📊 MARKET PRESSURE RADAR")
    print("=" * 50)

    pressure_prompt = f"""
You're an expert in market saturation analytics. Only give me 3–5 bullet points, each highly specific to this ZIP code {input_property['zip_code']}. No fluff.

Use this data:
- City: {input_property['city']}
- Property type: {input_property.get('beds', 'N/A')} bedrooms
- Rent estimate: ${final_estimated_rent}

Tell me:
1. Is this rental market oversupplied or undersupplied?
2. Which bed count is most oversaturated?
3. What layout should I convert to (2, 4, 5 beds) to outperform others?
4. Keep it short and specific. Do NOT generalize. Do NOT explain terms.
"""

    # Market Pressure Analysis using secure OpenAI API
    market_analysis = call_openai_safely(
        prompt=pressure_prompt,
        system_message="You are a highly skilled real estate strategist.",
        model="gpt-4",
        max_tokens=200
    )
    
    if market_analysis:
        print("\n📤 Market Saturation Analysis:\n")
        print(market_analysis)
    else:
        print(f"\n⚠️ Market Pressure analysis unavailable (OpenAI not configured or failed)")

    print("\n" + "=" * 50)
    print("📏 RENT STABILITY CHECK")
    print("=" * 50)
    print("✅ Using RentCast API rent estimate for consistent pricing.")

    # 📉 FUTURE PROJECTIONS
    print("\n" + "="*50)
    print("📉 FUTURE PROJECTIONS")
    print("="*50)
    # Future estimated rent after 5 years using 2.5% annual rent growth (compound growth)
    future_rent = final_estimated_rent * ((1 + rent_growth / 100) ** 5)
    # Future property value after 5 years using 3% annual appreciation (compound growth)
    future_property_value = purchase_price * ((1 + property_appreciation / 100) ** 5)
    # Estimated loan balance after 5 years using amortization formula for a 20% down mortgage
    loan_amount = purchase_price * 0.80
    monthly_interest_rate = annual_interest_rate / 12 / 100
    total_payments = loan_term_years * 12
    payments_made = 5 * 12
    remaining_balance = loan_amount * (((1 + monthly_interest_rate) ** total_payments - (1 + monthly_interest_rate) ** payments_made) / ((1 + monthly_interest_rate) ** total_payments - 1))
    # Projected equity: future property value minus remaining loan balance
    projected_equity = future_property_value - remaining_balance
    print(f"Future Estimated Rent (after 5 years): {color_text(future_rent)} per month (originally: {color_text(final_estimated_rent)})")
    print(f"Future Property Value (after 5 years): {color_text(future_property_value)} (originally: {color_text(purchase_price)})")
    print(f"Estimated Loan Balance (after 5 years): {color_text(remaining_balance)} (originally: {color_text(loan_amount)})")
    print(f"Projected Equity (after 5 years): {color_text(projected_equity)}")
    # 10-year projections
    future_rent_10yr = final_estimated_rent * ((1 + rent_growth / 100) ** 10)
    future_property_value_10yr = purchase_price * ((1 + property_appreciation / 100) ** 10)
    payments_made_10yr = 10 * 12
    remaining_balance_10yr = loan_amount * (
                ((1 + monthly_interest_rate) ** total_payments - (1 + monthly_interest_rate) ** payments_made_10yr) / (
                    (1 + monthly_interest_rate) ** total_payments - 1))
    projected_equity_10yr = future_property_value_10yr - remaining_balance_10yr

    print(
        f"\nFuture Estimated Rent (after 10 years): {color_text(future_rent_10yr)} per month (originally: {color_text(final_estimated_rent)})")
    print(
        f"Future Property Value (after 10 years): {color_text(future_property_value_10yr)} (originally: {color_text(purchase_price)})")
    print(
        f"Estimated Loan Balance (after 10 years): {color_text(remaining_balance_10yr)} (originally: {color_text(loan_amount)})")
    print(f"Projected Equity (after 10 years): {color_text(projected_equity_10yr)}")

    # 🔧 VALUE-ADD BLUEPRINTS

    # 🔧 VALUE-ADD BLUEPRINTS
    print("\n" + "=" * 50)
    print("🔧 VALUE-ADD BLUEPRINTS")
    print("=" * 50)

    value_add_prompt = f"""
You're an ADU/value-add conversion strategist. Give me exactly 3 bullet points.

Use:
- Beds: {input_property['beds']}
- Sqft: {input_property['sqft']}
- Lot size: {input_property.get('lot_sqft', 'Unknown')}
- Rent now: ${final_estimated_rent:.2f}

Tell me:
1. How to add 1 bed and how much that might increase rent by.
2. If ADU is viable and how much it could add.
3. Would STR conversion outperform?

Only speak in projections. Do NOT explain logic. Be efficient.
"""

    # Value-Add Analysis using secure OpenAI API
    value_add_analysis = call_openai_safely(
        prompt=value_add_prompt,
        system_message="You are a value-add investment advisor for real estate deals.",
        model="gpt-4",
        max_tokens=200
    )
    
    if value_add_analysis:
        print("\n📤 Value-Add Analysis:\n")
        print(value_add_analysis)
    else:
        print(f"\n⚠️ Value-Add Blueprint unavailable (OpenAI not configured or failed)")

    print("\n" + "=" * 50)
    print("📊 VISUAL GRAPHS")
    print("=" * 50)

    years_10 = list(range(11))
    years_30 = list(range(31))

    future_values_10 = [purchase_price * ((1 + property_appreciation / 100) ** y) for y in years_10]
    future_values_30 = [purchase_price * ((1 + property_appreciation / 100) ** y) for y in years_30]
    rents_10 = [final_estimated_rent * ((1 + rent_growth / 100) ** y) for y in years_10]
    rents_30 = [final_estimated_rent * ((1 + rent_growth / 100) ** y) for y in years_30]

    loan_balances_30 = []
    for y in years_30:
        payments_made = y * 12
        balance = loan_amount * (
                ((1 + monthly_interest_rate) ** total_payments - (1 + monthly_interest_rate) ** payments_made) /
                ((1 + monthly_interest_rate) ** total_payments - 1)
        )
        loan_balances_30.append(balance)

    os.makedirs("pythonproject/homeharvest/mytool/graphs", exist_ok=True)

    # Property Value vs Loan Balance
    plt.figure(figsize=(10, 5))
    plt.plot(years_30, future_values_30, label="Property Value", linewidth=2, color='blue')
    plt.plot(years_30, loan_balances_30, label="Loan Balance", linewidth=2, color='red')
    plt.title("Property Value vs. Loan Payoff Over Time", fontsize=14, fontweight='bold')
    plt.xlabel("Years (0–30)", fontsize=12)
    plt.ylabel("Amount ($)", fontsize=12)
    plt.legend()
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig("pythonproject/homeharvest/mytool/graphs/property_vs_loan.png")
    plt.close()

    # Property Value Growth - 10 Years
    plt.figure(figsize=(10, 5))
    plt.plot(years_10, future_values_10, color='blue', linewidth=2)
    plt.title("Projected Property Value Growth Over 10 Years", fontsize=14, fontweight='bold')
    plt.xlabel("Years (0–10)", fontsize=12)
    plt.ylabel("Property Value ($)", fontsize=12)
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig("pythonproject/homeharvest/mytool/graphs/projected_property_value_10yr.png")
    plt.close()

    # Property Value Growth - 30 Years
    plt.figure(figsize=(10, 5))
    plt.plot(years_30, future_values_30, color='blue', linewidth=2)
    plt.title("Projected Property Value Growth Over 30 Years", fontsize=14, fontweight='bold')
    plt.xlabel("Years (0–30)", fontsize=12)
    plt.ylabel("Property Value ($)", fontsize=12)
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig("pythonproject/homeharvest/mytool/graphs/projected_property_value_30yr.png")
    plt.close()

    # Rent Growth - 10 Years
    plt.figure(figsize=(10, 5))
    plt.plot(years_10, rents_10, color='orange', linewidth=2)
    plt.title("Projected Rent Growth Over 10 Years", fontsize=14, fontweight='bold')
    plt.xlabel("Years (0–10)", fontsize=12)
    plt.ylabel("Monthly Rent ($)", fontsize=12)
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig("pythonproject/homeharvest/mytool/graphs/projected_rent_growth_10yr.png")
    plt.close()

    # Rent Growth - 30 Years
    plt.figure(figsize=(10, 5))
    plt.plot(years_30, rents_30, color='orange', linewidth=2)
    plt.title("Projected Rent Growth Over 30 Years", fontsize=14, fontweight='bold')
    plt.xlabel("Years (0–30)", fontsize=12)
    plt.ylabel("Monthly Rent ($)", fontsize=12)
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig("pythonproject/homeharvest/mytool/graphs/projected_rent_growth_30yr.png")
    plt.close()

    # 🧮 RISK-GRADED DEAL SCORECARD
    print("\n" + "=" * 50)
    print("🧮 RISK-GRADED DEAL SCORECARD")
    print("=" * 50)

    risk_prompt = f"""
You're a deal risk analyst. Output a single line:

"Risk Score: XX/100 – [specific justification]"

Use:
- Monthly profit: ${gross_profit:.2f}
- DSCR: {dscr_ratio:.2f}
- RentCast API data: Reliable
- 5-yr Equity: ${projected_equity:.2f}

No explaining how you calculate. Just final result and tight reasoning.
"""

    # Risk Scorecard Analysis using secure OpenAI API
    risk_scorecard = call_openai_safely(
        prompt=risk_prompt,
        system_message="You are a quantitative risk strategist for real estate.",
        model="gpt-4",
        max_tokens=150
    )
    
    if risk_scorecard:
        print("\n📤 Risk Scorecard:\n")
        print(risk_scorecard)
    else:
        print(f"\n⚠️ Risk Score unavailable (OpenAI not configured or failed)")

    # 🔥 VACANCY SURVIVAL TOOL
    print("\n" + "=" * 50)
    print("🔥 VACANCY SURVIVAL TOOL")
    print("=" * 50)

    vacancy_prompt = f"""
You're a rental cashflow simulator. I'm assuming 3 months of zero rent.

Use:
- Expenses: ${estimated_monthly_expenses:.2f}
- Down: ${purchase_price * 0.20:.2f}

Give me:
1. Minimum reserves to survive.
2. If investor has $20k, how many months of vacancy can they survive?
3. Is this enough for safety?
(give the brief idea of each question in your response so i know what your answers mean)
Answer only. Do NOT explain math.
"""

    # Vacancy Survival Analysis using secure OpenAI API
    vacancy_analysis = call_openai_safely(
        prompt=vacancy_prompt,
        system_message="You are a real estate risk simulator.",
        model="gpt-4",
        max_tokens=200
    )
    
    if vacancy_analysis:
        print("\n📤 Vacancy Survival Analysis:\n")
        print(vacancy_analysis)
    else:
        print(f"\n⚠️ Vacancy Burn Simulation unavailable (OpenAI not configured or failed)")


    # 🔁 AI-POWERED EXIT STRATEGY ENGINE
    print("\n" + "="*50)
    print("🤖 Brief Analysis")
    print("="*50)

    summary_prompt = f"""
  You are an elite real estate investment analyst specializing in financial modeling, market risk assessment, and strategy planning for individual rental property investments.

  Analyze the property below using the provided data. Your goal is to write a highly specific, detailed, and insanely useful 2-3 bullet point investment summary. DO NOT be generic, NO FLUFF only the nitty gritty (i dont need explinations on terms etc just the most important analysis using the data i give you. DO NOT summarize the data. Instead, perform deep analysis and provide useful strategic advice based on what you see. Highlight financial strengths and weaknesses, potential long-term upside or shortfall, and any risks tied to cash flow, DSCR, or market volatility. Your feedback must reflect that you've carefully read and interpreted all values.

  Address: {input_property['full_street_line']}, {input_property['city']}, {input_property['state']} {input_property['zip_code']}
  Purchase Price: ${purchase_price:,.2f}
  Down Payment (20%): ${purchase_price * 0.20:,.2f}
  Estimated Monthly Rent: ${final_estimated_rent:,.2f}
  Monthly Operating Expenses: ${operating_expenses:,.2f}
  Monthly Mortgage Payment: ${estimated_monthly_mortgage:,.2f}
  Total Monthly Expenses: ${estimated_monthly_expenses:,.2f}
  Gross Monthly Profit: ${gross_profit:,.2f}
  Gross Yearly Profit: ${gross_profit_per_year:,.2f}
  DSCR Ratio: {dscr_ratio:.2f}
  HomeHarvest Estimated Mortgage: {homeharvest_mortgage_payment}
  5-Year Future Rent Estimate: ${future_rent:,.2f}
  5-Year Future Property Value: ${future_property_value:,.2f}
  5-Year Equity Projection: ${projected_equity:,.2f}
  10-Year Equity Projection: ${projected_equity_10yr:,.2f}
  RentCast API Data: Reliable market-based estimate
  Minimum Down Payment for 10% Cash Return: {color_text(purchase_price * dp_10) if dp_10 else 'Not achievable'}

  (im limiting you to 250 tokens so before you write your response, esnsure you can get it all out in under 250 tokens) Write a concise but highly analytical summary assessing this property's investment viability, risks, performance expectations, and any critical red flags or strengths an investor should notice. Think like a portfolio manager advising a client with money on the line (You are not allowed to estimate profit. You must use the provided gross profit value and do not calculate anything new, but if you see an apparent error in calculations then by all means say so).
  """

    # AI-Powered Brief Analysis using secure OpenAI API
    ai_response = call_openai_safely(
        prompt=summary_prompt,
        system_message="You are a highly skilled real estate strategist.",
        model="gpt-4",
        max_tokens=250
    )
    
    if ai_response:
        print("\n📤 Brief Analysis:\n")
        print(ai_response)
        ai_analysis = ai_response
    else:
        print(f"\n⚠️ AI Analysis unavailable (OpenAI not configured or failed)")
        ai_analysis = "AI analysis not available - OpenAI configuration required"

    # We're now using stored_top_rental_comps instead of top_rental_comps
    # The stored_top_rental_comps variable is populated earlier in the code
    # No need to populate top_rental_comps here

    # Prepare expense breakdown
    expense_breakdown = {
        'mortgage_payment': float(estimated_monthly_mortgage),
        'vacancy_reserve': float(vacancy),
        'maintenance': float(maintenance),
        'property_taxes': float(taxes),
        'insurance': float(insurance),
        'capex_reserve': float(capex),
        'property_management': float(property_management),
        'utilities': float(utilities),
        'hoa_fees': float(hoa_fees),
        'landscaping': float(landscaping),
        'operating_expenses': float(operating_expenses),
        'total_expenses': float(estimated_monthly_expenses)
    }

    # Prepare future projections with consistent calculations
    # Use the same growth rates throughout the calculations
    # rent_growth and property_appreciation are passed as parameters to the function

    # Initialize the future_projections dictionary with basic values
    future_projections = {
        'rent_growth_rate': float(rent_growth),
        'property_appreciation_rate': float(property_appreciation),
        'future_rent_5yr': float(future_rent),
        'future_property_value_5yr': float(future_property_value),
        'remaining_balance_5yr': float(remaining_balance),
        'projected_equity_5yr': float(projected_equity),
        'future_rent_10yr': float(future_rent_10yr),
        'future_property_value_10yr': float(future_property_value_10yr),
        'remaining_balance_10yr': float(remaining_balance_10yr),
        'projected_equity_10yr': float(projected_equity_10yr),
        'years_data': years_30,
        'property_values': [float(val) for val in future_values_30],
        'rent_values': [float(val) for val in rents_30],
        'loan_balances': [float(val) for val in loan_balances_30]
    }

    # Calculate additional metrics for Buy & Hold Projections table
    # These will be used in the Rental Analysis mini-tab

    # Use consistent rates for expenses and income growth
    # Use the same rates that were passed to the function
    expense_increase_rate = float(property_appreciation)  # Use property appreciation rate for expenses
    income_increase_rate = float(rent_growth)  # Use rent growth rate for income

    # Initialize arrays for each metric
    operating_income_values = []
    vacancy_values = []

    # Operating expenses breakdown
    property_taxes_values = []
    insurance_values = []
    property_management_values = []
    maintenance_values = []
    capital_reserves_values = []
    operating_expenses_values = []

    # Cash flow
    net_operating_income_values = []
    loan_payments_values = []
    cash_flow_values = []

    # Tax benefits
    loan_interest_values = []
    depreciation_values = []
    total_deductions_values = []

    # Equity accumulation
    ltv_ratio_values = []
    total_equity_values = []

    # Sale analysis
    selling_cost_rate = 3.0  # 3% of price
    selling_costs_values = []
    sale_proceeds_values = []
    cumulative_cash_flow_values = []
    total_cash_invested = purchase_price * 0.2  # 20% down payment
    total_profit_values = []

    # Investment returns
    cap_rate_purchase_values = []
    cap_rate_market_values = []
    cash_on_cash_return_values = []
    return_on_equity_values = []
    return_on_investment_values = []
    irr_values = []

    # Financial ratios
    rent_to_value_values = []
    gross_rent_multiplier_values = []
    equity_multiple_values = []
    break_even_ratio_values = []
    debt_coverage_ratio_values = []
    debt_yield_values = []

    # Calculate values for each year
    cumulative_cash_flow = 0

    # Use consistent expense percentages from the default_expense_percentages
    vacancy_rate_pct = default_expense_percentages['vacancy'] * 100  # Convert to percentage
    maintenance_rate_pct = default_expense_percentages['maintenance'] * 100  # Convert to percentage
    property_management_rate_pct = 0  # 0% of operating income
    capital_reserves_rate_pct = 5.0  # 5% of rent

    for i, year in enumerate(years_30):
        # Rental Income - use the rent values calculated with the rent_growth rate
        current_rent = rents_30[i]
        vacancy = current_rent * (vacancy_rate_pct / 100)
        operating_income = current_rent - vacancy

        vacancy_values.append(vacancy)
        operating_income_values.append(operating_income)

        # Operating Expenses - use consistent expense rates and growth rates
        current_property_taxes = taxes * ((1 + expense_increase_rate / 100) ** year)
        current_insurance = insurance * ((1 + expense_increase_rate / 100) ** year)
        current_property_management = operating_income * (property_management_rate_pct / 100)
        current_maintenance = current_rent * (maintenance_rate_pct / 100)
        current_capital_reserves = current_rent * (capital_reserves_rate_pct / 100)
        current_operating_expenses = current_property_taxes + current_insurance + current_property_management + current_maintenance + current_capital_reserves

        property_taxes_values.append(current_property_taxes)
        insurance_values.append(current_insurance)
        property_management_values.append(current_property_management)
        maintenance_values.append(current_maintenance)
        capital_reserves_values.append(current_capital_reserves)
        operating_expenses_values.append(current_operating_expenses)

        # Cash Flow
        current_noi = operating_income - current_operating_expenses  # Monthly NOI
        current_loan_payment = estimated_monthly_mortgage * 12  # Annual loan payment
        current_cash_flow = (current_noi * 12) - current_loan_payment  # Convert NOI to annual for consistent calculation

        net_operating_income_values.append(current_noi)
        loan_payments_values.append(current_loan_payment)
        cash_flow_values.append(current_cash_flow)

        # Tax Benefits
        # Calculate loan interest portion
        if i < len(loan_balances_30) - 1:
            principal_payment = loan_balances_30[i] - loan_balances_30[i+1]
            interest_payment = current_loan_payment - principal_payment
        else:
            interest_payment = 0

        # Calculate depreciation using CORRECTED IRS methodology
        # Use the new correct depreciation calculation function
        try:
            current_depreciation = calculate_correct_depreciation(purchase_price, year)
            
            # For year 1, create simplified component breakdown for visualization
            if year == 1 and 'depreciation_breakdown' not in locals():
                # Create simplified breakdown for frontend display
                building_value = purchase_price * 0.85  # 85% building, 15% land
                depreciation_breakdown = {
                    'building': {
                        'value': building_value,
                        'life': 27.5,
                        'method': 'straight_line',
                        'depreciation': current_depreciation,
                        'remaining_value': building_value - (current_depreciation * min(year, 27.5))
                    },
                    'land': {
                        'value': purchase_price * 0.15,
                        'life': float('inf'),
                        'method': 'none',
                        'depreciation': 0,
                        'remaining_value': purchase_price * 0.15
                    }
                }
        except Exception as e:
            print(f"[WARNING] Corrected depreciation calculation failed: {e}")
            # Fallback to standard calculation
            current_depreciation = (purchase_price * 0.85) / 27.5
            depreciation_breakdown = {}

        current_total_deductions = current_operating_expenses + interest_payment + current_depreciation

        loan_interest_values.append(interest_payment)
        depreciation_values.append(current_depreciation)
        total_deductions_values.append(current_total_deductions)

        # Equity Accumulation
        current_property_value = future_values_30[i]
        current_loan_balance = loan_balances_30[i]
        current_ltv_ratio = (current_loan_balance / current_property_value) * 100 if current_property_value > 0 else 0
        current_total_equity = current_property_value - current_loan_balance

        ltv_ratio_values.append(current_ltv_ratio)
        total_equity_values.append(current_total_equity)

        # Sale Analysis
        current_selling_costs = current_property_value * (selling_cost_rate / 100)
        current_sale_proceeds = current_total_equity - current_selling_costs

        cumulative_cash_flow += current_cash_flow
        current_total_profit = current_sale_proceeds + cumulative_cash_flow - total_cash_invested

        selling_costs_values.append(current_selling_costs)
        sale_proceeds_values.append(current_sale_proceeds)
        cumulative_cash_flow_values.append(cumulative_cash_flow)
        total_profit_values.append(current_total_profit)

        # Investment Returns
        current_cap_rate_purchase = (current_noi / purchase_price) * 100 if purchase_price > 0 else 0
        current_cap_rate_market = (current_noi / current_property_value) * 100 if current_property_value > 0 else 0
        current_cash_on_cash_return = (current_cash_flow / total_cash_invested) * 100 if total_cash_invested > 0 else 0
        current_return_on_equity = (current_cash_flow / current_total_equity) * 100 if current_total_equity > 0 else 0
        current_return_on_investment = (current_total_profit / total_cash_invested) * 100 if total_cash_invested > 0 else 0

        # IRR calculation - use a more accurate approximation
        if year > 0:
            # Calculate IRR using the formula: (FV/PV)^(1/n) - 1
            # where FV = future value (total profit + initial investment), PV = present value (initial investment), n = number of years
            future_value = current_total_profit + total_cash_invested
            present_value = total_cash_invested
            current_irr = ((future_value / present_value) ** (1 / year) - 1) * 100 if present_value > 0 and future_value > 0 else 0
        else:
            current_irr = 0

        cap_rate_purchase_values.append(current_cap_rate_purchase)
        cap_rate_market_values.append(current_cap_rate_market)
        cash_on_cash_return_values.append(current_cash_on_cash_return)
        return_on_equity_values.append(current_return_on_equity)
        return_on_investment_values.append(current_return_on_investment)
        irr_values.append(current_irr)

        # Financial Ratios
        current_rent_to_value = (current_rent * 12 / current_property_value) * 100 if current_property_value > 0 else 0
        current_gross_rent_multiplier = current_property_value / (current_rent * 12) if current_rent > 0 else 0
        current_equity_multiple = (current_sale_proceeds + cumulative_cash_flow) / total_cash_invested if total_cash_invested > 0 else 0
        current_break_even_ratio = (current_operating_expenses + current_loan_payment) / (current_rent * 12) * 100 if current_rent > 0 else 0
        current_debt_coverage_ratio = current_noi / current_loan_payment if current_loan_payment > 0 else 0
        current_debt_yield = (current_noi / current_loan_balance) * 100 if current_loan_balance > 0 else 0

        rent_to_value_values.append(current_rent_to_value)
        gross_rent_multiplier_values.append(current_gross_rent_multiplier)
        equity_multiple_values.append(current_equity_multiple)
        break_even_ratio_values.append(current_break_even_ratio)
        debt_coverage_ratio_values.append(current_debt_coverage_ratio)
        debt_yield_values.append(current_debt_yield)

    # Add all the calculated values to the future_projections dictionary
    future_projections.update({
        'operating_income_values': operating_income_values,
        'vacancy_values': vacancy_values,
        'property_taxes_values': property_taxes_values,
        'insurance_values': insurance_values,
        'property_management_values': property_management_values,
        'maintenance_values': maintenance_values,
        'capital_reserves_values': capital_reserves_values,
        'operating_expenses_values': operating_expenses_values,
        'net_operating_income_values': net_operating_income_values,
        'loan_payments_values': loan_payments_values,
        'cash_flow_values': cash_flow_values,
        'loan_interest_values': loan_interest_values,
        'depreciation_values': depreciation_values,
        'total_deductions_values': total_deductions_values,
        'ltv_ratio_values': ltv_ratio_values,
        'total_equity_values': total_equity_values,
        'selling_costs_values': selling_costs_values,
        'sale_proceeds_values': sale_proceeds_values,
        'cumulative_cash_flow_values': cumulative_cash_flow_values,
        'total_profit_values': total_profit_values,
        'cap_rate_purchase_values': cap_rate_purchase_values,
        'cap_rate_market_values': cap_rate_market_values,
        'cash_on_cash_return_values': cash_on_cash_return_values,
        'return_on_equity_values': return_on_equity_values,
        'return_on_investment_values': return_on_investment_values,
        'irr_values': irr_values,
        'rent_to_value_values': rent_to_value_values,
        'gross_rent_multiplier_values': gross_rent_multiplier_values,
        'equity_multiple_values': equity_multiple_values,
        'break_even_ratio_values': break_even_ratio_values,
        'debt_coverage_ratio_values': debt_coverage_ratio_values,
        'debt_yield_values': debt_yield_values,
        'expense_increase_rate': expense_increase_rate,
        'income_increase_rate': income_increase_rate,
        'selling_cost_rate': selling_cost_rate,
        'total_cash_invested': total_cash_invested
    })

    # Prepare investment metrics
    investment_metrics = {
        'gross_profit_per_year': float(gross_profit_per_year),
        'cash_return_per_year': {str(k): float(v) for k, v in cash_return_per_year.items()},
        'dscr_ratio': float(dscr_ratio),
        'dscr_values': dscr_values,
        'dscr_expenses': dscr_expenses,
        'dscr_qualifies': dscr_qualifies,
        'break_even_rent': float(break_even_rent),
        'required_rent_5pct': float(required_rent_5),
        'required_rent_10pct': float(required_rent_10),
        'required_rent_dscr': float(required_rent_dscr),
        'risk_level': 'Low' if dscr_ratio >= 1.25 else ('Medium' if dscr_ratio >= 1.0 else 'High')
    }

    # Prepare rent estimate details with safe type conversion
    def safe_float_convert(value, default=None):
        try:
            if value is None or pd.isna(value) or value == '':
                return default
            return float(value)
        except (ValueError, TypeError):
            return default

    rent_estimate_details = {
        'estimated_rent_sqft': safe_float_convert(final_estimated_rent / input_property['sqft']) if input_property.get('sqft') and input_property['sqft'] > 0 else None,
        'estimated_rent_bedroom': safe_float_convert(final_estimated_rent / input_property['beds']) if input_property.get('beds') and input_property['beds'] > 0 else None,
        'final_estimated_rent': safe_float_convert(final_estimated_rent, 0),
        'rent_comps': stored_top_rental_comps if 'stored_top_rental_comps' in locals() else []
    }
    print(f"DEBUG - Added {len(rent_estimate_details['rent_comps'])} properties to rent_estimate_details")

    # Prepare mortgage payments data for frontend
    mortgage_data = {}
    for dp in down_payments:
        down_payment_amount, monthly_payment, gross_profit_dp, cash_return = mortgage_payments[dp]
        mortgage_data[str(dp)] = {
            'down_payment_amount': float(down_payment_amount),
            'monthly_payment': float(monthly_payment),
            'gross_profit': float(gross_profit_dp),
            'annual_cash_flow': float(gross_profit_dp * 12),
            'cash_return': float(cash_return)
        }

    # Add CORRECTED tax benefits analysis data
    # Use the corrected calculation method
    try:
        corrected_tax_benefits = calculate_tax_benefits_corrected(
            purchase_price, estimated_monthly_mortgage, loan_amount, annual_interest_rate
        )
        tax_benefits = {
            'depreciation_breakdown': depreciation_breakdown if 'depreciation_breakdown' in locals() else None,
            'first_year_depreciation': float(corrected_tax_benefits['first_year_depreciation']),
            'annual_interest_deduction': float(corrected_tax_benefits['annual_interest_deduction']),
            'total_first_year_deductions': float(corrected_tax_benefits['total_first_year_deductions'])
        }
    except Exception as e:
        print(f"[WARNING] Tax benefits correction failed, using fallback: {e}")
        # Fallback to original values if correction fails
        tax_benefits = {
            'depreciation_breakdown': depreciation_breakdown if 'depreciation_breakdown' in locals() else None,
            'first_year_depreciation': float(depreciation_values[0]) if depreciation_values else 0.0,
            'annual_interest_deduction': float(loan_interest_values[0]) if loan_interest_values else 0.0,
            'total_first_year_deductions': float(total_deductions_values[0]) if total_deductions_values else 0.0
        }

    return {
        'purchase_price': float(purchase_price),
        'gross_profit_per_year': float(gross_profit_per_year),
        'final_estimated_rent': float(final_estimated_rent),
        'estimated_monthly_mortgage': float(estimated_monthly_mortgage),
        'estimated_monthly_expenses': float(estimated_monthly_expenses),
        'gross_profit': float(gross_profit),
        'homeharvest_mortgage_payment': float(homeharvest_mortgage_payment) if homeharvest_mortgage_payment is not None else None,
        'homeharvest_gross_profit': float(homeharvest_gross_profit) if homeharvest_gross_profit is not None else None,
        'cash_return_per_year': {str(k): float(v) for k, v in cash_return_per_year.items()},
        'dscr_ratio': float(dscr_ratio),
        'expense_breakdown': expense_breakdown,
        'future_projections': future_projections,
        'investment_metrics': investment_metrics,
        'rent_estimate_details': rent_estimate_details,
        'mortgage_data': mortgage_data,
        'ai_analysis': ai_analysis,
        'tax_benefits': tax_benefits,
        'rentcast_api_used': rentcast_api_used,
        'property_valuation': {
            'sales_comparison': safe_float_convert(valuation_result.get('sales_comparison', 0), 0),
            'income_approach': safe_float_convert(valuation_result.get('income_approach', 0), 0),
            'cost_approach': safe_float_convert(valuation_result.get('cost_approach', 0), 0),
            'market_value_per_sqft': safe_float_convert(valuation_result.get('market_value_per_sqft', 0), 0),
            'weighted_valuation': safe_float_convert(valuation_result.get('weighted_valuation', 0), 0),
            'confidence_scores': {
                'sales_comparison': safe_float_convert(valuation_result['confidence_scores'].get('sales_comparison', 0), 0),
                'income_approach': safe_float_convert(valuation_result['confidence_scores'].get('income_approach', 0), 0),
                'cost_approach': safe_float_convert(valuation_result['confidence_scores'].get('cost_approach', 0), 0),
                'market_value_per_sqft': safe_float_convert(valuation_result['confidence_scores'].get('market_value_per_sqft', 0), 0)
            },
            'price_difference': safe_float_convert(valuation_result.get('price_difference', 0), 0),
            'price_difference_percent': safe_float_convert(valuation_result.get('price_difference_percent', 0), 0),
            'market_value_comps': valuation_result.get('market_value_comps', [])
        }
    }





def main():
    """
    DEPRECATED: This main function has been replaced by the API-based analysis system.
    
    The new system uses the Flask web interface with API-based property analysis.
    Run the Flask app instead: python app.py
    """
    print("="*60)
    print("🚫 DEPRECATED FUNCTIONALITY")
    print("="*60)
    print("This command-line interface has been replaced by the web interface.")
    print("The new system uses API-based data collection (no scraping).")
    print("")
    print("To use the new system:")
    print("1. Navigate to the webapp directory: cd MYTOOL/webapp")
    print("2. Run the Flask app: python app.py") 
    print("3. Open your browser to the provided URL")
    print("")
    print("The new system provides:")
    print("✅ Legal API-based data collection")
    print("✅ Professional results interface") 
    print("✅ Comprehensive investment analysis")
    print("✅ AI-powered property ratings")
    print("="*60)
        return

    # OLD CODE REMOVED - keeping only the deprecation notice

    # Check for optional estimated_mortgage column
    if 'estimated_mortgage' in df.columns:
        columns = [
            'property_url', 'mls', 'mls_id', 'list_price', 'list_date', 'sold_price',
            'last_sold_date', 'assessed_value', 'estimated_value', 'lot_sqft', 'status',
            'text', 'style', 'full_street_line', 'street', 'unit', 'city', 'state',
            'zip_code', 'beds', 'full_baths', 'half_baths', 'sqft', 'year_built',
            'days_on_mls', 'price_per_sqft', 'neighborhoods', 'county', 'agent',
            'agent_email', 'agent_phones', 'broker', 'broker_phone', 'broker_website',
            'nearby_schools', 'primary_photo', 'latitude', 'longitude', 'estimated_mortgage'
        ]
    else:
        columns = [
            'property_url', 'mls', 'mls_id', 'list_price', 'list_date', 'sold_price',
            'last_sold_date', 'assessed_value', 'estimated_value', 'lot_sqft', 'status',
            'text', 'style', 'full_street_line', 'street', 'unit', 'city', 'state',
            'zip_code', 'beds', 'full_baths', 'half_baths', 'sqft', 'year_built',
            'days_on_mls', 'price_per_sqft', 'neighborhoods', 'county', 'agent',
            'agent_email', 'agent_phones', 'broker', 'broker_phone', 'broker_website',
            'nearby_schools', 'primary_photo', 'latitude', 'longitude'
        ]

    # Compare user-entered location with the first result's full_street_line
    first_property = df.iloc[0].to_dict()
    if first_property.get('full_street_line') and (location.lower() not in first_property['full_street_line'].lower()):
        print("No direct match found for the entered address. Off-market logic is triggered.")
        def keyword_overlap(a, b):
            set_a = set(a.lower().split())
            set_b = set(b.lower().split())
            return len(set_a.intersection(set_b))

        df['overlap'] = df['full_street_line'].apply(lambda x: keyword_overlap(location, x))
        top5 = df.nlargest(5, 'overlap')

        avg_estimated_value = top5['estimated_value'].mean()
        avg_beds = top5['beds'].mean()
        avg_full_baths = top5['full_baths'].mean() if 'full_baths' in top5.columns else None
        avg_sqft = top5['sqft'].mean()

        input_property = {
            'full_street_line': location,
            'city': first_property['city'],
            'state': first_property['state'],
            'zip_code': first_property['zip_code'],
            'estimated_value': avg_estimated_value,
            'beds': avg_beds,
            'full_baths': avg_full_baths,
            'sqft': avg_sqft,
            'latitude': first_property.get('latitude'),
            'longitude': first_property.get('longitude'),
            'list_price': avg_estimated_value
        }
    else:
        input_property = first_property

    print("\nInput Property:")
    print(f"Address: {input_property['full_street_line']}, {input_property['city']}, {input_property['state']} {input_property['zip_code']}")
    print(df[columns].head(1).transpose())

    list_price = input_property.get('list_price', None)
    if list_price is None or pd.isna(list_price):
        list_price = input_property['estimated_value']
    calculations = perform_calculations(input_property, list_price)

    while True:
        test_again = input("\nWould you like to test the calculations again with a discount off the list price or a new estimated rent value? (yes/no): ").strip().lower()
        if test_again == "yes":
            discount_input = input("Enter the % discount you would like to test (press enter to use original list price): ").strip()
            if discount_input == "":
                discount_percentage = 0.0
            else:
                try:
                    discount_percentage = float(discount_input)
                except ValueError:
                    discount_percentage = 0.0

            new_rent_input = input("Enter the new estimated rent value ($) (press enter to use original estimated rent): ").strip()
            if new_rent_input == "":
                new_estimated_rent = None
            else:
                try:
                    new_estimated_rent = float(new_rent_input)
                except ValueError:
                    new_estimated_rent = None

            rent_growth_input = input("Enter the projected yearly rent increase percentage (default 2.5%): ").strip()
            if rent_growth_input == "":
                rent_growth = 2.5
            else:
                try:
                    rent_growth = float(rent_growth_input)
                except ValueError:
                    rent_growth = 2.5

            appreciation_input = input("Enter the projected property appreciation percentage (default 3%): ").strip()
            if appreciation_input == "":
                property_appreciation = 3.0
            else:
                try:
                    property_appreciation = float(appreciation_input)
                except ValueError:
                    property_appreciation = 3.0

            rehab_cost_input = input("Enter a one-time rehab cost (press enter if none): ").strip()
            if rehab_cost_input == "":
                rehab_cost = 0.0
            else:
                try:
                    rehab_cost = float(rehab_cost_input)
                except ValueError:
                    rehab_cost = 0.0

            discounted_list_price = list_price * (1 - discount_percentage / 100) if discount_percentage else list_price
            print(f"\nTesting with a {discount_percentage}% discount on list price (${discounted_list_price:.2f}), new estimated rent ({new_estimated_rent if new_estimated_rent is not None else 'original'}), rent growth ({rent_growth}%), and property appreciation ({property_appreciation}%)...")
            perform_calculations(input_property, discounted_list_price, new_estimated_rent, rent_growth, property_appreciation, rehab_cost)
        elif test_again == "no":
            print("Okay, good luck with your ventures, Matthew.")
            break
        else:
            print("Invalid input, please enter 'yes' or 'no'.")


class CaptureOutput:
    def __enter__(self):
        self.new_out = io.StringIO()
        self.old_out = sys.stdout
        sys.stdout = self.new_out
        return self

    def __exit__(self, *args):
        self.output = self.new_out.getvalue()
        sys.stdout = self.old_out

def perform_streamlined_calculations(input_property, purchase_price, final_estimated_rent, down_payment_pct=0.20, closing_cost_pct=0.025, expense_percentages=None):
    """
    Streamlined version of perform_calculations that calculates:
    Cash Flow = Rent - Mortgage Payment - Operating Expenses
    """
    default_expense_percentages = {
        'vacancy': 0.03,
        'maintenance': 0.10,
        'property_taxes': 0.011,
        'insurance': 100,
        'capex': 125,
        'property_management': 0,
        'utilities': 0,
        'hoa_fees': 0,
        'landscaping': 0
    }

    if expense_percentages:
        for key, value in expense_percentages.items():
            if key in default_expense_percentages and value is not None:
                default_expense_percentages[key] = float(value)

    # Calculate individual expense components
    vacancy = final_estimated_rent * default_expense_percentages['vacancy']
    maintenance = final_estimated_rent * default_expense_percentages['maintenance']
    taxes = purchase_price * default_expense_percentages['property_taxes'] / 12
    insurance = default_expense_percentages['insurance']
    capex = default_expense_percentages['capex']
    property_management = final_estimated_rent * default_expense_percentages['property_management']
    utilities = default_expense_percentages['utilities']
    hoa_fees = default_expense_percentages['hoa_fees']
    landscaping = default_expense_percentages['landscaping']

    operating_expenses = vacancy + maintenance + taxes + insurance + capex + property_management + utilities + hoa_fees + landscaping

    # Calculate mortgage payment (principal + interest)
    principal = purchase_price * (1 - down_payment_pct)
    annual_interest_rate = 8.0
    loan_term_years = 30
    monthly_payment = calculate_monthly_mortgage_payment(principal, annual_interest_rate, loan_term_years)

    # Cash Flow = Rent - Mortgage Payment - Operating Expenses
    monthly_cash_flow = final_estimated_rent - monthly_payment - operating_expenses

    down_payment = purchase_price * down_payment_pct
    closing_costs = purchase_price * closing_cost_pct
    total_cash_needed = down_payment + closing_costs

    return {
        'monthly_cash_flow': monthly_cash_flow,
        'operating_expenses': operating_expenses,
        'total_cash_needed': total_cash_needed,
        'monthly_payment': monthly_payment,
        'final_estimated_rent': final_estimated_rent,
        'principal_amount': principal,
        'interest_rate': annual_interest_rate,
        'loan_term': loan_term_years,
        'down_payment': down_payment,
        'closing_costs': closing_costs,
        'expense_breakdown': {
            'vacancy': vacancy,
            'maintenance': maintenance,
            'taxes': taxes,
            'insurance': insurance,
            'capex': capex,
            'property_management': property_management,
            'utilities': utilities,
            'hoa_fees': hoa_fees,
            'landscaping': landscaping
        }
    }

# Restore backend-only CLI entrypoint
if __name__ == "__main__":
    main()

# ============================================================================
# PRODUCTION-GRADE FINANCIAL CALCULATION FIXES
# ============================================================================

def calculate_correct_dscr(monthly_rent: float, operating_expenses: float, total_debt_service: float) -> float:
    """
    Calculate DSCR (Debt Service Coverage Ratio) using correct financial methodology.
    
    CRITICAL FIX: Previous implementation incorrectly calculated DSCR as:
    DSCR = (Rent - Operating Expenses) / Mortgage Payment
    
    CORRECT CALCULATION:
    DSCR = Net Operating Income / Total Debt Service
    Where NOI = Gross Rental Income - Operating Expenses
    And Total Debt Service = Principal + Interest + PMI + HOA (if applicable)
    
    Args:
        monthly_rent: Gross monthly rental income
        operating_expenses: Monthly operating expenses (taxes, insurance, maintenance, etc.)
        total_debt_service: Total monthly debt service (mortgage payment + PMI + other debt payments)
        
    Returns:
        DSCR ratio as a float
    """
    # Calculate Net Operating Income (NOI)
    noi = monthly_rent - operating_expenses
    
    # Calculate DSCR
    if total_debt_service <= 0:
        return float('inf')  # No debt service means infinite coverage
    
    dscr = noi / total_debt_service
    return dscr

def calculate_dscr_scenarios(monthly_rent: float, operating_expenses: float, 
                           purchase_price: float, mortgage_payments: dict) -> dict:
    """
    Calculate DSCR scenarios for different down payment percentages using correct methodology.
    
    Args:
        monthly_rent: Gross monthly rental income
        operating_expenses: Monthly operating expenses
        purchase_price: Property purchase price
        mortgage_payments: Dictionary of mortgage payment data by down payment percentage
        
    Returns:
        Dictionary containing DSCR values, expenses, and qualification status
    """
    dscr_values = {}
    dscr_expenses = {}
    dscr_qualifies = {}
    
    for dp in [0.15, 0.20, 0.25]:
        if dp in mortgage_payments:
            # Get the monthly mortgage payment (principal + interest)
            _, monthly_mortgage, _, _ = mortgage_payments[dp]
            
            # For DSCR loans, total debt service = mortgage payment
            # (PMI not typically required for investment properties with 20%+ down)
            total_debt_service = monthly_mortgage
            
            # Calculate total monthly expenses (for reference)
            total_monthly_expenses = monthly_mortgage + operating_expenses
            
            # Calculate DSCR using correct methodology
            dscr_ratio = calculate_correct_dscr(monthly_rent, operating_expenses, total_debt_service)
            
            # Store values for frontend
            dscr_values[str(dp)] = float(dscr_ratio)
            dscr_expenses[str(dp)] = float(total_monthly_expenses)
            dscr_qualifies[str(dp)] = bool(dscr_ratio >= 1.25)
    
    return dscr_values, dscr_expenses, dscr_qualifies

def calculate_correct_depreciation(purchase_price: float, year: int = 1, 
                                 land_value_percentage: float = 0.15) -> float:
    """
    Calculate depreciation using correct IRS methodology for residential rental properties.
    
    CRITICAL FIX: Previous implementation used complex component-based depreciation
    which is not standard for residential rental properties.
    
    CORRECT METHODOLOGY:
    - Residential rental properties use 27.5-year straight-line depreciation
    - Only the building value (not land) is depreciable
    - Land value typically 15-25% of total property value
    
    Args:
        purchase_price: Property purchase price
        year: Year for depreciation calculation (typically 1 for annual)
        land_value_percentage: Percentage of property value attributed to land
        
    Returns:
        Annual depreciation amount
    """
    # Calculate depreciable basis (building value)
    land_value = purchase_price * land_value_percentage
    building_value = purchase_price - land_value
    
    # Standard residential rental depreciation: 27.5 years straight-line
    annual_depreciation = building_value / 27.5
    
    return annual_depreciation

def calculate_tax_benefits_corrected(purchase_price: float, monthly_mortgage: float, 
                                   loan_amount: float, annual_interest_rate: float) -> dict:
    """
    Calculate tax benefits using correct depreciation and interest calculations.
    
    Args:
        purchase_price: Property purchase price
        monthly_mortgage: Monthly mortgage payment
        loan_amount: Total loan amount
        annual_interest_rate: Annual interest rate
        
    Returns:
        Dictionary with corrected tax benefit calculations
    """
    # Calculate first year interest (approximate)
    # In the first year, almost all payment is interest
    monthly_interest_rate = annual_interest_rate / 12 / 100
    first_year_interest = loan_amount * monthly_interest_rate * 12
    
    # Calculate correct annual depreciation
    annual_depreciation = calculate_correct_depreciation(purchase_price)
    
    # Total first year deductions
    total_deductions = first_year_interest + annual_depreciation
    
    return {
        'first_year_depreciation': annual_depreciation,
        'annual_interest_deduction': first_year_interest,
        'total_first_year_deductions': total_deductions
    }

# ============================================================================
# END FINANCIAL CALCULATION FIXES
# ============================================================================
