"""
Main Controller for HomeHarvest Application

Handles primary application routes including:
- Index page and property analysis
- Property search and display
- User authentication flow
"""

import sys
import os
import traceback
import json
import pandas as pd
import numpy as np
import math
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, session
from flask_login import current_user, login_required
from datetime import datetime

# Add the parent directory to Python path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from homeharvester_user_input import analyze_property_from_flask
from config import get_config, get_flask_config

# Create logger after fixing import issue
import logging
logger = logging.getLogger('homeharvest.main')

# Create Blueprint
main_bp = Blueprint('main', __name__)

@main_bp.before_request
def track_page_view():
    """Track page views for analytics"""
    if request.endpoint in ['main.index']:
        # Log page view
        logger.info(
            f"Page view: {request.endpoint}",
            extra={
                'event_type': 'page_view',
                'endpoint': request.endpoint,
                'user_agent': request.headers.get('User-Agent', 'unknown'),
                'remote_addr': request.remote_addr
            }
        )

@main_bp.route('/', methods=['GET', 'POST'])
def index():
    """
    Main route for the application. Handles both GET and POST requests.
    - For unauthenticated users, it displays a landing page.
    - For authenticated users, it handles property analysis.
    """
    if not current_user.is_authenticated:
        return render_template('landing.html')

    result = {}
    address = None

    # Check for address in POST request with security validation
    if request.method == 'POST':
        try:
            # Import here to avoid circular imports
            from core.security import sanitize_input
            
            # Validate and sanitize address input
            address = sanitize_input(
                request.form.get('address'), 'address'
            )
            logger.info(
                f"Property analysis requested for address: {address}",
                extra={
                    'event_type': 'property_analysis_request',
                    'address': address,
                    'user_id': current_user.email
                }
            )
        except ValueError as e:
            logger.warning(
                f"Invalid input provided: {str(e)}",
                extra={
                    'event_type': 'validation_error',
                    'error': str(e),
                    'user_id': current_user.email
                }
            )
            flash(f'Invalid input: {str(e)}', 'danger')
            return render_template('index.html')
    # Check for address in GET request query parameters
    elif 'address' in request.args:
        try:
            from core.security import sanitize_input
            address = sanitize_input(
                request.args.get('address'), 'address'
            )
        except ValueError as e:
            logger.warning(
                f"Invalid address format in query parameters: {str(e)}",
                extra={
                    'event_type': 'validation_error',
                    'error': str(e),
                    'user_id': current_user.email
                }
            )
            flash(f'Invalid address format: {str(e)}', 'danger')
            return render_template('index.html')

    # Process property analysis if address is provided
    if address:
        try:
            logger.info(
                f"Starting property analysis for: {address}",
                extra={
                    'event_type': 'analysis_start',
                    'address': address,
                    'user_id': current_user.email
                }
            )

            # Check search limits
            if current_user.is_authenticated:
                if not current_user.can_search():
                    logger.warning(
                        f"Search limit exceeded for user: {current_user.email}",
                        extra={
                            'event_type': 'search_limit_exceeded',
                            'user_id': current_user.email,
                            'search_count': current_user.search_count,
                            'search_cap': current_user.search_cap
                        }
                    )
                    flash(f"Search limit reached. You have used {current_user.search_count}/{current_user.search_cap} searches.", 'warning')
                    return render_template('index.html')

            # Perform analysis
            result = analyze_property_from_flask(address)

            # Increment search count for authenticated users
            if current_user.is_authenticated and result and 'error' not in result:
                current_user.increment_search_count()
                logger.info(
                    f"Search count incremented for user: {current_user.email}",
                    extra={
                        'event_type': 'search_count_increment',
                        'user_id': current_user.email,
                        'new_count': current_user.search_count
                    }
                )

            # Validate and process result
            if not result:
                logger.warning(
                    f"No property_data returned from analysis for: {address}",
                    extra={
                        'event_type': 'analysis_no_data',
                        'address': address,
                        'user_id': current_user.email
                    }
                )
                flash("No property data found for the given address.", 'warning')
                return render_template('index.html')

            # Check for required fields in property_data
            if 'property_data' in result:
                required_fields = ['sqft', 'beds', 'baths', 'lot_sqft', 'year_built']
                for field in required_fields:
                    if field not in result['property_data'] or result['property_data'][field] is None:
                        logger.warning(
                            f"Missing property_data field: {field} for address: {address}",
                            extra={
                                'event_type': 'missing_field',
                                'field': field,
                                'address': address,
                                'user_id': current_user.email
                            }
                        )

                # Convert numeric fields safely
                numeric_fields = ['sqft', 'beds', 'baths', 'lot_sqft', 'year_built', 'list_price', 'estimated_value']
                for field in numeric_fields:
                    if field in result['property_data'] and result['property_data'][field] is not None:
                        try:
                            if pd.isna(result['property_data'][field]) or result['property_data'][field] == '':
                                result['property_data'][field] = 0
                            else:
                                result['property_data'][field] = float(result['property_data'][field])
                        except (ValueError, TypeError) as e:
                            logger.warning(
                                f"Error converting {field} to number: {e}",
                                extra={
                                    'event_type': 'conversion_error',
                                    'field': field,
                                    'value': result['property_data'][field],
                                    'error': str(e)
                                }
                            )
                            result['property_data'][field] = 0

        except Exception as e:
            logger.error(
                f"Exception during property analysis: {str(e)}",
                extra={
                    'event_type': 'analysis_error',
                    'address': address,
                    'error': str(e),
                    'user_id': current_user.email
                },
                exc_info=True
            )
            flash(f"Error analyzing property: {str(e)}", 'danger')
            return render_template('index.html')

        # Handle cash_return_per_year serialization
        if 'calculations' in result and hasattr(result['calculations'], 'cash_return_per_year'):
            try:
                if isinstance(result['calculations'].cash_return_per_year, dict):
                    # Convert any numpy/pandas data types to native Python types
                    clean_cash_return = {}
                    for k, v in result['calculations'].cash_return_per_year.items():
                        if pd.isna(v) or math.isinf(v):
                            clean_cash_return[str(k)] = 0.0
                        else:
                            clean_cash_return[str(k)] = float(v)
                    result['calculations'].cash_return_per_year = clean_cash_return
            except Exception as json_error:
                logger.error(
                    f"JSON serialization issue with cash_return_per_year: {str(json_error)}",
                    extra={
                        'event_type': 'serialization_error',
                        'field': 'cash_return_per_year',
                        'error': str(json_error)
                    }
                )

        try:
            # Template context processor for CSRF token
            csrf_token = session.get('csrf_token', '')
            
            logger.info(
                f"Property analysis completed successfully for: {address}",
                extra={
                    'event_type': 'analysis_complete',
                    'address': address,
                    'user_id': current_user.email,
                    'has_calculations': 'calculations' in result
                }
            )
            
            return render_template('index.html', result=result, csrf_token=csrf_token)
            
        except Exception as e:
            logger.error(
                f"Exception during template rendering: {str(e)}",
                extra={
                    'event_type': 'template_error',
                    'address': address,
                    'error': str(e),
                    'user_id': current_user.email
                },
                exc_info=True
            )
            flash("Error displaying results. Please try again.", 'danger')
            return render_template('index.html')

    # Generate CSRF token for the template
    csrf_token = session.get('csrf_token', '')
    return render_template('index.html', result=result, csrf_token=csrf_token)


@main_bp.route('/export_pdf_headless', methods=['POST'])
@login_required
def export_pdf_headless():
    """Export property analysis to PDF using headless browser"""
    try:
        logger.info(
            "PDF export requested",
            extra={
                'event_type': 'pdf_export_request',
                'user_id': current_user.email
            }
        )
        
        # Implementation would go here - this is a complex feature
        # For now, return a placeholder response
        
        logger.warning(
            "PDF export not yet implemented",
            extra={
                'event_type': 'feature_not_implemented',
                'feature': 'pdf_export'
            }
        )
        
        return jsonify({"error": "PDF export feature not yet implemented"}), 501
        
    except Exception as e:
        logger.error(
            f"Error during PDF export: {str(e)}",
            extra={
                'event_type': 'pdf_export_error',
                'error': str(e),
                'user_id': current_user.email
            },
            exc_info=True
        )
        return jsonify({"error": f"PDF export failed: {str(e)}"}), 500


# Template context processor to inject common variables
@main_bp.app_context_processor
def inject_template_vars():
    """Inject common template variables"""
    config = get_config()
    return {
        'app_version': config.get_version(),
        'environment': config.env,
        'csrf_token': session.get('csrf_token', '')
    } 