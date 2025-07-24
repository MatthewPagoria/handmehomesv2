// PropertySnapshotCard Component - Quick property facts
const PropertySnapshotCard = ({ propertyOverview }) => {
    const { createElement: h } = React;
    
    const details = [
        { 
            icon: 'fa-bed', 
            label: 'Bedrooms', 
            value: propertyOverview.beds || 0 
        },
        { 
            icon: 'fa-bath', 
            label: 'Bathrooms', 
            value: propertyOverview.baths || 0 
        },
        { 
            icon: 'fa-ruler-combined', 
            label: 'Square Feet', 
            value: window.CalculationUtils.formatNumber(propertyOverview.sqft || 0) 
        },
        { 
            icon: 'fa-expand', 
            label: 'Lot Size', 
            value: propertyOverview.lotSize ? 
                `${window.CalculationUtils.formatNumber(propertyOverview.lotSize)} sqft` : 
                'N/A' 
        },
        { 
            icon: 'fa-home', 
            label: 'Property Type', 
            value: propertyOverview.propertyType || 'Single Family' 
        },
        { 
            icon: 'fa-calendar', 
            label: 'Year Built', 
            value: propertyOverview.yearBuilt || 'N/A' 
        }
    ];

    return h('div', { className: 'investment-card' },
        h('div', { className: 'card-header' },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-home card-icon' }),
                'Property Snapshot'
            )
        ),
        h('div', { className: 'card-body' },
            h('div', { className: 'space-y-3' },
                details.map((detail, index) => 
                    h('div', { 
                        key: index,
                        className: 'flex items-center justify-between py-2 border-b border-gray-100 last:border-0' 
                    },
                        h('div', { className: 'flex items-center gap-3' },
                            h('i', { className: `fas ${detail.icon} text-gray-400 w-5` }),
                            h('span', { className: 'text-sm text-gray-600' }, detail.label)
                        ),
                        h('span', { className: 'font-semibold text-gray-900' }, detail.value)
                    )
                )
            )
        )
    );
};

// Export
window.PropertySnapshotCard = PropertySnapshotCard; 