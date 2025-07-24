// ValueAnalysisCard Component - Property value analysis with ATTOM data
const ValueAnalysisCard = ({ valueAnalysis }) => {
    const { createElement: h } = React;
    const [showComps, setShowComps] = React.useState(false);

    // Prepare chart data
    const chartData = valueAnalysis.avmTrend ? {
        labels: valueAnalysis.avmTrend.months,
        datasets: [{
            label: 'Estimated Value',
            data: valueAnalysis.avmTrend.values,
            borderColor: '#10b981',
            backgroundColor: 'rgba(16, 185, 129, 0.1)',
            tension: 0.4
        }]
    } : null;

    const chartOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: { display: false },
            tooltip: {
                callbacks: {
                    label: (context) => window.CalculationUtils.formatCurrency(context.parsed.y)
                }
            }
        },
        scales: {
            y: {
                ticks: {
                    callback: (value) => window.CalculationUtils.formatCurrency(value / 1000) + 'k'
                }
            }
        }
    };

    return h('div', { className: 'investment-card' },
        h('div', { className: 'card-header' },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-chart-line card-icon' }),
                'Property Value & Market Overview'
            ),
            h('div', { className: 'flex items-center gap-2' },
                h('span', { className: 'text-sm text-gray-500' }, 'Data from'),
                h('span', { className: 'text-sm font-semibold text-blue-600' }, 'ATTOM API')
            )
        ),
        h('div', { className: 'card-body' },
            // Value Metrics Grid
            h('div', { className: 'grid grid-cols-2 gap-4 mb-6' },
                // Estimated Value
                h('div', { className: 'col-span-2' },
                    h('div', { className: 'text-sm text-gray-600 mb-1' }, 'Estimated Value (AVM)'),
                    h('div', { className: 'text-3xl font-bold text-gray-900' }, 
                        window.CalculationUtils.formatCurrency(valueAnalysis.estimatedValue)
                    ),
                    h('div', { className: 'flex items-center gap-2 mt-1' },
                        h('span', { className: 'text-sm text-gray-500' }, 'Range:'),
                        h('span', { className: 'text-sm font-medium' }, 
                            `${window.CalculationUtils.formatCurrency(valueAnalysis.valueLow)} - ${window.CalculationUtils.formatCurrency(valueAnalysis.valueHigh)}`
                        ),
                        valueAnalysis.confidenceScore > 0 && h('span', { 
                            className: 'text-xs bg-green-100 text-green-800 px-2 py-1 rounded-full' 
                        }, `${valueAnalysis.confidenceScore}% Confidence`)
                    )
                ),

                // List Price
                h('div', null,
                    h('div', { className: 'text-sm text-gray-600 mb-1' }, 'List Price'),
                    h('div', { className: 'text-xl font-bold text-gray-900' }, 
                        window.CalculationUtils.formatCurrency(valueAnalysis.listPrice)
                    )
                ),

                // Price Per SqFt
                h('div', null,
                    h('div', { className: 'text-sm text-gray-600 mb-1' }, 'Price Per SqFt'),
                    h('div', { className: 'text-xl font-bold text-gray-900' }, 
                        window.CalculationUtils.formatCurrency(valueAnalysis.pricePerSqft)
                    )
                ),

                // Assessed Value
                valueAnalysis.assessedValue > 0 && h('div', null,
                    h('div', { className: 'text-sm text-gray-600 mb-1' }, 'Assessed Value'),
                    h('div', { className: 'text-xl font-bold text-gray-900' }, 
                        window.CalculationUtils.formatCurrency(valueAnalysis.assessedValue)
                    )
                ),

                // Last Sale
                valueAnalysis.lastSalePrice > 0 && h('div', null,
                    h('div', { className: 'text-sm text-gray-600 mb-1' }, 'Last Sale'),
                    h('div', { className: 'text-lg font-bold text-gray-900' }, 
                        window.CalculationUtils.formatCurrency(valueAnalysis.lastSalePrice)
                    ),
                    h('div', { className: 'text-xs text-gray-500' }, valueAnalysis.lastSaleDate)
                )
            ),

            // AVM Trend Chart
            chartData && h('div', { className: 'mb-6' },
                h('h4', { className: 'text-sm font-semibold text-gray-700 mb-3' }, '12-Month AVM Trend'),
                h('div', { className: 'chart-container', style: { height: '200px' } },
                    h(window.LineChart, {
                        width: '100%',
                        height: 200,
                        data: valueAnalysis.avmTrend.months.map((month, i) => ({
                            month,
                            value: valueAnalysis.avmTrend.values[i]
                        })),
                        margin: { top: 5, right: 5, left: 5, bottom: 5 }
                    },
                        h(h("div", { className: "chart-axis" }), { dataKey: 'month' }),
                        h(h("div", { className: "chart-axis" }), { 
                            tickFormatter: (value) => `$${(value / 1000).toFixed(0)}k`
                        }),
                        h(h("div", { className: "chart-tooltip" }), {
                            formatter: (value) => window.CalculationUtils.formatCurrency(value)
                        }),
                        h(h("div", { className: "chart-line" }), {
                            type: 'monotone',
                            dataKey: 'value',
                            stroke: '#10b981',
                            strokeWidth: 2,
                            dot: false
                        })
                    )
                )
            ),

            // Comparable Sales
            valueAnalysis.comparables && valueAnalysis.comparables.length > 0 && h('div', null,
                h('div', { 
                    className: 'flex items-center justify-between mb-3 cursor-pointer',
                    onClick: () => setShowComps(!showComps)
                },
                    h('h4', { className: 'text-sm font-semibold text-gray-700' }, 
                        `Comparable Sales (${valueAnalysis.comparables.length})`
                    ),
                    h('i', { className: `fas fa-chevron-${showComps ? 'up' : 'down'} text-gray-400` })
                ),
                
                showComps && h('div', { className: 'overflow-x-auto' },
                    h('table', { className: 'data-table' },
                        h('thead', null,
                            h('tr', null,
                                h('th', null, 'Address'),
                                h('th', null, 'Beds'),
                                h('th', null, 'Baths'),
                                h('th', null, 'SqFt'),
                                h('th', null, 'Price'),
                                h('th', null, 'Distance')
                            )
                        ),
                        h('tbody', null,
                            valueAnalysis.comparables.map((comp, index) =>
                                h('tr', { key: index },
                                    h('td', { className: 'font-medium' }, comp.address),
                                    h('td', null, comp.beds),
                                    h('td', null, comp.baths),
                                    h('td', null, window.CalculationUtils.formatNumber(comp.sqft)),
                                    h('td', { className: 'font-semibold' }, 
                                        window.CalculationUtils.formatCurrency(comp.price)
                                    ),
                                    h('td', null, `${comp.distance.toFixed(1)} mi`)
                                )
                            )
                        )
                    )
                )
            )
        )
    );
};

// Export
window.ValueAnalysisCard = ValueAnalysisCard; 