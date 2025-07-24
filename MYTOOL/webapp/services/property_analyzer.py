"""
Enhanced Property Analysis Service

This module provides comprehensive property analysis capabilities including
market analysis, risk assessment, and investment scoring.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import statistics

from .financial_calculator import EnhancedFinancialCalculator, LoanDetails, PropertyMetrics


@dataclass
class MarketData:
    """Market data for comparative analysis"""
    median_rent: float
    median_price: float
    rent_growth_trend: float
    price_growth_trend: float
    vacancy_rate: float
    days_on_market: float


@dataclass
class RiskFactors:
    """Risk assessment factors"""
    market_volatility: float
    tenant_demand: float
    economic_indicators: float
    property_condition: float
    location_score: float


class PropertyAnalyzer:
    """Enhanced property analysis with market intelligence and risk assessment"""
    
    def __init__(self):
        self.financial_calc = EnhancedFinancialCalculator()
        
    def analyze_property_comprehensive(self, property_data: Dict, purchase_price: float, 
                                     estimated_rent: float, market_data: Optional[MarketData] = None) -> Dict:
        """Perform comprehensive property analysis"""
        
        loan = LoanDetails(
            principal=purchase_price,
            interest_rate=0.08,  # 8% default
            term_years=30,
            down_payment_percent=0.20  # 20% default
        )
        
        monthly_expenses = self._estimate_monthly_expenses(property_data, estimated_rent)
        
        property_metrics = PropertyMetrics(
            monthly_rent=estimated_rent,
            monthly_expenses=monthly_expenses,
            property_value=purchase_price
        )
        
        analysis_results = {
            'basic_metrics': self._calculate_basic_metrics(loan, property_metrics),
            'cash_flow_projections': self.financial_calc.calculate_cash_flow_projections(loan, property_metrics, 10),
            'equity_buildup': self.financial_calc.calculate_equity_buildup(loan, property_metrics, 30),
            'break_even_scenarios': self.financial_calc.calculate_break_even_scenarios(loan, monthly_expenses),
            'tax_benefits': self.financial_calc.calculate_tax_benefits(loan, property_metrics, 10),
            'investment_returns': self.financial_calc.calculate_investment_returns(loan, property_metrics, 5),
            'amortization_schedule': self.financial_calc.generate_amortization_schedule(loan).to_dict('records'),
            'risk_assessment': self._assess_investment_risk(loan, property_metrics, market_data),
            'market_analysis': self._analyze_market_position(property_data, estimated_rent, market_data),
            'investment_score': None  # Will be calculated after other metrics
        }
        
        analysis_results['investment_score'] = self._calculate_investment_score(analysis_results)
        
        return analysis_results
    
    def _calculate_basic_metrics(self, loan: LoanDetails, property_metrics: PropertyMetrics) -> Dict:
        """Calculate basic investment metrics"""
        monthly_payment = self.financial_calc.calculate_monthly_payment(loan)
        monthly_cash_flow = property_metrics.monthly_rent - property_metrics.monthly_expenses - monthly_payment
        annual_cash_flow = monthly_cash_flow * 12
        
        cash_on_cash = (annual_cash_flow / loan.down_payment_amount) * 100 if loan.down_payment_amount > 0 else 0
        
        noi = (property_metrics.monthly_rent - property_metrics.monthly_expenses) * 12
        cap_rate = (noi / property_metrics.property_value) * 100
        
        annual_debt_service = monthly_payment * 12
        dscr = noi / annual_debt_service if annual_debt_service > 0 else float('inf')
        
        grm = property_metrics.property_value / (property_metrics.monthly_rent * 12)
        
        one_percent_rule = (property_metrics.monthly_rent / property_metrics.property_value) * 100
        
        return {
            'monthly_payment': monthly_payment,
            'monthly_cash_flow': monthly_cash_flow,
            'annual_cash_flow': annual_cash_flow,
            'cash_on_cash_return': cash_on_cash,
            'cap_rate': cap_rate,
            'dscr': dscr,
            'gross_rent_multiplier': grm,
            'one_percent_rule': one_percent_rule,
            'net_operating_income': noi
        }
    
    def _estimate_monthly_expenses(self, property_data: Dict, estimated_rent: float) -> float:
        """Estimate monthly operating expenses"""
        expense_rates = {
            'property_taxes': 0.012,  # 1.2% of property value annually
            'insurance': 0.003,       # 0.3% of property value annually
            'maintenance': 0.10,      # 10% of rent
            'vacancy': 0.07,          # 7% of rent
            'property_management': 0.08,  # 8% of rent
            'capex_reserve': 0.05     # 5% of rent
        }
        
        property_value = property_data.get('estimated_value', property_data.get('list_price', 0))
        
        annual_taxes = property_value * expense_rates['property_taxes']
        annual_insurance = property_value * expense_rates['insurance']
        
        monthly_maintenance = estimated_rent * expense_rates['maintenance']
        monthly_vacancy = estimated_rent * expense_rates['vacancy']
        monthly_management = estimated_rent * expense_rates['property_management']
        monthly_capex = estimated_rent * expense_rates['capex_reserve']
        
        total_monthly = (
            (annual_taxes + annual_insurance) / 12 +
            monthly_maintenance + monthly_vacancy + monthly_management + monthly_capex
        )
        
        return total_monthly
    
    def _assess_investment_risk(self, loan: LoanDetails, property_metrics: PropertyMetrics, 
                               market_data: Optional[MarketData] = None) -> Dict:
        """Assess investment risk factors"""
        risk_score = 0
        risk_factors = []
        
        basic_metrics = self._calculate_basic_metrics(loan, property_metrics)
        dscr = basic_metrics['dscr']
        
        if dscr < 1.0:
            risk_score += 30
            risk_factors.append("DSCR below 1.0 - negative cash flow risk")
        elif dscr < 1.25:
            risk_score += 15
            risk_factors.append("DSCR below 1.25 - tight cash flow")
        
        cash_on_cash = basic_metrics['cash_on_cash_return']
        if cash_on_cash < 5:
            risk_score += 20
            risk_factors.append("Low cash-on-cash return")
        
        cap_rate = basic_metrics['cap_rate']
        if cap_rate < 4:
            risk_score += 15
            risk_factors.append("Low cap rate - potential overvaluation")
        
        if market_data:
            if market_data.vacancy_rate > 0.10:
                risk_score += 10
                risk_factors.append("High market vacancy rate")
            
            if market_data.days_on_market > 90:
                risk_score += 5
                risk_factors.append("High days on market")
        
        if risk_score >= 50:
            risk_level = "High"
        elif risk_score >= 25:
            risk_level = "Medium"
        else:
            risk_level = "Low"
        
        return {
            'risk_score': risk_score,
            'risk_level': risk_level,
            'risk_factors': risk_factors,
            'dscr_risk': dscr < 1.25,
            'cash_flow_risk': cash_on_cash < 5,
            'market_risk': market_data.vacancy_rate > 0.10 if market_data else False
        }
    
    def _analyze_market_position(self, property_data: Dict, estimated_rent: float, 
                                market_data: Optional[MarketData] = None) -> Dict:
        """Analyze property's position in the market"""
        analysis = {
            'rent_to_market_ratio': 1.0,
            'price_to_market_ratio': 1.0,
            'market_position': 'Average',
            'rent_competitiveness': 'Market Rate'
        }
        
        if market_data:
            rent_ratio = estimated_rent / market_data.median_rent if market_data.median_rent > 0 else 1.0
            analysis['rent_to_market_ratio'] = rent_ratio
            
            if rent_ratio < 0.9:
                analysis['rent_competitiveness'] = 'Below Market'
            elif rent_ratio > 1.1:
                analysis['rent_competitiveness'] = 'Above Market'
            
            property_price = property_data.get('list_price', property_data.get('estimated_value', 0))
            price_ratio = property_price / market_data.median_price if market_data.median_price > 0 else 1.0
            analysis['price_to_market_ratio'] = price_ratio
            
            if rent_ratio > 1.05 and price_ratio < 0.95:
                analysis['market_position'] = 'Excellent'
            elif rent_ratio > 1.0 and price_ratio < 1.0:
                analysis['market_position'] = 'Good'
            elif rent_ratio < 0.95 or price_ratio > 1.05:
                analysis['market_position'] = 'Poor'
        
        return analysis
    
    def _calculate_investment_score(self, analysis_results: Dict) -> Dict:
        """Calculate overall investment score based on multiple factors"""
        score = 0
        max_score = 100
        
        cash_on_cash = analysis_results['basic_metrics']['cash_on_cash_return']
        if cash_on_cash >= 15:
            score += 30
        elif cash_on_cash >= 10:
            score += 25
        elif cash_on_cash >= 8:
            score += 20
        elif cash_on_cash >= 5:
            score += 15
        elif cash_on_cash >= 0:
            score += 10
        
        dscr = analysis_results['basic_metrics']['dscr']
        if dscr >= 1.5:
            score += 25
        elif dscr >= 1.25:
            score += 20
        elif dscr >= 1.1:
            score += 15
        elif dscr >= 1.0:
            score += 10
        
        cap_rate = analysis_results['basic_metrics']['cap_rate']
        if cap_rate >= 8:
            score += 20
        elif cap_rate >= 6:
            score += 15
        elif cap_rate >= 5:
            score += 10
        elif cap_rate >= 4:
            score += 5
        
        risk_level = analysis_results['risk_assessment']['risk_level']
        if risk_level == 'Low':
            score += 15
        elif risk_level == 'Medium':
            score += 10
        elif risk_level == 'High':
            score += 5
        
        market_position = analysis_results['market_analysis']['market_position']
        if market_position == 'Excellent':
            score += 10
        elif market_position == 'Good':
            score += 8
        elif market_position == 'Average':
            score += 5
        
        percentage = (score / max_score) * 100
        if percentage >= 90:
            grade = 'A+'
        elif percentage >= 85:
            grade = 'A'
        elif percentage >= 80:
            grade = 'A-'
        elif percentage >= 75:
            grade = 'B+'
        elif percentage >= 70:
            grade = 'B'
        elif percentage >= 65:
            grade = 'B-'
        elif percentage >= 60:
            grade = 'C+'
        elif percentage >= 55:
            grade = 'C'
        elif percentage >= 50:
            grade = 'C-'
        else:
            grade = 'D'
        
        return {
            'score': score,
            'max_score': max_score,
            'percentage': percentage,
            'grade': grade,
            'recommendation': self._get_investment_recommendation(percentage)
        }
    
    def _get_investment_recommendation(self, score_percentage: float) -> str:
        """Get investment recommendation based on score"""
        if score_percentage >= 85:
            return "Strong Buy - Excellent investment opportunity"
        elif score_percentage >= 75:
            return "Buy - Good investment with solid returns"
        elif score_percentage >= 65:
            return "Consider - Moderate investment potential"
        elif score_percentage >= 50:
            return "Caution - Below average investment"
        else:
            return "Avoid - Poor investment opportunity"
    
    def compare_properties(self, properties: List[Dict]) -> Dict:
        """Compare multiple properties and rank them"""
        if not properties:
            return {'rankings': [], 'comparison_metrics': {}}
        
        comparisons = []
        
        for prop in properties:
            analysis = self.analyze_property_comprehensive(
                prop['property_data'],
                prop['purchase_price'],
                prop['estimated_rent']
            )
            
            comparisons.append({
                'property': prop,
                'analysis': analysis,
                'score': analysis['investment_score']['score']
            })
        
        comparisons.sort(key=lambda x: x['score'], reverse=True)
        
        metrics = ['cash_on_cash_return', 'cap_rate', 'dscr']
        comparison_data = {}
        
        for metric in metrics:
            comparison_data[metric] = [
                comp['analysis']['basic_metrics'][metric] for comp in comparisons
            ]
        
        return {
            'rankings': comparisons,
            'comparison_metrics': comparison_data,
            'best_property': comparisons[0] if comparisons else None,
            'average_score': statistics.mean([comp['score'] for comp in comparisons])
        }
