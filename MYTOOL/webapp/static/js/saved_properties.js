class SavedPropertiesManager {
    constructor() {
        this.properties = [];
        this.init();
    }

    init() {
        this.loadProperties();
        this.setupEventListeners();
        this.setupExportFunctionality();
    }

    setupEventListeners() {
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('btn-remove')) {
                const propertyId = e.target.dataset.propertyId;
                this.removeProperty(propertyId);
            }
            
            if (e.target.classList.contains('btn-save-property')) {
                const propertyData = JSON.parse(e.target.dataset.property);
                this.saveProperty(propertyData);
            }
        });

        const searchInput = document.querySelector('#property-search');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => {
                this.filterProperties(e.target.value);
            });
        }

        const sortSelect = document.querySelector('#property-sort');
        if (sortSelect) {
            sortSelect.addEventListener('change', (e) => {
                this.sortProperties(e.target.value);
            });
        }
    }

    setupExportFunctionality() {
        const exportBtn = document.querySelector('#export-properties');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => {
                this.exportProperties();
            });
        }

        const exportCsvBtn = document.querySelector('#export-csv');
        if (exportCsvBtn) {
            exportCsvBtn.addEventListener('click', () => {
                this.exportToCSV();
            });
        }

        const exportPdfBtn = document.querySelector('#export-pdf');
        if (exportPdfBtn) {
            exportPdfBtn.addEventListener('click', () => {
                this.exportToPDF();
            });
        }
    }

    async loadProperties() {
        try {
            const response = await fetch('/api/saved-properties');
            if (response.ok) {
                this.properties = await response.json();
                this.renderProperties();
            }
        } catch (error) {
            console.error('Failed to load saved properties:', error);
        }
    }

    async saveProperty(propertyData) {
        try {
            const response = await fetch('/api/saved-properties', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(propertyData)
            });

            if (response.ok) {
                const savedProperty = await response.json();
                this.properties.push(savedProperty);
                this.renderProperties();
                this.showNotification('Property saved successfully!', 'success');
            }
        } catch (error) {
            console.error('Failed to save property:', error);
            this.showNotification('Failed to save property', 'error');
        }
    }

    async removeProperty(propertyId) {
        if (!confirm('Are you sure you want to remove this property?')) {
            return;
        }

        try {
            const response = await fetch(`/api/saved-properties/${propertyId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                this.properties = this.properties.filter(p => p.id !== propertyId);
                this.renderProperties();
                this.showNotification('Property removed successfully!', 'success');
            }
        } catch (error) {
            console.error('Failed to remove property:', error);
            this.showNotification('Failed to remove property', 'error');
        }
    }

    filterProperties(searchTerm) {
        const filtered = this.properties.filter(property => 
            property.address.toLowerCase().includes(searchTerm.toLowerCase()) ||
            property.city.toLowerCase().includes(searchTerm.toLowerCase()) ||
            property.state.toLowerCase().includes(searchTerm.toLowerCase())
        );
        this.renderProperties(filtered);
    }

    sortProperties(sortBy) {
        let sorted = [...this.properties];
        
        switch (sortBy) {
            case 'price-asc':
                sorted.sort((a, b) => a.list_price - b.list_price);
                break;
            case 'price-desc':
                sorted.sort((a, b) => b.list_price - a.list_price);
                break;
            case 'date-asc':
                sorted.sort((a, b) => new Date(a.saved_date) - new Date(b.saved_date));
                break;
            case 'date-desc':
                sorted.sort((a, b) => new Date(b.saved_date) - new Date(a.saved_date));
                break;
            case 'roi-desc':
                sorted.sort((a, b) => (b.roi || 0) - (a.roi || 0));
                break;
        }
        
        this.renderProperties(sorted);
    }

    renderProperties(propertiesToRender = this.properties) {
        const container = document.querySelector('#saved-properties-container');
        if (!container) return;

        if (propertiesToRender.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <h3>No saved properties</h3>
                    <p>Start analyzing properties to save them here.</p>
                </div>
            `;
            return;
        }

        container.innerHTML = propertiesToRender.map(property => `
            <div class="property-card" data-property-id="${property.id}">
                <div class="property-header">
                    <div class="property-address">${property.address}</div>
                    <div class="property-price">$${property.list_price?.toLocaleString()}</div>
                </div>
                <div class="property-details">
                    <div class="detail-item">
                        <span class="detail-label">Beds/Baths:</span>
                        <span class="detail-value">${property.beds}/${property.baths_full}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Square Feet:</span>
                        <span class="detail-value">${property.sqft?.toLocaleString()}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Estimated Rent:</span>
                        <span class="detail-value">$${property.estimated_rent?.toLocaleString()}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Cash Flow:</span>
                        <span class="detail-value ${property.cash_flow >= 0 ? 'positive' : 'negative'}">
                            $${property.cash_flow?.toLocaleString()}
                        </span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">ROI:</span>
                        <span class="detail-value">${property.roi?.toFixed(2)}%</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Saved:</span>
                        <span class="detail-value">${new Date(property.saved_date).toLocaleDateString()}</span>
                    </div>
                </div>
                <div class="property-actions">
                    <a href="/property/${property.id}" class="btn-view">View Details</a>
                    <button class="btn-remove" data-property-id="${property.id}">Remove</button>
                </div>
            </div>
        `).join('');
    }

    exportToCSV() {
        const headers = ['Address', 'Price', 'Beds', 'Baths', 'Sqft', 'Estimated Rent', 'Cash Flow', 'ROI', 'Saved Date'];
        const rows = this.properties.map(p => [
            p.address,
            p.list_price,
            p.beds,
            p.baths_full,
            p.sqft,
            p.estimated_rent,
            p.cash_flow,
            p.roi,
            p.saved_date
        ]);

        const csvContent = [headers, ...rows]
            .map(row => row.map(field => `"${field}"`).join(','))
            .join('\n');

        this.downloadFile(csvContent, 'saved-properties.csv', 'text/csv');
    }

    exportToPDF() {
        window.print();
    }

    exportProperties() {
        const data = {
            properties: this.properties,
            exported_at: new Date().toISOString(),
            total_count: this.properties.length
        };

        this.downloadFile(
            JSON.stringify(data, null, 2),
            'saved-properties.json',
            'application/json'
        );
    }

    downloadFile(content, filename, contentType) {
        const blob = new Blob([content], { type: contentType });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
    }

    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.textContent = message;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.classList.add('show');
        }, 100);
        
        setTimeout(() => {
            notification.classList.remove('show');
            setTimeout(() => {
                document.body.removeChild(notification);
            }, 300);
        }, 3000);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.savedPropertiesManager = new SavedPropertiesManager();
});

// Saved Properties Interactive JavaScript
document.addEventListener('DOMContentLoaded', function() {
    initializeSavedProperties();
});

function initializeSavedProperties() {
    initializeCharts();
    initializeTabs();
    initializeAnalytics();
    initializeActions();
    initializeModals();
    initializeTooltips();
    initializeExpandableDetails();
}

// Chart.js Configuration and Initialization
function initializeCharts() {
    // Get all property data from the JSON islands first
    const allPropertiesData = {};
    document.querySelectorAll('script[type="application/json"][id^="property-data-"]').forEach(script => {
        const propertyId = script.id.replace('property-data-', '');
        try {
            allPropertiesData[propertyId] = JSON.parse(script.textContent);
        } catch (e) {
            console.error('Error parsing property data for ' + propertyId, e);
        }
    });

    // Initialize expense charts
    document.querySelectorAll('.expense-chart').forEach(canvas => {
        const propertyId = canvas.dataset.propertyId;
        const propertyCalculations = allPropertiesData[propertyId];
        
        if (propertyCalculations && propertyCalculations.expense_breakdown) {
            createExpenseChart(canvas, propertyCalculations.expense_breakdown);
        }
    });

    // Initialize projection charts
    document.querySelectorAll('.projection-chart').forEach(canvas => {
        const propertyId = canvas.dataset.propertyId;
        const propertyCalculations = allPropertiesData[propertyId];
        
        if (propertyCalculations && propertyCalculations.future_projections) {
            createProjectionChart(canvas, propertyCalculations.future_projections);
        }
    });

    // Initialize full projection charts
    document.querySelectorAll('.projection-chart-full').forEach(canvas => {
        const propertyId = canvas.dataset.propertyId;
        const propertyCalculations = allPropertiesData[propertyId];
        
        if (propertyCalculations && propertyCalculations.future_projections) {
            createFullProjectionChart(canvas, propertyCalculations.future_projections);
        }
    });
}

function createExpenseChart(canvas, expenseData) {
    const ctx = canvas.getContext('2d');
    
    // Filter out total_expenses and prepare data
    const labels = [];
    const data = [];
    const colors = [
        '#667eea', '#764ba2', '#f093fb', '#f5576c', 
        '#11998e', '#38ef7d', '#fc466b', '#3f5efb',
        '#fbbf24', '#f59e0b', '#10b981', '#059669'
    ];

    Object.entries(expenseData).forEach(([key, value]) => {
        if (key !== 'total_expenses' && value > 0) {
            labels.push(key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()));
            data.push(value);
        }
    });

    if (data.length === 0) {
        // Create empty chart with message
        ctx.fillStyle = '#718096';
        ctx.font = '12px Arial';
        ctx.textAlign = 'center';
        ctx.fillText('No expense data available', canvas.width / 2, canvas.height / 2);
        return;
    }

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors.slice(0, data.length),
                borderWidth: 2,
                borderColor: '#ffffff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.label + ': $' + context.parsed.toLocaleString();
                        }
                    }
                }
            },
            cutout: '60%'
        }
    });
}

function createProjectionChart(canvas, projectionData) {
    const ctx = canvas.getContext('2d');
    
    // Get years data (first 10 years for mini chart)
    const years = projectionData.years_data ? projectionData.years_data.slice(0, 11) : Array.from({length: 11}, (_, i) => i);
    const propertyValues = projectionData.property_values ? projectionData.property_values.slice(0, 11) : [];
    
    if (propertyValues.length === 0) {
        ctx.fillStyle = '#718096';
        ctx.font = '12px Arial';
        ctx.textAlign = 'center';
        ctx.fillText('No projection data', canvas.width / 2, canvas.height / 2);
        return;
    }

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: years,
            datasets: [{
                label: 'Property Value',
                data: propertyValues,
                borderColor: '#667eea',
                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    callbacks: {
                        label: function(context) {
                            const label = context.dataset.label || '';
                            const value = context.parsed.y;
                            return label + ': $' + Math.round(value).toLocaleString();
                        }
                    }
                }
            },
            scales: {
                x: {
                    display: false
                },
                y: {
                    display: false
                }
            },
            elements: {
                point: {
                    radius: 0
                }
            }
        }
    });
}

function createFullProjectionChart(canvas, projectionData) {
    const ctx = canvas.getContext('2d');
    
    const years = projectionData.years_data || Array.from({length: 31}, (_, i) => i);
    const propertyValues = projectionData.property_values || [];
    const loanBalances = projectionData.loan_balances || [];

    if (propertyValues.length === 0) {
        ctx.fillStyle = '#718096';
        ctx.font = '14px Arial';
        ctx.textAlign = 'center';
        ctx.fillText('No projection data available', canvas.width / 2, canvas.height / 2);
        return;
    }

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: years,
            datasets: [{
                label: 'Property Value',
                data: propertyValues,
                borderColor: '#667eea',
                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4
            }, {
                label: 'Loan Balance',
                data: loanBalances,
                borderColor: '#f59e0b',
                backgroundColor: 'rgba(245, 158, 11, 0.1)',
                borderWidth: 2,
                borderDash: [5, 5],
                fill: false,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: {
                        usePointStyle: true,
                        padding: 20
                    }
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    callbacks: {
                        label: function(context) {
                            const label = context.dataset.label || '';
                            const value = context.parsed.y;
                            return label + ': $' + Math.round(value).toLocaleString();
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: 'Years'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: 'Value ($)'
                    },
                    ticks: {
                        callback: function(value) {
                            return '$' + (value / 1000) + 'k';
                        }
                    }
                }
            },
            interaction: {
                mode: 'nearest',
                axis: 'x',
                intersect: false
            }
        }
    });
}

// Tab System
function initializeTabs() {
    document.querySelectorAll('.tab-btn').forEach(button => {
        button.addEventListener('click', function() {
            const tabName = this.dataset.tab;
            const propertyCard = this.closest('.property-card');
            
            // Update active tab button
            propertyCard.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
            
            // Update active tab content
            propertyCard.querySelectorAll('.tab-content').forEach(content => {
                content.classList.remove('active');
                if (content.dataset.tab === tabName) {
                    content.classList.add('active');
                }
            });
        });
    });
}

// Analytics Toggle
function initializeAnalytics() {
    document.querySelectorAll('.toggle-analytics-btn').forEach(button => {
        button.addEventListener('click', function() {
            const analyticsContent = this.closest('.investment-analytics').querySelector('.analytics-content');
            const icon = this.querySelector('i');
            
            analyticsContent.style.maxHeight = analyticsContent.style.maxHeight ? null : analyticsContent.scrollHeight + "px";
            icon.classList.toggle('fa-chevron-up');
            icon.classList.toggle('fa-chevron-down');
        });
    });
}

// Action Buttons
function initializeActions() {
    // Favorite button
    document.querySelectorAll('.favorite-btn').forEach(button => {
        button.addEventListener('click', function() {
            const propertyId = this.dataset.propertyId;
            toggleFavorite(propertyId, this);
        });
    });

    // Delete button
    document.querySelectorAll('.delete-btn').forEach(button => {
        button.addEventListener('click', function() {
            const propertyId = this.dataset.propertyId;
            showDeleteConfirmation(propertyId);
        });
    });

    // Mark as sold button
    document.querySelectorAll('.mark-sold-btn').forEach(button => {
        button.addEventListener('click', function() {
            const propertyId = this.dataset.propertyId;
            showMarkSoldConfirmation(propertyId);
        });
    });
}

// Expandable Details
function initializeExpandableDetails() {
    document.querySelectorAll('.expand-btn').forEach(button => {
        button.addEventListener('click', function() {
            const propertyCard = this.closest('.property-card');
            const expandableDetails = propertyCard.querySelector('.expandable-details');
            const icon = this.querySelector('i');
            
            if (expandableDetails) {
                if (!propertyCard.classList.contains('is-expanded')) {
                    propertyCard.classList.add('is-expanded');
                    icon.className = 'fas fa-compress-alt';
                    expandableDetails.style.maxHeight = expandableDetails.scrollHeight + "px";
                } else {
                    propertyCard.classList.remove('is-expanded');
                    icon.className = 'fas fa-expand-alt';
                    expandableDetails.style.maxHeight = null;
                }
            }
        });
    });
}

// Modal System
function initializeModals() {
    const modal = document.getElementById('confirmationModal');
    if (!modal) return;
    
    const modalClose = modal.querySelector('.modal-close');
    const modalCancel = modal.querySelector('#modalCancel');
    
    if (modalClose) modalClose.addEventListener('click', hideModal);
    if (modalCancel) modalCancel.addEventListener('click', hideModal);
    
    // Close modal when clicking outside
    modal.addEventListener('click', function(e) {
        if (e.target === modal) {
            hideModal();
        }
    });
}

function showModal(message, onConfirm) {
    const modal = document.getElementById('confirmationModal');
    if (!modal) return;
    
    const modalMessage = modal.querySelector('#modalMessage');
    const modalConfirm = modal.querySelector('#modalConfirm');
    
    if (modalMessage) modalMessage.textContent = message;
    modal.classList.add('active');
    
    // Remove previous event listeners
    if (modalConfirm) {
        const newConfirmBtn = modalConfirm.cloneNode(true);
        modalConfirm.parentNode.replaceChild(newConfirmBtn, modalConfirm);
        
        newConfirmBtn.addEventListener('click', function() {
            hideModal();
            if (onConfirm) onConfirm();
        });
    }
}

function hideModal() {
    const modal = document.getElementById('confirmationModal');
    if (modal) modal.classList.remove('active');
}

// Tooltips
function initializeTooltips() {
    // CSS-based tooltips are sufficient for now
}

// API Functions
const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');

function toggleFavorite(propertyId, button) {
    fetch(`/user/toggle_favorite/${propertyId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRF-TOKEN': csrfToken
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            const icon = button.querySelector('i');
            button.classList.toggle('favorited', data.is_favorite);
            icon.className = data.is_favorite ? 'fas fa-star' : 'far fa-star';
            button.dataset.tooltip = data.is_favorite ? 'Remove from favorites' : 'Add to favorites';
            showNotification('Favorite status updated!', 'success');
        } else {
            showNotification(data.error || 'Failed to update favorite status.', 'error');
        }
    })
    .catch(error => {
        console.error('Error toggling favorite:', error);
    });
}

function showDeleteConfirmation(propertyId) {
    showModal('Are you sure you want to remove this property from your portfolio?', function() {
        deleteProperty(propertyId);
    });
}

function showMarkSoldConfirmation(propertyId) {
    showModal('Mark this property as sold? This will move it to your sold properties archive.', function() {
        markPropertyAsSold(propertyId);
    });
}

function deleteProperty(propertyId) {
    fetch(`/user/delete_property/${propertyId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRF-TOKEN': csrfToken
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            const propertyCard = document.querySelector(`.property-card[data-property-id="${propertyId}"]`);
            if (propertyCard) {
                propertyCard.style.animation = 'fadeOut 0.3s ease-out';
                setTimeout(() => {
                    propertyCard.remove();
                    showNotification('Property removed from portfolio.', 'success');
                    // Refresh the page to recalculate stats
                    setTimeout(() => {
                        window.location.reload();
                    }, 500);
                }, 300);
            }
        } else {
            showNotification(data.error || 'Failed to remove property.', 'error');
        }
    })
    .catch(error => {
        console.error('Error deleting property:', error);
        showNotification('Error removing property.', 'error');
    });
}

function markPropertyAsSold(propertyId) {
    fetch(`/user/mark_sold/${propertyId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRF-TOKEN': csrfToken
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Property marked as sold and archived.', 'success');
            const propertyCard = document.querySelector(`.property-card[data-property-id="${propertyId}"]`);
            if (propertyCard) {
                propertyCard.style.animation = 'fadeOut 0.3s ease-out';
                setTimeout(() => {
                    propertyCard.remove();
                }, 300);
            }
        } else {
            showNotification(data.error || 'Failed to mark property as sold.', 'error');
        }
    })
    .catch(error => {
        console.error('Error marking property as sold:', error);
        showNotification('Error marking property as sold.', 'error');
    });
}

// Utility Functions
function showNotification(message, type) {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.classList.add('show');
    }, 10);

    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 300);
    }, 3000);
}

// Inject CSS for notifications
const style = document.createElement('style');
style.textContent = `
    .notification {
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 12px 20px;
        border-radius: 8px;
        color: white;
        font-weight: 600;
        z-index: 10000;
        transform: translateX(120%);
        transition: transform 0.3s ease-out;
    }
    .notification.show {
        transform: translateX(0);
    }
    .notification-success {
        background: #10b981;
    }
    .notification-error {
        background: #ef4444;
    }
    @keyframes fadeOut {
        from { opacity: 1; transform: scale(1); }
        to { opacity: 0; transform: scale(0.95); }
    }
    .property-card.is-expanded .expandable-details {
        max-height: 1000px; /* or a sufficiently large value */
    }
    .expandable-details, .analytics-content {
        max-height: 0;
        overflow: hidden;
        transition: max-height 0.5s ease-in-out;
    }
`;
document.head.appendChild(style);
