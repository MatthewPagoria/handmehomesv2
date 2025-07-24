// LocationZoningCard Component - Location and zoning information
const LocationZoningCard = ({ propertyOverview, details }) => {
    const { createElement: h } = React;

    // Check if we have any location/zoning data
    if (!details || (!details.zoningType && !propertyOverview.latitude)) {
        return null;
    }

    return h('div', { className: 'investment-card' },
        h('div', { className: 'card-header' },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-map-marked-alt card-icon' }),
                'Location & Zoning'
            )
        ),
        h('div', { className: 'card-body' },
            h('div', { className: 'space-y-3' },
                // Coordinates
                (propertyOverview.latitude && propertyOverview.longitude) && h('div', { className: 'text-sm' },
                    h('span', { className: 'text-gray-600' }, 'Coordinates: '),
                    h('span', { className: 'font-medium text-gray-900' }, 
                        `${propertyOverview.latitude.toFixed(6)}, ${propertyOverview.longitude.toFixed(6)}`
                    )
                ),
                
                // Zoning
                details.zoningType && h('div', { className: 'text-sm' },
                    h('span', { className: 'text-gray-600' }, 'Zoning: '),
                    h('span', { className: 'font-medium text-gray-900' }, details.zoningType)
                ),
                
                // HOA
                details.hoaFee && h('div', { className: 'text-sm' },
                    h('span', { className: 'text-gray-600' }, 'HOA Fee: '),
                    h('span', { className: 'font-medium text-gray-900' }, 
                        window.CalculationUtils.formatCurrency(details.hoaFee) + '/mo'
                    )
                ),
                
                // Additional details
                details.attomId && h('div', { className: 'text-sm' },
                    h('span', { className: 'text-gray-600' }, 'ATTOM ID: '),
                    h('span', { className: 'font-medium text-gray-900' }, details.attomId)
                ),
                
                details.apn && h('div', { className: 'text-sm' },
                    h('span', { className: 'text-gray-600' }, 'APN: '),
                    h('span', { className: 'font-medium text-gray-900' }, details.apn)
                )
            )
        )
    );
};

// Export
window.LocationZoningCard = LocationZoningCard; 