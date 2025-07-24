/**
 * Enhanced Charts for Real Estate Investment Analysis
 * 
 * This module provides interactive charts and visualizations for property analysis
 * using Chart.js and other visualization libraries.
 */

class PropertyAnalysisCharts {
    constructor() {
        this.charts = {};
        this.defaultColors = {
            primary: '#3498db',
            secondary: '#2ecc71',
            warning: '#f39c12',
            danger: '#e74c3c',
            info: '#9b59b6',
            success: '#27ae60',
            dark: '#34495e'
        };
    }

    /**
     * Create cash flow projection chart
     */
    createCashFlowChart(containerId, data) {
        const ctx = document.getElementById(containerId).getContext('2d');
        
        if (this.charts[containerId]) {
            this.charts[containerId].destroy();
        }

        this.charts[containerId] = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.years,
                datasets: [
                    {
                        label: 'Annual Cash Flow',
                        data: data.cash_flows,
                        borderColor: this.defaultColors.primary,
                        backgroundColor: this.defaultColors.primary + '20',
                        fill: true,
                        tension: 0.4
                    },
                    {
                        label: 'Cumulative Cash Flow',
                        data: data.cumulative_cash_flow,
                        borderColor: this.defaultColors.secondary,
                        backgroundColor: this.defaultColors.secondary + '20',
                        fill: false,
                        tension: 0.4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Cash Flow Projections'
                    },
                    legend: {
                        position: 'top'
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                        callbacks: {
                            label: function(context) {
                                return context.dataset.label + ': $' + 
                                       context.parsed.y.toLocaleString();
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Year'
                        }
                    },
                    y: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Cash Flow ($)'
                        },
                        ticks: {
                            callback: function(value) {
                                return '$' + value.toLocaleString();
                            }
                        }
                    }
                },
                interaction: {
                    mode: 'nearest',
                    axis: 'x',
                    intersect: false
                }
            }
        });
    }

    /**
     * Create equity buildup chart
     */
    createEquityChart(containerId, data) {
        const ctx = document.getElementById(containerId).getContext('2d');
        
        if (this.charts[containerId]) {
            this.charts[containerId].destroy();
        }

        this.charts[containerId] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.years,
                datasets: [
                    {
                        label: 'Property Value',
                        data: data.property_values,
                        backgroundColor: this.defaultColors.info + '60',
                        borderColor: this.defaultColors.info,
                        borderWidth: 1
                    },
                    {
                        label: 'Loan Balance',
                        data: data.loan_balances,
                        backgroundColor: this.defaultColors.danger + '60',
                        borderColor: this.defaultColors.danger,
                        borderWidth: 1
                    },
                    {
                        label: 'Equity',
                        data: data.equity_amounts,
                        backgroundColor: this.defaultColors.success + '60',
                        borderColor: this.defaultColors.success,
                        borderWidth: 1
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Equity Buildup Over Time'
                    },
                    legend: {
                        position: 'top'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return context.dataset.label + ': $' + 
                                       context.parsed.y.toLocaleString();
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        title: {
                            display: true,
                            text: 'Year'
                        }
                    },
                    y: {
                        stacked: false,
                        title: {
                            display: true,
                            text: 'Value ($)'
                        },
                        ticks: {
                            callback: function(value) {
                                return '$' + (value / 1000).toFixed(0) + 'K';
                            }
                        }
                    }
                }
            }
        });
    }

    /**
     * Create investment metrics radar chart
     */
    createMetricsRadarChart(containerId, metrics) {
        const ctx = document.getElementById(containerId).getContext('2d');
        
        if (this.charts[containerId]) {
            this.charts[containerId].destroy();
        }

        const normalizedData = {
            'Cash-on-Cash Return': Math.min(metrics.cash_on_cash_return * 10, 100),
            'Cap Rate': Math.min(metrics.cap_rate * 12.5, 100),
            'DSCR': Math.min(metrics.dscr * 40, 100),
            'ROI': Math.min(metrics.total_return_percentage || 0, 100),
            'Market Position': metrics.market_score || 50
        };

        this.charts[containerId] = new Chart(ctx, {
            type: 'radar',
            data: {
                labels: Object.keys(normalizedData),
                datasets: [{
                    label: 'Investment Metrics',
                    data: Object.values(normalizedData),
                    backgroundColor: this.defaultColors.primary + '40',
                    borderColor: this.defaultColors.primary,
                    borderWidth: 2,
                    pointBackgroundColor: this.defaultColors.primary,
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: this.defaultColors.primary
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Investment Performance Radar'
                    }
                },
                scales: {
                    r: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            stepSize: 20
                        }
                    }
                }
            }
        });
    }

    /**
     * Create expense breakdown pie chart
     */
    createExpenseBreakdownChart(containerId, expenseData) {
        const ctx = document.getElementById(containerId).getContext('2d');
        
        if (this.charts[containerId]) {
            this.charts[containerId].destroy();
        }

        const labels = Object.keys(expenseData);
        const data = Object.values(expenseData);
        const colors = [
            this.defaultColors.primary,
            this.defaultColors.secondary,
            this.defaultColors.warning,
            this.defaultColors.danger,
            this.defaultColors.info,
            this.defaultColors.success,
            this.defaultColors.dark
        ];

        this.charts[containerId] = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: labels,
                datasets: [{
                    data: data,
                    backgroundColor: colors.slice(0, labels.length),
                    borderWidth: 2,
                    borderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Monthly Expense Breakdown'
                    },
                    legend: {
                        position: 'right'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = ((context.parsed / total) * 100).toFixed(1);
                                return context.label + ': $' + context.parsed.toLocaleString() + 
                                       ' (' + percentage + '%)';
                            }
                        }
                    }
                }
            }
        });
    }

    /**
     * Create amortization schedule chart
     */
    createAmortizationChart(containerId, scheduleData) {
        const ctx = document.getElementById(containerId).getContext('2d');
        
        if (this.charts[containerId]) {
            this.charts[containerId].destroy();
        }

        const sampledData = scheduleData.filter((_, index) => index % 12 === 0);
        
        this.charts[containerId] = new Chart(ctx, {
            type: 'line',
            data: {
                labels: sampledData.map(d => `Year ${d.year}`),
                datasets: [
                    {
                        label: 'Principal Payment',
                        data: sampledData.map(d => d.principal),
                        backgroundColor: this.defaultColors.success + '60',
                        borderColor: this.defaultColors.success,
                        fill: true
                    },
                    {
                        label: 'Interest Payment',
                        data: sampledData.map(d => d.interest),
                        backgroundColor: this.defaultColors.warning + '60',
                        borderColor: this.defaultColors.warning,
                        fill: true
                    },
                    {
                        label: 'Remaining Balance',
                        data: sampledData.map(d => d.balance),
                        backgroundColor: this.defaultColors.danger + '20',
                        borderColor: this.defaultColors.danger,
                        fill: false,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Loan Amortization Schedule'
                    }
                },
                scales: {
                    x: {
                        title: {
                            display: true,
                            text: 'Time'
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        title: {
                            display: true,
                            text: 'Monthly Payment ($)'
                        },
                        ticks: {
                            callback: function(value) {
                                return '$' + value.toLocaleString();
                            }
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        title: {
                            display: true,
                            text: 'Loan Balance ($)'
                        },
                        ticks: {
                            callback: function(value) {
                                return '$' + (value / 1000).toFixed(0) + 'K';
                            }
                        },
                        grid: {
                            drawOnChartArea: false,
                        },
                    }
                }
            }
        });
    }

    /**
     * Create sensitivity analysis heatmap
     */
    createSensitivityHeatmap(containerId, sensitivityData) {
        const container = document.getElementById(containerId);
        container.innerHTML = this.generateSensitivityTable(sensitivityData);
    }

    /**
     * Generate sensitivity analysis table
     */
    generateSensitivityTable(data) {
        let html = '<table class="table table-bordered sensitivity-table">';
        html += '<thead><tr><th>Variable</th><th>Low</th><th>Base</th><th>High</th><th>Impact</th></tr></thead>';
        html += '<tbody>';
        
        for (const [variable, values] of Object.entries(data)) {
            const impact = this.calculateImpact(values);
            html += `<tr>
                <td>${variable}</td>
                <td class="text-danger">$${values.low.toLocaleString()}</td>
                <td class="text-info">$${values.base.toLocaleString()}</td>
                <td class="text-success">$${values.high.toLocaleString()}</td>
                <td class="${impact > 0 ? 'text-success' : 'text-danger'}">${impact > 0 ? '+' : ''}${impact.toFixed(1)}%</td>
            </tr>`;
        }
        
        html += '</tbody></table>';
        return html;
    }

    /**
     * Calculate impact percentage for sensitivity analysis
     */
    calculateImpact(values) {
        return ((values.high - values.low) / values.base) * 100;
    }

    /**
     * Update chart data dynamically
     */
    updateChart(containerId, newData) {
        if (this.charts[containerId]) {
            const chart = this.charts[containerId];
            chart.data = newData;
            chart.update();
        }
    }

    /**
     * Destroy all charts
     */
    destroyAllCharts() {
        Object.values(this.charts).forEach(chart => chart.destroy());
        this.charts = {};
    }

    /**
     * Export chart as image
     */
    exportChart(containerId, filename = 'chart.png') {
        if (this.charts[containerId]) {
            const chart = this.charts[containerId];
            const url = chart.toBase64Image();
            const link = document.createElement('a');
            link.download = filename;
            link.href = url;
            link.click();
        }
    }
}

document.addEventListener('DOMContentLoaded', function() {
    window.propertyCharts = new PropertyAnalysisCharts();
});

if (typeof module !== 'undefined' && module.exports) {
    module.exports = PropertyAnalysisCharts;
}
