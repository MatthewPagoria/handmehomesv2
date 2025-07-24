// BuyHoldProjection Component - Comprehensive 30-year investment projections
const BuyHoldProjection = ({ buyHoldProjections }) => {
    const { createElement: h } = React;
    const [isExpanded, setIsExpanded] = React.useState(true);
    const [selectedChart, setSelectedChart] = React.useState('equity');

    const { projectionRows, rentGrowthRate, propertyAppreciationRate, charts } = buyHoldProjections;

    // Chart components based on selection
    const renderChart = () => {
        switch (selectedChart) {
            case 'equity':
                return h('div', { className: 'chart-container' },
                    h(window.LineChart, {
                        width: '100%',
                        height: 300,
                        data: charts.equityGrowth,
                        margin: { top: 5, right: 30, left: 20, bottom: 5 }
                    },
                        h(h("div", { className: "chart-axis" }), { dataKey: 'year' }),
                        h(h("div", { className: "chart-axis" }), { 
                            tickFormatter: (value) => `$${(value / 1000).toFixed(0)}k`
                        }),
                        h(h("div", { className: "chart-tooltip" }), {
                            formatter: (value) => window.CalculationUtils.formatCurrency(value)
                        }),
                        h(h("div", { className: "chart-legend" })),
                        h(h("div", { className: "chart-line" }), {
                            type: 'monotone',
                            dataKey: 'propertyValue',
                            stroke: '#10b981',
                            name: 'Property Value',
                            strokeWidth: 2
                        }),
                        h(h("div", { className: "chart-line" }), {
                            type: 'monotone',
                            dataKey: 'loanBalance',
                            stroke: '#ef4444',
                            name: 'Loan Balance',
                            strokeWidth: 2
                        }),
                        h(h("div", { className: "chart-line" }), {
                            type: 'monotone',
                            dataKey: 'equity',
                            stroke: '#3b82f6',
                            name: 'Equity',
                            strokeWidth: 2
                        })
                    )
                );
            
            case 'cashflow':
                return h('div', { className: 'chart-container' },
                    h(window.BarChart, {
                        width: '100%',
                        height: 300,
                        data: charts.cashFlowProjection,
                        margin: { top: 5, right: 30, left: 20, bottom: 5 }
                    },
                        h(h("div", { className: "chart-axis" }), { dataKey: 'year' }),
                        h(h("div", { className: "chart-axis" }), { 
                            tickFormatter: (value) => `$${(value / 1000).toFixed(0)}k`
                        }),
                        h(h("div", { className: "chart-tooltip" }), {
                            formatter: (value) => window.CalculationUtils.formatCurrency(value)
                        }),
                        h(h("div", { className: "chart-legend" })),
                        h(h("div", { className: "chart-bar" }), { dataKey: 'noi', fill: '#10b981', name: 'NOI' }),
                        h(h("div", { className: "chart-bar" }), { dataKey: 'debtService', fill: '#ef4444', name: 'Debt Service' }),
                        h(h("div", { className: "chart-bar" }), { dataKey: 'cashFlow', fill: '#3b82f6', name: 'Cash Flow' })
                    )
                );
            
            case 'expenses':
                return h('div', { className: 'chart-container' },
                    h(window.PieChart, {
                        width: '100%',
                        height: 300
                    },
                        h(h("div", { className: "chart-pie" }), {
                            data: charts.expenseBreakdown,
                            cx: '50%',
                            cy: '50%',
                            labelLine: false,
                            label: (entry) => `${entry.name}: ${entry.percentage.toFixed(1)}%`,
                            outerRadius: 100,
                            fill: '#8884d8',
                            dataKey: 'value'
                        },
                            charts.expenseBreakdown.map((entry, index) => 
                                h(h("div", { className: "chart-cell" }), { 
                                    key: `cell-${index}`, 
                                    fill: ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884d8'][index % 5] 
                                })
                            )
                        ),
                        h(h("div", { className: "chart-tooltip" }), {
                            formatter: (value) => window.CalculationUtils.formatCurrency(value)
                        })
                    )
                );
        }
    };

    return h('div', { className: 'investment-card col-span-full' },
        h('div', { className: 'card-header cursor-pointer', onClick: () => setIsExpanded(!isExpanded) },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-chart-bar card-icon' }),
                'Buy & Hold Projection Analysis (30 Years)'
            ),
            h('div', { className: 'flex items-center gap-4' },
                h('div', { className: 'text-sm' },
                    h('span', { className: 'text-gray-600' }, 'Rent Growth: '),
                    h('span', { className: 'font-semibold text-green-600' }, `${rentGrowthRate}%/yr`)
                ),
                h('div', { className: 'text-sm' },
                    h('span', { className: 'text-gray-600' }, 'Appreciation: '),
                    h('span', { className: 'font-semibold text-blue-600' }, `${propertyAppreciationRate}%/yr`)
                ),
                h('i', { className: `fas fa-chevron-${isExpanded ? 'up' : 'down'} text-gray-400` })
            )
        ),
        
        isExpanded && h('div', { className: 'card-body' },
            // Chart Selection Tabs
            h('div', { className: 'flex gap-2 mb-6 border-b' },
                [
                    { id: 'equity', label: 'Equity Growth', icon: 'fa-chart-line' },
                    { id: 'cashflow', label: 'Cash Flow', icon: 'fa-money-bill-wave' },
                    { id: 'expenses', label: 'Expenses', icon: 'fa-pie-chart' }
                ].map(tab =>
                    h('button', {
                        key: tab.id,
                        className: `px-4 py-2 flex items-center gap-2 border-b-2 transition-colors ${
                            selectedChart === tab.id 
                                ? 'border-blue-500 text-blue-600' 
                                : 'border-transparent text-gray-600 hover:text-gray-900'
                        }`,
                        onClick: () => setSelectedChart(tab.id)
                    },
                        h('i', { className: `fas ${tab.icon}` }),
                        tab.label
                    )
                )
            ),

            // Selected Chart
            renderChart(),

            // Projection Table
            h('div', { className: 'mt-8 overflow-x-auto' },
                h('table', { className: 'w-full text-sm' },
                    // Table Header
                    h('thead', null,
                        h('tr', { className: 'border-b-2 border-gray-200' },
                            h('th', { className: 'text-left py-3 px-2 font-semibold text-gray-700', rowSpan: 2 }, 'Year'),
                            h('th', { className: 'text-center py-2 px-2 font-semibold text-gray-700 bg-green-50', colSpan: 4 }, 'Income Analysis'),
                            h('th', { className: 'text-center py-2 px-2 font-semibold text-gray-700 bg-red-50', colSpan: 3 }, 'Operating Expenses'),
                            h('th', { className: 'text-center py-2 px-2 font-semibold text-gray-700 bg-blue-50', colSpan: 3 }, 'Cash Flow'),
                            h('th', { className: 'text-center py-2 px-2 font-semibold text-gray-700 bg-purple-50', colSpan: 3 }, 'Tax Benefits'),
                            h('th', { className: 'text-center py-2 px-2 font-semibold text-gray-700 bg-amber-50', colSpan: 3 }, 'Equity & Returns')
                        ),
                        h('tr', { className: 'border-b border-gray-200' },
                            // Income Analysis
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-green-50' }, 'Gross Rent'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-green-50' }, 'Vacancy'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-green-50' }, 'EGI'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-green-50' }, 'Expense %'),
                            // Operating Expenses
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-red-50' }, 'Op Expenses'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-red-50' }, 'Debt Service'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-red-50' }, 'Total Exp'),
                            // Cash Flow
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-blue-50' }, 'NOI'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-blue-50' }, 'Cash Flow'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-blue-50' }, 'DSCR'),
                            // Tax Benefits
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-purple-50' }, 'Depreciation'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-purple-50' }, 'Interest'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-purple-50' }, 'Tax Shield'),
                            // Equity & Returns
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-amber-50' }, 'Property Value'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-amber-50' }, 'Equity'),
                            h('th', { className: 'text-right py-2 px-2 text-xs bg-amber-50' }, 'Cash-on-Cash')
                        )
                    ),
                    
                    // Table Body
                    h('tbody', null,
                        projectionRows.map((row, index) =>
                            h('tr', { 
                                key: row.year,
                                className: `border-b hover:bg-gray-50 ${row.year === 1 ? 'font-semibold' : ''}`
                            },
                                h('td', { className: 'py-2 px-2 font-medium' }, `Year ${row.year}`),
                                // Income Analysis
                                h('td', { className: 'text-right py-2 px-2 bg-green-50' }, 
                                    window.CalculationUtils.formatCurrency(row.annualRent)
                                ),
                                h('td', { className: 'text-right py-2 px-2 bg-green-50' }, 
                                    window.CalculationUtils.formatCurrency(row.vacancy)
                                ),
                                h('td', { className: 'text-right py-2 px-2 bg-green-50' }, 
                                    window.CalculationUtils.formatCurrency(row.effectiveGrossIncome)
                                ),
                                h('td', { className: 'text-right py-2 px-2 bg-green-50' }, 
                                    `${((row.operatingExpenses / row.effectiveGrossIncome) * 100).toFixed(1)}%`
                                ),
                                // Operating Expenses
                                h('td', { className: 'text-right py-2 px-2 bg-red-50' }, 
                                    window.CalculationUtils.formatCurrency(row.operatingExpenses)
                                ),
                                h('td', { className: 'text-right py-2 px-2 bg-red-50' }, 
                                    window.CalculationUtils.formatCurrency(row.debtService)
                                ),
                                h('td', { className: 'text-right py-2 px-2 bg-red-50' }, 
                                    window.CalculationUtils.formatCurrency(row.operatingExpenses + row.debtService)
                                ),
                                // Cash Flow
                                h('td', { className: 'text-right py-2 px-2 bg-blue-50' }, 
                                    window.CalculationUtils.formatCurrency(row.noi)
                                ),
                                h('td', { 
                                    className: `text-right py-2 px-2 bg-blue-50 font-medium ${
                                        window.CalculationUtils.getValueColorClass(row.cashFlow)
                                    }` 
                                }, 
                                    window.CalculationUtils.formatCurrency(row.cashFlow)
                                ),
                                h('td', { 
                                    className: `text-right py-2 px-2 bg-blue-50 ${
                                        row.dscr >= 1.25 ? 'text-green-600' : row.dscr >= 1.0 ? 'text-amber-600' : 'text-red-600'
                                    }` 
                                }, 
                                    row.dscr.toFixed(2)
                                ),
                                // Tax Benefits
                                h('td', { className: 'text-right py-2 px-2 bg-purple-50' }, 
                                    window.CalculationUtils.formatCurrency(row.depreciation)
                                ),
                                h('td', { className: 'text-right py-2 px-2 bg-purple-50' }, 
                                    window.CalculationUtils.formatCurrency(row.interestDeduction)
                                ),
                                h('td', { className: 'text-right py-2 px-2 bg-purple-50' }, 
                                    window.CalculationUtils.formatCurrency(row.taxShield)
                                ),
                                // Equity & Returns
                                h('td', { className: 'text-right py-2 px-2 bg-amber-50' }, 
                                    window.CalculationUtils.formatCurrency(row.propertyValue)
                                ),
                                h('td', { className: 'text-right py-2 px-2 bg-amber-50 font-medium' }, 
                                    window.CalculationUtils.formatCurrency(row.equity)
                                ),
                                h('td', { 
                                    className: `text-right py-2 px-2 bg-amber-50 font-medium ${
                                        window.CalculationUtils.getValueColorClass(row.cashOnCash)
                                    }` 
                                }, 
                                    `${row.cashOnCash.toFixed(1)}%`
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
window.BuyHoldProjection = BuyHoldProjection; 