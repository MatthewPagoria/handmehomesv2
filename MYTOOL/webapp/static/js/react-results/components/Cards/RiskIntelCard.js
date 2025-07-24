// RiskIntelCard Component - Risk assessment and mitigation strategies
const RiskIntelCard = ({ riskAssessment }) => {
    const { createElement: h } = React;

    // Get risk level styling
    const getRiskBadgeClass = (risk) => {
        switch (risk?.toLowerCase()) {
            case 'low':
                return 'bg-green-100 text-green-800';
            case 'medium':
                return 'bg-amber-100 text-amber-800';
            case 'high':
                return 'bg-red-100 text-red-800';
            default:
                return 'bg-gray-100 text-gray-800';
        }
    };

    return h('div', { className: 'investment-card' },
        h('div', { className: 'card-header' },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-shield-alt card-icon' }),
                'Risk Assessment'
            )
        ),
        h('div', { className: 'card-body' },
            // Overall Risk Level
            h('div', { className: 'text-center mb-6 p-4 bg-gray-50 rounded-lg' },
                h('div', { className: 'text-sm text-gray-600 mb-2' }, 'Overall Risk Level'),
                h('div', { 
                    className: `inline-flex items-center px-4 py-2 rounded-full text-lg font-bold ${getRiskBadgeClass(riskAssessment.overallRisk)}` 
                },
                    h('i', { className: `fas fa-exclamation-triangle mr-2` }),
                    riskAssessment.overallRisk
                )
            ),

            // Risk Categories
            h('div', { className: 'space-y-3 mb-6' },
                [
                    { label: 'Market Risk', value: riskAssessment.marketRisk },
                    { label: 'Financial Risk', value: riskAssessment.financialRisk },
                    { label: 'Location Risk', value: riskAssessment.locationRisk },
                    { label: 'Condition Risk', value: riskAssessment.conditionRisk }
                ].map((risk, index) =>
                    h('div', { key: index, className: 'flex items-center justify-between' },
                        h('span', { className: 'text-sm text-gray-600' }, risk.label),
                        h('span', { 
                            className: `px-2 py-1 rounded-full text-xs font-medium ${getRiskBadgeClass(risk.value)}` 
                        }, risk.value)
                    )
                )
            ),

            // Natural Disaster Risk
            riskAssessment.naturalDisasterRisk && h('div', { className: 'mb-6' },
                h('h4', { className: 'text-sm font-semibold text-gray-700 mb-3' }, 'Natural Disaster Risk'),
                h('div', { className: 'grid grid-cols-3 gap-2' },
                    Object.entries(riskAssessment.naturalDisasterRisk).map(([type, level]) =>
                        h('div', { key: type, className: 'text-center' },
                            h('div', { className: 'text-xs text-gray-600 capitalize mb-1' }, type),
                            h('div', { 
                                className: `text-sm font-medium ${
                                    level === 'Low' ? 'text-green-600' : 
                                    level === 'Medium' ? 'text-amber-600' : 
                                    'text-red-600'
                                }` 
                            }, level)
                        )
                    )
                )
            ),

            // Risk Factors
            riskAssessment.riskFactors && riskAssessment.riskFactors.length > 0 && h('div', { className: 'mb-6' },
                h('h4', { className: 'text-sm font-semibold text-gray-700 mb-3' }, 
                    `Risk Factors (${riskAssessment.riskFactors.length})`
                ),
                h('ul', { className: 'space-y-2' },
                    riskAssessment.riskFactors.slice(0, 5).map((factor, index) =>
                        h('li', { 
                            key: index, 
                            className: 'flex items-start gap-2 text-sm text-gray-600' 
                        },
                            h('i', { className: 'fas fa-exclamation-circle text-amber-500 mt-0.5' }),
                            h('span', null, factor)
                        )
                    )
                )
            ),

            // Mitigation Strategies
            riskAssessment.mitigationStrategies && riskAssessment.mitigationStrategies.length > 0 && h('div', null,
                h('h4', { className: 'text-sm font-semibold text-gray-700 mb-3' }, 'Mitigation Strategies'),
                h('ul', { className: 'space-y-2' },
                    riskAssessment.mitigationStrategies.slice(0, 5).map((strategy, index) =>
                        h('li', { 
                            key: index, 
                            className: 'flex items-start gap-2 text-sm text-gray-600' 
                        },
                            h('i', { className: 'fas fa-check-circle text-green-500 mt-0.5' }),
                            h('span', null, strategy)
                        )
                    )
                )
            ),

            // Insurance Requirements
            riskAssessment.insuranceRequirements && riskAssessment.insuranceRequirements.length > 0 && h('div', { className: 'mt-4 p-3 bg-blue-50 rounded-lg' },
                h('div', { className: 'text-sm font-medium text-blue-900 mb-1' }, 'Insurance Requirements'),
                h('ul', { className: 'text-sm text-blue-700' },
                    riskAssessment.insuranceRequirements.map((req, index) =>
                        h('li', { key: index }, `• ${req}`)
                    )
                )
            )
        )
    );
};

// Export
window.RiskIntelCard = RiskIntelCard; 