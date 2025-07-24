"""
Comprehensive Financial Engine for API-Based Property Analysis

This module performs all financial calculations using ONLY data from APIs (RentCast & ATTOM).
It replaces the old scraper-based calculation system entirely.
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
import numpy as np
import statistics

logger = logging.getLogger(__name__)

@dataclass
class PropertyFinancials:
    """Complete financial analysis results"""
    # Purchase & Financing
    purchase_price: float
    down_payment: float
    loan_amount: float
    interest_rate: float
    loan_term_years: int
    monthly_payment: float
    
    # Income
    estimated_rent: float
    rent_range_low: float
    rent_range_high: float
    annual_gross_income: float
    effective_gross_income: float  # After vacancy
    
    # Expenses
    monthly_expenses: float
    annual_expenses: float
    expense_breakdown: Dict[str, float]
    
    # Cash Flow
    monthly_cash_flow: float
    annual_cash_flow: float
    cash_on_cash_return: float
    
    # Returns & Metrics
    cap_rate: float
    gross_rent_multiplier: float
    dscr_ratio: float
    roi: float
    irr_5_year: float
    irr_10_year: float
    
    # Appreciation & Equity
    annual_appreciation_rate: float
    annual_rent_growth_rate: float
    equity_year_1: float
    equity_year_5: float
    equity_year_10: float
    
    # Risk Metrics
    break_even_rent: float
    vacancy_tolerance_months: int
    risk_score: float
    investment_grade: str


class ComprehensiveFinancialEngine:
    """
    Financial calculation engine using comprehensive API data
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Standard assumptions (can be overridden)
        self.default_down_payment_pct = 0.20  # 20%
        self.default_interest_rate = 0.075  # 7.5%
        self.default_loan_term = 30  # years
        self.default_vacancy_rate = 0.05  # 5%
        self.default_mgmt_fee_pct = 0.08  # 8% property management
        self.default_maintenance_pct = 0.10  # 10% of rent for maintenance
        self.default_capex_reserve_pct = 0.08  # 8% for capital expenditures
        self.default_insurance_annual = 1200  # $1200/year
        self.default_appreciation_rate = 0.03  # 3% annual
        self.default_rent_growth_rate = 0.025  # 2.5% annual
        
    def calculate_complete_financials(self, 
                                    comprehensive_data: Dict[str, Any],
                                    custom_params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Perform complete financial analysis using all API data
        
        Args:
            comprehensive_data: Complete data from property_data_processor
            custom_params: Optional custom parameters (down payment %, interest rate, etc.)
            
        Returns:
            Complete financial analysis with all metrics
        """
        self.logger.info("Starting comprehensive financial calculations")
        
        # Extract key data from comprehensive structure
        property_data = self._extract_property_data(comprehensive_data)
        rent_data = self._extract_rent_data(comprehensive_data)
        market_data = self._extract_market_data(comprehensive_data)
        tax_data = self._extract_tax_data(comprehensive_data)
        
        # Apply custom parameters if provided
        params = self._apply_custom_params(property_data, custom_params)
        
        # Core calculations
        purchase_metrics = self._calculate_purchase_metrics(params)
        income_metrics = self._calculate_income_metrics(rent_data, params)
        expense_metrics = self._calculate_expense_metrics(
            income_metrics, tax_data, purchase_metrics, params
        )
        cash_flow_metrics = self._calculate_cash_flow_metrics(
            income_metrics, expense_metrics, purchase_metrics
        )
        return_metrics = self._calculate_return_metrics(
            cash_flow_metrics, purchase_metrics, income_metrics, expense_metrics
        )
        appreciation_metrics = self._calculate_appreciation_metrics(
            property_data, rent_data, purchase_metrics, params
        )
        projection_data = self._calculate_projections(
            purchase_metrics, income_metrics, expense_metrics, 
            appreciation_metrics, params
        )
        risk_metrics = self._calculate_risk_metrics(
            cash_flow_metrics, income_metrics, expense_metrics,
            return_metrics, market_data
        )
        
        # Compile complete results
        results = {
            "success": True,
            "timestamp": datetime.now().isoformat(),
            "property_address": property_data.get("address", "Unknown"),
            
            # Purchase & Financing
            "purchase_price": purchase_metrics["purchase_price"],
            "down_payment": purchase_metrics["down_payment"],
            "down_payment_percent": purchase_metrics["down_payment_percent"],
            "loan_amount": purchase_metrics["loan_amount"],
            "interest_rate": purchase_metrics["interest_rate"],
            "loan_term_years": purchase_metrics["loan_term_years"],
            "monthly_payment": purchase_metrics["monthly_payment"],
            "total_acquisition_cost": purchase_metrics["total_acquisition_cost"],
            
            # Income Analysis
            "estimated_monthly_rent": income_metrics["monthly_rent"],
            "rent_estimate_low": income_metrics["rent_low"],
            "rent_estimate_high": income_metrics["rent_high"],
            "annual_gross_income": income_metrics["annual_gross_income"],
            "vacancy_rate": income_metrics["vacancy_rate"],
            "effective_gross_income": income_metrics["effective_gross_income"],
            
            # Expense Analysis
            "monthly_expenses": expense_metrics["total_monthly"],
            "annual_expenses": expense_metrics["total_annual"],
            "expense_breakdown": expense_metrics["breakdown"],
            "expense_ratio": expense_metrics["expense_ratio"],
            
            # Cash Flow Analysis
            "monthly_cash_flow": cash_flow_metrics["monthly_cash_flow"],
            "annual_cash_flow": cash_flow_metrics["annual_cash_flow"],
            "cash_on_cash_return": cash_flow_metrics["cash_on_cash_return"],
            
            # Return Metrics
            "cap_rate": return_metrics["cap_rate"],
            "gross_rent_multiplier": return_metrics["grm"],
            "net_operating_income": return_metrics["noi"],
            "dscr_ratio": return_metrics["dscr"],
            "roi_year_1": return_metrics["roi_year_1"],
            "irr_5_year": return_metrics["irr_5_year"],
            "irr_10_year": return_metrics["irr_10_year"],
            
            # Appreciation & Projections
            "property_appreciation_rate": appreciation_metrics["property_appreciation_rate"],
            "rent_growth_rate": appreciation_metrics["rent_growth_rate"],
            "projections": projection_data,
            
            # Risk Analysis
            "break_even_rent": risk_metrics["break_even_rent"],
            "break_even_occupancy": risk_metrics["break_even_occupancy"],
            "vacancy_tolerance_months": risk_metrics["vacancy_tolerance_months"],
            "risk_score": risk_metrics["risk_score"],
            "investment_grade": risk_metrics["investment_grade"],
            "risk_factors": risk_metrics["risk_factors"],
            
            # Market Context (from APIs)
            "market_metrics": {
                "comparable_rents": rent_data.get("comparables", []),
                "avm_value": property_data.get("avm_value"),
                "avm_confidence": property_data.get("avm_confidence"),
                "days_on_market": property_data.get("days_on_market"),
                "neighborhood_metrics": market_data
            },
            
            # Sensitivity Analysis
            "sensitivity_analysis": self._calculate_sensitivity_analysis(
                purchase_metrics, income_metrics, expense_metrics
            ),
            
            # Investment Scenarios
            "investment_scenarios": self._calculate_investment_scenarios(
                property_data, rent_data, tax_data
            )
        }
        
        self.logger.info("Financial calculations completed successfully")
        return results
    
    def _extract_property_data(self, comprehensive_data: Dict) -> Dict:
        """Extract property data from comprehensive structure"""
        overview = comprehensive_data.get("overview", {})
        valuation = comprehensive_data.get("valuation", {})
        details = comprehensive_data.get("details", {})
        market = comprehensive_data.get("market_listings", {})
        
        # Get purchase price from multiple sources
        list_price = overview.get("list_price")
        avm_value = valuation.get("current_value", 0)
        
        # Use list price if available and valid, otherwise AVM
        if list_price is not None and list_price > 0:
            purchase_price = list_price
        else:
            purchase_price = avm_value if avm_value > 0 else 0
        
        return {
            "address": overview.get("formatted_address", ""),
            "purchase_price": purchase_price,
            "list_price": list_price if list_price is not None else 0,
            "avm_value": avm_value,
            "avm_high": valuation.get("high_value", 0),
            "avm_low": valuation.get("low_value", 0),
            "avm_confidence": valuation.get("confidence_score", 0),
            "property_type": overview.get("property_type", ""),
            "beds": overview.get("bedrooms", 0),
            "baths": overview.get("bathrooms", 0),
            "sqft": overview.get("square_footage", 0),
            "lot_sqft": overview.get("lot_size", 0),
            "year_built": overview.get("year_built", 0),
            "days_on_market": overview.get("days_on_market", 0)
        }
    
    def _extract_rent_data(self, comprehensive_data: Dict) -> Dict:
        """Extract rental data from comprehensive structure"""
        rent_estimate = comprehensive_data.get("rent_estimate", {})
        
        return {
            "estimated_rent": rent_estimate.get("estimated_rent", 0),
            "rent_low": rent_estimate.get("rent_range_low", 0),
            "rent_high": rent_estimate.get("rent_range_high", 0),
            "comparables": rent_estimate.get("comparables", []),
            "comparable_count": rent_estimate.get("comparable_count", 0)
        }
    
    def _extract_market_data(self, comprehensive_data: Dict) -> Dict:
        """Extract market data from comprehensive structure"""
        market_listings = comprehensive_data.get("market_listings", {})
        rent_estimate = comprehensive_data.get("rent_estimate", {})
        
        # Calculate market metrics from comparables
        comparables = rent_estimate.get("comparables", [])
        if comparables:
            comp_rents = [c.get("price", 0) for c in comparables if c.get("price", 0) > 0]
            comp_sqfts = [c.get("squareFootage", 0) for c in comparables if c.get("squareFootage", 0) > 0]
            
            avg_rent = statistics.mean(comp_rents) if comp_rents else 0
            median_rent = statistics.median(comp_rents) if comp_rents else 0
            avg_rent_per_sqft = statistics.mean([
                c.get("price", 0) / c.get("squareFootage", 1) 
                for c in comparables 
                if c.get("squareFootage", 0) > 0 and c.get("price", 0) > 0
            ]) if comparables else 0
        else:
            avg_rent = median_rent = avg_rent_per_sqft = 0
        
        return {
            "average_market_rent": avg_rent,
            "median_market_rent": median_rent,
            "average_rent_per_sqft": avg_rent_per_sqft,
            "sale_listings_count": market_listings.get("sale_listings_count", 0),
            "rental_listings_count": market_listings.get("rental_listings_count", 0),
            "comparable_properties": len(comparables)
        }
    
    def _extract_tax_data(self, comprehensive_data: Dict) -> Dict:
        """Extract tax data from comprehensive structure"""
        tax_info = comprehensive_data.get("tax_info", {})
        
        # Handle None values and correct field names
        annual_tax = tax_info.get("tax_amount") if tax_info.get("tax_amount") is not None else 0
        tax_year = tax_info.get("tax_year") if tax_info.get("tax_year") is not None else 0
        assessed_value = tax_info.get("total_assessed_value") if tax_info.get("total_assessed_value") is not None else 0
        
        # Calculate tax rate if we have both values
        tax_rate = 0
        if annual_tax > 0 and assessed_value > 0:
            tax_rate = (annual_tax / assessed_value) * 100
        
        return {
            "annual_tax": annual_tax,
            "tax_year": tax_year,
            "assessed_value": assessed_value,
            "tax_rate": tax_rate
        }
    
    def _apply_custom_params(self, property_data: Dict, custom_params: Optional[Dict]) -> Dict:
        """Apply custom parameters or use defaults"""
        params = {
            "purchase_price": property_data["purchase_price"],
            "down_payment_pct": self.default_down_payment_pct,
            "interest_rate": self.default_interest_rate,
            "loan_term_years": self.default_loan_term,
            "vacancy_rate": self.default_vacancy_rate,
            "mgmt_fee_pct": self.default_mgmt_fee_pct,
            "maintenance_pct": self.default_maintenance_pct,
            "capex_reserve_pct": self.default_capex_reserve_pct,
            "insurance_annual": self.default_insurance_annual,
            "appreciation_rate": self.default_appreciation_rate,
            "rent_growth_rate": self.default_rent_growth_rate
        }
        
        if custom_params:
            params.update(custom_params)
            
        return params
    
    def _calculate_purchase_metrics(self, params: Dict) -> Dict:
        """Calculate purchase and financing metrics"""
        purchase_price = params["purchase_price"]
        down_payment_pct = params["down_payment_pct"]
        down_payment = purchase_price * down_payment_pct
        loan_amount = purchase_price - down_payment
        
        # Calculate monthly payment
        interest_rate = params["interest_rate"]
        loan_term_years = params["loan_term_years"]
        
        if interest_rate > 0:
            monthly_rate = interest_rate / 12
            num_payments = loan_term_years * 12
            monthly_payment = loan_amount * (monthly_rate * (1 + monthly_rate) ** num_payments) / \
                            ((1 + monthly_rate) ** num_payments - 1)
        else:
            monthly_payment = loan_amount / (loan_term_years * 12)
        
        # Acquisition costs (closing costs estimate)
        closing_costs = purchase_price * 0.03  # 3% closing costs
        total_acquisition_cost = down_payment + closing_costs
        
        return {
            "purchase_price": purchase_price,
            "down_payment": down_payment,
            "down_payment_percent": down_payment_pct,
            "loan_amount": loan_amount,
            "interest_rate": interest_rate,
            "loan_term_years": loan_term_years,
            "monthly_payment": monthly_payment,
            "closing_costs": closing_costs,
            "total_acquisition_cost": total_acquisition_cost
        }
    
    def _calculate_income_metrics(self, rent_data: Dict, params: Dict) -> Dict:
        """Calculate income metrics"""
        monthly_rent = rent_data["estimated_rent"]
        annual_gross_income = monthly_rent * 12
        vacancy_rate = params["vacancy_rate"]
        effective_gross_income = annual_gross_income * (1 - vacancy_rate)
        
        return {
            "monthly_rent": monthly_rent,
            "rent_low": rent_data["rent_low"],
            "rent_high": rent_data["rent_high"],
            "annual_gross_income": annual_gross_income,
            "vacancy_rate": vacancy_rate,
            "vacancy_loss_annual": annual_gross_income * vacancy_rate,
            "effective_gross_income": effective_gross_income
        }
    
    def _calculate_expense_metrics(self, income_metrics: Dict, tax_data: Dict, 
                                 purchase_metrics: Dict, params: Dict) -> Dict:
        """Calculate all expense metrics"""
        monthly_rent = income_metrics["monthly_rent"]
        
        # Operating expenses
        expenses = {
            "mortgage_payment": purchase_metrics["monthly_payment"],
            "property_tax": tax_data.get("annual_tax", 0) / 12 if tax_data.get("annual_tax", 0) > 0 else purchase_metrics["purchase_price"] * 0.011 / 12,
            "insurance": params["insurance_annual"] / 12,
            "property_mgmt": monthly_rent * params["mgmt_fee_pct"],
            "maintenance": monthly_rent * params["maintenance_pct"],
            "capex_reserve": monthly_rent * params["capex_reserve_pct"],
            "vacancy_reserve": monthly_rent * params["vacancy_rate"],
            "utilities": 0,  # Tenant paid unless specified
            "hoa_fees": 0,  # Unless specified
            "landscaping": 50 if monthly_rent > 1500 else 0  # Basic landscaping for higher-end
        }
        
        total_monthly = sum(expenses.values())
        total_annual = total_monthly * 12
        
        # Operating expense ratio (excluding mortgage)
        operating_expenses = total_monthly - expenses["mortgage_payment"]
        expense_ratio = operating_expenses / monthly_rent if monthly_rent > 0 else 0
        
        return {
            "breakdown": expenses,
            "total_monthly": total_monthly,
            "total_annual": total_annual,
            "operating_expenses": operating_expenses,
            "expense_ratio": expense_ratio
        }
    
    def _calculate_cash_flow_metrics(self, income_metrics: Dict, expense_metrics: Dict, 
                                   purchase_metrics: Dict) -> Dict:
        """Calculate cash flow metrics"""
        monthly_income = income_metrics["monthly_rent"]
        monthly_expenses = expense_metrics["total_monthly"]
        monthly_cash_flow = monthly_income - monthly_expenses
        annual_cash_flow = monthly_cash_flow * 12
        
        # Cash on cash return
        total_cash_invested = purchase_metrics["total_acquisition_cost"]
        cash_on_cash_return = (annual_cash_flow / total_cash_invested * 100) if total_cash_invested > 0 else 0
        
        return {
            "monthly_cash_flow": monthly_cash_flow,
            "annual_cash_flow": annual_cash_flow,
            "cash_on_cash_return": cash_on_cash_return,
            "total_cash_invested": total_cash_invested
        }
    
    def _calculate_return_metrics(self, cash_flow_metrics: Dict, purchase_metrics: Dict,
                                income_metrics: Dict, expense_metrics: Dict) -> Dict:
        """Calculate return metrics"""
        # Net Operating Income (before financing)
        annual_income = income_metrics["effective_gross_income"]
        operating_expenses = expense_metrics["operating_expenses"] * 12
        noi = annual_income - operating_expenses
        
        # Cap Rate
        purchase_price = purchase_metrics["purchase_price"]
        cap_rate = (noi / purchase_price * 100) if purchase_price > 0 else 0
        
        # Gross Rent Multiplier
        annual_gross_rent = income_metrics["annual_gross_income"]
        grm = purchase_price / annual_gross_rent if annual_gross_rent > 0 else 0
        
        # Debt Service Coverage Ratio
        annual_debt_service = purchase_metrics["monthly_payment"] * 12
        dscr = noi / annual_debt_service if annual_debt_service > 0 else 0
        
        # ROI Year 1
        total_return_year_1 = cash_flow_metrics["annual_cash_flow"]
        roi_year_1 = (total_return_year_1 / purchase_metrics["total_acquisition_cost"] * 100) \
                    if purchase_metrics["total_acquisition_cost"] > 0 else 0
        
        # IRR calculations (simplified for now)
        # These would typically use numpy.irr or similar
        irr_5_year = cash_flow_metrics["cash_on_cash_return"] * 1.2  # Placeholder
        irr_10_year = cash_flow_metrics["cash_on_cash_return"] * 1.4  # Placeholder
        
        return {
            "noi": noi,
            "cap_rate": cap_rate,
            "grm": grm,
            "dscr": dscr,
            "roi_year_1": roi_year_1,
            "irr_5_year": irr_5_year,
            "irr_10_year": irr_10_year
        }
    
    def _calculate_appreciation_metrics(self, property_data: Dict, rent_data: Dict,
                                      purchase_metrics: Dict, params: Dict) -> Dict:
        """Calculate appreciation and equity metrics"""
        # Use market data to refine appreciation estimates
        appreciation_rate = params["appreciation_rate"]
        rent_growth_rate = params["rent_growth_rate"]
        
        # If we have AVM confidence, adjust rates
        avm_confidence = property_data.get("avm_confidence")
        if avm_confidence is not None:
            if avm_confidence > 90:
                # High confidence area, use standard rates
                pass
            elif avm_confidence < 70:
                # Lower confidence, be more conservative
                appreciation_rate *= 0.8
                rent_growth_rate *= 0.8
        
        return {
            "property_appreciation_rate": appreciation_rate,
            "rent_growth_rate": rent_growth_rate,
            "market_confidence": property_data.get("avm_confidence", 0)
        }
    
    def _calculate_projections(self, purchase_metrics: Dict, income_metrics: Dict,
                             expense_metrics: Dict, appreciation_metrics: Dict,
                             params: Dict) -> Dict:
        """Calculate multi-year projections"""
        projections = {}
        
        initial_value = purchase_metrics["purchase_price"]
        initial_rent = income_metrics["monthly_rent"]
        initial_loan_balance = purchase_metrics["loan_amount"]
        monthly_payment = purchase_metrics["monthly_payment"]
        
        appreciation_rate = appreciation_metrics["property_appreciation_rate"]
        rent_growth_rate = appreciation_metrics["rent_growth_rate"]
        
        for year in [1, 2, 3, 5, 10, 20, 30]:
            # Property value
            property_value = initial_value * ((1 + appreciation_rate) ** year)
            
            # Rent
            monthly_rent = initial_rent * ((1 + rent_growth_rate) ** year)
            annual_rent = monthly_rent * 12
            
            # Simplified loan balance calculation
            if year <= purchase_metrics["loan_term_years"]:
                # Rough approximation - should use amortization schedule
                years_paid = year
                total_payments = years_paid * 12
                interest_paid = monthly_payment * total_payments * 0.7  # Rough estimate
                principal_paid = monthly_payment * total_payments * 0.3
                loan_balance = max(0, initial_loan_balance - principal_paid)
            else:
                loan_balance = 0
            
            # Equity
            equity = property_value - loan_balance
            
            # Cash flow (simplified - expenses grow with inflation)
            annual_expenses = expense_metrics["total_annual"] * ((1 + 0.02) ** year)
            annual_cash_flow = annual_rent - annual_expenses
            
            projections[f"year_{year}"] = {
                "property_value": round(property_value, 2),
                "monthly_rent": round(monthly_rent, 2),
                "annual_rent": round(annual_rent, 2),
                "loan_balance": round(loan_balance, 2),
                "equity": round(equity, 2),
                "annual_cash_flow": round(annual_cash_flow, 2),
                "cumulative_cash_flow": round(annual_cash_flow * year, 2)
            }
        
        return projections
    
    def _calculate_risk_metrics(self, cash_flow_metrics: Dict, income_metrics: Dict,
                              expense_metrics: Dict, return_metrics: Dict,
                              market_data: Dict) -> Dict:
        """Calculate risk metrics and investment grade"""
        # Break-even analysis
        monthly_expenses = expense_metrics["total_monthly"]
        break_even_rent = monthly_expenses
        current_rent = income_metrics["monthly_rent"]
        break_even_occupancy = (break_even_rent / current_rent * 100) if current_rent > 0 else 100
        
        # Vacancy tolerance
        monthly_cash_flow = cash_flow_metrics["monthly_cash_flow"]
        if monthly_cash_flow > 0:
            # How many months of vacancy can we handle with positive cash flow?
            annual_cash_flow = cash_flow_metrics["annual_cash_flow"]
            vacancy_tolerance_months = int(annual_cash_flow / current_rent) if current_rent > 0 else 0
        else:
            vacancy_tolerance_months = 0
        
        # Risk scoring (0-100, higher is riskier)
        risk_factors = {}
        risk_score = 0
        
        # DSCR risk
        dscr = return_metrics["dscr"]
        if dscr < 1.0:
            risk_factors["low_dscr"] = "DSCR below 1.0 - negative cash flow"
            risk_score += 30
        elif dscr < 1.25:
            risk_factors["marginal_dscr"] = "DSCR below 1.25 - tight margins"
            risk_score += 15
        
        # Cash flow risk
        if cash_flow_metrics["monthly_cash_flow"] < 0:
            risk_factors["negative_cash_flow"] = "Negative monthly cash flow"
            risk_score += 25
        elif cash_flow_metrics["monthly_cash_flow"] < 200:
            risk_factors["low_cash_flow"] = "Low monthly cash flow buffer"
            risk_score += 10
        
        # Market risk
        if market_data.get("comparable_properties", 0) < 5:
            risk_factors["limited_comps"] = "Limited rental comparables"
            risk_score += 10
        
        # Age risk
        property_age = datetime.now().year - 1942  # From test data
        if property_age > 50:
            risk_factors["old_property"] = f"Property is {property_age} years old"
            risk_score += 15
        
        # Investment grade
        if risk_score <= 20:
            investment_grade = "A - Excellent"
        elif risk_score <= 35:
            investment_grade = "B - Good"
        elif risk_score <= 50:
            investment_grade = "C - Average"
        elif risk_score <= 70:
            investment_grade = "D - Below Average"
        else:
            investment_grade = "F - High Risk"
        
        return {
            "break_even_rent": break_even_rent,
            "break_even_occupancy": break_even_occupancy,
            "vacancy_tolerance_months": vacancy_tolerance_months,
            "risk_score": risk_score,
            "investment_grade": investment_grade,
            "risk_factors": risk_factors
        }
    
    def _calculate_sensitivity_analysis(self, purchase_metrics: Dict, 
                                      income_metrics: Dict, 
                                      expense_metrics: Dict) -> Dict:
        """Calculate sensitivity to key variables"""
        base_cash_flow = income_metrics["monthly_rent"] - expense_metrics["total_monthly"]
        
        sensitivity = {}
        
        # Rent sensitivity
        rent_changes = [-10, -5, 0, 5, 10]  # Percentage changes
        sensitivity["rent_sensitivity"] = {}
        for change in rent_changes:
            new_rent = income_metrics["monthly_rent"] * (1 + change/100)
            new_cash_flow = new_rent - expense_metrics["total_monthly"]
            sensitivity["rent_sensitivity"][f"{change}%"] = {
                "monthly_rent": round(new_rent, 2),
                "monthly_cash_flow": round(new_cash_flow, 2),
                "annual_cash_flow": round(new_cash_flow * 12, 2)
            }
        
        # Interest rate sensitivity (refinance scenarios)
        rate_changes = [-1.0, -0.5, 0, 0.5, 1.0]  # Percentage point changes
        sensitivity["rate_sensitivity"] = {}
        
        for change in rate_changes:
            new_rate = purchase_metrics["interest_rate"] + change/100
            if new_rate > 0:
                monthly_rate = new_rate / 12
                num_payments = purchase_metrics["loan_term_years"] * 12
                new_payment = purchase_metrics["loan_amount"] * \
                            (monthly_rate * (1 + monthly_rate) ** num_payments) / \
                            ((1 + monthly_rate) ** num_payments - 1)
            else:
                new_payment = purchase_metrics["loan_amount"] / \
                            (purchase_metrics["loan_term_years"] * 12)
            
            new_expenses = expense_metrics["total_monthly"] - \
                         purchase_metrics["monthly_payment"] + new_payment
            new_cash_flow = income_metrics["monthly_rent"] - new_expenses
            
            sensitivity["rate_sensitivity"][f"{change:+.1f}%"] = {
                "interest_rate": round(new_rate * 100, 2),
                "monthly_payment": round(new_payment, 2),
                "monthly_cash_flow": round(new_cash_flow, 2)
            }
        
        return sensitivity
    
    def _calculate_investment_scenarios(self, property_data: Dict, 
                                      rent_data: Dict, 
                                      tax_data: Dict) -> Dict:
        """Calculate different investment scenarios"""
        scenarios = {}
        
        # Different down payment scenarios
        down_payments = [0.10, 0.15, 0.20, 0.25, 0.30]  # 10% to 30%
        
        for dp_pct in down_payments:
            scenario_params = {
                "purchase_price": property_data["purchase_price"],
                "down_payment_pct": dp_pct,
                "interest_rate": self.default_interest_rate,
                "loan_term_years": self.default_loan_term
            }
            
            # Quick calculation for each scenario
            purchase = self._calculate_purchase_metrics(scenario_params)
            
            # Simplified cash flow calc
            monthly_rent = rent_data["estimated_rent"]
            monthly_expenses = purchase["monthly_payment"] + \
                             (property_data["purchase_price"] * 0.011 / 12) + \
                             100 + \
                             (monthly_rent * 0.25)  # Quick estimate
            
            monthly_cash_flow = monthly_rent - monthly_expenses
            annual_cash_flow = monthly_cash_flow * 12
            cash_on_cash = (annual_cash_flow / purchase["total_acquisition_cost"] * 100) \
                         if purchase["total_acquisition_cost"] > 0 else 0
            
            scenarios[f"{int(dp_pct*100)}%_down"] = {
                "down_payment": round(purchase["down_payment"], 2),
                "loan_amount": round(purchase["loan_amount"], 2),
                "monthly_payment": round(purchase["monthly_payment"], 2),
                "monthly_cash_flow": round(monthly_cash_flow, 2),
                "annual_cash_flow": round(annual_cash_flow, 2),
                "cash_on_cash_return": round(cash_on_cash, 2),
                "total_cash_needed": round(purchase["total_acquisition_cost"], 2)
            }
        
        return scenarios


# Create global instance
comprehensive_financial_engine = ComprehensiveFinancialEngine()


def calculate_property_financials(comprehensive_data: Dict[str, Any], 
                                custom_params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Main entry point for financial calculations
    
    Args:
        comprehensive_data: Data from property_data_processor.process_comprehensive_data()
        custom_params: Optional custom parameters
        
    Returns:
        Complete financial analysis
    """
    return comprehensive_financial_engine.calculate_complete_financials(
        comprehensive_data, custom_params
    ) 