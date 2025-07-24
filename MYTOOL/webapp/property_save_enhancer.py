"""
ENHANCED PROPERTY SAVE SYSTEM
============================

This module enhances the property save functionality to ensure all key metrics
and property images are properly extracted, organized, and saved to the database.
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

class PropertyDataEnhancer:
    """Enhanced property data processing for comprehensive metric extraction"""
    
    @staticmethod
    def enhance_property_data(property_data: Dict[str, Any], calculations: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhanced property data processing that extracts and organizes all key metrics
        and property images for optimal storage and retrieval.
        """
        try:
            enhanced = {
                'raw_property_data': property_data,
                'raw_calculations': calculations,
                'extracted_metrics': PropertyDataEnhancer._extract_key_metrics(property_data, calculations),
                'property_images': PropertyDataEnhancer._extract_property_images(property_data),
                'formatted_data': PropertyDataEnhancer._format_display_data(property_data, calculations),
                'processing_timestamp': datetime.now().isoformat(),
                'data_version': '2.1'  # Version for future compatibility
            }
            
            logger.info("Successfully enhanced property data with comprehensive metrics and images")
            return enhanced
            
        except Exception as e:
            logger.error(f"Error enhancing property data: {e}")
            # Return fallback structure
            return {
                'raw_property_data': property_data,
                'raw_calculations': calculations,
                'extracted_metrics': {},
                'property_images': PropertyDataEnhancer._extract_property_images(property_data),
                'formatted_data': {},
                'processing_timestamp': datetime.now().isoformat(),
                'data_version': '2.1',
                'enhancement_error': str(e)
            }
    
    @staticmethod
    def _extract_property_images(property_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract and format property images for carousel display"""
        try:
            images = {
                'primary_photo': None,
                'photos': [],
                'alt_photos': '',
                'image_count': 0
            }
            
            # Extract primary photo
            if 'primary_photo' in property_data and property_data['primary_photo']:
                images['primary_photo'] = property_data['primary_photo']
                images['photos'].append(property_data['primary_photo'])
            
            # Extract alt photos (comma-separated string)
            if 'alt_photos' in property_data and property_data['alt_photos']:
                images['alt_photos'] = property_data['alt_photos']
                alt_photos_list = [photo.strip() for photo in property_data['alt_photos'].split(',') if photo.strip()]
                for photo in alt_photos_list:
                    if photo and photo not in images['photos']:
                        images['photos'].append(photo)
            
            # Extract photos array if available
            if 'photos' in property_data and isinstance(property_data['photos'], list):
                for photo in property_data['photos']:
                    if photo and photo not in images['photos']:
                        images['photos'].append(photo)
            
            # Set image count
            images['image_count'] = len(images['photos'])
            
            # Ensure we have a fallback image if no images available
            if not images['photos']:
                images['photos'] = []
                images['primary_photo'] = None
            
            logger.info(f"Extracted {images['image_count']} property images")
            return images
            
        except Exception as e:
            logger.error(f"Error extracting property images: {e}")
            return {
                'primary_photo': None,
                'photos': [],
                'alt_photos': '',
                'image_count': 0,
                'extraction_error': str(e)
            }
    
    @staticmethod
    def _extract_key_metrics(property_data: Dict[str, Any], calculations: Dict[str, Any]) -> Dict[str, Any]:
        """Extract comprehensive key metrics for easy display"""
        
        def safe_float(value, default=None):
            """Safely convert value to float"""
            try:
                return float(value) if value is not None else default
            except (ValueError, TypeError):
                return default
        
        def safe_int(value, default=None):
            """Safely convert value to int"""
            try:
                return int(value) if value is not None else default
            except (ValueError, TypeError):
                return default
        
        def safe_get(data, key, default=None):
            """Safely get value from nested dictionary"""
            try:
                return data.get(key, default) if isinstance(data, dict) else default
            except:
                return default
        
        try:
            # Basic Property Information
            basic_info = {
                'address': safe_get(property_data, 'address') or f"{safe_get(property_data, 'full_street_line', '')}, {safe_get(property_data, 'city', '')}, {safe_get(property_data, 'state', '')} {safe_get(property_data, 'zip_code', '')}".strip(),
                'city': safe_get(property_data, 'city'),
                'state': safe_get(property_data, 'state'),
                'zip_code': safe_get(property_data, 'zip_code'),
                'beds': safe_int(safe_get(property_data, 'beds')),
                'baths': safe_int(safe_get(property_data, 'full_baths') or safe_get(property_data, 'baths')),
                'sqft': safe_int(safe_get(property_data, 'sqft')),
                'year_built': safe_int(safe_get(property_data, 'year_built')),
                'property_type': safe_get(property_data, 'property_type'),
                'lot_size': safe_get(property_data, 'lot_size')
            }
            
            # Financial Metrics
            financial_metrics = {
                'list_price': safe_float(safe_get(property_data, 'list_price') or safe_get(property_data, 'estimated_value')),
                'estimated_rent': safe_float(safe_get(calculations, 'final_estimated_rent')),
                'monthly_cash_flow': safe_float(safe_get(calculations, 'gross_profit')),
                'annual_cash_flow': safe_float(safe_get(calculations, 'gross_profit_per_year')),
                'cap_rate': safe_float(safe_get(calculations, 'cap_rate')),
                'cash_on_cash_return': safe_float(safe_get(calculations, 'cash_on_cash_return')),
                'dscr_ratio': safe_float(safe_get(calculations, 'dscr_ratio')),
                'total_roi': safe_float(safe_get(calculations, 'total_roi')),
                'break_even_rent': safe_float(safe_get(calculations, 'break_even_rent'))
            }
            
            # Investment Analysis
            investment_metrics = {}
            if 'investment_metrics' in calculations:
                inv_metrics = calculations['investment_metrics']
                investment_metrics = {
                    'total_investment': safe_float(safe_get(inv_metrics, 'total_investment')),
                    'down_payment': safe_float(safe_get(inv_metrics, 'down_payment')),
                    'closing_costs': safe_float(safe_get(inv_metrics, 'closing_costs')),
                    'monthly_mortgage': safe_float(safe_get(inv_metrics, 'monthly_mortgage')),
                    'total_monthly_expenses': safe_float(safe_get(inv_metrics, 'total_monthly_expenses')),
                    'loan_to_value': safe_float(safe_get(inv_metrics, 'loan_to_value')),
                    'debt_to_income': safe_float(safe_get(inv_metrics, 'debt_to_income'))
                }
            
            # Expense Breakdown
            expense_breakdown = {}
            if 'expense_breakdown' in calculations:
                exp_breakdown = calculations['expense_breakdown']
                expense_breakdown = {
                    'property_taxes': safe_float(safe_get(exp_breakdown, 'property_taxes')),
                    'insurance': safe_float(safe_get(exp_breakdown, 'insurance')),
                    'maintenance': safe_float(safe_get(exp_breakdown, 'maintenance')),
                    'vacancy': safe_float(safe_get(exp_breakdown, 'vacancy')),
                    'property_management': safe_float(safe_get(exp_breakdown, 'property_management')),
                    'utilities': safe_float(safe_get(exp_breakdown, 'utilities')),
                    'other_expenses': safe_float(safe_get(exp_breakdown, 'other_expenses')),
                    'total_expenses': safe_float(safe_get(exp_breakdown, 'total_expenses'))
                }
            
            # Future Projections
            future_projections = {}
            if 'future_projections' in calculations:
                proj = calculations['future_projections']
                future_projections = {
                    'property_value_1yr': safe_float(safe_get(proj, 'property_value_1yr')),
                    'property_value_5yr': safe_float(safe_get(proj, 'property_value_5yr')),
                    'property_value_10yr': safe_float(safe_get(proj, 'property_value_10yr')),
                    'rent_1yr': safe_float(safe_get(proj, 'rent_1yr')),
                    'rent_5yr': safe_float(safe_get(proj, 'rent_5yr')),
                    'rent_10yr': safe_float(safe_get(proj, 'rent_10yr')),
                    'total_equity_5yr': safe_float(safe_get(proj, 'total_equity_5yr')),
                    'total_equity_10yr': safe_float(safe_get(proj, 'total_equity_10yr')),
                    'appreciation_rate': safe_float(safe_get(proj, 'appreciation_rate')),
                    'rent_growth_rate': safe_float(safe_get(proj, 'rent_growth_rate'))
                }
            
            # Rent Estimate Details
            rent_details = {}
            if 'rent_estimate_details' in calculations:
                rent_est = calculations['rent_estimate_details']
                rent_details = {
                    'estimated_rent': safe_float(safe_get(rent_est, 'estimated_rent')),
                    'rent_per_sqft': safe_float(safe_get(rent_est, 'rent_per_sqft')),
                    'confidence_score': safe_float(safe_get(rent_est, 'confidence_score')),
                    'comparable_count': safe_int(safe_get(rent_est, 'comparable_count')),
                    'market_trend': safe_get(rent_est, 'market_trend'),
                    'rent_range_low': safe_float(safe_get(rent_est, 'rent_range_low')),
                    'rent_range_high': safe_float(safe_get(rent_est, 'rent_range_high'))
                }
            
            # Comprehensive metrics dictionary
            comprehensive_metrics = {
                'basic_info': basic_info,
                'financial_metrics': financial_metrics,
                'investment_metrics': investment_metrics,
                'expense_breakdown': expense_breakdown,
                'future_projections': future_projections,
                'rent_details': rent_details,
                'extracted_at': datetime.now().isoformat()
            }
            
            logger.info("Successfully extracted comprehensive property metrics")
            return comprehensive_metrics
            
        except Exception as e:
            logger.error(f"Error extracting key metrics: {e}")
            return {
                'basic_info': {},
                'financial_metrics': {},
                'investment_metrics': {},
                'expense_breakdown': {},
                'future_projections': {},
                'rent_details': {},
                'extracted_at': datetime.now().isoformat(),
                'extraction_error': str(e)
            }
    
    @staticmethod
    def _format_display_data(property_data: Dict[str, Any], calculations: Dict[str, Any]) -> Dict[str, Any]:
        """Format data for optimal display in the UI"""
        
        def format_currency(value, default="--"):
            """Format currency value"""
            try:
                if value is None:
                    return default
                return f"${float(value):,.0f}"
            except:
                return default
        
        def format_percentage(value, default="--"):
            """Format percentage value"""
            try:
                if value is None:
                    return default
                return f"{float(value):.1f}%"
            except:
                return default
        
        def format_ratio(value, default="--"):
            """Format ratio value"""
            try:
                if value is None:
                    return default
                return f"{float(value):.2f}"
            except:
                return default
        
        def format_number(value, default="--"):
            """Format number value"""
            try:
                if value is None:
                    return default
                return f"{float(value):,.0f}"
            except:
                return default
        
        try:
            # Get extracted metrics
            metrics = PropertyDataEnhancer._extract_key_metrics(property_data, calculations)
            
            # Format display data
            formatted = {
                'basic_info': {
                    'address': metrics['basic_info']['address'] or 'N/A',
                    'beds': f"{metrics['basic_info']['beds'] or '--'} beds",
                    'baths': f"{metrics['basic_info']['baths'] or '--'} baths",
                    'sqft': f"{format_number(metrics['basic_info']['sqft'])} sqft",
                    'year_built': f"Built {metrics['basic_info']['year_built'] or 'N/A'}"
                },
                'financial_display': {
                    'list_price': format_currency(metrics['financial_metrics']['list_price']),
                    'estimated_rent': format_currency(metrics['financial_metrics']['estimated_rent']),
                    'monthly_cash_flow': format_currency(metrics['financial_metrics']['monthly_cash_flow']),
                    'dscr_ratio': format_ratio(metrics['financial_metrics']['dscr_ratio']),
                    'cap_rate': format_percentage(metrics['financial_metrics']['cap_rate']),
                    'cash_on_cash_return': format_percentage(metrics['financial_metrics']['cash_on_cash_return']),
                    'total_roi': format_percentage(metrics['financial_metrics']['total_roi']),
                    'break_even_rent': format_currency(metrics['financial_metrics']['break_even_rent'])
                },
                'investment_display': {
                    'total_investment': format_currency(metrics['investment_metrics'].get('total_investment')),
                    'down_payment': format_currency(metrics['investment_metrics'].get('down_payment')),
                    'monthly_mortgage': format_currency(metrics['investment_metrics'].get('monthly_mortgage')),
                    'total_monthly_expenses': format_currency(metrics['investment_metrics'].get('total_monthly_expenses'))
                },
                'projections_display': {
                    'property_value_5yr': format_currency(metrics['future_projections'].get('property_value_5yr')),
                    'property_value_10yr': format_currency(metrics['future_projections'].get('property_value_10yr')),
                    'rent_5yr': format_currency(metrics['future_projections'].get('rent_5yr')),
                    'rent_10yr': format_currency(metrics['future_projections'].get('rent_10yr')),
                    'total_equity_5yr': format_currency(metrics['future_projections'].get('total_equity_5yr')),
                    'total_equity_10yr': format_currency(metrics['future_projections'].get('total_equity_10yr'))
                },
                'formatted_at': datetime.now().isoformat()
            }
            
            return formatted
            
        except Exception as e:
            logger.error(f"Error formatting display data: {e}")
            return {
                'basic_info': {},
                'financial_display': {},
                'investment_display': {},
                'projections_display': {},
                'formatted_at': datetime.now().isoformat(),
                'format_error': str(e)
            }

def enhance_property_for_saving(property_data: Dict[str, Any], calculations: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main function to enhance property data before saving.
    This ensures all key metrics and images are extracted and properly organized.
    """
    return PropertyDataEnhancer.enhance_property_data(property_data, calculations) 