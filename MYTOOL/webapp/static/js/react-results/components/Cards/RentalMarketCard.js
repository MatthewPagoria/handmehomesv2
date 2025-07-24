// RentalMarketCard Component - Rental market analysis with RentCast data
const RentalMarketCard = ({ rentalAnalysis }) => {
    const { createElement: h } = React;
    const [showComps, setShowComps] = React.useState(false);

    // Calculate rent-to-value percentage
    const monthlyRentToValue = rentalAnalysis.rentToValueRatio || 0;

    // Prepare chart data for rent range visualization
    const rentRangeData = {
        low: rentalAnalysis.rentRangeLow,
        estimated: rentalAnalysis.estimatedMonthlyRent,
        high: rentalAnalysis.rentRangeHigh
    };

    return h('div', { className: 'investment-card' },
        h('div', { className: 'card-header' },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-dollar-sign card-icon' }),
                'Rental Market Analysis'
            ),
            h('div', { className: 'flex items-center gap-2' },
                h('span', { className: 'text-sm text-gray-500' }, 'Data from'),
                h('span', { className: 'text-sm font-semibold text-green-600' }, 'RentCast API')
            )
        ),
        h('div', { className: 'card-body' },
            // Main Rent Estimate
            h('div', { className: 'text-center mb-6 p-4 bg-green-50 rounded-lg' },
                h('div', { className: 'text-sm text-gray-600 mb-1' }, 'Estimated Monthly Rent'),
                h('div', { className: 'text-4xl font-bold text-green-600' }, 
                    window.CalculationUtils.formatCurrency(rentalAnalysis.estimatedMonthlyRent)
                ),
                h('div', { className: 'flex items-center justify-center gap-2 mt-2' },
                    h('span', { className: 'text-sm text-gray-500' }, 'Range:'),
                    h('span', { className: 'text-sm font-medium text-gray-700' }, 
                        `${window.CalculationUtils.formatCurrency(rentalAnalysis.rentRangeLow)} - ${window.CalculationUtils.formatCurrency(rentalAnalysis.rentRangeHigh)}`
                    )
                ),
                rentalAnalysis.rentConfidence && h('div', { className: 'mt-2' },
                    h('span', { className: 'text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded-full' },
                        `${rentalAnalysis.rentConfidence} Confidence`
                    )
                )
            ),

            // Key Metrics Grid
            h('div', { className: 'grid grid-cols-2 gap-4 mb-6' },
                // Rent-to-Value Ratio
                h('div', { className: 'p-3 bg-gray-50 rounded-lg' },
                    h('div', { className: 'text-sm text-gray-600 mb-1' }, 'Rent-to-Value'),
                    h('div', { className: 'text-2xl font-bold' }, 
                        window.CalculationUtils.formatPercentage(monthlyRentToValue)
                    ),
                    h('div', { className: 'text-xs text-gray-500' }, 
                        monthlyRentToValue >= 1.0 ? '✓ Good' : monthlyRentToValue >= 0.8 ? '~ Fair' : '✗ Low'
                    )
                ),

                // Gross Rent Multiplier
                h('div', { className: 'p-3 bg-gray-50 rounded-lg' },
                    h('div', { className: 'text-sm text-gray-600 mb-1' }, 'GRM'),
                    h('div', { className: 'text-2xl font-bold' }, 
                        rentalAnalysis.grossRentMultiplier.toFixed(1)
                    ),
                    h('div', { className: 'text-xs text-gray-500' }, 'Years')
                ),

                // Comparable Count
                h('div', { className: 'p-3 bg-gray-50 rounded-lg' },
                    h('div', { className: 'text-sm text-gray-600 mb-1' }, 'Comparables'),
                    h('div', { className: 'text-2xl font-bold' }, 
                        rentalAnalysis.comparableCount
                    ),
                    h('div', { className: 'text-xs text-gray-500' }, 'Properties')
                ),

                // Market Growth
                h('div', { className: 'p-3 bg-gray-50 rounded-lg' },
                    h('div', { className: 'text-sm text-gray-600 mb-1' }, 'Rent Growth'),
                    h('div', { className: 'text-2xl font-bold' }, 
                        `${rentalAnalysis.marketRentGrowth}%`
                    ),
                    h('div', { className: 'text-xs text-gray-500' }, 'Annual')
                )
            ),

            // Rent Range Visualization
            h('div', { className: 'mb-6' },
                h('h4', { className: 'text-sm font-semibold text-gray-700 mb-3' }, 'Rent Range Analysis'),
                h('div', { className: 'relative pt-1' },
                    h('div', { className: 'flex mb-2 items-center justify-between' },
                        h('div', null,
                            h('span', { className: 'text-xs font-semibold inline-block text-green-600' },
                                'Low'
                            )
                        ),
                        h('div', null,
                            h('span', { className: 'text-xs font-semibold inline-block text-green-600' },
                                'Subject Property'
                            )
                        ),
                        h('div', null,
                            h('span', { className: 'text-xs font-semibold inline-block text-green-600' },
                                'High'
                            )
                        )
                    ),
                    h('div', { className: 'overflow-hidden h-2 mb-4 text-xs flex rounded bg-green-100' },
                        h('div', {
                            className: 'shadow-none flex flex-col text-center whitespace-nowrap text-white justify-center bg-green-500',
                            style: {
                                width: `${((rentRangeData.estimated - rentRangeData.low) / (rentRangeData.high - rentRangeData.low)) * 100}%`
                            }
                        })
                    ),
                    h('div', { className: 'flex justify-between text-xs text-gray-600' },
                        h('span', null, window.CalculationUtils.formatCurrency(rentRangeData.low)),
                        h('span', { className: 'font-bold' }, window.CalculationUtils.formatCurrency(rentRangeData.estimated)),
                        h('span', null, window.CalculationUtils.formatCurrency(rentRangeData.high))
                    )
                )
            ),

            // Rental Comparables
            rentalAnalysis.rentalComps && rentalAnalysis.rentalComps.length > 0 && h('div', null,
                h('div', { 
                    className: 'flex items-center justify-between mb-3 cursor-pointer',
                    onClick: () => setShowComps(!showComps)
                },
                    h('h4', { className: 'text-sm font-semibold text-gray-700' }, 
                        `Top ${rentalAnalysis.rentalComps.length} Rental Comparables`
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
                                h('th', null, 'Rent'),
                                h('th', null, 'Distance'),
                                h('th', null, 'Match')
                            )
                        ),
                        h('tbody', null,
                            rentalAnalysis.rentalComps.map((comp, index) =>
                                h('tr', { key: index },
                                    h('td', { className: 'font-medium' }, comp.address),
                                    h('td', null, comp.beds),
                                    h('td', null, comp.baths),
                                    h('td', null, window.CalculationUtils.formatNumber(comp.sqft)),
                                    h('td', { className: 'font-semibold text-green-600' }, 
                                        window.CalculationUtils.formatCurrency(comp.rent)
                                    ),
                                    h('td', null, `${comp.distance.toFixed(1)} mi`),
                                    h('td', null,
                                        h('div', { className: 'flex items-center gap-1' },
                                            h('span', { className: 'text-sm font-medium' }, 
                                                `${(comp.correlation * 100).toFixed(0)}%`
                                            ),
                                            h('div', { className: 'w-16 bg-gray-200 rounded-full h-2' },
                                                h('div', {
                                                    className: 'bg-green-500 h-2 rounded-full',
                                                    style: { width: `${comp.correlation * 100}%` }
                                                })
                                            )
                                        )
                                    )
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
window.RentalMarketCard = RentalMarketCard; 