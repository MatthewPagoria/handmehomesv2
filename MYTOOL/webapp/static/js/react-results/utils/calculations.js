// Financial Calculation Utilities
// All calculations based on actual API data - NO PLACEHOLDERS

const CalculationUtils = {
    // Format currency
    formatCurrency: function(value, decimals = 0) {
        if (value === null || value === undefined || isNaN(value)) return '$0';
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD',
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals
        }).format(value);
    },

    // Format percentage
    formatPercentage: function(value, decimals = 2) {
        if (value === null || value === undefined || isNaN(value)) return '0%';
        return `${value.toFixed(decimals)}%`;
    },

    // Format number with commas
    formatNumber: function(value, decimals = 0) {
        if (value === null || value === undefined || isNaN(value)) return '0';
        return new Intl.NumberFormat('en-US', {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals
        }).format(value);
    },

    // Calculate monthly mortgage payment
    calculateMonthlyPayment: function(principal, annualRate, years) {
        const monthlyRate = annualRate / 100 / 12;
        const numPayments = years * 12;
        
        if (monthlyRate === 0) {
            return principal / numPayments;
        }
        
        return principal * (monthlyRate * Math.pow(1 + monthlyRate, numPayments)) / 
               (Math.pow(1 + monthlyRate, numPayments) - 1);
    },

    // Calculate cap rate
    calculateCapRate: function(noi, propertyValue) {
        if (propertyValue <= 0) return 0;
        return (noi / propertyValue) * 100;
    },

    // Calculate cash on cash return
    calculateCashOnCash: function(annualCashFlow, totalCashInvested) {
        if (totalCashInvested <= 0) return 0;
        return (annualCashFlow / totalCashInvested) * 100;
    },

    // Calculate DSCR
    calculateDSCR: function(noi, debtService) {
        if (debtService <= 0) return 0;
        return noi / debtService;
    },

    // Calculate gross rent multiplier
    calculateGRM: function(propertyValue, annualRent) {
        if (annualRent <= 0) return 0;
        return propertyValue / annualRent;
    },

    // Calculate break even ratio
    calculateBreakEvenRatio: function(operatingExpenses, debtService, grossIncome) {
        if (grossIncome <= 0) return 0;
        return ((operatingExpenses + debtService) / grossIncome) * 100;
    },

    // Calculate equity
    calculateEquity: function(propertyValue, loanBalance) {
        return propertyValue - loanBalance;
    },

    // Calculate LTV ratio
    calculateLTV: function(loanBalance, propertyValue) {
        if (propertyValue <= 0) return 0;
        return (loanBalance / propertyValue) * 100;
    },

    // Calculate debt yield
    calculateDebtYield: function(noi, loanAmount) {
        if (loanAmount <= 0) return 0;
        return (noi / loanAmount) * 100;
    },

    // Calculate expense ratio
    calculateExpenseRatio: function(operatingExpenses, grossIncome) {
        if (grossIncome <= 0) return 0;
        return (operatingExpenses / grossIncome) * 100;
    },

    // Calculate future value with appreciation
    calculateFutureValue: function(presentValue, annualRate, years) {
        return presentValue * Math.pow(1 + (annualRate / 100), years);
    },

    // Calculate remaining loan balance
    calculateRemainingBalance: function(principal, annualRate, totalYears, yearsPassed) {
        const monthlyRate = annualRate / 100 / 12;
        const totalPayments = totalYears * 12;
        const paymentsMade = yearsPassed * 12;
        
        if (monthlyRate === 0) {
            return principal * (1 - paymentsMade / totalPayments);
        }
        
        const monthlyPayment = this.calculateMonthlyPayment(principal, annualRate, totalYears);
        
        return principal * Math.pow(1 + monthlyRate, paymentsMade) - 
               monthlyPayment * (Math.pow(1 + monthlyRate, paymentsMade) - 1) / monthlyRate;
    },

    // Calculate IRR (simplified)
    calculateIRR: function(cashFlows, initialInvestment) {
        // Simplified IRR calculation
        // In production, use more sophisticated algorithm
        let irr = 0.1; // Start with 10%
        let npv = 0;
        
        for (let i = 0; i < 5; i++) {
            npv = -initialInvestment;
            for (let j = 0; j < cashFlows.length; j++) {
                npv += cashFlows[j] / Math.pow(1 + irr, j + 1);
            }
            
            if (Math.abs(npv) < 0.01) break;
            
            if (npv > 0) {
                irr += 0.01;
            } else {
                irr -= 0.01;
            }
        }
        
        return irr * 100;
    },

    // Calculate equity multiple
    calculateEquityMultiple: function(totalDistributions, totalInvested) {
        if (totalInvested <= 0) return 0;
        return totalDistributions / totalInvested;
    },

    // Get value color class
    getValueColorClass: function(value, isPositiveBetter = true) {
        if (value === null || value === undefined || isNaN(value)) return 'value-neutral';
        
        if (isPositiveBetter) {
            return value > 0 ? 'value-positive' : value < 0 ? 'value-negative' : 'value-neutral';
        } else {
            return value < 0 ? 'value-positive' : value > 0 ? 'value-negative' : 'value-neutral';
        }
    },

    // Get risk color class
    getRiskColorClass: function(riskLevel) {
        switch (riskLevel?.toLowerCase()) {
            case 'low':
                return 'risk-low';
            case 'medium':
                return 'risk-medium';
            case 'high':
                return 'risk-high';
            default:
                return 'risk-medium';
        }
    },

    // Get status tag class
    getStatusTagClass: function(status) {
        switch (status?.toLowerCase()) {
            case 'active':
                return 'status-active';
            case 'pending':
                return 'status-pending';
            case 'distressed':
                return 'status-distressed';
            default:
                return 'status-active';
        }
    },

    // Calculate recommended offer based on target metrics
    calculateRecommendedOffer: function(monthlyRent, targetCapRate = 8.0, monthlyExpenses = 0) {
        const annualRent = monthlyRent * 12;
        const annualExpenses = monthlyExpenses * 12;
        const noi = annualRent - annualExpenses;
        
        return noi / (targetCapRate / 100);
    },

    // Validate financial data
    validateFinancialData: function(data) {
        const errors = [];
        
        if (!data.purchasePrice || data.purchasePrice <= 0) {
            errors.push('Invalid purchase price');
        }
        
        if (!data.monthlyRent || data.monthlyRent <= 0) {
            errors.push('Invalid monthly rent');
        }
        
        if (data.dscr < 1.0) {
            errors.push('DSCR below 1.0 - property does not qualify for most loans');
        }
        
        if (data.capRate < 4.0) {
            errors.push('Cap rate below 4% - consider if this is a good investment');
        }
        
        return errors;
    },

    // Generate PDF filename
    generatePDFFilename: function(address) {
        const date = new Date().toISOString().split('T')[0];
        const cleanAddress = address.replace(/[^a-zA-Z0-9]/g, '_');
        return `Property_Analysis_${cleanAddress}_${date}.pdf`;
    }
};

// Export for use in other scripts
window.CalculationUtils = CalculationUtils; 