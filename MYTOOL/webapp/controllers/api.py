"""
API Controller for HomeHarvest Application

Handles all API endpoints including:
- Property analysis API
- Property updates and recalculations
- Sensitivity analysis
- Projections updates
"""

import sys
import os
import traceback
import json
import pandas as pd
from flask import Blueprint, request, jsonify
from flask_login import current_user, login_required
from datetime import datetime

# Add the parent directory to Python path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from homeharvester_user_input import analyze_property_from_flask
from config import get_config

# Create logger
import logging
logger = logging.getLogger('homeharvest.api')

# Create Blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/property', methods=['POST'])
@login_required
def api_property_analysis():
    """API endpoint for property analysis (JSON response)"""
    try:
        data = request.get_json()
        if not data or 'address' not in data:
            logger.warning(
                "API property analysis called without address",
                extra={
                    'event_type': 'api_missing_address',
                    'user_id': current_user.email
                }
            )
            return jsonify({"error": "Address is required"}), 400

        # Import here to avoid circular imports
        from core.security import sanitize_input
        
        address = sanitize_input(data['address'], 'address')
        
        logger.info(
            f"API property analysis requested for: {address}",
            extra={
                'event_type': 'api_analysis_request',
                'address': address,
                'user_id': current_user.email
            }
        )

        # Check search limits
        if not current_user.can_search():
            logger.warning(
                f"API search limit exceeded for user: {current_user.email}",
                extra={
                    'event_type': 'api_search_limit_exceeded',
                    'user_id': current_user.email,
                    'search_count': current_user.search_count,
                    'search_cap': current_user.search_cap
                }
            )
            return jsonify({
                "error": f"Search limit reached. You have used {current_user.search_count}/{current_user.search_cap} searches."
            }), 429

        # Perform analysis
        result = analyze_property_from_flask(address)

        if current_user.is_authenticated and result and 'error' not in result:
            current_user.increment_search_count()
            logger.info(
                f"API search count incremented for user: {current_user.email}",
                extra={
                    'event_type': 'api_search_count_increment',
                    'user_id': current_user.email,
                    'new_count': current_user.search_count
                }
            )

        logger.info(
            f"API property analysis completed for: {address}",
            extra={
                'event_type': 'api_analysis_complete',
                'address': address,
                'user_id': current_user.email,
                'success': 'error' not in result
            }
        )

        return jsonify(result)

    except Exception as e:
        logger.error(
            f"API property analysis error: {str(e)}",
            extra={
                'event_type': 'api_analysis_error',
                'error': str(e),
                'user_id': current_user.email
            },
            exc_info=True
        )
        return jsonify({"error": f"Analysis failed: {str(e)}"}), 500


@api_bp.route('/update_property', methods=['POST'])
@login_required  
def update_property():
    """API endpoint for updating property values with comprehensive security validation"""
    try:
        # Comprehensive input validation and sanitization
        try:
            data = request.get_json()
            if data is None:
                return jsonify({"error": "Invalid JSON data provided"}), 400
                
            from core.security import sanitize_input, validate_numeric_input, validate_expense_percentages
                
            # Validate and sanitize address
            raw_address = data.get('address')
            if not raw_address:
                return jsonify({"error": "Address is required"}), 400
            address = sanitize_input(raw_address, 'address')
            
            # Validate update type
            raw_update_type = data.get('update_type')
            if not raw_update_type:
                return jsonify({"error": "Update type is required"}), 400
            update_type = sanitize_input(raw_update_type, 'general_text')
            
            # Validate allowed update types
            allowed_types = ['rent', 'price', 'expenses']
            if update_type not in allowed_types:
                return jsonify({"error": f"Invalid update type. Allowed: {allowed_types}"}), 400
            
            # Validate value for non-expense updates
            value = None
            if update_type != 'expenses':
                raw_value = data.get('value')
                if raw_value is None:
                    return jsonify({"error": "Value is required for this update type"}), 400
                try:
                    if update_type == 'rent':
                        value = validate_numeric_input(raw_value, min_val=100, max_val=50000)
                    elif update_type == 'price':
                        value = validate_numeric_input(raw_value, min_val=10000, max_val=10000000)
                except ValueError as e:
                    return jsonify({"error": f"Invalid {update_type} value: {str(e)}"}), 400
            
            # Validate expense percentages if provided
            expense_percentages = None
            if update_type == 'expenses' or data.get('expense_percentages'):
                raw_percentages = data.get('expense_percentages')
                if raw_percentages:
                    try:
                        expense_percentages = validate_expense_percentages(raw_percentages)
                    except ValueError as e:
                        return jsonify({"error": f"Invalid expense percentages: {str(e)}"}), 400
                        
        except ValueError as e:
            return jsonify({"error": f"Validation error: {str(e)}"}), 400
        except Exception as e:
            logger.error(
                f"Failed to validate input data: {str(e)}",
                extra={
                    'event_type': 'update_property_validation_error',
                    'error': str(e),
                    'user_id': current_user.email
                },
                exc_info=True
            )
            return jsonify({"error": f"Failed to validate input data: {str(e)}"}), 400

        # Get other values if provided (for preserving multiple custom values)
        other_type = data.get('other_type')
        other_value = data.get('other_value')
        other_type2 = data.get('other_type2')
        other_value2 = data.get('other_value2')

        logger.info(
            f"Received update request for address: {address}",
            extra={
                'event_type': 'update_property_request',
                'address': address,
                'update_type': update_type,
                'user_id': current_user.email
            }
        )

        # Check search limits
        if current_user.is_authenticated:
            if not current_user.can_search():
                logger.warning(
                    f"Update property search limit exceeded for user: {current_user.email}",
                    extra={
                        'event_type': 'update_property_limit_exceeded',
                        'user_id': current_user.email,
                        'search_count': current_user.search_count,
                        'search_cap': current_user.search_cap
                    }
                )
                return jsonify({"error": f"Search limit reached. You have used {current_user.search_count}/{current_user.search_cap} searches."}), 429

        # Get original property data
        logger.info(
            f"Getting original property data for address: {address}",
            extra={
                'event_type': 'update_property_get_original',
                'address': address,
                'user_id': current_user.email
            }
        )
        
        try:
            # Get the original property data first
            original_result = analyze_property_from_flask(address)
            
            # Increment search count after successful property retrieval
            if current_user.is_authenticated and original_result and 'error' not in original_result:
                current_user.increment_search_count()

        except Exception as e:
            logger.error(
                f"Exception while analyzing property: {str(e)}",
                extra={
                    'event_type': 'update_property_analysis_error',
                    'address': address,
                    'error': str(e),
                    'user_id': current_user.email
                },
                exc_info=True
            )
            return jsonify({"error": f"Failed to analyze property: {str(e)}"}), 500

        if 'property_data' not in original_result or 'calculations' not in original_result:
            logger.error(
                f"Could not retrieve property data for address: {address}",
                extra={
                    'event_type': 'update_property_no_data',
                    'address': address,
                    'user_id': current_user.email
                }
            )
            return jsonify({"error": "Could not retrieve property data"}), 400

        # Get the input property and purchase price
        input_property = original_result['property_data']
        purchase_price = input_property.get('list_price')
        if purchase_price is None or pd.isna(purchase_price):
            purchase_price = input_property.get('estimated_value')
            if purchase_price is None or pd.isna(purchase_price):
                logger.warning(
                    "Both list_price and estimated_value are missing, using default value",
                    extra={
                        'event_type': 'missing_price_data',
                        'address': address
                    }
                )
                purchase_price = 100000  # Default fallback

        # Get the original rent
        current_rent = original_result.get('calculations', {}).get('final_estimated_rent')
        if current_rent is None or pd.isna(current_rent):
            logger.warning(
                "final_estimated_rent is missing, using default value",
                extra={
                    'event_type': 'missing_rent_data',
                    'address': address
                }
            )
            current_rent = 1000  # Default fallback

        current_price = purchase_price

        # Handle other_type values (preserving custom values from previous updates)
        if other_type and other_value:
            try:
                float_value = float(other_value)
                if other_type == 'rent':
                    current_rent = float_value
                    logger.info(f"Using provided rent value: {current_rent}")
                elif other_type == 'price':
                    current_price = float_value
                    logger.info(f"Using provided price value: {current_price}")
            except (ValueError, TypeError) as e:
                logger.warning(f"Could not convert other_value to float: {e}")

        # Handle other_type2 values
        if other_type2 and other_value2:
            try:
                float_value = float(other_value2)
                if other_type2 == 'rent':
                    current_rent = float_value
                    logger.info(f"Using provided rent value from other_type2: {current_rent}")
                elif other_type2 == 'price':
                    current_price = float_value
                    logger.info(f"Using provided price value from other_type2: {current_price}")
            except (ValueError, TypeError) as e:
                logger.warning(f"Could not convert other_value2 to float: {e}")

        logger.info(
            f"Updating property values - Type: {update_type}, Value: {value}, Rent: {current_rent}, Price: {current_price}",
            extra={
                'event_type': 'update_property_values',
                'address': address,
                'update_type': update_type,
                'current_rent': current_rent,
                'current_price': current_price,
                'user_id': current_user.email
            }
        )

        # Perform recalculation based on update type
        try:
            if update_type == 'rent':
                try:
                    float_value = float(value)
                    logger.info(f"Recalculating with rent={float_value}, price={current_price}")
                    new_result = analyze_property_from_flask(
                        address,
                        final_estimated_rent=float_value,
                        purchase_price=current_price,
                        expense_percentages=expense_percentages
                    )
                except (ValueError, TypeError) as e:
                    logger.error(f"Could not convert rent value to float: {e}")
                    return jsonify({"error": "Invalid rent value format"}), 400

            elif update_type == 'price':
                try:
                    float_value = float(value)
                    logger.info(f"Recalculating with rent={current_rent}, price={float_value}")
                    new_result = analyze_property_from_flask(
                        address,
                        final_estimated_rent=current_rent,
                        purchase_price=float_value,
                        expense_percentages=expense_percentages
                    )
                except (ValueError, TypeError) as e:
                    logger.error(f"Could not convert price value to float: {e}")
                    return jsonify({"error": "Invalid price value format"}), 400

            elif update_type == 'expenses':
                logger.info(f"Recalculating with custom expense percentages: {expense_percentages}")
                if not isinstance(expense_percentages, dict):
                    logger.error(f"expense_percentages is not a dictionary: {type(expense_percentages)}")
                    return jsonify({"error": "Invalid expense percentages format"}), 400

                # Process the expense percentages dictionary
                try:
                    # Convert percentage values to proper format for the analysis function
                    processed_expenses = {}
                    for key, value in expense_percentages.items():
                        try:
                            processed_expenses[key] = float(value)
                        except (ValueError, TypeError) as e:
                            logger.error(f"Could not convert {key} value to float: {e}")
                            return jsonify({"error": f"Invalid value for {key}: must be a number"}), 400

                    new_result = analyze_property_from_flask(
                        address,
                        final_estimated_rent=current_rent,
                        purchase_price=current_price,
                        expense_percentages=processed_expenses
                    )
                except Exception as e:
                    logger.error(
                        f"Exception during expenses update: {str(e)}",
                        extra={
                            'event_type': 'update_property_expenses_error',
                            'address': address,
                            'error': str(e),
                            'user_id': current_user.email
                        },
                        exc_info=True
                    )
                    return jsonify({"error": f"Failed to update with custom expenses: {str(e)}"}), 500

            logger.info(
                "Recalculation successful",
                extra={
                    'event_type': 'update_property_recalc_success',
                    'address': address,
                    'update_type': update_type,
                    'user_id': current_user.email
                }
            )

            # Process the result to handle any JSON serialization issues
            def process_special_values(obj):
                """Process special values for JSON serialization"""
                if isinstance(obj, dict):
                    return {k: process_special_values(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [process_special_values(item) for item in obj]
                elif pd.isna(obj) or (isinstance(obj, float) and (math.isinf(obj) or math.isnan(obj))):
                    return 0.0
                elif hasattr(obj, 'item'):  # numpy types
                    return obj.item()
                else:
                    return obj

            processed_result = process_special_values(new_result)
            
            logger.info(
                "Successfully processed result for JSON serialization",
                extra={
                    'event_type': 'update_property_json_success',
                    'address': address,
                    'user_id': current_user.email
                }
            )

            return jsonify(processed_result)

        except Exception as e:
            logger.error(
                f"Exception during recalculation: {str(e)}",
                extra={
                    'event_type': 'update_property_recalc_error',
                    'address': address,
                    'error': str(e),
                    'user_id': current_user.email
                },
                exc_info=True
            )
            return jsonify({"error": f"Recalculation failed: {str(e)}"}), 500

    except Exception as e:
        logger.error(
            f"Exception during property update: {str(e)}",
            extra={
                'event_type': 'update_property_general_error',
                'error': str(e),
                'user_id': current_user.email
            },
            exc_info=True
        )
        return jsonify({"error": f"Property update failed: {str(e)}"}), 500


@api_bp.route('/sensitivity_analysis', methods=['POST'])
@login_required
def sensitivity_analysis():
    """API endpoint for performing sensitivity analysis on a property"""
    try:
        data = request.get_json()
        address = data.get('address')
        variables = data.get('variables')
        metrics = data.get('metrics')

        logger.info(
            f"Received sensitivity analysis request for address: {address}",
            extra={
                'event_type': 'sensitivity_analysis_request',
                'address': address,
                'user_id': current_user.email
            }
        )

        if not address:
            logger.error(
                f"Address is missing from request data: {data}",
                extra={
                    'event_type': 'sensitivity_analysis_missing_address',
                    'user_id': current_user.email
                }
            )
            return jsonify({"error": "Address is required"}), 400

        # Get the original property data
        logger.info(f"Getting property data for address: {address}")
        
        if current_user.is_authenticated:
            if not current_user.can_search():
                return jsonify({"error": f"Search limit reached. You have used {current_user.search_count}/{current_user.search_cap} searches."}), 429
        
        original_result = analyze_property_from_flask(address)
        
        if current_user.is_authenticated and original_result and 'error' not in original_result:
            current_user.increment_search_count()

        if 'property_data' not in original_result or 'calculations' not in original_result:
            logger.error(f"Could not retrieve property data for address: {address}")
            return jsonify({"error": "Could not retrieve property data"}), 400

        # Get the input property and purchase price
        input_property = original_result['property_data']
        purchase_price = input_property.get('list_price')
        if purchase_price is None or pd.isna(purchase_price):
            purchase_price = input_property.get('estimated_value')

        # Get the current rent
        current_rent = original_result.get('calculations', {}).get('final_estimated_rent')

        logger.info(
            f"Performing sensitivity analysis for address: {address}, Purchase price: {purchase_price}, Current rent: {current_rent}",
            extra={
                'event_type': 'sensitivity_analysis_start',
                'address': address,
                'purchase_price': purchase_price,
                'current_rent': current_rent,
                'user_id': current_user.email
            }
        )

        # Import sensitivity analysis function
        from sensitivity_analysis import perform_sensitivity_analysis
        
        # Perform the sensitivity analysis
        sensitivity_result = perform_sensitivity_analysis(
            input_property, purchase_price, current_rent, variables, metrics
        )

        logger.info(
            "Sensitivity analysis completed successfully",
            extra={
                'event_type': 'sensitivity_analysis_complete',
                'address': address,
                'user_id': current_user.email
            }
        )

        return jsonify(sensitivity_result)

    except Exception as e:
        logger.error(
            f"Exception during sensitivity analysis: {str(e)}",
            extra={
                'event_type': 'sensitivity_analysis_error',
                'error': str(e),
                'user_id': current_user.email
            },
            exc_info=True
        )
        return jsonify({"error": f"Sensitivity analysis failed: {str(e)}"}), 500


@api_bp.route('/update_projections', methods=['POST'])
@login_required
def update_projections():
    """Update future projections with new parameters"""
    try:
        data = request.get_json()
        
        logger.info(
            "Update projections requested",
            extra={
                'event_type': 'update_projections_request',
                'user_id': current_user.email
            }
        )

        # Extract parameters
        current_value = float(data.get('current_value', 0))
        current_rent = float(data.get('current_rent', 0))
        appreciation_rate = float(data.get('appreciation_rate', 3.0))
        rent_growth_rate = float(data.get('rent_growth_rate', 2.5))
        loan_amount = float(data.get('loan_amount', 0))
        interest_rate = float(data.get('interest_rate', 6.5))
        loan_term = int(data.get('loan_term', 30))

        # Calculate projections for 30 years
        years = list(range(31))  # 0 to 30 years
        property_values = []
        rent_values = []
        loan_balances = []

        for year in years:
            # Property value appreciation
            property_value = current_value * ((1 + appreciation_rate / 100) ** year)
            property_values.append(property_value)
            
            # Rent growth
            rent_value = current_rent * ((1 + rent_growth_rate / 100) ** year)
            rent_values.append(rent_value)
            
            # Loan balance calculation (simplified)
            if year == 0:
                loan_balance = loan_amount
            elif year >= loan_term:
                loan_balance = 0
            else:
                # Simplified calculation - in reality would need amortization schedule
                remaining_years = loan_term - year
                loan_balance = loan_amount * (remaining_years / loan_term)
            
            loan_balances.append(loan_balance)

        result = {
            'years_data': years,
            'property_values': property_values,
            'rent_values': rent_values, 
            'loan_balances': loan_balances,
            'parameters': {
                'current_value': current_value,
                'current_rent': current_rent,
                'appreciation_rate': appreciation_rate,
                'rent_growth_rate': rent_growth_rate,
                'loan_amount': loan_amount,
                'interest_rate': interest_rate,
                'loan_term': loan_term
            }
        }

        logger.info(
            "Update projections completed successfully",
            extra={
                'event_type': 'update_projections_complete',
                'user_id': current_user.email
            }
        )

        return jsonify(result)
        
    except Exception as e:
        logger.error(
            f"Update projections error: {str(e)}",
            extra={
                'event_type': 'update_projections_error',
                'error': str(e),
                'user_id': current_user.email
            },
            exc_info=True
        )
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500


@api_bp.route('/scraper/health')
def scraper_health():
    """Health check endpoint for scraper service"""
    logger.info(
        "Scraper health check requested",
        extra={'event_type': 'scraper_health_check'}
    )
    
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'property_scraper'
    })


@api_bp.route('/scraper/enhanced-status')
def enhanced_scraper_status():
    """Check enhanced anti-detection scraper status and capabilities"""
    try:
        # Try to import and get status from the enhanced scraper
        try:
            from services.enhanced_scraper_service import get_scraper_status
            enhanced_status = get_scraper_status()
            
            logger.info(
                "Enhanced scraper status check successful",
                extra={
                    'event_type': 'enhanced_scraper_status_success',
                    'selenium_available': enhanced_status.get('selenium_available'),
                    'playwright_available': enhanced_status.get('playwright_available')
                }
            )
            
            return jsonify({
                'status': 'operational',
                'enhanced_scraper': enhanced_status,
                'message': 'Enhanced anti-detection scraper is ready',
                'timestamp': datetime.now().isoformat()
            })
            
        except ImportError as e:
            logger.warning(f"Enhanced scraper not available: {e}")
            return jsonify({
                'status': 'not_available',
                'error': 'Enhanced scraper service not available',
                'fallback_available': True,
                'timestamp': datetime.now().isoformat()
            }), 200
            
    except Exception as e:
        logger.error(
            f"Enhanced scraper status check failed: {e}",
            extra={
                'event_type': 'enhanced_scraper_status_error',
                'error': str(e)
            },
            exc_info=True
        )
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500


@api_bp.route('/scraper/test-windows')
def test_windows_scraper():
    """Test the enhanced scraper specifically for Windows compatibility"""
    try:
        # This endpoint helps test if the enhanced scraper works on Windows
        from services.enhanced_scraper_service import scrape_property_ultimate
        
        logger.info(
            "Testing enhanced scraper for Windows compatibility",
            extra={'event_type': 'windows_scraper_test'}
        )
        
        # Test with a simple, known address
        test_address = "Dallas, TX"
        
        # Quick test with minimal parameters
        test_result = scrape_property_ultimate(
            location=test_address,
            listing_type="for_sale",
            past_days=30,
            extra_property_data=False
        )
        
        success = isinstance(test_result, pd.DataFrame) and not test_result.empty
        
        logger.info(
            f"Windows scraper test {'successful' if success else 'failed'}",
            extra={
                'event_type': 'windows_scraper_test_result',
                'success': success,
                'properties_found': len(test_result) if success else 0
            }
        )
        
        return jsonify({
            'status': 'success' if success else 'empty_result',
            'test_address': test_address,
            'properties_found': len(test_result) if success else 0,
            'message': 'Enhanced scraper working on Windows' if success else 'No properties found but scraper functional',
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(
            f"Windows scraper test failed: {e}",
            extra={
                'event_type': 'windows_scraper_test_error',
                'error': str(e)
            },
            exc_info=True
        )
        return jsonify({
            'status': 'error',
            'error': str(e),
            'message': 'Enhanced scraper test failed on Windows',
            'timestamp': datetime.now().isoformat()
        }), 500 