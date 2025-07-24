"""
Sensitivity Analysis Module for HomeHarvest

This module provides functions for performing sensitivity analysis on real estate investments.
It allows users to understand how changes in key variables affect investment performance metrics.
"""

import numpy as np
from homeharvester_user_input import perform_calculations

def perform_sensitivity_analysis(input_property, purchase_price, base_rent=None, variables=None, metrics=None):
    """
    Perform sensitivity analysis on a property by varying key variables and measuring their impact on metrics.
    
    Args:
        input_property (dict): Property data dictionary
        purchase_price (float): Base purchase price for the property
        base_rent (float, optional): Base estimated rent for the property
        variables (dict, optional): Custom variables to analyze with their ranges
        metrics (list, optional): Custom metrics to track
        
    Returns:
        dict: Sensitivity analysis results
    """
    # Define default variables to analyze if not provided
    default_variables = {
        "purchase_price": {
            "label": "Purchase Price",
            "base_value": purchase_price,
            "range": np.linspace(purchase_price * 0.8, purchase_price * 1.2, 5),
            "format": "${:,.0f}"
        },
        "interest_rate": {
            "label": "Interest Rate",
            "base_value": 8.0,  # 8% is the default in perform_calculations
            "range": np.linspace(6.0, 10.0, 5),
            "format": "{:.1f}%"
        },
        "down_payment": {
            "label": "Down Payment",
            "base_value": 0.2,  # 20% is the default in perform_calculations
            "range": np.linspace(0.1, 0.3, 5),
            "format": "{:.0f}%",
            "formatter": lambda x: f"{int(x * 100)}%"  # Custom formatter for display
        },
        "rent_growth": {
            "label": "Annual Rent Growth",
            "base_value": 2.5,  # 2.5% is the default in perform_calculations
            "range": np.linspace(1.0, 4.0, 5),
            "format": "{:.1f}%"
        },
        "property_appreciation": {
            "label": "Property Appreciation",
            "base_value": 3.0,  # 3.0% is the default in perform_calculations
            "range": np.linspace(1.0, 5.0, 5),
            "format": "{:.1f}%"
        },
        "vacancy_rate": {
            "label": "Vacancy Rate",
            "base_value": 0.07,  # 7% is the default in perform_calculations
            "range": np.linspace(0.03, 0.11, 5),
            "format": "{:.1f}%",
            "formatter": lambda x: f"{x * 100:.1f}%"  # Custom formatter for display
        },
        "maintenance_rate": {
            "label": "Maintenance Rate",
            "base_value": 0.10,  # 10% is the default in perform_calculations
            "range": np.linspace(0.05, 0.15, 5),
            "format": "{:.1f}%",
            "formatter": lambda x: f"{x * 100:.1f}%"  # Custom formatter for display
        }
    }
    
    # Use provided variables or defaults
    analysis_variables = variables or default_variables
    
    # Define default metrics to track if not provided
    default_metrics = [
        {
            "key": "gross_profit",
            "label": "Monthly Cash Flow",
            "format": "${:,.2f}",
            "higher_is_better": True
        },
        {
            "key": "gross_profit_per_year",
            "label": "Annual Cash Flow",
            "format": "${:,.2f}",
            "higher_is_better": True
        },
        {
            "key": "cash_return_per_year.0.2",
            "label": "Cash on Cash Return (20% down)",
            "format": "{:.2f}%",
            "higher_is_better": True
        },
        {
            "key": "dscr_ratio",
            "label": "DSCR Ratio",
            "format": "{:.2f}",
            "higher_is_better": True
        },
        {
            "key": "future_projections.projected_equity_5yr",
            "label": "5-Year Equity",
            "format": "${:,.2f}",
            "higher_is_better": True
        },
        {
            "key": "investment_metrics.break_even_rent",
            "label": "Break-Even Rent",
            "format": "${:,.2f}",
            "higher_is_better": False
        }
    ]
    
    # Use provided metrics or defaults
    analysis_metrics = metrics or default_metrics
    
    # Initialize results dictionary
    results = {
        "variables": analysis_variables,
        "metrics": analysis_metrics,
        "analysis": {},
        "insights": []
    }
    
    # Perform analysis for each variable
    for var_name, var_config in analysis_variables.items():
        variable_results = []
        
        for value in var_config["range"]:
            # Create a copy of the base parameters
            params = {}
            
            # Set the variable value for this iteration
            if var_name == "purchase_price":
                params["purchase_price"] = value
            elif var_name == "interest_rate":
                # Interest rate is handled differently in perform_calculations
                # We'll need to modify the calculations to accept this parameter
                continue
            elif var_name == "down_payment":
                # Down payment is handled differently in perform_calculations
                # We'll need to modify the calculations to accept this parameter
                continue
            elif var_name == "rent_growth":
                params["rent_growth"] = value
            elif var_name == "property_appreciation":
                params["property_appreciation"] = value
            elif var_name == "vacancy_rate":
                # Create expense_percentages dictionary with modified vacancy rate
                params["expense_percentages"] = {"vacancy": value}
            elif var_name == "maintenance_rate":
                # Create expense_percentages dictionary with modified maintenance rate
                params["expense_percentages"] = {"maintenance": value}
            
            # Set the base rent if provided
            if base_rent is not None:
                params["final_estimated_rent"] = base_rent
            
            # Perform calculations with the modified parameters
            try:
                calculations = perform_calculations(input_property, purchase_price, **params)
                
                # Extract metric values
                metric_values = {}
                for metric in analysis_metrics:
                    key_parts = metric["key"].split(".")
                    
                    # Navigate nested dictionaries
                    current_value = calculations
                    for part in key_parts:
                        if isinstance(current_value, dict) and part in current_value:
                            current_value = current_value[part]
                        elif isinstance(current_value, dict) and part.isdigit():
                            # Handle array-like dictionaries (e.g., cash_return_per_year.0.2)
                            current_value = current_value.get(part, 0)
                        else:
                            current_value = 0
                            break
                    
                    metric_values[metric["key"]] = float(current_value) if current_value is not None else 0
                
                # Format the value for display
                value_formatted = None
                if "formatter" in var_config:
                    value_formatted = var_config["formatter"](value)
                elif "format" in var_config:
                    format_str = var_config["format"]
                    if "%}" in format_str:
                        # Handle percentage format
                        if format_str.startswith("{:."):
                            decimals = int(format_str[3])
                            value_formatted = f"{value:.{decimals}f}%"
                        else:
                            value_formatted = f"{value:.1f}%"
                    elif "${:," in format_str:
                        # Handle currency format
                        value_formatted = f"${value:,.0f}"
                    else:
                        # Default format
                        value_formatted = f"{value}"
                
                # Add result to variable results
                variable_results.append({
                    "value": value,
                    "value_formatted": value_formatted,
                    "metrics": metric_values
                })
            except Exception as e:
                print(f"Error calculating sensitivity for {var_name}={value}: {str(e)}")
                continue
        
        # Add variable results to analysis
        results["analysis"][var_name] = variable_results
    
    # Generate insights
    results["insights"] = generate_insights(results)
    
    return results

def generate_insights(results):
    """
    Generate insights from sensitivity analysis results.
    
    Args:
        results (dict): Sensitivity analysis results
        
    Returns:
        list: List of insights
    """
    insights = []
    
    # Find the most sensitive variable for each metric
    for metric in results["metrics"]:
        metric_key = metric["key"]
        max_sensitivity = 0
        most_sensitive_var = None
        
        for var_name, var_results in results["analysis"].items():
            if not var_results or len(var_results) < 2:
                continue
                
            # Extract values for this metric
            values = [result["metrics"].get(metric_key, 0) for result in var_results]
            if not values:
                continue
                
            # Calculate sensitivity as range / average
            value_range = max(values) - min(values)
            value_avg = sum(values) / len(values)
            
            if value_avg == 0:
                sensitivity = 0
            else:
                sensitivity = abs(value_range / value_avg)
            
            if sensitivity > max_sensitivity:
                max_sensitivity = sensitivity
                most_sensitive_var = var_name
        
        if most_sensitive_var:
            var_config = results["variables"][most_sensitive_var]
            
            # Create insight
            insights.append({
                "type": "neutral",
                "title": f"Key Driver of {metric['label']}",
                "description": f"{var_config['label']} has the strongest impact on {metric['label']}, with a sensitivity of {max_sensitivity:.1%}."
            })
    
    # Add general insights if we have enough data
    if insights:
        # Find the variable with the most positive impact on cash flow
        if "gross_profit_per_year" in [m["key"] for m in results["metrics"]]:
            best_var = None
            best_impact = 0
            
            for var_name, var_results in results["analysis"].items():
                if not var_results or len(var_results) < 2:
                    continue
                    
                # Extract values for cash flow
                values = [result["metrics"].get("gross_profit_per_year", 0) for result in var_results]
                if not values:
                    continue
                    
                # Calculate impact as range
                value_range = max(values) - min(values)
                
                if value_range > best_impact:
                    best_impact = value_range
                    best_var = var_name
            
            if best_var:
                var_config = results["variables"][best_var]
                
                # Create insight
                insights.append({
                    "type": "positive",
                    "title": "Biggest Cash Flow Opportunity",
                    "description": f"Optimizing {var_config['label']} offers the greatest potential to improve cash flow, with up to ${best_impact:,.2f} annual impact."
                })
    
    return insights