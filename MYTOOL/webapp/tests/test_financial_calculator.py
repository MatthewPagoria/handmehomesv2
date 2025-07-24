"""
Tests for Enhanced Financial Calculator

This module contains comprehensive tests for the financial calculation services.
"""

import unittest
import numpy as np
import pandas as pd
from datetime import datetime

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from services.financial_calculator import EnhancedFinancialCalculator, LoanDetails, PropertyMetrics


class TestLoanDetails(unittest.TestCase):
    """Test LoanDetails dataclass"""
    
    def setUp(self):
        self.loan = LoanDetails(
            principal=400000,
            interest_rate=0.08,
            term_years=30,
            down_payment_percent=0.20
        )
    
    def test_loan_amount_calculation(self):
        """Test loan amount calculation"""
        expected_loan_amount = 400000 * 0.80
        self.assertEqual(self.loan.loan_amount, expected_loan_amount)
    
    def test_down_payment_calculation(self):
        """Test down payment calculation"""
        expected_down_payment = 400000 * 0.20
        self.assertEqual(self.loan.down_payment_amount, expected_down_payment)


class TestPropertyMetrics(unittest.TestCase):
    """Test PropertyMetrics dataclass"""
    
    def setUp(self):
        self.property_metrics = PropertyMetrics(
            monthly_rent=2500,
            monthly_expenses=800,
            property_value=400000
        )
    
    def test_default_rates(self):
        """Test default growth and vacancy rates"""
        self.assertEqual(self.property_metrics.rent_growth_rate, 0.025)
        self.assertEqual(self.property_metrics.appreciation_rate, 0.03)
        self.assertEqual(self.property_metrics.vacancy_rate, 0.07)


class TestEnhancedFinancialCalculator(unittest.TestCase):
    """Test Enhanced Financial Calculator"""
    
    def setUp(self):
        self.calculator = EnhancedFinancialCalculator()
        self.loan = LoanDetails(
            principal=400000,
            interest_rate=0.08,
            term_years=30,
            down_payment_percent=0.20
        )
        self.property_metrics = PropertyMetrics(
            monthly_rent=2500,
            monthly_expenses=800,
            property_value=400000
        )
    
    def test_monthly_payment_calculation(self):
        """Test monthly mortgage payment calculation"""
        payment = self.calculator.calculate_monthly_payment(self.loan)
        
        expected_payment = 2348.05  # More precise calculation
        self.assertAlmostEqual(payment, expected_payment, places=1)
    
    def test_monthly_payment_zero_interest(self):
        """Test monthly payment with zero interest rate"""
        zero_interest_loan = LoanDetails(
            principal=400000,
            interest_rate=0.0,
            term_years=30,
            down_payment_percent=0.20
        )
        
        payment = self.calculator.calculate_monthly_payment(zero_interest_loan)
        expected_payment = zero_interest_loan.loan_amount / (30 * 12)
        self.assertAlmostEqual(payment, expected_payment, places=2)
    
    def test_amortization_schedule_generation(self):
        """Test amortization schedule generation"""
        schedule = self.calculator.generate_amortization_schedule(self.loan)
        
        self.assertIsInstance(schedule, pd.DataFrame)
        
        required_columns = ['month', 'year', 'payment', 'principal', 'interest', 'balance']
        for col in required_columns:
            self.assertIn(col, schedule.columns)
        
        self.assertEqual(len(schedule), 30 * 12)
        
        self.assertAlmostEqual(schedule.iloc[-1]['balance'], 0, places=0)
        
        payments = schedule['payment'].unique()
        self.assertEqual(len(payments), 1)  # All payments should be the same
    
    def test_equity_buildup_calculation(self):
        """Test equity buildup calculation"""
        equity_data = self.calculator.calculate_equity_buildup(self.loan, self.property_metrics, 5)
        
        required_keys = ['years', 'property_values', 'loan_balances', 'equity_amounts']
        for key in required_keys:
            self.assertIn(key, equity_data)
        
        self.assertEqual(len(equity_data['years']), 5)
        
        property_values = equity_data['property_values']
        for i in range(1, len(property_values)):
            self.assertGreater(property_values[i], property_values[i-1])
        
        loan_balances = equity_data['loan_balances']
        for i in range(1, len(loan_balances)):
            self.assertLess(loan_balances[i], loan_balances[i-1])
    
    def test_break_even_scenarios(self):
        """Test break-even scenario calculations"""
        scenarios = self.calculator.calculate_break_even_scenarios(self.loan, 800)
        
        required_scenarios = ['break_even_rent', 'cash_flow_positive', 'five_percent_return', 'ten_percent_return', 'dscr_125']
        for scenario in required_scenarios:
            self.assertIn(scenario, scenarios)
            self.assertIsNotNone(scenarios[scenario])
        
        self.assertGreater(scenarios['cash_flow_positive'], scenarios['break_even_rent'])
        self.assertGreater(scenarios['ten_percent_return'], scenarios['five_percent_return'])
    
    def test_cash_flow_projections(self):
        """Test cash flow projections"""
        projections = self.calculator.calculate_cash_flow_projections(self.loan, self.property_metrics, 5)
        
        required_keys = ['years', 'gross_rents', 'cash_flows', 'cash_on_cash_returns']
        for key in required_keys:
            self.assertIn(key, projections)
        
        self.assertEqual(len(projections['years']), 5)
        
        gross_rents = projections['gross_rents']
        for i in range(1, len(gross_rents)):
            self.assertGreater(gross_rents[i], gross_rents[i-1])
    
    def test_tax_benefits_calculation(self):
        """Test tax benefits calculation"""
        tax_benefits = self.calculator.calculate_tax_benefits(self.loan, self.property_metrics, 5)
        
        required_keys = ['years', 'interest_deductions', 'depreciation_deductions', 'tax_savings']
        for key in required_keys:
            self.assertIn(key, tax_benefits)
        
        self.assertEqual(len(tax_benefits['years']), 5)
        
        depreciation_deductions = tax_benefits['depreciation_deductions']
        expected_annual_depreciation = self.property_metrics.property_value / 27.5
        for deduction in depreciation_deductions:
            self.assertAlmostEqual(deduction, expected_annual_depreciation, places=2)
        
        interest_deductions = tax_benefits['interest_deductions']
        for i in range(1, len(interest_deductions)):
            self.assertLess(interest_deductions[i], interest_deductions[i-1])
    
    def test_investment_returns_calculation(self):
        """Test investment returns calculation"""
        returns = self.calculator.calculate_investment_returns(self.loan, self.property_metrics, 5)
        
        required_keys = ['irr', 'total_return', 'total_return_percentage', 'net_sale_proceeds']
        for key in required_keys:
            self.assertIn(key, returns)
        
        self.assertGreaterEqual(returns['irr'], -100)
        self.assertLessEqual(returns['irr'], 100)
        
        expected_percentage = (returns['total_return'] / self.loan.down_payment_amount) * 100
        self.assertAlmostEqual(returns['total_return_percentage'], expected_percentage, places=2)
    
    def test_irr_calculation(self):
        """Test IRR calculation method"""
        cash_flows = [-100000, 20000, 25000, 30000, 35000, 40000]
        irr = self.calculator._calculate_irr(cash_flows)
        
        self.assertGreater(irr, 0)
        self.assertLess(irr, 1)  # Should be less than 100%
    
    def test_edge_cases(self):
        """Test edge cases and error handling"""
        small_loan = LoanDetails(
            principal=1000,
            interest_rate=0.08,
            term_years=30,
            down_payment_percent=0.20
        )
        
        payment = self.calculator.calculate_monthly_payment(small_loan)
        self.assertGreater(payment, 0)
        
        high_interest_loan = LoanDetails(
            principal=400000,
            interest_rate=0.50,  # 50% interest rate
            term_years=30,
            down_payment_percent=0.20
        )
        
        payment = self.calculator.calculate_monthly_payment(high_interest_loan)
        self.assertGreater(payment, 0)


if __name__ == '__main__':
    unittest.main()
