// PieChart Component - Simple fallback chart without Recharts dependency
const PieChart = ({ data, width = 400, height = 200, title = "Chart" }) => {
    const { createElement: h } = React;
    
    if (!data || !Array.isArray(data) || data.length === 0) {
        return h('div', { className: 'text-center text-gray-500 p-4' }, 'No data available');
    }
    
    try {
        // Simple fallback chart using HTML/CSS
        const total = data.reduce((sum, item) => sum + (item.value || 0), 0);
        
        return h('div', { className: 'chart-container' },
            h('h3', { className: 'text-sm font-semibold text-gray-700 mb-2' }, title),
            h('div', { 
                className: 'bg-white border rounded-lg p-4',
                style: { width: width, height: height }
            },
                h('div', { className: 'flex flex-wrap gap-2' },
                    data.map((item, index) => {
                        const percentage = total > 0 ? ((item.value || 0) / total) * 100 : 0;
                        const colors = ['bg-primary', 'bg-secondary', 'bg-success', 'bg-warning', 'bg-danger'];
                        const colorClass = colors[index % colors.length];
                        
                        return h('div', {
                            key: index,
                            className: 'flex items-center gap-2'
                        },
                            h('div', {
                                className: `${colorClass} w-4 h-4 rounded`
                            }),
                            h('span', { className: 'text-sm' }, item.name || `Item ${index}`),
                            h('span', { className: 'text-sm text-gray-500' }, `${percentage.toFixed(1)}%`)
                        );
                    })
                )
            )
        );
    } catch (error) {
        console.error('Error rendering PieChart:', error);
        return h('div', { className: 'text-center text-red-500 p-4' }, 'Chart error');
    }
};

// Expose to global scope
window.PieChart = PieChart; 