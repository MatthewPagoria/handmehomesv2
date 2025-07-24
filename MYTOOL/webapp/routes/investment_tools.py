"""
Investment Tools Routes
HandMeHomes Professional Investment Analysis Tools
"""

from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
import json
import math
from datetime import datetime

investment_tools = Blueprint('investment_tools', __name__)

@investment_tools.route('/tools/cash-flow-analysis')
@login_required
def cash_flow_analysis():
    """Cash Flow Analysis Tool"""
    return render_template('investment_tools/cash_flow_analysis.html')

@investment_tools.route('/tools/roi-calculator')
@login_required
def roi_calculator():
    """ROI Calculator Tool"""
    return render_template('investment_tools/roi_calculator.html')

@investment_tools.route('/tools/market-insights')
@login_required
def market_insights():
    """Market Insights Tool"""
    return render_template('investment_tools/market_insights.html')

@investment_tools.route('/tools/rent-estimator')
@login_required
def rent_estimator():
    """Rent Estimator Tool"""
    return render_template('investment_tools/rent_estimator.html')

@investment_tools.route('/tools/investment-metrics')
@login_required
def investment_metrics():
    """Investment Metrics Tool"""
    return render_template('investment_tools/investment_metrics.html')

# API Routes for Calculations
@investment_tools.route('/api/cash-flow/calculate', methods=['POST'])
@login_required
def calculate_cash_flow():
    """Calculate cash flow analysis"""
    try:
        data = request.get_json()
        
        # Extract input data
        purchase_price = float(data.get('purchase_price', 0))
        down_payment = float(data.get('down_payment', 0))
        loan_amount = purchase_price - down_payment
        interest_rate = float(data.get('interest_rate', 0)) / 100
        loan_term = int(data.get('loan_term', 30))
        monthly_rent = float(data.get('monthly_rent', 0))
        property_tax = float(data.get('property_tax', 0))
        insurance = float(data.get('insurance', 0))
        maintenance = float(data.get('maintenance', 0))
        property_management = float(data.get('property_management', 0))
        vacancy_rate = float(data.get('vacancy_rate', 0)) / 100
        
        # Calculate monthly mortgage payment
        monthly_rate = interest_rate / 12
        num_payments = loan_term * 12
        if monthly_rate > 0:
            monthly_mortgage = loan_amount * (monthly_rate * (1 + monthly_rate)**num_payments) / ((1 + monthly_rate)**num_payments - 1)
        else:
            monthly_mortgage = 0
        
        # Calculate monthly expenses
        monthly_expenses = monthly_mortgage + (property_tax / 12) + (insurance / 12) + maintenance + property_management
        
        # Calculate effective gross income (accounting for vacancy)
        effective_gross_income = monthly_rent * (1 - vacancy_rate)
        
        # Calculate net operating income
        noi = effective_gross_income - (property_tax / 12) - (insurance / 12) - maintenance - property_management
        
        # Calculate cash flow
        cash_flow = effective_gross_income - monthly_expenses
        
        # Calculate cash-on-cash return
        total_cash_invested = down_payment + float(data.get('closing_costs', 0))
        annual_cash_flow = cash_flow * 12
        cash_on_cash_return = (annual_cash_flow / total_cash_invested) * 100 if total_cash_invested > 0 else 0
        
        # Calculate cap rate
        cap_rate = (noi * 12 / purchase_price) * 100 if purchase_price > 0 else 0
        
        result = {
            'monthly_mortgage': round(monthly_mortgage, 2),
            'monthly_expenses': round(monthly_expenses, 2),
            'effective_gross_income': round(effective_gross_income, 2),
            'net_operating_income': round(noi, 2),
            'monthly_cash_flow': round(cash_flow, 2),
            'annual_cash_flow': round(annual_cash_flow, 2),
            'cash_on_cash_return': round(cash_on_cash_return, 2),
            'cap_rate': round(cap_rate, 2),
            'total_cash_invested': round(total_cash_invested, 2)
        }
        
        return jsonify({'success': True, 'data': result})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@investment_tools.route('/api/roi/calculate', methods=['POST'])
@login_required
def calculate_roi():
    """Calculate ROI analysis"""
    try:
        data = request.get_json()
        
        # Extract input data
        purchase_price = float(data.get('purchase_price', 0))
        down_payment = float(data.get('down_payment', 0))
        closing_costs = float(data.get('closing_costs', 0))
        renovation_costs = float(data.get('renovation_costs', 0))
        monthly_rent = float(data.get('monthly_rent', 0))
        annual_appreciation = float(data.get('annual_appreciation', 0)) / 100
        holding_period = int(data.get('holding_period', 5))
        selling_costs = float(data.get('selling_costs', 0))
        
        # Calculate total investment
        total_investment = down_payment + closing_costs + renovation_costs
        
        # Calculate future value
        future_value = purchase_price * (1 + annual_appreciation) ** holding_period
        
        # Calculate total rental income
        total_rental_income = monthly_rent * 12 * holding_period
        
        # Calculate net proceeds from sale
        net_proceeds = future_value - selling_costs
        
        # Calculate total return
        total_return = (net_proceeds - purchase_price) + total_rental_income
        
        # Calculate ROI
        roi = (total_return / total_investment) * 100 if total_investment > 0 else 0
        
        # Calculate annualized ROI
        annualized_roi = ((1 + roi / 100) ** (1 / holding_period) - 1) * 100
        
        result = {
            'total_investment': round(total_investment, 2),
            'future_value': round(future_value, 2),
            'total_rental_income': round(total_rental_income, 2),
            'net_proceeds': round(net_proceeds, 2),
            'total_return': round(total_return, 2),
            'roi_percentage': round(roi, 2),
            'annualized_roi': round(annualized_roi, 2)
        }
        
        return jsonify({'success': True, 'data': result})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@investment_tools.route('/api/rent/estimate', methods=['POST'])
@login_required
def estimate_rent():
    """Estimate rental income"""
    try:
        data = request.get_json()
        
        # Extract input data
        property_type = data.get('property_type', 'single_family')
        bedrooms = int(data.get('bedrooms', 3))
        bathrooms = float(data.get('bathrooms', 2))
        square_feet = float(data.get('square_feet', 1500))
        zip_code = data.get('zip_code', '')
        year_built = int(data.get('year_built', 2000))
        
        # Base rent estimates (simplified - in real app would use market data)
        base_rates = {
            'single_family': 1.2,
            'townhouse': 1.1,
            'condo': 1.0,
            'duplex': 1.3,
            'multi_family': 1.4
        }
        
        base_rate = base_rates.get(property_type, 1.0)
        
        # Calculate base rent
        base_rent = square_feet * base_rate
        
        # Adjust for bedrooms and bathrooms
        bedroom_adjustment = (bedrooms - 2) * 200  # $200 per additional bedroom
        bathroom_adjustment = (bathrooms - 2) * 100  # $100 per additional bathroom
        
        # Age adjustment
        age = datetime.now().year - year_built
        age_adjustment = max(-500, -age * 10)  # Older properties get slight discount
        
        # Calculate estimated rent
        estimated_rent = base_rent + bedroom_adjustment + bathroom_adjustment + age_adjustment
        
        # Market variation (simplified)
        market_multipliers = {
            '75201': 1.5,  # Dallas
            '78701': 1.4,  # Austin
            '77001': 1.3,  # Houston
            '78201': 1.2,  # San Antonio
        }
        
        market_multiplier = market_multipliers.get(zip_code, 1.0)
        final_estimate = estimated_rent * market_multiplier
        
        # Range estimates
        low_estimate = final_estimate * 0.9
        high_estimate = final_estimate * 1.1
        
        result = {
            'estimated_rent': round(final_estimate, 2),
            'low_estimate': round(low_estimate, 2),
            'high_estimate': round(high_estimate, 2),
            'base_calculation': round(base_rent, 2),
            'adjustments': {
                'bedrooms': bedroom_adjustment,
                'bathrooms': bathroom_adjustment,
                'age': age_adjustment,
                'market': market_multiplier
            }
        }
        
        return jsonify({'success': True, 'data': result})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@investment_tools.route('/api/metrics/calculate', methods=['POST'])
@login_required
def calculate_metrics():
    """Calculate comprehensive investment metrics"""
    try:
        data = request.get_json()
        
        # Extract input data
        purchase_price = float(data.get('purchase_price', 0))
        down_payment = float(data.get('down_payment', 0))
        monthly_rent = float(data.get('monthly_rent', 0))
        property_tax = float(data.get('property_tax', 0))
        insurance = float(data.get('insurance', 0))
        maintenance = float(data.get('maintenance', 0))
        property_management = float(data.get('property_management', 0))
        vacancy_rate = float(data.get('vacancy_rate', 0)) / 100
        annual_appreciation = float(data.get('annual_appreciation', 0)) / 100
        holding_period = int(data.get('holding_period', 5))
        
        # Calculate key metrics
        loan_amount = purchase_price - down_payment
        annual_rent = monthly_rent * 12
        effective_annual_rent = annual_rent * (1 - vacancy_rate)
        
        # Operating expenses
        annual_expenses = property_tax + insurance + (maintenance * 12) + (property_management * 12)
        
        # Net Operating Income
        noi = effective_annual_rent - annual_expenses
        
        # Cap Rate
        cap_rate = (noi / purchase_price) * 100 if purchase_price > 0 else 0
        
        # Cash-on-Cash Return (simplified)
        annual_cash_flow = noi - (loan_amount * 0.05)  # Assuming 5% interest
        cash_on_cash = (annual_cash_flow / down_payment) * 100 if down_payment > 0 else 0
        
        # Price per Square Foot (if provided)
        square_feet = float(data.get('square_feet', 0))
        price_per_sqft = purchase_price / square_feet if square_feet > 0 else 0
        
        # Rent per Square Foot
        rent_per_sqft = annual_rent / square_feet if square_feet > 0 else 0
        
        # Gross Rent Multiplier
        grm = purchase_price / annual_rent if annual_rent > 0 else 0
        
        # Future Value
        future_value = purchase_price * (1 + annual_appreciation) ** holding_period
        
        # Total Return
        total_return = (future_value - purchase_price) + (annual_cash_flow * holding_period)
        total_roi = (total_return / down_payment) * 100 if down_payment > 0 else 0
        
        result = {
            'cap_rate': round(cap_rate, 2),
            'cash_on_cash_return': round(cash_on_cash, 2),
            'price_per_sqft': round(price_per_sqft, 2),
            'rent_per_sqft': round(rent_per_sqft, 2),
            'gross_rent_multiplier': round(grm, 2),
            'net_operating_income': round(noi, 2),
            'annual_cash_flow': round(annual_cash_flow, 2),
            'future_value': round(future_value, 2),
            'total_return': round(total_return, 2),
            'total_roi': round(total_roi, 2)
        }
        
        return jsonify({'success': True, 'data': result})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}) 