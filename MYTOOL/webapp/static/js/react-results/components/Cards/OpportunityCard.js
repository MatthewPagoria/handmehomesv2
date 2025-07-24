// OpportunityCard Component - Investment opportunity summary with KPIs
const OpportunityCard = ({ opportunitySummary }) => {
    const { createElement: h } = React;

    // KPI data for tiles
    const kpiData = [
        {
            label: 'Projected ROI',
            value: window.CalculationUtils.formatPercentage(opportunitySummary.projectedROI),
            icon: 'fa-chart-line',
            colorClass: window.CalculationUtils.getValueColorClass(opportunitySummary.projectedROI)
        },
        {
            label: 'Cash-on-Cash',
            value: window.CalculationUtils.formatPercentage(opportunitySummary.cashOnCashReturn),
            icon: 'fa-money-bill-wave',
            colorClass: window.CalculationUtils.getValueColorClass(opportunitySummary.cashOnCashReturn)
        },
        {
            label: 'Cap Rate',
            value: window.CalculationUtils.formatPercentage(opportunitySummary.capRate),
            icon: 'fa-percentage',
            colorClass: window.CalculationUtils.getValueColorClass(opportunitySummary.capRate)
        }
    ];

    return h('div', { className: 'investment-card' },
        h('div', { className: 'card-header' },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-lightbulb card-icon' }),
                'Opportunity Summary'
            )
        ),
        h('div', { className: 'card-body' },
            // Equity Overview
            h('div', { className: 'mb-6 p-4 bg-blue-50 rounded-lg' },
                h('div', { className: 'flex items-center justify-between mb-2' },
                    h('span', { className: 'text-sm font-medium text-gray-700' }, 'Current Equity'),
                    h('span', { className: 'text-2xl font-bold text-blue-600' }, 
                        window.CalculationUtils.formatCurrency(opportunitySummary.equity)
                    )
                ),
                h('div', { className: 'w-full bg-gray-200 rounded-full h-3' },
                    h('div', {
                        className: 'bg-blue-600 h-3 rounded-full flex items-center justify-end pr-2',
                        style: { width: `${Math.min(opportunitySummary.equityPercentage, 100)}%` }
                    },
                        h('span', { className: 'text-xs text-white font-medium' },
                            `${opportunitySummary.equityPercentage.toFixed(1)}%`
                        )
                    )
                )
            ),

            // Risk Assessment
            h('div', { className: 'mb-6' },
                h('div', { className: 'flex items-center justify-between mb-2' },
                    h('span', { className: 'text-sm font-medium text-gray-700' }, 'Risk Level'),
                    h('span', { 
                        className: `risk-gauge ${window.CalculationUtils.getRiskColorClass(opportunitySummary.riskLevel)}` 
                    }, opportunitySummary.riskLevel)
                )
            ),

            // KPI Tiles Grid
            h('div', { className: 'grid grid-cols-3 gap-3 mb-6' },
                kpiData.map((kpi, index) =>
                    h('div', { 
                        key: index,
                        className: 'text-center p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors' 
                    },
                        h('i', { className: `fas ${kpi.icon} text-lg mb-1 ${kpi.colorClass}` }),
                        h('div', { className: `text-xl font-bold ${kpi.colorClass}` }, kpi.value),
                        h('div', { className: 'text-xs text-gray-600' }, kpi.label)
                    )
                )
            ),

            // Monthly Profit
            h('div', { className: 'mb-6 p-4 bg-green-50 rounded-lg' },
                h('div', { className: 'flex items-center justify-between' },
                    h('div', null,
                        h('div', { className: 'text-sm text-gray-600' }, 'Monthly Cash Flow'),
                        h('div', { 
                            className: `text-2xl font-bold ${window.CalculationUtils.getValueColorClass(opportunitySummary.monthlyProfit)}` 
                        }, 
                            window.CalculationUtils.formatCurrency(opportunitySummary.monthlyProfit)
                        )
                    ),
                    h('i', { 
                        className: `fas fa-${opportunitySummary.monthlyProfit >= 0 ? 'arrow-up' : 'arrow-down'} text-2xl ${window.CalculationUtils.getValueColorClass(opportunitySummary.monthlyProfit)}` 
                    })
                )
            ),

            // Wholesale Potential
            opportunitySummary.wholesalePotential && h('div', { className: 'mb-6' },
                h('h4', { className: 'text-sm font-semibold text-gray-700 mb-3' }, 'Wholesale Potential'),
                h('div', { className: 'space-y-2' },
                    h('div', { className: 'flex justify-between text-sm' },
                        h('span', { className: 'text-gray-600' }, 'ARV (After Repair Value)'),
                        h('span', { className: 'font-medium' }, 
                            window.CalculationUtils.formatCurrency(opportunitySummary.wholesalePotential.arv)
                        )
                    ),
                    h('div', { className: 'flex justify-between text-sm' },
                        h('span', { className: 'text-gray-600' }, 'Max Wholesale Offer'),
                        h('span', { className: 'font-medium' }, 
                            window.CalculationUtils.formatCurrency(opportunitySummary.wholesalePotential.maxOffer)
                        )
                    ),
                    h('div', { className: 'flex justify-between text-sm' },
                        h('span', { className: 'text-gray-600' }, 'Potential Profit'),
                        h('span', { 
                            className: `font-bold ${window.CalculationUtils.getValueColorClass(opportunitySummary.wholesalePotential.profit)}` 
                        }, 
                            window.CalculationUtils.formatCurrency(opportunitySummary.wholesalePotential.profit)
                        )
                    ),
                    h('div', { className: 'pt-2 border-t' },
                        opportunitySummary.wholesalePotential.viable ?
                            h('span', { className: 'text-sm text-green-600 font-medium' }, 
                                '✓ Viable wholesale opportunity'
                            ) :
                            h('span', { className: 'text-sm text-red-600 font-medium' }, 
                                '✗ Not viable for wholesale'
                            )
                    )
                )
            ),

            // Recommended Offer
            h('div', { className: 'p-4 bg-amber-50 rounded-lg' },
                h('div', { className: 'flex items-center justify-between' },
                    h('div', null,
                        h('div', { className: 'text-sm text-gray-600' }, 'Recommended Offer (8% Cap)'),
                        h('div', { className: 'text-xl font-bold text-amber-600' }, 
                            window.CalculationUtils.formatCurrency(opportunitySummary.recommendedOffer)
                        )
                    ),
                    h('i', { className: 'fas fa-calculator text-amber-600' })
                )
            )
        )
    );
};

// Export
window.OpportunityCard = OpportunityCard; 