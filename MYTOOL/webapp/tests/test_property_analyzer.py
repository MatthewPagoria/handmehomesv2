"""
Tests for Property Analyzer

This module contains tests for the property analysis services.
"""

import unittest
from unittest.mock import Mock, patch

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from services.property_analyzer import PropertyAnalyzer, MarketData, RiskFactors
from services.financial_calculator import LoanDetails, PropertyMetrics


class TestPropertyAnalyzer(unittest.TestCase):
    """Test Property Analyzer"""
    
    def setUp(self):
        self.analyzer = PropertyAnalyzer()
        self.sample_property_data = {
            'address': '123 Main St',
            'estimated_value': 400000,
            'list_price': 400000,
            'beds': 3,
            'baths': 2,
            'sqft': 1500
        }
        self.purchase_price = 400000
        self.estimated_rent = 2500
    
    def test_comprehensive_analysis(self):
        """Test comprehensive property analysis"""
        analysis = self.analyzer.analyze_property_comprehensive(
            self.sample_property_data,
            self.purchase_price,
            self.estimated_rent
        )
        
        required_sections = [
            'basic_metrics',
            'cash_flow_projections',
            'equity_buildup',
            'break_even_scenarios',
            'tax_benefits',
            'investment_returns',
            'risk_assessment',
            'market_analysis',
            'investment_score'
        ]
        
        for section in required_sections:
            self.assertIn(section, analysis)
    
    def test_basic_metrics_calculation(self):
        """Test basic metrics calculation"""
        loan = LoanDetails(
            principal=self.purchase_price,
            interest_rate=0.08,
            term_years=30,
            down_payment_percent=0.20
        )
        
        property_metrics = PropertyMetrics(
            monthly_rent=self.estimated_rent,
            monthly_expenses=800,
            property_value=self.purchase_price
        )
        
        metrics = self.analyzer._calculate_basic_metrics(loan, property_metrics)
        
        required_metrics = [
            'monthly_payment',
            'monthly_cash_flow',
            'cash_on_cash_return',
            'cap_rate',
            'dscr',
            'gross_rent_multiplier',
            'one_percent_rule'
        ]
        
        for metric in required_metrics:
            self.assertIn(metric, metrics)
            self.assertIsInstance(metrics[metric], (int, float))
    
    def test_expense_estimation(self):
        """Test monthly expense estimation"""
        expenses = self.analyzer._estimate_monthly_expenses(
            self.sample_property_data,
            self.estimated_rent
        )
        
        self.assertIsInstance(expenses, (int, float))
        self.assertGreater(expenses, 0)
        
        self.assertLess(expenses, self.estimated_rent)
    
    def test_risk_assessment(self):
        """Test investment risk assessment"""
        loan = LoanDetails(
            principal=self.purchase_price,
            interest_rate=0.08,
            term_years=30,
            down_payment_percent=0.20
        )
        
        property_metrics = PropertyMetrics(
            monthly_rent=self.estimated_rent,
            monthly_expenses=800,
            property_value=self.purchase_price
        )
        
        risk_assessment = self.analyzer._assess_investment_risk(loan, property_metrics)
        
        required_components = ['risk_score', 'risk_level', 'risk_factors']
        for component in required_components:
            self.assertIn(component, risk_assessment)
        
        self.assertIsInstance(risk_assessment['risk_score'], (int, float))
        
        self.assertIn(risk_assessment['risk_level'], ['Low', 'Medium', 'High'])
        
        self.assertIsInstance(risk_assessment['risk_factors'], list)
    
    def test_market_analysis(self):
        """Test market position analysis"""
        market_data = MarketData(
            median_rent=2400,
            median_price=380000,
            rent_growth_trend=0.03,
            price_growth_trend=0.04,
            vacancy_rate=0.08,
            days_on_market=45
        )
        
        analysis = self.analyzer._analyze_market_position(
            self.sample_property_data,
            self.estimated_rent,
            market_data
        )
        
        required_components = [
            'rent_to_market_ratio',
            'price_to_market_ratio',
            'market_position',
            'rent_competitiveness'
        ]
        
        for component in required_components:
            self.assertIn(component, analysis)
        
        self.assertGreater(analysis['rent_to_market_ratio'], 0)
        self.assertGreater(analysis['price_to_market_ratio'], 0)
    
    def test_investment_scoring(self):
        """Test investment scoring system"""
        mock_analysis = {
            'basic_metrics': {
                'cash_on_cash_return': 12.0,
                'cap_rate': 6.5,
                'dscr': 1.3
            },
            'risk_assessment': {
                'risk_level': 'Low'
            },
            'market_analysis': {
                'market_position': 'Good'
            }
        }
        
        score_data = self.analyzer._calculate_investment_score(mock_analysis)
        
        required_components = ['score', 'max_score', 'percentage', 'grade', 'recommendation']
        for component in required_components:
            self.assertIn(component, score_data)
        
        self.assertGreaterEqual(score_data['score'], 0)
        self.assertLessEqual(score_data['score'], score_data['max_score'])
        
        expected_percentage = (score_data['score'] / score_data['max_score']) * 100
        self.assertAlmostEqual(score_data['percentage'], expected_percentage, places=2)
    
    def test_property_comparison(self):
        """Test property comparison functionality"""
        properties = [
            {
                'property_data': self.sample_property_data,
                'purchase_price': 400000,
                'estimated_rent': 2500
            },
            {
                'property_data': {
                    'address': '456 Oak Ave',
                    'estimated_value': 350000,
                    'list_price': 350000,
                    'beds': 2,
                    'baths': 2,
                    'sqft': 1200
                },
                'purchase_price': 350000,
                'estimated_rent': 2200
            }
        ]
        
        comparison = self.analyzer.compare_properties(properties)
        
        required_components = ['rankings', 'comparison_metrics', 'best_property', 'average_score']
        for component in required_components:
            self.assertIn(component, comparison)
        
        self.assertEqual(len(comparison['rankings']), len(properties))
        
        if comparison['rankings']:
            best_score = comparison['rankings'][0]['score']
            for ranking in comparison['rankings'][1:]:
                self.assertGreaterEqual(best_score, ranking['score'])
    
    def test_recommendation_logic(self):
        """Test investment recommendation logic"""
        test_cases = [
            (95, "Strong Buy"),
            (80, "Buy"),
            (70, "Consider"),
            (55, "Caution"),
            (30, "Avoid")
        ]
        
        for score, expected_keyword in test_cases:
            recommendation = self.analyzer._get_investment_recommendation(score)
            self.assertIn(expected_keyword, recommendation)


class TestMarketData(unittest.TestCase):
    """Test MarketData dataclass"""
    
    def test_market_data_creation(self):
        """Test MarketData creation"""
        market_data = MarketData(
            median_rent=2400,
            median_price=380000,
            rent_growth_trend=0.03,
            price_growth_trend=0.04,
            vacancy_rate=0.08,
            days_on_market=45
        )
        
        self.assertEqual(market_data.median_rent, 2400)
        self.assertEqual(market_data.median_price, 380000)
        self.assertEqual(market_data.vacancy_rate, 0.08)


class TestRiskFactors(unittest.TestCase):
    """Test RiskFactors dataclass"""
    
    def test_risk_factors_creation(self):
        """Test RiskFactors creation"""
        risk_factors = RiskFactors(
            market_volatility=0.15,
            tenant_demand=0.85,
            economic_indicators=0.75,
            property_condition=0.90,
            location_score=0.80
        )
        
        self.assertEqual(risk_factors.market_volatility, 0.15)
        self.assertEqual(risk_factors.tenant_demand, 0.85)
        self.assertEqual(risk_factors.location_score, 0.80)


if __name__ == '__main__':
    unittest.main()
