class AdminDashboard {
    constructor() {
        this.charts = {};
        this.currentPage = 1;
        this.refreshInterval = null;
        this.init();
    }

    init() {
        this.loadStats();
        this.loadUsers();
        this.loadAnalytics();
        this.setupEventListeners();
        this.startAutoRefresh();
    }

    setupEventListeners() {
        document.getElementById('refresh-users').addEventListener('click', () => {
            this.loadUsers();
        });

        document.getElementById('analytics-period').addEventListener('change', (e) => {
            this.loadAnalytics(e.target.value);
        });
    }

    startAutoRefresh() {
        this.refreshInterval = setInterval(() => {
            this.loadStats();
            this.loadUsers(this.currentPage, false);
        }, 30000);
    }

    async loadStats() {
        try {
            const response = await fetch('/admin/api/stats');
            const data = await response.json();
            
            document.getElementById('total-users').textContent = data.total_users;
            document.getElementById('verified-users').textContent = data.verified_users;
            document.getElementById('today-visits').textContent = data.today_visits;
            document.getElementById('today-signups').textContent = data.today_signups;
        } catch (error) {
            console.error('Error loading stats:', error);
        }
    }

    async loadUsers(page = 1, showLoading = true) {
        if (showLoading) {
            document.getElementById('users-tbody').innerHTML = `
                <tr>
                    <td colspan="10" class="loading-row">
                        <i class="fas fa-spinner fa-spin"></i> Loading users...
                    </td>
                </tr>
            `;
        }

        try {
            const response = await fetch(`/admin/api/users?page=${page}&per_page=10`);
            const data = await response.json();
            
            this.currentPage = page;
            this.renderUsers(data.users);
            this.renderPagination(data);
        } catch (error) {
            console.error('Error loading users:', error);
            document.getElementById('users-tbody').innerHTML = `
                <tr>
                    <td colspan="10" class="error-message">
                        Error loading users. Please try again.
                    </td>
                </tr>
            `;
        }
    }

    renderUsers(users) {
        const tbody = document.getElementById('users-tbody');
        
        if (users.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="10" style="text-align: center; padding: 40px; color: #6c757d;">
                        No users found.
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = users.map(user => `
            <tr data-user-id="${user.id}">
                <td>
                    <strong>${user.email}</strong>
                </td>
                <td>${user.first_name || ''} ${user.last_name || ''}</td>
                <td>
                    <span class="tier-badge tier-${user.subscription_tier || 'free'}">
                        ${this.getTierDisplayName(user.subscription_tier || 'free')}
                    </span>
                </td>
                <td>
                    <select class="status-dropdown user-update-field" 
                            data-user-id="${user.id}" data-field="is_verified">
                        <option value="true" ${user.is_verified ? 'selected' : ''}>Verified</option>
                        <option value="false" ${!user.is_verified ? 'selected' : ''}>Unverified</option>
                    </select>
                </td>
                <td>
                    <span class="usage-display">${user.search_count || 0}/${this.getSearchLimit(user)}</span>
                </td>
                <td>
                    <input type="number" class="search-cap-input user-update-field" value="${user.search_cap || this.getDefaultSearchLimit(user.subscription_tier)}" 
                           data-user-id="${user.id}" data-field="search_cap" min="0" max="100000" style="width: 80px;"
                           placeholder="Auto">
                </td>
                <td>
                    <span class="usage-display">${user.zip_search_count || 0}/${this.getZipSearchLimit(user)}</span>
                </td>
                <td>
                    <input type="number" class="zip-search-cap-input user-update-field" value="${user.zip_search_cap || ''}" 
                           data-user-id="${user.id}" data-field="zip_search_cap" min="0" max="100000" style="width: 80px;"
                           placeholder="Tier">
                </td>
                <td>
                    ${user.is_hardcoded_admin ? 
                        `<span class="status-badge status-permanent-admin" title="Permanent admin - cannot be changed">
                            <i class="fas fa-crown"></i> Permanent Admin
                        </span>` :
                        `<select class="status-dropdown user-update-field" 
                                data-user-id="${user.id}" data-field="is_admin">
                            <option value="true" ${user.is_admin ? 'selected' : ''}>Admin</option>
                            <option value="false" ${!user.is_admin ? 'selected' : ''}>User</option>
                        </select>`
                    }
                </td>
                <td>
                    <div class="action-buttons">
                        <button class="btn btn-sm btn-secondary" onclick="adminDashboard.resetSearches('${user.id}')" title="Reset search counts">
                            <i class="fas fa-redo"></i>
                        </button>
                        <button class="btn btn-sm btn-primary" onclick="adminDashboard.updateUser('${user.id}')" title="Save changes">
                            <i class="fas fa-save"></i> Save
                        </button>
                        <button class="btn btn-sm btn-success" onclick="openTrialModal('${user.id}', '${user.subscription_tier || 'free'}')" title="Grant trial">
                            <i class="fas fa-clock"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `).join('');

        this.attachUserEventListeners();
    }

    attachUserEventListeners() {
        // No-op, handled by onclick handlers now
    }

    getTierDisplayName(tier) {
        const tierNames = {
            'free': 'Free',
            'starter': 'Starter',
            'pro': 'Pro',
            'enterprise': 'Enterprise',
            'admin': 'Admin'
        };
        return tierNames[tier] || 'Free';
    }

    getSearchLimit(user) {
        // If user has a custom search cap set, use it
        if (user.search_cap !== null && user.search_cap !== undefined) {
            return user.search_cap;
        }

        // Return default tier limit
        return this.getDefaultSearchLimit(user.subscription_tier);
    }

    getDefaultSearchLimit(tier) {
        const tierLimits = {
            'free': 3,
            'starter': 20,
            'pro': 75,
            'enterprise': 200,
            'admin': 'Unlimited'
        };
        return tierLimits[tier] || 3;
    }

    getZipSearchLimit(user) {
        // If user has a custom ZIP search cap set, use it
        if (user.zip_search_cap !== null && user.zip_search_cap !== undefined) {
            return user.zip_search_cap;
        }

        // Return default tier limit
        return this.getDefaultZipSearchLimit(user.subscription_tier);
    }

    getDefaultZipSearchLimit(tier) {
        const tierLimits = {
            'free': 0,
            'starter': 1,
            'pro': 5,
            'enterprise': 12,
            'admin': 'Unlimited'
        };
        return tierLimits[tier] || 0;
    }

    getTrialStatus(user) {
        if (!user.trial_active) {
            return '<span class="text-muted">No Trial</span>';
        }

        const trialPlan = user.trial_plan || 'Unknown';
        const trialEnd = user.trial_end_date;
        
        if (trialEnd) {
            const endDate = new Date(trialEnd);
            const now = new Date();
            const daysLeft = Math.ceil((endDate - now) / (1000 * 60 * 60 * 24));
            
            if (daysLeft > 0) {
                return `
                    <span class="trial-badge">
                        <i class="fas fa-clock"></i> ${trialPlan.charAt(0).toUpperCase() + trialPlan.slice(1)} Trial
                    </span>
                    <div class="trial-countdown">${daysLeft} days left</div>
                `;
            } else {
                return `
                    <span class="trial-badge trial-expired">
                        <i class="fas fa-exclamation-triangle"></i> Trial Expired
                    </span>
                `;
            }
        }

        return `
            <span class="trial-badge">
                <i class="fas fa-clock"></i> ${trialPlan.charAt(0).toUpperCase() + trialPlan.slice(1)} Trial
            </span>
        `;
    }

    async updateUser(userId) {
        const row = document.querySelector(`tr[data-user-id="${userId}"]`);
        const fields = row.querySelectorAll('.user-update-field');
        
        // Get the user email from the row
        const userEmail = row.querySelector('td:first-child strong').textContent;
        
        const updateData = {};
        fields.forEach(field => {
            const fieldName = field.dataset.field;
            let value = field.value;

            if (field.type === 'checkbox' || (field.tagName === 'SELECT' && (value === 'true' || value === 'false'))) {
                value = (value === 'true');
            } else if (field.type === 'number') {
                // Handle empty values for caps - empty means use tier defaults
                if ((fieldName === 'zip_search_cap' || fieldName === 'search_cap') && value === '') {
                    value = null;
                } else {
                    value = parseInt(value, 10);
                    // Validate reasonable limits
                    if (fieldName === 'search_cap' && value > 100000) {
                        value = 100000;
                    }
                    if (fieldName === 'zip_search_cap' && value > 100000) {
                        value = 100000;
                    }
                }
            }
            updateData[fieldName] = value;
        });

        // Show loading state
        const saveButton = row.querySelector('.btn-primary');
        const originalText = saveButton.innerHTML;
        saveButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';
        saveButton.disabled = true;

        try {
            const response = await fetch(`/admin/api/users/${encodeURIComponent(userEmail)}/update`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(updateData)
            });

            const result = await response.json();
            
            if (result.success) {
                this.showMessage('User limits updated successfully! Changes saved to database.', 'success');
                this.loadUsers(this.currentPage, false); // Refresh the user list
            } else {
                this.showMessage(result.error || 'Failed to update user limits', 'error');
            }
        } catch (error) {
            console.error('Error updating user:', error);
            this.showMessage('An error occurred while updating the user limits.', 'error');
        } finally {
            // Restore button state
            saveButton.innerHTML = originalText;
            saveButton.disabled = false;
        }
    }

    renderPagination(data) {
        const container = document.getElementById('users-pagination');
        const { current_page, pages, has_prev, has_next } = data;
        
        let html = '';
        
        if (has_prev) {
            html += `<button onclick="adminDashboard.loadUsers(${current_page - 1})">Previous</button>`;
        }
        
        for (let i = Math.max(1, current_page - 2); i <= Math.min(pages, current_page + 2); i++) {
            html += `<button class="${i === current_page ? 'active' : ''}" 
                     onclick="adminDashboard.loadUsers(${i})">${i}</button>`;
        }
        
        if (has_next) {
            html += `<button onclick="adminDashboard.loadUsers(${current_page + 1})">Next</button>`;
        }
        
        container.innerHTML = html;
    }

    async loadAnalytics(days = 30) {
        try {
            const response = await fetch(`/admin/api/analytics?days=${days}`);
            const data = await response.json();
            
            this.renderCharts(data);
        } catch (error) {
            console.error('Error loading analytics:', error);
        }
    }

    renderCharts(data) {
        this.renderDailyUsersChart(data.daily_users);
        this.renderPageVisitsChart(data.daily_visits);
        this.renderSignupTrendsChart(data.signup_trends);
        this.renderUserGrowthChart(data.daily_users);
    }

    renderDailyUsersChart(data) {
        const ctx = document.getElementById('daily-users-chart').getContext('2d');
        
        if (this.charts.dailyUsers) {
            this.charts.dailyUsers.destroy();
        }

        this.charts.dailyUsers = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.map(d => this.formatChartDate(d.date)),
                datasets: [{
                    label: 'Daily Active Users',
                    data: data.map(d => d.count),
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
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
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }

    renderPageVisitsChart(data) {
        const ctx = document.getElementById('page-visits-chart').getContext('2d');
        
        if (this.charts.pageVisits) {
            this.charts.pageVisits.destroy();
        }

        this.charts.pageVisits = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.map(d => this.formatChartDate(d.date)),
                datasets: [{
                    label: 'Page Visits',
                    data: data.map(d => d.count),
                    backgroundColor: 'rgba(79, 172, 254, 0.8)',
                    borderColor: '#4facfe',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    renderSignupTrendsChart(data) {
        const ctx = document.getElementById('signup-trends-chart').getContext('2d');
        
        if (this.charts.signupTrends) {
            this.charts.signupTrends.destroy();
        }

        this.charts.signupTrends = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.map(d => this.formatChartDate(d.date)),
                datasets: [{
                    label: 'New Signups',
                    data: data.map(d => d.count),
                    borderColor: '#43e97b',
                    backgroundColor: 'rgba(67, 233, 123, 0.1)',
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
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }

    renderUserGrowthChart(data) {
        const ctx = document.getElementById('user-growth-chart').getContext('2d');
        
        if (this.charts.userGrowth) {
            this.charts.userGrowth.destroy();
        }

        let cumulative = 0;
        const cumulativeData = data.map(d => {
            cumulative += d.count;
            return cumulative;
        });

        this.charts.userGrowth = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.map(d => this.formatChartDate(d.date)),
                datasets: [{
                    label: 'Total Active Users',
                    data: cumulativeData,
                    borderColor: '#f093fb',
                    backgroundColor: 'rgba(240, 147, 251, 0.1)',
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
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
    }

    formatChartDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    }

    showMessage(message, type) {
        const existingMessage = document.querySelector('.admin-message');
        if (existingMessage) {
            existingMessage.remove();
        }

        const messageDiv = document.createElement('div');
        messageDiv.className = `admin-message ${type}-message`;
        messageDiv.textContent = message;
        
        document.querySelector('.admin-container').insertBefore(
            messageDiv, 
            document.querySelector('.admin-content')
        );

        setTimeout(() => {
            messageDiv.remove();
        }, 5000);
    }

    async resetSearches(userId) {
        if (!confirm('Are you sure you want to reset both regular and ZIP search counts for this user?')) {
            return;
        }

        // Get the user email from the row
        const row = document.querySelector(`tr[data-user-id="${userId}"]`);
        const userEmail = row.querySelector('td:first-child strong').textContent;

        try {
            const response = await fetch(`/admin/api/users/${encodeURIComponent(userEmail)}/reset_searches`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });

            const result = await response.json();
            
            if (result.success) {
                this.showMessage('Search counts reset successfully (including ZIP searches).', 'success');
                this.loadUsers(this.currentPage, false);
            } else {
                this.showMessage(result.error || 'Failed to reset searches.', 'error');
            }
        } catch (error) {
            console.error('Error resetting searches:', error);
            this.showMessage('An error occurred while resetting searches.', 'error');
        }
    }

    async endTrial(userId) {
        if (!confirm('Are you sure you want to end this user\'s trial? They will be reverted to their previous plan.')) {
            return;
        }

        // Get the user email from the row
        const row = document.querySelector(`tr[data-user-id="${userId}"]`);
        const userEmail = row.querySelector('td:first-child strong').textContent;

        try {
            const response = await fetch(`/admin/api/users/${encodeURIComponent(userEmail)}/end-trial`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });

            const result = await response.json();
            
            if (result.success) {
                this.showMessage('Trial ended successfully. User reverted to previous plan.', 'success');
                this.loadUsers(this.currentPage, false);
            } else {
                this.showMessage(result.error || 'Failed to end trial.', 'error');
            }
        } catch (error) {
            console.error('Error ending trial:', error);
            this.showMessage('An error occurred while ending the trial.', 'error');
        }
    }

    viewUserDetails(userId) {
        // Implement if needed
    }

    destroy() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
        }
        
        Object.values(this.charts).forEach(chart => {
            if (chart) chart.destroy();
        });
    }
}

document.addEventListener('DOMContentLoaded', function() {
    window.adminDashboard = new AdminDashboard();
});

window.addEventListener('beforeunload', function() {
    if (window.adminDashboard) {
        window.adminDashboard.destroy();
    }
});
