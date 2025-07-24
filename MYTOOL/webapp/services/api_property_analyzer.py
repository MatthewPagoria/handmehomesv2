"""
API-Based Property Analyzer

Comprehensive property analysis using only API data sources:
- RentCast API (sale listings, rental listings, rent estimates)
- ATTOM API (property details, valuations, tax data)

This completely replaces the scraping-based analysis system.
"""

import logging
import time
from typing import Dict, Any, Optional
from .rentcast_service import rentcast_service, RentCastAPIError
from .attom_service import attom_service, AttomAPIError
from .property_data_models import property_data_processor, ComprehensivePropertyData
from .openai_property_rating_service import openai_property_rating_service

logger = logging.getLogger(__name__)

class APIPropertyAnalyzer:
    """Comprehensive property analysis using only API data sources"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.rentcast = rentcast_service
        self.attom = attom_service
        self.processor = property_data_processor
    
    def analyze_property_comprehensive(self, address: str) -> Dict[str, Any]:
        """
        Perform comprehensive property analysis using APIs only
        
        This method:
        1. Calls RentCast API (2 endpoints: sale listings, rental listings, rent estimate)
        2. Calls ATTOM API (1 endpoint: property AVM data)
        3. Processes all data through structured models
        4. Returns formatted data for the new results page
        
        Args:
            address: Property address to analyze
            
        Returns:
            Dict containing comprehensive property analysis data
        """
        self.logger.info(f"Starting comprehensive API-based property analysis for: {address}")
        start_time = time.time()
        
        analysis_result = {
            "success": False,
            "address": address,
            "timestamp": time.time(),
            "execution_time": 0.0,
            "api_calls_made": 0,
            "errors": [],
            "property_data": None,
            "calculations": None
        }
        
        try:
            # Step 1: Get comprehensive RentCast data (2 API calls)
            self.logger.info("Fetching comprehensive RentCast data...")
            try:
                rentcast_data = self.rentcast.get_comprehensive_property_data(address)
                self.logger.info(f"RentCast data retrieved successfully. API calls: {rentcast_data.get('api_calls_made', 0)}")
            except RentCastAPIError as e:
                error_msg = f"RentCast API failed: {str(e)}"
                self.logger.error(error_msg)
                analysis_result["errors"].append(error_msg)
                rentcast_data = {"errors": [error_msg], "api_calls_made": 0}
            
            # Step 2: Get comprehensive ATTOM data (1 API call)
            self.logger.info("Fetching comprehensive ATTOM data...")
            try:
                attom_data = self.attom.get_comprehensive_property_data(address)
                self.logger.info(f"ATTOM data retrieved successfully. API calls: {attom_data.get('api_calls_made', 0)}")
            except AttomAPIError as e:
                error_msg = f"ATTOM API failed: {str(e)}"
                self.logger.error(error_msg)
                analysis_result["errors"].append(error_msg)
                attom_data = {"errors": [error_msg], "api_calls_made": 0}
            
            # Step 3: Process data through structured models
            self.logger.info("Processing comprehensive property data...")
            comprehensive_property_data = self.processor.process_comprehensive_data(
                rentcast_data, attom_data
            )
            
            # Step 4: Convert to legacy format for calculations
            legacy_property_data = self._convert_to_legacy_format(comprehensive_property_data)
            
            # Step 5: Perform financial calculations
            calculations = self._perform_financial_calculations(
                legacy_property_data, 
                comprehensive_property_data
            )
            
            # Step 6: Generate AI property analysis (OpenAI)
            ai_analysis = None
            try:
                ai_analysis = openai_property_rating_service.analyze_property_comprehensive(
                    comprehensive_property_data, calculations, address
                )
                self.logger.info("AI property analysis completed successfully")
            except Exception as e:
                self.logger.warning(f"AI analysis failed but continuing: {str(e)}")
            
            # Step 7: Format final result
            # Convert comprehensive_data and ai_analysis to dict for JSON serialization
            from dataclasses import asdict
            comprehensive_data_dict = asdict(comprehensive_property_data) if comprehensive_property_data else None
            ai_analysis_dict = asdict(ai_analysis) if ai_analysis else None
            
            analysis_result.update({
                "success": True,
                "property_data": legacy_property_data,
                "calculations": calculations,
                "comprehensive_data": comprehensive_data_dict,
                "ai_analysis": ai_analysis_dict,
                "api_calls_made": comprehensive_property_data.api_calls_made,
                "errors": comprehensive_property_data.errors,
                "data_source": "api_only"
            })
            
            execution_time = time.time() - start_time
            analysis_result["execution_time"] = execution_time
            
            self.logger.info(f"Comprehensive property analysis completed successfully in {execution_time:.2f}s")
            self.logger.info(f"Total API calls made: {comprehensive_property_data.api_calls_made}")
            
            return analysis_result
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Comprehensive property analysis failed: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            analysis_result.update({
                "success": False,
                "error": error_msg,
                "execution_time": execution_time
            })
            
            return analysis_result
    
    def _convert_to_legacy_format(self, comprehensive_data: ComprehensivePropertyData) -> Dict[str, Any]:
        """
        Convert comprehensive data to legacy format for compatibility
        
        This ensures existing calculations and templates continue to work
        while we transition to the new system.
        """
        overview = comprehensive_data.overview
        valuation = comprehensive_data.valuation
        details = comprehensive_data.details
        
        legacy_data = {
            # Basic property information
            "full_street_line": overview.formatted_address,
            "street": overview.street_address,
            "city": overview.city,
            "state": overview.state,
            "zip_code": overview.zip_code,
            "latitude": overview.latitude,
            "longitude": overview.longitude,
            
            # Property characteristics
            "property_type": overview.property_type,
            "beds": overview.bedrooms,
            "full_baths": overview.bathrooms,
            "sqft": overview.square_footage,
            "lot_sqft": overview.lot_size,
            "year_built": overview.year_built,
            
            # Pricing
            "list_price": overview.list_price or valuation.current_value,
            "estimated_value": valuation.current_value or overview.list_price,
            "price_per_sqft": overview.price_per_sqft,
            
            # Market information
            "status": overview.status,
            "days_on_market": overview.days_on_market,
            "mls_number": overview.mls_number,
            
            # Additional details from ATTOM
            "construction_type": details.construction_type,
            "foundation": details.foundation_type,
            "roof_type": details.roof_type,
            "heating": details.heating,
            "cooling": details.cooling,
            "garage_type": details.garage_type,
            "parking_spaces": details.parking_spaces,
            
            # Tax information
            "tax_amount": comprehensive_data.tax_info.tax_amount,
            "tax_year": comprehensive_data.tax_info.tax_year,
            "assessed_value": valuation.assessed_value,
            
            # Owner information
            "owner_name": comprehensive_data.ownership.owner_name,
            "owner_type": comprehensive_data.ownership.owner_type,
            "last_sale_date": comprehensive_data.ownership.last_sale_date,
            "last_sale_amount": comprehensive_data.ownership.last_sale_amount,
            
            # Agent information
            "listing_agent": {
                "name": overview.listing_agent_name,
                "phone": overview.listing_agent_phone,
                "email": overview.listing_agent_email
            }
        }
        
        # Ensure required fields have values
        if not legacy_data.get("list_price") and not legacy_data.get("estimated_value"):
            # If we have no pricing data, this is a problem
            self.logger.warning("No pricing data available from any API source")
            legacy_data["estimated_value"] = 0
            legacy_data["list_price"] = 0
        
        return legacy_data
    
    def _perform_financial_calculations(self, legacy_property_data: Dict[str, Any], 
                                      comprehensive_data: ComprehensivePropertyData) -> Dict[str, Any]:
        """
        Perform financial calculations using the new comprehensive financial engine
        """
        try:
            # Import the new comprehensive financial engine
            from .comprehensive_financial_engine import calculate_property_financials
            from dataclasses import asdict
            
            # Convert comprehensive data to dict for the financial engine
            comprehensive_data_dict = asdict(comprehensive_data)
            
            # Get custom parameters if any (can be extended based on user input)
            custom_params = {}
            
            # Call the new comprehensive financial engine
            self.logger.info("Performing comprehensive financial calculations with all API data")
            
            financial_results = calculate_property_financials(
                comprehensive_data_dict,
                custom_params
            )
            
            # Extract and format calculations for the frontend
            calculations = {
                # Basic info
                "purchase_price": financial_results["purchase_price"],
                "final_estimated_rent": financial_results["estimated_monthly_rent"],
                
                # Monthly figures
                "estimated_monthly_mortgage": financial_results["monthly_payment"],
                "estimated_monthly_expenses": financial_results["monthly_expenses"],
                "gross_profit": financial_results["monthly_cash_flow"],
                "gross_profit_per_year": financial_results["annual_cash_flow"],
                
                # Key metrics
                "cash_return_per_year": {
                    "10%": financial_results["investment_scenarios"]["10%_down"]["cash_on_cash_return"],
                    "15%": financial_results["investment_scenarios"]["15%_down"]["cash_on_cash_return"],
                    "20%": financial_results["investment_scenarios"]["20%_down"]["cash_on_cash_return"],
                    "25%": financial_results["investment_scenarios"]["25%_down"]["cash_on_cash_return"],
                    "30%": financial_results["investment_scenarios"]["30%_down"]["cash_on_cash_return"]
                },
                "dscr_ratio": financial_results["dscr_ratio"],
                "cap_rate": financial_results["cap_rate"],
                "gross_rent_multiplier": financial_results["gross_rent_multiplier"],
                
                # Expense breakdown
                "expense_breakdown": financial_results["expense_breakdown"],
                
                # Future projections
                "future_projections": financial_results["projections"],
                
                # Investment metrics
                "investment_metrics": {
                    "roi_year_1": financial_results["roi_year_1"],
                    "irr_5_year": financial_results["irr_5_year"],
                    "irr_10_year": financial_results["irr_10_year"],
                    "break_even_rent": financial_results["break_even_rent"],
                    "vacancy_tolerance_months": financial_results["vacancy_tolerance_months"]
                },
                
                # Risk assessment
                "risk_score": financial_results["risk_score"],
                "investment_grade": financial_results["investment_grade"],
                "risk_factors": financial_results["risk_factors"],
                
                # Mortgage data
                "mortgage_data": {
                    "loan_amount": financial_results["loan_amount"],
                    "down_payment": financial_results["down_payment"],
                    "interest_rate": financial_results["interest_rate"],
                    "loan_term": financial_results["loan_term_years"],
                    "monthly_payment": financial_results["monthly_payment"]
                },
                
                # Sensitivity analysis
                "sensitivity_analysis": financial_results["sensitivity_analysis"],
                
                # Complete financial results for advanced analysis
                "comprehensive_financials": financial_results
            }
            
            # Add additional data for the new results page
            calculations.update({
                "api_data_available": True,
                "rentcast_api_used": True,
                "attom_api_used": True,
                "comprehensive_rent_data": {
                    "estimated_rent": comprehensive_data.rent_estimate.estimated_rent,
                    "rent_range_low": comprehensive_data.rent_estimate.rent_range_low,
                    "rent_range_high": comprehensive_data.rent_estimate.rent_range_high,
                    "comparable_count": comprehensive_data.rent_estimate.comparable_count,
                    "comparables": comprehensive_data.rent_estimate.comparables
                },
                "valuation_data": {
                    "current_value": comprehensive_data.valuation.current_value,
                    "high_value": comprehensive_data.valuation.high_value,
                    "low_value": comprehensive_data.valuation.low_value,
                    "confidence_score": comprehensive_data.valuation.confidence_score,
                    "assessed_value": comprehensive_data.valuation.assessed_value
                },
                "market_listings_data": {
                    "sale_listings_count": comprehensive_data.market_listings.sale_listings_count,
                    "rental_listings_count": comprehensive_data.market_listings.rental_listings_count,
                    "sale_listings": comprehensive_data.market_listings.sale_listings[:5],  # Top 5 for display
                    "rental_listings": comprehensive_data.market_listings.rental_listings[:5]  # Top 5 for display
                },
                "property_details": {
                    "lot_size": comprehensive_data.overview.lot_size,  # lot_size is in overview
                    "construction_type": comprehensive_data.details.construction_type,
                    "foundation_type": comprehensive_data.details.foundation_type,
                    "roof_type": comprehensive_data.details.roof_type,
                    "parking_type": comprehensive_data.details.garage_type,
                    "parking_spaces": comprehensive_data.details.parking_spaces,
                    "zoning": comprehensive_data.details.zoning_type,
                    "census_tract": comprehensive_data.details.census_tract,
                    "lot_frontage": comprehensive_data.details.lot_frontage,
                    "lot_depth": comprehensive_data.details.lot_depth
                },
                "tax_data": {
                    "annual_tax": comprehensive_data.tax_info.tax_amount,
                    "tax_year": comprehensive_data.tax_info.tax_year,
                    "assessed_value": comprehensive_data.tax_info.total_assessed_value,
                    "tax_rate": (comprehensive_data.tax_info.tax_amount / comprehensive_data.tax_info.total_assessed_value * 100) if comprehensive_data.tax_info.total_assessed_value and comprehensive_data.tax_info.tax_amount else 0
                },
                "ownership_info": {
                    "owner_name": comprehensive_data.ownership.owner_name,
                    "owner_type": comprehensive_data.ownership.owner_type,
                    "last_sale_date": comprehensive_data.ownership.last_sale_date,
                    "last_sale_amount": comprehensive_data.ownership.last_sale_amount,
                    "seller_name": comprehensive_data.ownership.seller_name,
                    "absentee_owner": comprehensive_data.ownership.absentee_owner
                },
                "rent_estimate_details": [
                    {
                        "address": comp.get("formattedAddress", ""),
                        "rent": comp.get("price", 0),
                        "beds": comp.get("bedrooms", 0),
                        "baths": comp.get("bathrooms", 0),
                        "sqft": comp.get("squareFootage", 0),
                        "distance": comp.get("distance", 0),
                        "correlation": comp.get("correlation", 0)
                    }
                    for comp in comprehensive_data.rent_estimate.comparables[:15]  # Top 15 comparables
                ]
            })
            
            self.logger.info("Comprehensive financial calculations completed")
            return calculations
            
        except Exception as e:
            self.logger.error(f"Financial calculations failed: {str(e)}", exc_info=True)
            
            # Return minimal calculations to prevent errors
            return {
                "error": f"Financial calculations failed: {str(e)}",
                "final_estimated_rent": comprehensive_data.rent_estimate.estimated_rent or 0,
                "purchase_price": legacy_property_data.get("list_price", 0),
                "api_data_available": True,
                "rentcast_api_used": True,
                "attom_api_used": True
            }

# Global instance
api_property_analyzer = APIPropertyAnalyzer()

def analyze_property_with_apis(address: str) -> Dict[str, Any]:
    """
    Main function to analyze property using APIs only (replacement for scraping)
    
    Args:
        address: Property address to analyze
        
    Returns:
        Dict containing comprehensive property analysis
    """
    return api_property_analyzer.analyze_property_comprehensive(address) 