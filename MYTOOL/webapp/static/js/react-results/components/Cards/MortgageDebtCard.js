// Mortgage & Debt Profile Card Component
window.MortgageDebtCard = function({ mortgageData = {}, calculations = {} }) {
    const { React } = window;
    const { useState } = React;
    const { formatCurrency, formatPercent } = window.CalculationUtils;
    
    // State for expanded sections
    const [isPaymentExpanded, setIsPaymentExpanded] = useState(true);
    const [isLoanExpanded, setIsLoanExpanded] = useState(false);
    
    // Extract mortgage details with defaults
    const loanAmount = mortgageData.loan_amount || (calculations.purchase_price * 0.8) || 0;
    const downPayment = mortgageData.down_payment || (calculations.purchase_price * 0.2) || 0;
    const interestRate = mortgageData.interest_rate || 7.5;
    const loanTerm = mortgageData.loan_term || 30;
    const monthlyPayment = calculations.estimated_monthly_mortgage || mortgageData.monthly_payment || 0;
    
    // Calculate additional loan metrics
    const totalPayments = loanTerm * 12;
    const totalInterest = (monthlyPayment * totalPayments) - loanAmount;
    const ltv = calculations.purchase_price ? (loanAmount / calculations.purchase_price) * 100 : 0;
    
    // Payment breakdown from calculations
    const paymentBreakdown = calculations.expense_breakdown || {};
    
    // Debt service metrics
    const annualDebtService = monthlyPayment * 12;
    const dscrRatio = calculations.dscr_ratio || 0;
    const noi = calculations.dscr_ratio ? annualDebtService * calculations.dscr_ratio : 0;
    
    return React.createElement('div', {
        className: 'bg-white rounded-xl shadow-sm p-6'
    }, [
        // Header
        React.createElement('div', {
            key: 'header',
            className: 'flex items-center justify-between mb-6'
        }, [
            React.createElement('div', {
                key: 'title-section',
                className: 'flex items-center gap-3'
            }, [
                React.createElement('div', {
                    key: 'icon',
                    className: 'w-10 h-10 bg-indigo-100 rounded-lg flex items-center justify-center'
                }, React.createElement('svg', {
                    className: 'w-6 h-6 text-indigo-600',
                    fill: 'none',
                    stroke: 'currentColor',
                    viewBox: '0 0 24 24'
                }, React.createElement('path', {
                    strokeLinecap: 'round',
                    strokeLinejoin: 'round',
                    strokeWidth: 2,
                    d: 'M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z'
                }))),
                React.createElement('h2', {
                    key: 'title',
                    className: 'text-xl font-semibold text-gray-900'
                }, 'Mortgage & Debt Profile')
            ]),
            React.createElement('span', {
                key: 'ltv-badge',
                className: ltv > 80 ? 'px-3 py-1 bg-yellow-100 text-yellow-800 text-sm font-medium rounded-full' :
                          'px-3 py-1 bg-green-100 text-green-800 text-sm font-medium rounded-full'
            }, `${ltv.toFixed(1)}% LTV`)
        ]),
        
        // Loan Overview Grid
        React.createElement('div', {
            key: 'loan-overview',
            className: 'grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6'
        }, [
            React.createElement('div', {
                key: 'loan-amount',
                className: 'p-4 bg-gray-50 rounded-lg'
            }, [
                React.createElement('p', {
                    key: 'label',
                    className: 'text-sm text-gray-600 mb-1'
                }, 'Loan Amount'),
                React.createElement('p', {
                    key: 'value',
                    className: 'text-xl font-semibold text-gray-900'
                }, formatCurrency(loanAmount))
            ]),
            React.createElement('div', {
                key: 'down-payment',
                className: 'p-4 bg-gray-50 rounded-lg'
            }, [
                React.createElement('p', {
                    key: 'label',
                    className: 'text-sm text-gray-600 mb-1'
                }, 'Down Payment'),
                React.createElement('p', {
                    key: 'value',
                    className: 'text-xl font-semibold text-gray-900'
                }, formatCurrency(downPayment))
            ]),
            React.createElement('div', {
                key: 'interest-rate',
                className: 'p-4 bg-gray-50 rounded-lg'
            }, [
                React.createElement('p', {
                    key: 'label',
                    className: 'text-sm text-gray-600 mb-1'
                }, 'Interest Rate'),
                React.createElement('p', {
                    key: 'value',
                    className: 'text-xl font-semibold text-gray-900'
                }, `${interestRate.toFixed(2)}%`)
            ]),
            React.createElement('div', {
                key: 'loan-term',
                className: 'p-4 bg-gray-50 rounded-lg'
            }, [
                React.createElement('p', {
                    key: 'label',
                    className: 'text-sm text-gray-600 mb-1'
                }, 'Loan Term'),
                React.createElement('p', {
                    key: 'value',
                    className: 'text-xl font-semibold text-gray-900'
                }, `${loanTerm} Years`)
            ])
        ]),
        
        // Monthly Payment Section
        React.createElement('div', {
            key: 'payment-section',
            className: 'border-t pt-6'
        }, [
            React.createElement('div', {
                key: 'payment-header',
                className: 'flex items-center justify-between mb-4 cursor-pointer',
                onClick: () => setIsPaymentExpanded(!isPaymentExpanded)
            }, [
                React.createElement('h3', {
                    key: 'title',
                    className: 'text-lg font-semibold text-gray-900'
                }, 'Monthly Payment Breakdown'),
                React.createElement('svg', {
                    key: 'chevron',
                    className: `w-5 h-5 text-gray-600 transform transition-transform ${isPaymentExpanded ? 'rotate-180' : ''}`,
                    fill: 'none',
                    stroke: 'currentColor',
                    viewBox: '0 0 24 24'
                }, React.createElement('path', {
                    strokeLinecap: 'round',
                    strokeLinejoin: 'round',
                    strokeWidth: 2,
                    d: 'M19 9l-7 7-7-7'
                }))
            ]),
            
            isPaymentExpanded && React.createElement('div', {
                key: 'payment-content',
                className: 'space-y-3'
            }, [
                // Total Monthly Payment
                React.createElement('div', {
                    key: 'total-payment',
                    className: 'flex items-center justify-between p-3 bg-indigo-50 rounded-lg'
                }, [
                    React.createElement('span', {
                        key: 'label',
                        className: 'font-medium text-indigo-900'
                    }, 'Total Monthly Payment'),
                    React.createElement('span', {
                        key: 'value',
                        className: 'text-xl font-bold text-indigo-900'
                    }, formatCurrency(monthlyPayment))
                ]),
                
                // Payment Components
                ...(paymentBreakdown['Mortgage Payment'] ? [
                    React.createElement('div', {
                        key: 'mortgage-component',
                        className: 'flex items-center justify-between px-3 py-2'
                    }, [
                        React.createElement('span', {
                            key: 'label',
                            className: 'text-gray-700'
                        }, 'Principal & Interest'),
                        React.createElement('span', {
                            key: 'value',
                            className: 'font-medium text-gray-900'
                        }, formatCurrency(parseFloat(paymentBreakdown['Mortgage Payment']) || monthlyPayment))
                    ])
                ] : []),
                
                ...(paymentBreakdown['Property Taxes (1.1% annual)'] ? [
                    React.createElement('div', {
                        key: 'tax-component',
                        className: 'flex items-center justify-between px-3 py-2'
                    }, [
                        React.createElement('span', {
                            key: 'label',
                            className: 'text-gray-700'
                        }, 'Property Taxes'),
                        React.createElement('span', {
                            key: 'value',
                            className: 'font-medium text-gray-900'
                        }, formatCurrency(parseFloat(paymentBreakdown['Property Taxes (1.1% annual)']) || 0))
                    ])
                ] : []),
                
                ...(paymentBreakdown['Insurance'] ? [
                    React.createElement('div', {
                        key: 'insurance-component',
                        className: 'flex items-center justify-between px-3 py-2'
                    }, [
                        React.createElement('span', {
                            key: 'label',
                            className: 'text-gray-700'
                        }, 'Insurance'),
                        React.createElement('span', {
                            key: 'value',
                            className: 'font-medium text-gray-900'
                        }, formatCurrency(parseFloat(paymentBreakdown['Insurance']) || 0))
                    ])
                ] : [])
            ])
        ]),
        
        // Debt Service Coverage
        React.createElement('div', {
            key: 'dscr-section',
            className: 'border-t pt-6 mt-6'
        }, [
            React.createElement('h3', {
                key: 'title',
                className: 'text-lg font-semibold text-gray-900 mb-4'
            }, 'Debt Service Coverage'),
            
            React.createElement('div', {
                key: 'dscr-grid',
                className: 'grid grid-cols-1 lg:grid-cols-3 gap-4'
            }, [
                React.createElement('div', {
                    key: 'dscr-ratio',
                    className: 'p-4 bg-gray-50 rounded-lg text-center'
                }, [
                    React.createElement('p', {
                        key: 'label',
                        className: 'text-sm text-gray-600 mb-2'
                    }, 'DSCR Ratio'),
                    React.createElement('p', {
                        key: 'value',
                        className: dscrRatio >= 1.25 ? 'text-2xl font-bold text-green-600' :
                                  dscrRatio >= 1.0 ? 'text-2xl font-bold text-yellow-600' :
                                  'text-2xl font-bold text-red-600'
                    }, dscrRatio.toFixed(2)),
                    React.createElement('p', {
                        key: 'status',
                        className: 'text-xs mt-1 ' + (
                            dscrRatio >= 1.25 ? 'text-green-600' :
                            dscrRatio >= 1.0 ? 'text-yellow-600' :
                            'text-red-600'
                        )
                    }, dscrRatio >= 1.25 ? 'Qualifies for DSCR Loan' :
                       dscrRatio >= 1.0 ? 'Marginal' :
                       'Does Not Qualify')
                ]),
                
                React.createElement('div', {
                    key: 'annual-noi',
                    className: 'p-4 bg-gray-50 rounded-lg text-center'
                }, [
                    React.createElement('p', {
                        key: 'label',
                        className: 'text-sm text-gray-600 mb-2'
                    }, 'Annual NOI'),
                    React.createElement('p', {
                        key: 'value',
                        className: 'text-2xl font-bold text-gray-900'
                    }, formatCurrency(noi))
                ]),
                
                React.createElement('div', {
                    key: 'annual-debt',
                    className: 'p-4 bg-gray-50 rounded-lg text-center'
                }, [
                    React.createElement('p', {
                        key: 'label',
                        className: 'text-sm text-gray-600 mb-2'
                    }, 'Annual Debt Service'),
                    React.createElement('p', {
                        key: 'value',
                        className: 'text-2xl font-bold text-gray-900'
                    }, formatCurrency(annualDebtService))
                ])
            ])
        ]),
        
        // Loan Details (Collapsible)
        React.createElement('div', {
            key: 'loan-details',
            className: 'border-t pt-6 mt-6'
        }, [
            React.createElement('div', {
                key: 'details-header',
                className: 'flex items-center justify-between mb-4 cursor-pointer',
                onClick: () => setIsLoanExpanded(!isLoanExpanded)
            }, [
                React.createElement('h3', {
                    key: 'title',
                    className: 'text-lg font-semibold text-gray-900'
                }, 'Loan Lifetime Details'),
                React.createElement('svg', {
                    key: 'chevron',
                    className: `w-5 h-5 text-gray-600 transform transition-transform ${isLoanExpanded ? 'rotate-180' : ''}`,
                    fill: 'none',
                    stroke: 'currentColor',
                    viewBox: '0 0 24 24'
                }, React.createElement('path', {
                    strokeLinecap: 'round',
                    strokeLinejoin: 'round',
                    strokeWidth: 2,
                    d: 'M19 9l-7 7-7-7'
                }))
            ]),
            
            isLoanExpanded && React.createElement('div', {
                key: 'details-content',
                className: 'grid grid-cols-1 lg:grid-cols-3 gap-4'
            }, [
                React.createElement('div', {
                    key: 'total-payments',
                    className: 'p-4 bg-gray-50 rounded-lg'
                }, [
                    React.createElement('p', {
                        key: 'label',
                        className: 'text-sm text-gray-600 mb-1'
                    }, 'Total of Payments'),
                    React.createElement('p', {
                        key: 'value',
                        className: 'text-xl font-semibold text-gray-900'
                    }, formatCurrency(monthlyPayment * totalPayments))
                ]),
                React.createElement('div', {
                    key: 'total-interest',
                    className: 'p-4 bg-gray-50 rounded-lg'
                }, [
                    React.createElement('p', {
                        key: 'label',
                        className: 'text-sm text-gray-600 mb-1'
                    }, 'Total Interest Paid'),
                    React.createElement('p', {
                        key: 'value',
                        className: 'text-xl font-semibold text-gray-900'
                    }, formatCurrency(totalInterest))
                ]),
                React.createElement('div', {
                    key: 'interest-percent',
                    className: 'p-4 bg-gray-50 rounded-lg'
                }, [
                    React.createElement('p', {
                        key: 'label',
                        className: 'text-sm text-gray-600 mb-1'
                    }, 'Interest as % of Loan'),
                    React.createElement('p', {
                        key: 'value',
                        className: 'text-xl font-semibold text-gray-900'
                    }, formatPercent(loanAmount > 0 ? totalInterest / loanAmount : 0))
                ])
            ])
        ])
    ]);
}; 