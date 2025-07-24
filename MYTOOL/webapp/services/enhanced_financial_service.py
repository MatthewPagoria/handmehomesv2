"""
Enhanced Financial Calculator Service

Provides a robust, cached, and validated financial calculation service that integrates
with the core infrastructure components.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta
import math

# Import core infrastructure
from .core.state_manager import state_manager, StateType
from .core.cache_manager import cache_manager, cached, CacheLevel
from .core.logger_factory import get_logger, get_performance_logger, get_error_tracker, log_operation, LogContext
from .core.resilience_manager import resilience_manager, resilient, retry, RetryConfig
from .core.performance_monitor import monitor_performance
from .core.service_registry import register_service

# Import existing financial calculator
from .financial_calculator import EnhancedFinancialCalculator


@register_service("enhanced_financial", config={
    "cache_ttl": 7200,
    "validation_enabled": True,
    "precision": 2
})
class EnhancedFinancialService:
    """
    Enhanced financial calculator service with infrastructure integration.
    
    Features:
    - Multi-layer caching for calculations
    - Input validation and sanitization
    - Performance monitoring
    - Structured logging
    - State management for calculation results
    - Error handling and recovery
    """
    
    def __init__(self, cache_ttl: int = 7200, validation_enabled: bool = True, precision: int = 2):
        self.cache_ttl = cache_ttl
        self.validation_enabled = validation_enabled
        self.precision = precision
        
        # Initialize infrastructure components
        self.logger = get_logger("enhanced_financial")
        self.perf_logger = get_performance_logger("enhanced_financial")
        self.error_tracker = get_error_tracker("enhanced_financial")
        
        # Initialize financial calculator
        self.calculator = EnhancedFinancialCalculator()
        
        # Setup retry handler for complex calculations
        self._setup_resilience_patterns()
        
        self.logger.info("Enhanced financial service initialized")
    
    @monitor_performance("calculate_mortgage")
    @cached(ttl=3600, levels=[CacheLevel.MEMORY])
    # @resilient("mortgage_calculation", retry_handler="financial_calculations")
    def calculate_mortgage(self, principal: float, annual_rate: float, years: int,
                          context: Optional[LogContext] = None) -> Dict[str, Any]:
        """
        Calculate mortgage payment with enhanced validation and caching.
        
        Args:
            principal: Loan principal amount
            annual_rate: Annual interest rate (percentage)
            years: Loan term in years
            context: Logging context
            
        Returns:
            Dictionary with mortgage calculation results
        """
        with log_operation("calculate_mortgage", "enhanced_financial", context):
            # Validate inputs
            if self.validation_enabled:
                self._validate_mortgage_inputs(principal, annual_rate, years)
            
            self.logger.info(f"Calculating mortgage: ${principal:,.2f} at {annual_rate}% for {years} years")
            
            try:
                # Calculate using existing calculator
                monthly_rate = annual_rate / 100 / 12
                total_payments = years * 12
                
                if monthly_rate == 0:
                    monthly_payment = principal / total_payments
                else:
                    monthly_payment = principal * (monthly_rate * (1 + monthly_rate) ** total_payments) / ((1 + monthly_rate) ** total_payments - 1)
                
                total_payment = monthly_payment * total_payments
                total_interest = total_payment - principal
                
                result = {
                    'monthly_payment': round(monthly_payment, self.precision),
                    'total_payment': round(total_payment, self.precision),
                    'total_interest': round(total_interest, self.precision),
                    'principal': principal,
                    'annual_rate': annual_rate,
                    'years': years,
                    'monthly_rate': monthly_rate,
                    'total_payments': total_payments
                }
                
                # Store calculation result
                self._store_calculation_result("mortgage", result, context)
                
                return result
                
            except Exception as e:
                self.error_tracker.track_error(e, context)
                self.logger.error(f"Mortgage calculation failed: {e}")
                raise
    
    @monitor_performance("calculate_roi")
    @cached(ttl=1800, levels=[CacheLevel.MEMORY])
    def calculate_roi(self, purchase_price: float, monthly_rent: float, monthly_expenses: float,
                     down_payment: float, context: Optional[LogContext] = None) -> Dict[str, Any]:
        """
        Calculate ROI metrics for real estate investment.
        
        Args:
            purchase_price: Property purchase price
            monthly_rent: Monthly rental income
            monthly_expenses: Monthly expenses
            down_payment: Down payment amount
            context: Logging context
            
        Returns:
            Dictionary with ROI calculation results
        """
        with log_operation("calculate_roi", "enhanced_financial", context):
            # Validate inputs
            if self.validation_enabled:
                self._validate_roi_inputs(purchase_price, monthly_rent, monthly_expenses, down_payment)
            
            self.logger.info(f"Calculating ROI: ${purchase_price:,.2f} property, ${monthly_rent}/month rent")
            
            try:
                # Calculate ROI metrics
                annual_rent = monthly_rent * 12
                annual_expenses = monthly_expenses * 12
                net_income = annual_rent - annual_expenses
                
                # Cash on cash return
                cash_on_cash = (net_income / down_payment) * 100 if down_payment > 0 else 0
                
                # Cap rate
                cap_rate = (net_income / purchase_price) * 100 if purchase_price > 0 else 0
                
                # Gross rent multiplier
                grm = purchase_price / annual_rent if annual_rent > 0 else 0
                
                # 1% rule
                one_percent_rule = (monthly_rent / purchase_price) * 100 if purchase_price > 0 else 0
                
                result = {
                    'annual_rent': round(annual_rent, self.precision),
                    'annual_expenses': round(annual_expenses, self.precision),
                    'net_income': round(net_income, self.precision),
                    'cash_on_cash_return': round(cash_on_cash, self.precision),
                    'cap_rate': round(cap_rate, self.precision),
                    'gross_rent_multiplier': round(grm, self.precision),
                    'one_percent_rule': round(one_percent_rule, self.precision),
                    'purchase_price': purchase_price,
                    'down_payment': down_payment
                }
                
                # Store calculation result
                self._store_calculation_result("roi", result, context)
                
                return result
                
            except Exception as e:
                self.error_tracker.track_error(e, context)
                self.logger.error(f"ROI calculation failed: {e}")
                raise
    
    @monitor_performance("calculate_dscr")
    @cached(ttl=1800, levels=[CacheLevel.MEMORY])
    def calculate_dscr(self, monthly_rent: float, monthly_expenses: float, monthly_debt_service: float,
                      context: Optional[LogContext] = None) -> Dict[str, Any]:
        """
        Calculate Debt Service Coverage Ratio (DSCR).
        
        Args:
            monthly_rent: Monthly rental income
            monthly_expenses: Monthly expenses (excluding debt service)
            monthly_debt_service: Monthly debt service payment
            context: Logging context
            
        Returns:
            Dictionary with DSCR calculation results
        """
        with log_operation("calculate_dscr", "enhanced_financial", context):
            # Validate inputs
            if self.validation_enabled:
                self._validate_dscr_inputs(monthly_rent, monthly_expenses, monthly_debt_service)
            
            self.logger.info(f"Calculating DSCR: ${monthly_rent}/month rent, ${monthly_debt_service}/month debt")
            
            try:
                # Calculate DSCR
                net_operating_income = monthly_rent - monthly_expenses
                dscr = net_operating_income / monthly_debt_service if monthly_debt_service > 0 else float('inf')
                
                # Determine risk level
                if dscr >= 1.25:
                    risk_level = "Low"
                elif dscr >= 1.0:
                    risk_level = "Medium"
                else:
                    risk_level = "High"
                
                result = {
                    'net_operating_income': round(net_operating_income, self.precision),
                    'monthly_debt_service': monthly_debt_service,
                    'dscr': round(dscr, 3),
                    'risk_level': risk_level,
                    'monthly_rent': monthly_rent,
                    'monthly_expenses': monthly_expenses
                }
                
                # Store calculation result
                self._store_calculation_result("dscr", result, context)
                
                return result
                
            except Exception as e:
                self.error_tracker.track_error(e, context)
                self.logger.error(f"DSCR calculation failed: {e}")
                raise
    
    @monitor_performance("calculate_future_projections")
    @cached(ttl=3600, levels=[CacheLevel.MEMORY, CacheLevel.DISK])
    def calculate_future_projections(self, current_value: float, current_rent: float,
                                   appreciation_rate: float, rent_growth_rate: float,
                                   years: int = 30, context: Optional[LogContext] = None) -> Dict[str, Any]:
        """
        Calculate future property value and rent projections.
        
        Args:
            current_value: Current property value
            current_rent: Current monthly rent
            appreciation_rate: Annual property appreciation rate (percentage)
            rent_growth_rate: Annual rent growth rate (percentage)
            years: Number of years to project
            context: Logging context
            
        Returns:
            Dictionary with future projections
        """
        with log_operation("calculate_future_projections", "enhanced_financial", context):
            # Validate inputs
            if self.validation_enabled:
                self._validate_projection_inputs(current_value, current_rent, appreciation_rate, rent_growth_rate, years)
            
            self.logger.info(f"Calculating projections: {years} years, {appreciation_rate}% appreciation, {rent_growth_rate}% rent growth")
            
            try:
                # Calculate projections
                years_data = list(range(years + 1))
                property_values = []
                rent_values = []
                
                for year in years_data:
                    property_value = current_value * ((1 + appreciation_rate / 100) ** year)
                    rent_value = current_rent * ((1 + rent_growth_rate / 100) ** year)
                    
                    property_values.append(round(property_value, self.precision))
                    rent_values.append(round(rent_value, self.precision))
                
                result = {
                    'years_data': years_data,
                    'property_values': property_values,
                    'rent_values': rent_values,
                    'current_value': current_value,
                    'current_rent': current_rent,
                    'appreciation_rate': appreciation_rate,
                    'rent_growth_rate': rent_growth_rate,
                    'projection_years': years,
                    'final_property_value': property_values[-1],
                    'final_rent': rent_values[-1]
                }
                
                # Store calculation result
                self._store_calculation_result("future_projections", result, context)
                
                return result
                
            except Exception as e:
                self.error_tracker.track_error(e, context)
                self.logger.error(f"Future projections calculation failed: {e}")
                raise
    
    def _validate_mortgage_inputs(self, principal: float, annual_rate: float, years: int):
        """Validate mortgage calculation inputs"""
        if principal <= 0:
            raise ValueError("Principal must be positive")
        if annual_rate < 0 or annual_rate > 100:
            raise ValueError("Annual rate must be between 0 and 100")
        if years <= 0 or years > 50:
            raise ValueError("Years must be between 1 and 50")
    
    def _validate_roi_inputs(self, purchase_price: float, monthly_rent: float, monthly_expenses: float, down_payment: float):
        """Validate ROI calculation inputs"""
        if purchase_price <= 0:
            raise ValueError("Purchase price must be positive")
        if monthly_rent < 0:
            raise ValueError("Monthly rent cannot be negative")
        if monthly_expenses < 0:
            raise ValueError("Monthly expenses cannot be negative")
        if down_payment < 0 or down_payment > purchase_price:
            raise ValueError("Down payment must be between 0 and purchase price")
    
    def _validate_dscr_inputs(self, monthly_rent: float, monthly_expenses: float, monthly_debt_service: float):
        """Validate DSCR calculation inputs"""
        if monthly_rent < 0:
            raise ValueError("Monthly rent cannot be negative")
        if monthly_expenses < 0:
            raise ValueError("Monthly expenses cannot be negative")
        if monthly_debt_service <= 0:
            raise ValueError("Monthly debt service must be positive")
    
    def _validate_projection_inputs(self, current_value: float, current_rent: float,
                                  appreciation_rate: float, rent_growth_rate: float, years: int):
        """Validate projection calculation inputs"""
        if current_value <= 0:
            raise ValueError("Current value must be positive")
        if current_rent < 0:
            raise ValueError("Current rent cannot be negative")
        if appreciation_rate < -50 or appreciation_rate > 50:
            raise ValueError("Appreciation rate must be between -50 and 50")
        if rent_growth_rate < -50 or rent_growth_rate > 50:
            raise ValueError("Rent growth rate must be between -50 and 50")
        if years <= 0 or years > 100:
            raise ValueError("Years must be between 1 and 100")
    
    def _store_calculation_result(self, calculation_type: str, result: Dict[str, Any], context: Optional[LogContext] = None):
        """Store calculation result in state manager"""
        try:
            state_key = f"financial_calc_{calculation_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            state_manager.set_state(
                StateType.ANALYSIS_RESULT,
                result,
                state_key,
                ttl_seconds=self.cache_ttl,
                metadata={
                    'calculation_type': calculation_type,
                    'calculated_at': datetime.now().isoformat(),
                    'context': asdict(context) if context else {}
                }
            )
            self.logger.debug(f"Stored {calculation_type} calculation result")
        except Exception as e:
            self.logger.error(f"Failed to store calculation result: {e}")
    
    def get_service_stats(self) -> Dict[str, Any]:
        """Get service statistics"""
        return {
            'service': 'enhanced_financial',
            'cache_stats': cache_manager.get_stats(),
            'state_stats': state_manager.get_stats(),
            'performance_stats': self.perf_logger.get_metrics()
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check"""
        try:
            # Test basic functionality
            test_result = self.calculate_mortgage(300000, 4.5, 30)
            
            return {
                'status': 'healthy',
                'service': 'enhanced_financial',
                'test_result': 'success' if test_result else 'failed',
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'service': 'enhanced_financial',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def _setup_resilience_patterns(self):
        """Setup retry handlers for complex calculations"""
        # Disable retry handlers for now
        pass
        # retry_config = RetryConfig(
        #     max_attempts=self.max_retries,
        #     base_delay=1.0,
        #     max_delay=30.0,
        #     exponential_base=2.0,
        #     jitter=True
        # )
        # resilience_manager.add_retry_handler("financial_calculations", retry_config)


# Global enhanced financial service instance
enhanced_financial_service = EnhancedFinancialService() 