// LineChart Component - Simple fallback chart without Recharts dependency
const LineChart = ({ data, width = 400, height = 200, title = "Chart" }) => {
    const { createElement: h } = React;
    
    if (!data || !Array.isArray(data) || data.length === 0) {
        return h('div', { className: 'text-center text-gray-500 p-4' }, 'No data available');
    }
    
    try {
        // Simple fallback chart using HTML/CSS
        const maxValue = Math.max(...data.map(d => d.value || 0));
        const minValue = Math.min(...data.map(d => d.value || 0));
        const range = maxValue - minValue;
        
        return h('div', { className: 'chart-container' },
            h('h3', { className: 'text-sm font-semibold text-gray-700 mb-2' }, title),
            h('div', { 
                className: 'bg-white border rounded-lg p-4',
                style: { width: width, height: height }
            },
                h('div', { 
                    className: 'flex items-end justify-between h-32 gap-1',
                    style: { height: height - 60 }
                },
                    data.map((item, index) => {
                        const height = range > 0 ? ((item.value - minValue) / range) * 100 : 50;
                        return h('div', {
                            key: index,
                            className: 'bg-primary flex-1 rounded-t',
                            style: { 
                                height: `${height}%`,
                                minHeight: '4px'
                            }
                        });
                    })
                ),
                h('div', { className: 'flex justify-between text-xs text-gray-500 mt-2' },
                    data.map((item, index) => 
                        h('span', { key: index }, item.name || index)
                    )
                )
            )
        );
    } catch (error) {
        console.error('Error rendering LineChart:', error);
        return h('div', { className: 'text-center text-red-500 p-4' }, 'Chart error');
    }
};

// Expose to global scope
window.LineChart = LineChart; 