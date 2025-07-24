from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, session
from flask_login import login_required, current_user
import json
import time
import pandas as pd
from datetime import datetime
# DEPRECATED: scraping functionality removed
# from homeharvest import scrape_property
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from homeharvester_user_input import perform_streamlined_calculations

zip_search = Blueprint('zip_search', __name__)

def update_progress(stage, progress, message):
    session['zip_search_progress'] = {
        'stage': stage,
        'progress': progress,
        'message': message,
        'timestamp': datetime.now().isoformat()
    }

@zip_search.route('/zip_search')
def zip_search_page():
    """ZIP code search page"""
    from tier_service import tier_service
    
    # Check if user can access ZIP search feature
    can_access_zip_search = False
    zip_usage_info = None
    
    if current_user.is_authenticated:
        can_access_zip_search = tier_service.has_feature_access(current_user, 'zip_search')
        zip_usage_info = tier_service.get_zip_search_usage_info(current_user)
    
    return render_template('zip_search.html', 
                         title='Search by ZIP Code',
                         can_access_zip_search=can_access_zip_search,
                         zip_usage_info=zip_usage_info)

@zip_search.route('/zip_search/results', methods=['POST'])
def zip_search_results():
    """Handle ZIP code search with progressive filtering"""
    zip_code = request.form.get('zip_code', '').strip()
    down_payment_pct = float(request.form.get('down_payment_pct', 0.20))
    closing_cost_pct = float(request.form.get('closing_cost_pct', 2.5)) / 100
    available_cash = float(request.form.get('available_cash', 0))
    
    if not zip_code or not available_cash:
        flash('Please enter both ZIP code and available cash amount', 'danger')
        return redirect(url_for('zip_search.zip_search_page'))
    
    session['zip_search_params'] = {
        'zip_code': zip_code,
        'down_payment_pct': down_payment_pct,
        'closing_cost_pct': closing_cost_pct,
        'available_cash': available_cash
    }
    
    update_progress('fetch', 0, 'Starting property search...')
    
    return render_template('zip_search_results.html', 
                         zip_code=zip_code,
                         title=f'ZIP Search Results - {zip_code}')

@zip_search.route('/api/zip_search/progress')
def get_progress():
    """API endpoint to get current progress"""
    progress = session.get('zip_search_progress', {
        'stage': 'fetch',
        'progress': 0,
        'message': 'Initializing...'
    })
    return jsonify(progress)

@zip_search.route('/api/zip_search/process', methods=['POST'])
@login_required
def process_zip_search():
    """API endpoint to process ZIP search with progressive filtering"""
    # Check ZIP search limits FIRST
    from tier_service import tier_service
    
    if not tier_service.has_feature_access(current_user, 'zip_search'):
        return jsonify({
            'success': False,
            'error': 'ZIP search is not available on your current plan. Upgrade to Starter or higher to access this feature.'
        }), 429
    
    params = session.get('zip_search_params')
    if not params:
        return jsonify({'error': 'No search parameters found'}), 400
    
    try:
        update_progress('fetch', 25, f'Scraping properties in {params["zip_code"]}...')
        
        # DEPRECATED: Scraping functionality removed for legal compliance
        # properties = scrape_property(
        #     location=params['zip_code'],
        #     listing_type="for_sale",
        properties = pd.DataFrame()  # Empty DataFrame - scraping disabled
        # Original call was:
        # scrape_property(location=params['zip_code'], listing_type="for_sale", past_days=365 * 2, extra_property_data=True)
        
        if properties.empty:
            return jsonify({'error': 'No properties found in this ZIP code'})
        
        update_progress('fetch', 100, f'Found {len(properties)} properties')
        time.sleep(0.5)
        
        update_progress('cash-filter', 0, 'Filtering by cash requirements...')
        
        # First filter out empty lots and invalid properties
        valid_properties = []
        for _, prop in properties.iterrows():
            if is_valid_property(prop):
                valid_properties.append(prop)
        
        update_progress('cash-filter', 0, f'Filtering {len(valid_properties)} valid properties by cash requirements...')
        
        cash_filtered_properties = []
        total_props = len(valid_properties)
        
        for idx, prop in enumerate(valid_properties):
            list_price = prop.get('list_price')
            estimated_value = prop.get('estimated_value')
            
            if pd.isna(list_price):
                list_price = None
            if pd.isna(estimated_value):
                estimated_value = None
                
            purchase_price = list_price if list_price is not None else (estimated_value if estimated_value is not None else 0)
            
            if purchase_price is None or purchase_price <= 0:
                continue
                
            down_payment = purchase_price * params['down_payment_pct']
            closing_costs = purchase_price * params['closing_cost_pct']
            total_cash_needed = down_payment + closing_costs
            
            if total_cash_needed <= params['available_cash'] * 1.3:
                cash_filtered_properties.append((prop, purchase_price, total_cash_needed))
            
            progress = int((idx + 1) / total_props * 100)
            if progress % 10 == 0:
                update_progress('cash-filter', progress, 
                              f'Filtered {len(cash_filtered_properties)} of {idx + 1} valid properties')
        
        update_progress('cash-filter', 100, f'{len(cash_filtered_properties)} properties meet cash requirements')
        time.sleep(0.5)
        
        update_progress('analysis', 0, 'Running streamlined analysis...')
        
        analyzed_properties = []
        total_filtered = len(cash_filtered_properties)
        
        for idx, (prop, purchase_price, total_cash_needed) in enumerate(cash_filtered_properties):
            estimated_rent = estimate_rent_with_rentcast(prop)
            
            if estimated_rent <= 0:
                continue
            
            analysis = perform_streamlined_calculations(
                prop.to_dict(), 
                purchase_price, 
                estimated_rent,
                params['down_payment_pct'],
                params['closing_cost_pct']
            )
            
            analyzed_properties.append({
                'property': enrich_property_data(prop.to_dict()),
                'analysis': analysis,
                'total_cash_needed': total_cash_needed
            })
            
            progress = int((idx + 1) / total_filtered * 100)
            if progress % 20 == 0:
                update_progress('analysis', progress, f'Analyzed {idx + 1} of {total_filtered} properties')
        
        update_progress('analysis', 100, f'Analysis complete for {len(analyzed_properties)} properties')
        time.sleep(0.5)
        
        update_progress('results', 0, 'Filtering for positive cash flow...')
        
        positive_cash_flow_properties = [
            prop for prop in analyzed_properties 
            if prop['analysis']['monthly_cash_flow'] > 0
        ]
        
        positive_cash_flow_properties.sort(
            key=lambda x: x['analysis']['monthly_cash_flow'], 
            reverse=True
        )
        
        update_progress('results', 100, f'Found {len(positive_cash_flow_properties)} profitable properties')
        
        return jsonify({
            'success': True,
            'total_found': len(properties),
            'cash_filtered': len(cash_filtered_properties),
            'analyzed': len(analyzed_properties),
            'profitable': len(positive_cash_flow_properties),
            'properties': positive_cash_flow_properties[:20]
        })
        
    except Exception as e:
        update_progress('error', 0, f'Error: {str(e)}')
        return jsonify({'error': str(e)}), 500

def enrich_property_data(prop_dict):
    """Clean property data and ensure proper types without adding fake values"""
    enriched = prop_dict.copy()
    
    if pd.isna(enriched.get('list_price')) or enriched.get('list_price') is None:
        if enriched.get('estimated_value') and not pd.isna(enriched.get('estimated_value')):
            enriched['list_price'] = enriched['estimated_value']
    
    for field in ['beds', 'full_baths', 'sqft', 'list_price', 'lot_sqft', 'year_built']:
        if enriched.get(field) is not None and not pd.isna(enriched.get(field)):
            try:
                if field in ['sqft', 'list_price', 'lot_sqft']:
                    enriched[field] = float(enriched[field])
                else:
                    enriched[field] = int(enriched[field])
            except (ValueError, TypeError):
                enriched[field] = None
    
    return enriched

def is_valid_property(prop):
    """Filter out empty lots and properties without essential data"""
    beds = prop.get('beds')
    if pd.isna(beds) or beds is None or beds == 0:
        return False
    
    sqft = prop.get('sqft')
    if pd.isna(sqft) or sqft is None or sqft == 0:
        return False
    
    list_price = prop.get('list_price')
    estimated_value = prop.get('estimated_value')
    if (pd.isna(list_price) or list_price is None or list_price == 0) and \
       (pd.isna(estimated_value) or estimated_value is None or estimated_value == 0):
        return False
    
    property_type = prop.get('property_type', '').lower()
    if 'land' in property_type or 'lot' in property_type or 'vacant' in property_type:
        return False
    
    return True

def estimate_rent_with_rentcast(property_data):
    """Get rent estimate from RentCast API"""
    from services.rentcast_service import rentcast_service, RentCastAPIError
    
    try:
        address_parts = []
        if property_data.get('street'):
            address_parts.append(property_data['street'])
        elif property_data.get('full_street_line'):
            address_parts.append(property_data['full_street_line'])
            
        if property_data.get('city'):
            address_parts.append(property_data['city'])
        if property_data.get('state'):
            address_parts.append(property_data['state'])
        if property_data.get('zip_code'):
            address_parts.append(str(property_data['zip_code']))
            
        address = ", ".join(address_parts)
        
        rent_data = rentcast_service.get_rent_estimate(
            address=address,
            bedrooms=property_data.get('beds'),
            bathrooms=property_data.get('full_baths'),
            square_footage=property_data.get('sqft')
        )
        
        return rent_data['rent']
        
    except RentCastAPIError as e:
        print(f"[WARNING] RentCast API failed for {address}: {str(e)}")
        return 0
