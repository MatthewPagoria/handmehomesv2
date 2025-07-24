// AdvancedMetricsCard Component - Advanced investment metrics dashboard
const AdvancedMetricsCard = ({ advancedMetrics }) => {
    const { createElement: h } = React;

    // Define metric groups
    const metricGroups = [
        {
            title: 'Return Metrics',
            metrics: [
                { 
                    label: 'Cap Rate', 
                    value: advancedMetrics.capRate,
                    format: 'percentage',
                    target: 8.0,
                    description: 'Net Operating Income / Property Value'
                },
                { 
                    label: 'Cash-on-Cash', 
                    value: advancedMetrics.cashOnCashReturn,
                    format: 'percentage',
                    target: 10.0,
                    description: 'Annual Cash Flow / Cash Invested'
                },
                { 
                    label: 'IRR', 
                    value: advancedMetrics.irr,
                    format: 'percentage',
                    target: 15.0,
                    description: 'Internal Rate of Return'
                }
            ]
        },
        {
            title: 'Risk Metrics',
            metrics: [
                { 
                    label: 'DSCR', 
                    value: advancedMetrics.dscr,
                    format: 'number',
                    target: 1.25,
                    description: 'Debt Service Coverage Ratio',
                    reverseColor: false
                },
                { 
                    label: 'Break-Even', 
                    value: advancedMetrics.breakEvenRatio,
                    format: 'percentage',
                    target: 85.0,
                    description: 'Operating Expenses + Debt / Gross Income',
                    reverseColor: true
                },
                { 
                    label: 'Debt Yield', 
                    value: advancedMetrics.debtYield,
                    format: 'percentage',
                    target: 10.0,
                    description: 'NOI / Loan Amount'
                }
            ]
        },
        {
            title: 'Value Metrics',
            metrics: [
                { 
                    label: 'GRM', 
                    value: advancedMetrics.grossRentMultiplier,
                    format: 'number',
                    target: 10.0,
                    description: 'Price / Annual Rent',
                    reverseColor: true
                },
                { 
                    label: 'Rent/Value', 
                    value: advancedMetrics.rentToValue,
                    format: 'percentage',
                    target: 1.0,
                    description: 'Monthly Rent / Property Value %'
                },
                { 
                    label: 'Equity Multiple', 
                    value: advancedMetrics.equityMultiple,
                    format: 'multiplier',
                    target: 2.0,
                    description: 'Total Return / Investment'
                }
            ]
        },
        {
            title: 'Operating Metrics',
            metrics: [
                { 
                    label: 'Expense Ratio', 
                    value: advancedMetrics.expenseRatio,
                    format: 'percentage',
                    target: 40.0,
                    description: 'Operating Expenses / Gross Income',
                    reverseColor: true
                },
                { 
                    label: 'Vacancy Rate', 
                    value: advancedMetrics.vacancyRate,
                    format: 'percentage',
                    target: 5.0,
                    description: 'Assumed Vacancy %',
                    reverseColor: true
                },
                { 
                    label: 'Mgmt Fee', 
                    value: advancedMetrics.managementFee,
                    format: 'percentage',
                    target: 0.0,
                    description: 'Property Management %',
                    reverseColor: true
                }
            ]
        }
    ];

    // Format value based on type
    const formatValue = (value, format) => {
        switch (format) {
            case 'percentage':
                return window.CalculationUtils.formatPercentage(value);
            case 'multiplier':
                return `${value.toFixed(2)}x`;
            case 'number':
            default:
                return value.toFixed(2);
        }
    };

    // Get performance indicator
    const getPerformance = (value, target, reverseColor = false) => {
        const ratio = value / target;
        if (reverseColor) {
            if (ratio <= 0.9) return { color: 'text-green-600', icon: 'fa-check-circle' };
            if (ratio <= 1.1) return { color: 'text-amber-600', icon: 'fa-exclamation-circle' };
            return { color: 'text-red-600', icon: 'fa-times-circle' };
        } else {
            if (ratio >= 1.1) return { color: 'text-green-600', icon: 'fa-check-circle' };
            if (ratio >= 0.9) return { color: 'text-amber-600', icon: 'fa-exclamation-circle' };
            return { color: 'text-red-600', icon: 'fa-times-circle' };
        }
    };

    return h('div', { className: 'investment-card' },
        h('div', { className: 'card-header' },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-tachometer-alt card-icon' }),
                'Advanced Metrics Dashboard'
            )
        ),
        h('div', { className: 'card-body' },
            h('div', { className: 'space-y-6' },
                metricGroups.map((group, groupIndex) =>
                    h('div', { key: groupIndex },
                        h('h4', { className: 'text-sm font-semibold text-gray-700 mb-3' }, group.title),
                        h('div', { className: 'grid grid-cols-3 gap-3' },
                            group.metrics.map((metric, index) => {
                                const performance = getPerformance(
                                    metric.value, 
                                    metric.target, 
                                    metric.reverseColor
                                );
                                
                                return h('div', {
                                    key: index,
                                    className: 'relative group cursor-help'
                                },
                                    h('div', { 
                                        className: 'p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors'
                                    },
                                        h('div', { className: 'flex items-center justify-between mb-1' },
                                            h('span', { className: 'text-xs text-gray-600' }, metric.label),
                                            h('i', { 
                                                className: `fas ${performance.icon} text-xs ${performance.color}` 
                                            })
                                        ),
                                        h('div', { 
                                            className: `text-lg font-bold ${performance.color}` 
                                        }, formatValue(metric.value, metric.format)),
                                        h('div', { className: 'text-xs text-gray-500' }, 
                                            `Target: ${formatValue(metric.target, metric.format)}`
                                        )
                                    ),
                                    // Tooltip
                                    h('div', { 
                                        className: 'absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 px-3 py-2 bg-gray-900 text-white text-xs rounded-lg opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none whitespace-nowrap z-10'
                                    },
                                        metric.description,
                                        h('div', { 
                                            className: 'absolute top-full left-1/2 transform -translate-x-1/2 -mt-1 w-0 h-0 border-l-4 border-l-transparent border-r-4 border-r-transparent border-t-4 border-t-gray-900'
                                        })
                                    )
                                );
                            })
                        )
                    )
                )
            ),

            // Summary Performance Score
            h('div', { className: 'mt-6 pt-6 border-t' },
                h('div', { className: 'text-center' },
                    h('h4', { className: 'text-sm font-semibold text-gray-700 mb-2' }, 
                        'Overall Investment Score'
                    ),
                    h('div', { className: 'flex items-center justify-center gap-2' },
                        [1, 2, 3, 4, 5].map(star => {
                            const score = calculateOverallScore(advancedMetrics);
                            const filled = score >= star;
                            return h('i', {
                                key: star,
                                className: `fas fa-star text-2xl ${
                                    filled ? 'text-amber-400' : 'text-gray-300'
                                }`
                            });
                        })
                    ),
                    h('p', { className: 'text-xs text-gray-600 mt-2' },
                        'Based on comparison to target metrics'
                    )
                )
            )
        )
    );
};

// Add scoring method
function calculateOverallScore(metrics) {
    let score = 0;
    
    // Cap Rate (weight: 20%)
    if (metrics.capRate >= 8) score += 1;
    else if (metrics.capRate >= 6) score += 0.5;
    
    // Cash-on-Cash (weight: 20%)
    if (metrics.cashOnCashReturn >= 10) score += 1;
    else if (metrics.cashOnCashReturn >= 8) score += 0.5;
    
    // DSCR (weight: 20%)
    if (metrics.dscr >= 1.25) score += 1;
    else if (metrics.dscr >= 1.0) score += 0.5;
    
    // Break-Even (weight: 20%)
    if (metrics.breakEvenRatio <= 85) score += 1;
    else if (metrics.breakEvenRatio <= 90) score += 0.5;
    
    // GRM (weight: 20%)
    if (metrics.grossRentMultiplier <= 10) score += 1;
    else if (metrics.grossRentMultiplier <= 12) score += 0.5;
    
    return score;
}

// Export
window.AdvancedMetricsCard = AdvancedMetricsCard; 