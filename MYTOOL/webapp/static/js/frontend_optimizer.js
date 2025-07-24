class FrontendOptimizer {
    constructor() {
        this.cache = new Map();
        this.requestQueue = [];
        this.isProcessing = false;
        this.init();
    }

    init() {
        this.setupLazyLoading();
        this.setupRequestOptimization();
        this.setupCacheManagement();
        this.setupPerformanceMonitoring();
    }

    setupLazyLoading() {
        if ('IntersectionObserver' in window) {
            const imageObserver = new IntersectionObserver((entries, observer) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const img = entry.target;
                        img.src = img.dataset.src;
                        img.classList.remove('lazy');
                        observer.unobserve(img);
                    }
                });
            });

            document.querySelectorAll('img[data-src]').forEach(img => {
                imageObserver.observe(img);
            });
        }
    }

    setupRequestOptimization() {
        this.debounce = (func, wait) => {
            let timeout;
            return function executedFunction(...args) {
                const later = () => {
                    clearTimeout(timeout);
                    func(...args);
                };
                clearTimeout(timeout);
                timeout = setTimeout(later, wait);
            };
        };

        const optimizedSearch = this.debounce((query) => {
            this.performSearch(query);
        }, 300);

        const searchInput = document.querySelector('#address-input');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => {
                optimizedSearch(e.target.value);
            });
        }
    }

    setupCacheManagement() {
        this.cacheTimeout = 5 * 60 * 1000; // 5 minutes
        
        setInterval(() => {
            const now = Date.now();
            for (const [key, value] of this.cache.entries()) {
                if (now - value.timestamp > this.cacheTimeout) {
                    this.cache.delete(key);
                }
            }
        }, 60000); // Clean cache every minute
    }

    setupPerformanceMonitoring() {
        if ('PerformanceObserver' in window) {
            const observer = new PerformanceObserver((list) => {
                for (const entry of list.getEntries()) {
                    if (entry.entryType === 'navigation') {
                        console.log('Page load time:', entry.loadEventEnd - entry.loadEventStart);
                    }
                }
            });
            observer.observe({ entryTypes: ['navigation'] });
        }
    }

    async performSearch(query) {
        if (!query || query.length < 3) return;

        const cacheKey = `search_${query}`;
        const cached = this.cache.get(cacheKey);
        
        if (cached) {
            this.displaySearchResults(cached.data);
            return;
        }

        try {
            const response = await fetch('/api/search/suggestions', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ query })
            });

            if (response.ok) {
                const data = await response.json();
                this.cache.set(cacheKey, {
                    data,
                    timestamp: Date.now()
                });
                this.displaySearchResults(data);
            }
        } catch (error) {
            console.warn('Search request failed:', error);
        }
    }

    displaySearchResults(results) {
        const container = document.querySelector('#search-suggestions');
        if (!container) return;

        container.innerHTML = '';
        
        if (results && results.length > 0) {
            results.forEach(result => {
                const item = document.createElement('div');
                item.className = 'suggestion-item';
                item.textContent = result.address;
                item.addEventListener('click', () => {
                    document.querySelector('#address-input').value = result.address;
                    container.innerHTML = '';
                });
                container.appendChild(item);
            });
        }
    }

    preloadCriticalResources() {
        const criticalResources = [
            '/static/css/styles.css',
            '/static/js/main.js'
        ];

        criticalResources.forEach(resource => {
            const link = document.createElement('link');
            link.rel = 'preload';
            link.href = resource;
            link.as = resource.endsWith('.css') ? 'style' : 'script';
            document.head.appendChild(link);
        });
    }

    optimizeImages() {
        const images = document.querySelectorAll('img');
        images.forEach(img => {
            if (!img.loading) {
                img.loading = 'lazy';
            }
        });
    }

    enableServiceWorker() {
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.register('/static/js/sw.js')
                .then(registration => {
                    console.log('Service Worker registered:', registration);
                })
                .catch(error => {
                    console.log('Service Worker registration failed:', error);
                });
        }
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.frontendOptimizer = new FrontendOptimizer();
});
