"""
Enhanced Financial Calculator Service

This module provides advanced financial calculations for real estate investment analysis,
including improved amortization models, equity buildup calculations, and break-even analysis.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass
class LoanDetails:
    """Loan details for mortgage calculations"""
    principal: float
    interest_rate: float
    term_years: int
    down_payment_percent: float
    
    @property
    def loan_amount(self) -> float:
        return self.principal * (1 - self.down_payment_percent)
    
    @property
    def down_payment_amount(self) -> float:
        return self.principal * self.down_payment_percent


@dataclass
class PropertyMetrics:
    """Property financial metrics"""
    monthly_rent: float
    monthly_expenses: float
    property_value: float
    rent_growth_rate: float = 0.025  # 2.5% annual
    appreciation_rate: float = 0.03  # 3% annual
    vacancy_rate: float = 0.07  # 7%


class EnhancedFinancialCalculator:
    """Enhanced financial calculator with advanced analysis capabilities"""
    
    def __init__(self):
        self.tax_rate = 0.25  # 25% tax rate assumption
        self.depreciation_period = 27.5  # years for residential property
    
    def calculate_monthly_payment(self, loan: LoanDetails) -> float:
        """Calculate monthly mortgage payment using standard amortization formula"""
        if loan.interest_rate == 0:
            return loan.loan_amount / (loan.term_years * 12)
        
        monthly_rate = loan.interest_rate / 12
        num_payments = loan.term_years * 12
        
        payment = loan.loan_amount * (
            monthly_rate * (1 + monthly_rate) ** num_payments
        ) / ((1 + monthly_rate) ** num_payments - 1)
        
        return payment
    
    def generate_amortization_schedule(self, loan: LoanDetails) -> pd.DataFrame:
        """Generate detailed amortization schedule"""
        monthly_payment = self.calculate_monthly_payment(loan)
        monthly_rate = loan.interest_rate / 12
        
        schedule = []
        remaining_balance = loan.loan_amount
        
        for month in range(1, loan.term_years * 12 + 1):
            interest_payment = remaining_balance * monthly_rate
            principal_payment = monthly_payment - interest_payment
            remaining_balance -= principal_payment
            
            if remaining_balance < 0:
                principal_payment += remaining_balance
                remaining_balance = 0
            
            schedule.append({
                'month': month,
                'year': (month - 1) // 12 + 1,
                'payment': monthly_payment,
                'principal': principal_payment,
                'interest': interest_payment,
                'balance': remaining_balance,
                'cumulative_principal': loan.loan_amount - remaining_balance,
                'cumulative_interest': sum(row['interest'] for row in schedule) + interest_payment
            })
            
            if remaining_balance <= 0:
                break
        
        return pd.DataFrame(schedule)
    
    def calculate_equity_buildup(self, loan: LoanDetails, property_metrics: PropertyMetrics, years: int = 30) -> Dict:
        """Calculate equity buildup over time with appreciation and principal paydown"""
        amortization = self.generate_amortization_schedule(loan)
        
        equity_data = {
            'years': [],
            'property_values': [],
            'loan_balances': [],
            'equity_amounts': [],
            'equity_percentages': [],
            'principal_paydown': [],
            'appreciation_gains': []
        }
        
        initial_value = property_metrics.property_value
        
        for year in range(1, years + 1):
            current_value = initial_value * (1 + property_metrics.appreciation_rate) ** year
            
            year_end_month = min(year * 12, len(amortization))
            if year_end_month > 0:
                loan_balance = amortization.iloc[year_end_month - 1]['balance']
                principal_paid = amortization.iloc[year_end_month - 1]['cumulative_principal']
            else:
                loan_balance = 0
                principal_paid = loan.loan_amount
            
            equity_amount = current_value - loan_balance
            equity_percentage = (equity_amount / current_value) * 100
            appreciation_gain = current_value - initial_value
            
            equity_data['years'].append(year)
            equity_data['property_values'].append(current_value)
            equity_data['loan_balances'].append(loan_balance)
            equity_data['equity_amounts'].append(equity_amount)
            equity_data['equity_percentages'].append(equity_percentage)
            equity_data['principal_paydown'].append(principal_paid)
            equity_data['appreciation_gains'].append(appreciation_gain)
        
        return equity_data
    
    def calculate_break_even_scenarios(self, loan: LoanDetails, monthly_expenses: float) -> Dict:
        """Calculate break-even rent for various scenarios"""
        monthly_payment = self.calculate_monthly_payment(loan)
        
        scenarios = {
            'break_even_rent': monthly_payment + monthly_expenses,
            'cash_flow_positive': monthly_payment + monthly_expenses + 1,  # $1 positive
            'five_percent_return': None,
            'ten_percent_return': None,
            'dscr_125': None  # 1.25 DSCR requirement
        }
        
        annual_investment = loan.down_payment_amount
        
        target_annual_cash_flow = annual_investment * 0.05
        target_monthly_cash_flow = target_annual_cash_flow / 12
        scenarios['five_percent_return'] = monthly_payment + monthly_expenses + target_monthly_cash_flow
        
        target_annual_cash_flow = annual_investment * 0.10
        target_monthly_cash_flow = target_annual_cash_flow / 12
        scenarios['ten_percent_return'] = monthly_payment + monthly_expenses + target_monthly_cash_flow
        
        total_debt_service = monthly_payment * 12
        required_noi = total_debt_service * 1.25
        scenarios['dscr_125'] = (required_noi + monthly_expenses * 12) / 12
        
        return scenarios
    
    def calculate_cash_flow_projections(self, loan: LoanDetails, property_metrics: PropertyMetrics, years: int = 10) -> Dict:
        """Calculate detailed cash flow projections over time"""
        monthly_payment = self.calculate_monthly_payment(loan)
        amortization = self.generate_amortization_schedule(loan)
        
        projections = {
            'years': [],
            'gross_rents': [],
            'effective_rents': [],  # After vacancy
            'operating_expenses': [],
            'net_operating_income': [],
            'debt_service': [],
            'cash_flows': [],
            'cumulative_cash_flow': [],
            'cash_on_cash_returns': [],
            'cap_rates': [],
            'dscr_ratios': []
        }
        
        cumulative_cf = 0
        annual_debt_service = monthly_payment * 12
        
        for year in range(1, years + 1):
            gross_rent = property_metrics.monthly_rent * 12 * (1 + property_metrics.rent_growth_rate) ** (year - 1)
            effective_rent = gross_rent * (1 - property_metrics.vacancy_rate)
            
            operating_expenses = property_metrics.monthly_expenses * 12 * (1 + property_metrics.appreciation_rate) ** (year - 1)
            
            noi = effective_rent - operating_expenses
            
            cash_flow = noi - annual_debt_service
            cumulative_cf += cash_flow
            
            current_value = property_metrics.property_value * (1 + property_metrics.appreciation_rate) ** year
            
            cash_on_cash = (cash_flow / loan.down_payment_amount) * 100 if loan.down_payment_amount > 0 else 0
            cap_rate = (noi / current_value) * 100 if current_value > 0 else 0
            dscr = noi / annual_debt_service if annual_debt_service > 0 else float('inf')
            
            projections['years'].append(year)
            projections['gross_rents'].append(gross_rent)
            projections['effective_rents'].append(effective_rent)
            projections['operating_expenses'].append(operating_expenses)
            projections['net_operating_income'].append(noi)
            projections['debt_service'].append(annual_debt_service)
            projections['cash_flows'].append(cash_flow)
            projections['cumulative_cash_flow'].append(cumulative_cf)
            projections['cash_on_cash_returns'].append(cash_on_cash)
            projections['cap_rates'].append(cap_rate)
            projections['dscr_ratios'].append(dscr)
        
        return projections
    
    def calculate_tax_benefits(self, loan: LoanDetails, property_metrics: PropertyMetrics, years: int = 10) -> Dict:
        """Calculate tax benefits including depreciation and interest deductions"""
        amortization = self.generate_amortization_schedule(loan)
        annual_depreciation = property_metrics.property_value / self.depreciation_period
        
        tax_benefits = {
            'years': [],
            'interest_deductions': [],
            'depreciation_deductions': [],
            'total_deductions': [],
            'tax_savings': [],
            'cumulative_tax_savings': []
        }
        
        cumulative_savings = 0
        
        for year in range(1, years + 1):
            year_start = (year - 1) * 12
            year_end = min(year * 12, len(amortization))
            
            if year_end > year_start:
                annual_interest = amortization.iloc[year_start:year_end]['interest'].sum()
            else:
                annual_interest = 0
            
            total_deductions = annual_interest + annual_depreciation
            tax_savings = total_deductions * self.tax_rate
            cumulative_savings += tax_savings
            
            tax_benefits['years'].append(year)
            tax_benefits['interest_deductions'].append(annual_interest)
            tax_benefits['depreciation_deductions'].append(annual_depreciation)
            tax_benefits['total_deductions'].append(total_deductions)
            tax_benefits['tax_savings'].append(tax_savings)
            tax_benefits['cumulative_tax_savings'].append(cumulative_savings)
        
        return tax_benefits
    
    def calculate_investment_returns(self, loan: LoanDetails, property_metrics: PropertyMetrics, 
                                   holding_period: int = 5) -> Dict:
        """Calculate comprehensive investment returns including IRR and total return"""
        cash_flows = self.calculate_cash_flow_projections(loan, property_metrics, holding_period)
        equity_buildup = self.calculate_equity_buildup(loan, property_metrics, holding_period)
        tax_benefits = self.calculate_tax_benefits(loan, property_metrics, holding_period)
        
        final_value = equity_buildup['property_values'][-1]
        final_loan_balance = equity_buildup['loan_balances'][-1]
        selling_costs = final_value * 0.06  # 6% selling costs
        net_sale_proceeds = final_value - final_loan_balance - selling_costs
        
        initial_investment = -loan.down_payment_amount
        annual_cash_flows = cash_flows['cash_flows']
        final_cash_flow = annual_cash_flows[-1] + net_sale_proceeds
        
        cf_series = [initial_investment] + annual_cash_flows[:-1] + [final_cash_flow]
        
        try:
            irr = self._calculate_irr(cf_series)
        except:
            irr = 0
        
        total_cash_received = sum(annual_cash_flows) + net_sale_proceeds
        total_return = total_cash_received - loan.down_payment_amount
        total_return_percentage = (total_return / loan.down_payment_amount) * 100
        
        avg_annual_return = (total_return / holding_period / loan.down_payment_amount) * 100
        
        return {
            'irr': irr * 100,  # Convert to percentage
            'total_return': total_return,
            'total_return_percentage': total_return_percentage,
            'average_annual_return': avg_annual_return,
            'net_sale_proceeds': net_sale_proceeds,
            'total_cash_flows': sum(annual_cash_flows),
            'total_tax_savings': tax_benefits['cumulative_tax_savings'][-1],
            'equity_gain': equity_buildup['equity_amounts'][-1] - loan.down_payment_amount
        }
    
    def _calculate_irr(self, cash_flows: List[float], guess: float = 0.1) -> float:
        """Calculate IRR using Newton-Raphson method"""
        def npv(rate, cfs):
            return sum(cf / (1 + rate) ** i for i, cf in enumerate(cfs))
        
        def npv_derivative(rate, cfs):
            return sum(-i * cf / (1 + rate) ** (i + 1) for i, cf in enumerate(cfs))
        
        rate = guess
        for _ in range(100):  # Max iterations
            npv_val = npv(rate, cash_flows)
            if abs(npv_val) < 1e-6:
                return rate
            
            npv_deriv = npv_derivative(rate, cash_flows)
            if abs(npv_deriv) < 1e-10:
                break
            
            rate = rate - npv_val / npv_deriv
        
        return rate
