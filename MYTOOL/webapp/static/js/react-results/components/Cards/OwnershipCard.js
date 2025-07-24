// OwnershipCard Component - Ownership and agent information
const OwnershipCard = ({ propertyOverview, ownership }) => {
    const { createElement: h } = React;

    // Check if we have any ownership data
    const hasOwnerData = ownership && (ownership.ownerName || ownership.mailingAddress);
    const hasAgentData = propertyOverview.agentName || propertyOverview.agentPhone || propertyOverview.agentEmail;
    
    if (!hasOwnerData && !hasAgentData) {
        return null; // Don't render if no data available
    }

    return h('div', { className: 'investment-card' },
        h('div', { className: 'card-header' },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-user-tie card-icon' }),
                'Ownership & Agent'
            )
        ),
        h('div', { className: 'card-body' },
            // Owner Information
            hasOwnerData && h('div', { className: 'mb-4' },
                h('h4', { className: 'text-sm font-semibold text-gray-700 mb-2' }, 'Owner Information'),
                h('div', { className: 'space-y-2' },
                    ownership.ownerName && h('div', { className: 'text-sm' },
                        h('span', { className: 'text-gray-600' }, 'Name: '),
                        h('span', { className: 'font-medium text-gray-900' }, ownership.ownerName)
                    ),
                    ownership.mailingAddress && h('div', { className: 'text-sm' },
                        h('span', { className: 'text-gray-600' }, 'Mailing: '),
                        h('span', { className: 'font-medium text-gray-900' }, ownership.mailingAddress)
                    ),
                    ownership.absenteeOwner !== undefined && h('div', { className: 'text-sm' },
                        h('span', { className: 'text-gray-600' }, 'Absentee: '),
                        h('span', { 
                            className: `font-medium ${ownership.absenteeOwner ? 'text-amber-600' : 'text-green-600'}` 
                        }, ownership.absenteeOwner ? 'Yes' : 'No')
                    )
                )
            ),

            // Agent Information
            hasAgentData && h('div', null,
                h('h4', { className: 'text-sm font-semibold text-gray-700 mb-2' }, 'Listing Agent'),
                h('div', { className: 'space-y-2' },
                    propertyOverview.agentName && h('div', { className: 'text-sm' },
                        h('span', { className: 'text-gray-600' }, 'Name: '),
                        h('span', { className: 'font-medium text-gray-900' }, propertyOverview.agentName)
                    ),
                    propertyOverview.agentPhone && h('div', { className: 'text-sm' },
                        h('span', { className: 'text-gray-600' }, 'Phone: '),
                        h('a', { 
                            href: `tel:${propertyOverview.agentPhone}`,
                            className: 'font-medium text-blue-600 hover:text-blue-800' 
                        }, propertyOverview.agentPhone)
                    ),
                    propertyOverview.agentEmail && h('div', { className: 'text-sm' },
                        h('span', { className: 'text-gray-600' }, 'Email: '),
                        h('a', { 
                            href: `mailto:${propertyOverview.agentEmail}`,
                            className: 'font-medium text-blue-600 hover:text-blue-800' 
                        }, propertyOverview.agentEmail)
                    ),
                    propertyOverview.brokerName && h('div', { className: 'text-sm mt-2' },
                        h('span', { className: 'text-gray-600' }, 'Broker: '),
                        h('span', { className: 'font-medium text-gray-900' }, propertyOverview.brokerName)
                    )
                )
            )
        )
    );
};

// Export
window.OwnershipCard = OwnershipCard; 