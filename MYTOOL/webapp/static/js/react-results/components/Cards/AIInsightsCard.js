// AIInsightsCard Component - AI-powered property insights
const AIInsightsCard = ({ aiInsights }) => {
    const { createElement: h } = React;
    const [expandedSection, setExpandedSection] = React.useState('overall');

    if (!aiInsights) {
        return null;
    }

    // Rating sections
    const ratingSections = [
        { key: 'overall', title: 'Overall Investment', rating: aiInsights.overallRating },
        { key: 'location', title: 'Location Quality', rating: aiInsights.locationQuality },
        { key: 'condition', title: 'Property Condition', rating: aiInsights.propertyCondition },
        { key: 'market', title: 'Market Potential', rating: aiInsights.marketPotential },
        { key: 'financial', title: 'Financial Performance', rating: aiInsights.financialPerformance },
        { key: 'risk', title: 'Risk Assessment', rating: aiInsights.riskAssessment }
    ];

    // Get grade color
    const getGradeColor = (grade) => {
        if (!grade) return 'text-gray-500';
        if (grade.startsWith('A')) return 'text-green-600';
        if (grade.startsWith('B')) return 'text-blue-600';
        if (grade.startsWith('C')) return 'text-amber-600';
        if (grade.startsWith('D')) return 'text-orange-600';
        return 'text-red-600';
    };

    return h('div', { className: 'investment-card' },
        h('div', { className: 'card-header' },
            h('h3', { className: 'card-title' },
                h('i', { className: 'fas fa-brain card-icon' }),
                'AI Investment Analysis'
            ),
            h('div', { className: 'flex items-center gap-2' },
                h('span', { className: 'text-xs text-gray-500' }, 'Powered by'),
                h('span', { className: 'text-xs font-semibold text-purple-600' }, 'OpenAI GPT-4'),
                h('span', { 
                    className: `text-xs px-2 py-1 rounded-full bg-${
                        aiInsights.confidenceLevel === 'High' ? 'green' : 
                        aiInsights.confidenceLevel === 'Medium' ? 'amber' : 'red'
                    }-100 text-${
                        aiInsights.confidenceLevel === 'High' ? 'green' : 
                        aiInsights.confidenceLevel === 'Medium' ? 'amber' : 'red'
                    }-800` 
                }, aiInsights.confidenceLevel + ' Confidence')
            )
        ),
        h('div', { className: 'card-body' },
            // Summary
            aiInsights.summary && h('div', { className: 'mb-6 p-4 bg-purple-50 rounded-lg' },
                h('p', { className: 'text-sm text-gray-700 leading-relaxed' }, aiInsights.summary)
            ),

            // Ratings Grid
            h('div', { className: 'mb-6' },
                h('h4', { className: 'text-sm font-semibold text-gray-700 mb-3' }, 'Category Ratings'),
                h('div', { className: 'space-y-2' },
                    ratingSections.map(section => {
                        const rating = section.rating;
                        if (!rating || !rating.grade) return null;
                        
                        const isExpanded = expandedSection === section.key;
                        
                        return h('div', { 
                            key: section.key,
                            className: 'border rounded-lg overflow-hidden transition-all duration-200'
                        },
                            h('div', {
                                className: 'flex items-center justify-between p-3 cursor-pointer hover:bg-gray-50',
                                onClick: () => setExpandedSection(isExpanded ? null : section.key)
                            },
                                h('div', { className: 'flex items-center gap-3' },
                                    h('div', { 
                                        className: `text-2xl font-bold ${getGradeColor(rating.grade)}` 
                                    }, rating.grade),
                                    h('div', null,
                                        h('div', { className: 'font-medium text-gray-900' }, section.title),
                                        h('div', { className: 'text-xs text-gray-500' }, 
                                            `Score: ${rating.score}/100`
                                        )
                                    )
                                ),
                                h('i', { 
                                    className: `fas fa-chevron-${isExpanded ? 'up' : 'down'} text-gray-400` 
                                })
                            ),
                            isExpanded && h('div', { className: 'px-3 pb-3 border-t bg-gray-50' },
                                h('p', { className: 'text-sm text-gray-700 mt-2' }, rating.justification),
                                rating.strengths && rating.strengths.length > 0 && h('div', { className: 'mt-2' },
                                    h('span', { className: 'text-xs font-medium text-green-700' }, 'Strengths:'),
                                    h('ul', { className: 'mt-1 space-y-1' },
                                        rating.strengths.map((strength, idx) =>
                                            h('li', { key: idx, className: 'text-xs text-gray-600 flex items-start gap-1' },
                                                h('span', { className: 'text-green-500 mt-0.5' }, '•'),
                                                strength
                                            )
                                        )
                                    )
                                ),
                                rating.concerns && rating.concerns.length > 0 && h('div', { className: 'mt-2' },
                                    h('span', { className: 'text-xs font-medium text-red-700' }, 'Concerns:'),
                                    h('ul', { className: 'mt-1 space-y-1' },
                                        rating.concerns.map((concern, idx) =>
                                            h('li', { key: idx, className: 'text-xs text-gray-600 flex items-start gap-1' },
                                                h('span', { className: 'text-red-500 mt-0.5' }, '•'),
                                                concern
                                            )
                                        )
                                    )
                                )
                            )
                        );
                    })
                )
            ),

            // Key Insights
            h('div', { className: 'grid grid-cols-1 md:grid-cols-2 gap-4' },
                // Strengths
                aiInsights.strengths && aiInsights.strengths.length > 0 && h('div', null,
                    h('h4', { className: 'text-sm font-semibold text-green-700 mb-2' }, 
                        h('i', { className: 'fas fa-check-circle mr-1' }),
                        'Key Strengths'
                    ),
                    h('ul', { className: 'space-y-1' },
                        aiInsights.strengths.map((strength, idx) =>
                            h('li', { key: idx, className: 'text-sm text-gray-600 flex items-start gap-2' },
                                h('i', { className: 'fas fa-check text-green-500 mt-0.5 text-xs' }),
                                strength
                            )
                        )
                    )
                ),

                // Concerns
                aiInsights.concerns && aiInsights.concerns.length > 0 && h('div', null,
                    h('h4', { className: 'text-sm font-semibold text-red-700 mb-2' }, 
                        h('i', { className: 'fas fa-exclamation-triangle mr-1' }),
                        'Primary Concerns'
                    ),
                    h('ul', { className: 'space-y-1' },
                        aiInsights.concerns.map((concern, idx) =>
                            h('li', { key: idx, className: 'text-sm text-gray-600 flex items-start gap-2' },
                                h('i', { className: 'fas fa-times text-red-500 mt-0.5 text-xs' }),
                                concern
                            )
                        )
                    )
                )
            ),

            // Recommendations
            aiInsights.recommendations && aiInsights.recommendations.length > 0 && h('div', { className: 'mt-6' },
                h('h4', { className: 'text-sm font-semibold text-blue-700 mb-2' }, 
                    h('i', { className: 'fas fa-lightbulb mr-1' }),
                    'Investment Recommendations'
                ),
                h('ul', { className: 'space-y-2' },
                    aiInsights.recommendations.map((rec, idx) =>
                        h('li', { key: idx, className: 'flex items-start gap-2' },
                            h('span', { className: 'text-blue-500 font-bold' }, `${idx + 1}.`),
                            h('span', { className: 'text-sm text-gray-700' }, rec)
                        )
                    )
                )
            ),

            // Timestamp
            aiInsights.timestamp && h('div', { className: 'mt-4 text-xs text-gray-500 text-right' },
                `Analysis performed: ${new Date(aiInsights.timestamp).toLocaleString()}`
            )
        )
    );
};

// Export
window.AIInsightsCard = AIInsightsCard; 