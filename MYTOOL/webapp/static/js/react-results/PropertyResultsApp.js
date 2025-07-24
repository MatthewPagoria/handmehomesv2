// PropertyResultsApp - Main React application for property results
const PropertyResultsApp = () => {
    const { createElement: h } = React;
    const [isLoading, setIsLoading] = React.useState(true);
    const [data, setData] = React.useState(null);
    const [error, setError] = React.useState(null);

    React.useEffect(() => {
        // Initialize data from window globals
        try {
            console.log('🔍 DEBUG: Starting PropertyResultsApp initialization');
            console.log('🔍 DEBUG: window.DataMapper available:', !!window.DataMapper);
            console.log('🔍 DEBUG: window.ResultsLayout available:', !!window.ResultsLayout);
            
            // Map the data using DataMapper
            const mappedData = window.DataMapper.mapPropertyData(
                window.propertyData,
                window.calculationsData,
                window.comprehensiveData,
                window.aiAnalysis
            );

            console.log('🔍 DEBUG: Mapped data result:', mappedData);

            if (!mappedData) {
                throw new Error('Failed to map property data');
            }

            setData(mappedData);
            setIsLoading(false);
            
            // Hide loading overlay
            setTimeout(() => {
                const loadingOverlay = document.getElementById('loading-overlay');
                if (loadingOverlay) {
                    loadingOverlay.style.display = 'none';
                }
            }, 500);
            
        } catch (err) {
            console.error('❌ ERROR: Error initializing property data:', err);
            setError(err.message);
            setIsLoading(false);
        }
    }, []);

    if (error) {
        console.log('🔍 DEBUG: Rendering error state');
        return h('div', { className: 'min-h-screen bg-gray-50 flex items-center justify-center' },
            h('div', { className: 'text-center' },
                h('div', { className: 'text-red-600 text-xl mb-4' }, 
                    h('i', { className: 'fas fa-exclamation-triangle text-4xl mb-4 block' }),
                    'Error Loading Property Data'
                ),
                h('p', { className: 'text-gray-600 mb-4' }, error),
                h('button', {
                    className: 'action-button action-primary',
                    onClick: () => window.location.href = '/'
                }, 'Return to Search')
            )
        );
    }

    if (isLoading || !data) {
        console.log('🔍 DEBUG: Rendering loading state');
        return h('div', { className: 'min-h-screen bg-gray-50 flex items-center justify-center' },
            h('div', { className: 'text-center' },
                h('div', { className: 'inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary' }),
                h('p', { className: 'mt-4 text-lg text-gray-700' }, 'Loading Property Analysis...')
            )
        );
    }

    console.log('🔍 DEBUG: Rendering main content with data:', data);
    return h(window.ResultsLayout, { data });
};

// Initialize the app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    console.log('🔍 DEBUG: DOM Content Loaded');
    console.log('🔍 DEBUG: React available:', !!React);
    console.log('🔍 DEBUG: ReactDOM available:', !!ReactDOM);
    
    // Set a timeout to show fallback content if React doesn't load
    const timeoutId = setTimeout(() => {
        console.error('❌ ERROR: React app failed to load within 10 seconds');
        showFallbackContent('React app failed to load within 10 seconds');
    }, 10000);
    
    // Check if we have the required data
    if (!window.propertyData || !window.calculationsData) {
        console.error('❌ ERROR: Missing required property data');
        console.log('🔍 DEBUG: propertyData:', window.propertyData);
        console.log('🔍 DEBUG: calculationsData:', window.calculationsData);
        clearTimeout(timeoutId);
        showFallbackContent('Missing required property data');
        return;
    }

    // Mount the React app
    try {
        console.log('🔍 DEBUG: Mounting React app');
        const root = document.getElementById('property-results-root');
        console.log('🔍 DEBUG: Root element found:', !!root);
        
        if (!root) {
            throw new Error('Root element not found');
        }
        
        ReactDOM.render(React.createElement(PropertyResultsApp), root);
        console.log('🔍 DEBUG: React app mounted successfully');
        clearTimeout(timeoutId);
    } catch (err) {
        console.error('❌ ERROR: Failed to mount React app:', err);
        clearTimeout(timeoutId);
        showFallbackContent(`Failed to mount React app: ${err.message}`);
    }
});

// Function to show fallback content
function showFallbackContent(errorMessage) {
    const loadingOverlay = document.getElementById('loading-overlay');
    const fallbackContent = document.getElementById('fallback-content');
    const debugInfo = document.getElementById('debug-info');
    
    if (loadingOverlay) {
        loadingOverlay.style.display = 'none';
    }
    
    if (fallbackContent && debugInfo) {
        fallbackContent.classList.remove('hidden');
        
        // Display debug information
        debugInfo.innerHTML = `
            <p><strong>Error:</strong> ${errorMessage}</p>
            <p><strong>Property Data Available:</strong> ${!!window.propertyData}</p>
            <p><strong>Calculations Available:</strong> ${!!window.calculationsData}</p>
            <p><strong>Comprehensive Data Available:</strong> ${!!window.comprehensiveData}</p>
            <p><strong>AI Analysis Available:</strong> ${!!window.aiAnalysis}</p>
            <p><strong>Property Address:</strong> ${window.propertyAddress || 'Not available'}</p>
            <p><strong>React Available:</strong> ${!!React}</p>
            <p><strong>ReactDOM Available:</strong> ${!!ReactDOM}</p>
            <p><strong>DataMapper Available:</strong> ${!!window.DataMapper}</p>
            <p><strong>ResultsLayout Available:</strong> ${!!window.ResultsLayout}</p>
            <hr class="my-4">
            <p><strong>Property Data Preview:</strong></p>
            <pre class="text-xs bg-gray-100 p-2 rounded overflow-auto max-h-32">${JSON.stringify(window.propertyData, null, 2).substring(0, 500)}...</pre>
            <p><strong>Calculations Preview:</strong></p>
            <pre class="text-xs bg-gray-100 p-2 rounded overflow-auto max-h-32">${JSON.stringify(window.calculationsData, null, 2).substring(0, 500)}...</pre>
        `;
    }
} 