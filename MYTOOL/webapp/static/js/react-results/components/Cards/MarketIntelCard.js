// MarketIntelCard Component - Market intelligence and demographics
const MarketIntelCard = ({ marketIntelligence }) => {
    const { createElement: h } = React;

    return h('div', { className: 'investment-card' },
        h('div', { className: 'card-header' },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-chart-area card-icon' }),
                'Market Intelligence'
            )
        ),
        h('div', { className: 'card-body' },
            // Market Metrics
            h('div', { className: 'space-y-4' },
                // Days on Market
                h('div', { className: 'flex items-center justify-between' },
                    h('span', { className: 'text-sm text-gray-600' }, 'Avg Days on Market'),
                    h('span', { className: 'font-semibold text-gray-900' }, 
                        `${marketIntelligence.daysOnMarket} days`
                    )
                ),
                
                // Appreciation
                h('div', { className: 'flex items-center justify-between' },
                    h('span', { className: 'text-sm text-gray-600' }, 'Neighborhood Appreciation'),
                    h('span', { 
                        className: `font-semibold ${window.CalculationUtils.getValueColorClass(marketIntelligence.neighborhoodAppreciation)}` 
                    }, 
                        `${marketIntelligence.neighborhoodAppreciation}%/yr`
                    )
                ),
                
                // Price Trend
                h('div', { className: 'flex items-center justify-between' },
                    h('span', { className: 'text-sm text-gray-600' }, 'Price Trend'),
                    h('span', { 
                        className: `font-semibold ${window.CalculationUtils.getValueColorClass(marketIntelligence.priceTrend)}` 
                    }, 
                        `+${marketIntelligence.priceTrend}%`
                    )
                ),
                
                // Inventory Level
                h('div', { className: 'flex items-center justify-between' },
                    h('span', { className: 'text-sm text-gray-600' }, 'Inventory Level'),
                    h('span', { className: 'font-semibold text-gray-900' }, 
                        marketIntelligence.inventoryLevel
                    )
                ),
                
                // Median Home Price
                marketIntelligence.medianHomePrice > 0 && h('div', { className: 'flex items-center justify-between' },
                    h('span', { className: 'text-sm text-gray-600' }, 'Median Home Price'),
                    h('span', { className: 'font-semibold text-gray-900' }, 
                        window.CalculationUtils.formatCurrency(marketIntelligence.medianHomePrice)
                    )
                ),
                
                // Price per SqFt Average
                marketIntelligence.pricePerSqftAvg > 0 && h('div', { className: 'flex items-center justify-between' },
                    h('span', { className: 'text-sm text-gray-600' }, 'Avg Price/SqFt'),
                    h('span', { className: 'font-semibold text-gray-900' }, 
                        window.CalculationUtils.formatCurrency(marketIntelligence.pricePerSqftAvg)
                    )
                )
            ),

            // Demographics Section
            marketIntelligence.demographics && h('div', { className: 'mt-6 pt-6 border-t' },
                h('h4', { className: 'text-sm font-semibold text-gray-700 mb-3' }, 'Demographics'),
                h('div', { className: 'grid grid-cols-2 gap-3' },
                    // School Rating
                    marketIntelligence.demographics.schoolRating > 0 && h('div', { className: 'text-center p-2 bg-blue-50 rounded' },
                        h('div', { className: 'text-lg font-bold text-blue-600' }, 
                            `${marketIntelligence.demographics.schoolRating}/10`
                        ),
                        h('div', { className: 'text-xs text-gray-600' }, 'School Rating')
                    ),
                    
                    // Walk Score
                    marketIntelligence.demographics.walkScore > 0 && h('div', { className: 'text-center p-2 bg-green-50 rounded' },
                        h('div', { className: 'text-lg font-bold text-green-600' }, 
                            marketIntelligence.demographics.walkScore
                        ),
                        h('div', { className: 'text-xs text-gray-600' }, 'Walk Score')
                    ),
                    
                    // Crime Index
                    marketIntelligence.demographics.crimeIndex > 0 && h('div', { className: 'text-center p-2 bg-red-50 rounded' },
                        h('div', { className: 'text-lg font-bold text-red-600' }, 
                            marketIntelligence.demographics.crimeIndex
                        ),
                        h('div', { className: 'text-xs text-gray-600' }, 'Crime Index')
                    ),
                    
                    // Employment Rate
                    marketIntelligence.demographics.employmentRate > 0 && h('div', { className: 'text-center p-2 bg-amber-50 rounded' },
                        h('div', { className: 'text-lg font-bold text-amber-600' }, 
                            `${marketIntelligence.demographics.employmentRate}%`
                        ),
                        h('div', { className: 'text-xs text-gray-600' }, 'Employment')
                    )
                ),
                
                // Additional Demographics
                h('div', { className: 'mt-3 space-y-2' },
                    marketIntelligence.demographics.population > 0 && h('div', { className: 'flex justify-between text-sm' },
                        h('span', { className: 'text-gray-600' }, 'Population'),
                        h('span', { className: 'font-medium text-gray-900' }, 
                            window.CalculationUtils.formatNumber(marketIntelligence.demographics.population)
                        )
                    ),
                    marketIntelligence.demographics.medianIncome > 0 && h('div', { className: 'flex justify-between text-sm' },
                        h('span', { className: 'text-gray-600' }, 'Median Income'),
                        h('span', { className: 'font-medium text-gray-900' }, 
                            window.CalculationUtils.formatCurrency(marketIntelligence.demographics.medianIncome)
                        )
                    )
                )
            )
        )
    );
};

// Export
window.MarketIntelCard = MarketIntelCard; 