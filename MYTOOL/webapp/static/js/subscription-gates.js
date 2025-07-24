/**
 * Comprehensive Subscription Feature Gating System
 * Handles search locking, feature restrictions, and upgrade prompts
 * 
 * ============================================================================
 * TEMPORARY TESTING MODE - SEARCH BAR LOCKING DISABLED
 * ============================================================================
 * The search bar locking has been temporarily disabled for testing.
 * To re-enable, search for "TEMPORARILY DISABLED" and uncomment the code.
 * ============================================================================
 */
class SubscriptionGates {
    constructor() {
        this.init();
        this.setupFeatureGating();
    }

    init() {
        console.log('🔒 SubscriptionGates initialized');
        this.userTier = this.getUserTier();
        this.hasSubscriptionPlan = this.getHasSubscriptionPlan();
        
        // TEMPORARILY DISABLED FOR TESTING - REMOVE THESE COMMENTS TO RE-ENABLE
        // Check if search should be locked
        // if (!this.hasSubscriptionPlan) {
        //     this.lockSearchBar();
        // }
        
        console.log('🧪 [TESTING MODE] Search bar locking disabled for testing');
    }

    getUserTier() {
        // Get user tier from body data attribute
        const body = document.body;
        return body.dataset.userTier || null;
    }

    getHasSubscriptionPlan() {
        // Check if user has selected a subscription plan
        const body = document.body;
        return body.classList.contains('has-subscription-plan');
    }

    lockSearchBar() {
        console.log('🔒 Locking search bar - no subscription plan selected');
        
        const searchInput = document.getElementById('address-input');
        const searchButton = document.querySelector('button[type="submit"]');
        const searchForm = document.getElementById('property-search-form');
        
        if (searchInput && searchButton) {
            // Disable the input and button
            searchInput.disabled = true;
            searchButton.disabled = true;
            
            // Add lock styling
            searchInput.style.backgroundColor = '#f8f9fa';
            searchInput.style.borderColor = '#dee2e6';
            searchInput.style.cursor = 'not-allowed';
            searchButton.style.cursor = 'not-allowed';
            searchButton.style.opacity = '0.6';
            
            // Change placeholder to guide user
            searchInput.placeholder = "🔒 Visit pricing page to select a plan before searching";
            
            // Add click handler to show modal
            const showUpgradeModal = (e) => {
                e.preventDefault();
                e.stopPropagation();
                this.showPlanSelectionModal();
                return false;
            };
            
            searchInput.addEventListener('click', showUpgradeModal);
            searchButton.addEventListener('click', showUpgradeModal);
            
            if (searchForm) {
                searchForm.addEventListener('submit', showUpgradeModal);
            }
        }
    }

    showPlanSelectionModal() {
        console.log('📋 Showing plan selection modal');
        
        // Remove any existing modal
        const existingModal = document.getElementById('plan-selection-modal');
        if (existingModal) {
            existingModal.remove();
        }
        
        // Create modal HTML
        const modalHTML = `
            <div id="plan-selection-modal" class="subscription-modal" style="
                position: fixed; 
                top: 0; 
                left: 0; 
                width: 100vw; 
                height: 100vh; 
                background: rgba(0,0,0,0.7); 
                z-index: 999999; 
                display: flex; 
                align-items: center; 
                justify-content: center;
            ">
                <div class="modal-content" style="
                    background: white; 
                    border-radius: 16px; 
                    padding: 2rem; 
                    max-width: 500px; 
                    margin: 20px; 
                    box-shadow: 0 10px 40px rgba(0,0,0,0.3);
                    text-align: center;
                ">
                    <div style="margin-bottom: 1.5rem;">
                        <i class="fas fa-lock" style="font-size: 3rem; color: #6c757d; margin-bottom: 1rem;"></i>
                        <h3 style="margin-bottom: 1rem; color: #495057;">Select a Plan to Start Searching</h3>
                        <p style="color: #6c757d; margin-bottom: 1.5rem;">
                            Choose a subscription plan to unlock property analysis features. 
                            Even our free plan gives you 3 property searches per month!
                        </p>
                    </div>
                    
                    <div style="display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap;">
                        <a href="/pricing" class="btn btn-primary btn-lg" style="
                            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                            border: none;
                            padding: 12px 24px;
                            text-decoration: none;
                            border-radius: 8px;
                            color: white;
                            font-weight: 600;
                        ">
                            <i class="fas fa-rocket me-2"></i>Choose Plan
                        </a>
                        <button onclick="SubscriptionGates.closeModal()" class="btn btn-secondary" style="
                            background: #6c757d;
                            border: none;
                            padding: 12px 24px;
                            border-radius: 8px;
                            color: white;
                        ">
                            Close
                        </button>
                    </div>
                </div>
            </div>
        `;
        
        // Add modal to page
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        
        // Auto-close after 10 seconds
        setTimeout(() => {
            this.closeModal();
        }, 10000);
    }

    static closeModal() {
        const modal = document.getElementById('plan-selection-modal');
        if (modal) {
            modal.remove();
        }
    }

    setupFeatureGating() {
        console.log('🎯 Setting up feature gating for tier:', this.userTier);
        
        // Apply feature gates based on user tier
        if (this.userTier) {
            this.applyTierBasedGating(this.userTier);
        }
    }

    applyTierBasedGating(tier) {
        const tierConfig = {
            'free': {
                searches: 3,
                features: ['basic_property_info', 'property_photos', 'basic_rent_estimate']
            },
            'starter': {
                searches: 20,
                features: ['basic_property_info', 'property_photos', 'basic_rent_estimate', 
                          'cash_flow_analysis', 'investment_metrics', 'basic_projections_5yr']
            },
            'pro': {
                searches: 75,
                features: ['basic_property_info', 'property_photos', 'basic_rent_estimate',
                          'cash_flow_analysis', 'investment_metrics', 'basic_projections_5yr',
                          'ai_insights', 'advanced_projections_30yr', 'sensitivity_analysis', 'export_pdf']
            },
            'enterprise': {
                searches: 200,
                features: ['basic_property_info', 'property_photos', 'basic_rent_estimate',
                          'cash_flow_analysis', 'investment_metrics', 'basic_projections_5yr',
                          'ai_insights', 'advanced_projections_30yr', 'sensitivity_analysis', 'export_pdf',
                          'team_management', 'api_access', 'white_label_reports']
            }
        };

        const config = tierConfig[tier] || tierConfig['free'];
        console.log('📊 Applying feature gates for', tier, 'tier:', config);

        // Lock features not available in current tier
        this.lockUnavailableFeatures(config.features);
    }

    lockUnavailableFeatures(availableFeatures) {
        // Define all possible features and their selectors
        const featureSelectors = {
            'cash_flow_analysis': '.expense-breakdown-container, .cash-flow-section',
            'investment_metrics': '.investment-metrics-container, .dscr-section, .cap-rate-section',
            'basic_projections_5yr': '.projections-5yr-container, .future-projections-5yr',
            'ai_insights': '.ai-analysis-container, .ai-insights-section',
            'advanced_projections_30yr': '.projections-30yr-container, .future-projections-30yr',
            'sensitivity_analysis': '.sensitivity-analysis-container, .what-if-scenarios',
            'export_pdf': '.pdf-export-container, #export-report-btn',
            'team_management': '.team-features-container, .collaboration-tools',
            'api_access': '.api-access-container, .integration-tools'
        };

        // Lock features not in availableFeatures
        Object.keys(featureSelectors).forEach(feature => {
            if (!availableFeatures.includes(feature)) {
                const selectors = featureSelectors[feature];
                const elements = document.querySelectorAll(selectors);
                
                elements.forEach(element => {
                    this.lockFeatureElement(element, feature);
                });
            }
        });
    }

    lockFeatureElement(element, featureName) {
        if (!element) return;

        // Add locked styling
        element.style.position = 'relative';
        element.style.opacity = '0.6';
        element.style.pointerEvents = 'none';
        
        // Add lock overlay
        const overlay = document.createElement('div');
        overlay.className = 'feature-lock-overlay';
        overlay.style.cssText = `
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(255, 255, 255, 0.9);
            backdrop-filter: blur(2px);
            border-radius: 8px;
            border: 2px dashed #dee2e6;
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 10;
            cursor: pointer;
        `;
        
        const lockContent = document.createElement('div');
        lockContent.style.cssText = `
            text-align: center;
            padding: 20px;
            max-width: 300px;
        `;
        
        const upgradeRequirements = {
            'cash_flow_analysis': 'starter',
            'investment_metrics': 'starter', 
            'basic_projections_5yr': 'starter',
            'ai_insights': 'pro',
            'advanced_projections_30yr': 'pro',
            'sensitivity_analysis': 'pro',
            'export_pdf': 'pro',
            'team_management': 'enterprise',
            'api_access': 'enterprise'
        };
        
        const requiredTier = upgradeRequirements[featureName] || 'pro';
        
        lockContent.innerHTML = `
            <i class="fas fa-lock" style="font-size: 2rem; color: #6c757d; margin-bottom: 10px;"></i>
            <h6 style="color: #495057; margin-bottom: 8px;">${this.getFeatureDisplayName(featureName)}</h6>
            <p style="color: #6c757d; font-size: 0.85rem; margin-bottom: 12px;">
                ${this.getFeatureDescription(featureName)}
            </p>
            <a href="/pricing" class="btn btn-primary btn-sm" style="
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                border: none;
                font-size: 0.8rem;
                padding: 6px 12px;
                text-decoration: none;
                color: white;
            ">
                <i class="fas fa-arrow-up me-1"></i>Upgrade
            </a>
        `;
        
        overlay.appendChild(lockContent);
        element.appendChild(overlay);
        
        // Add click handler for overlay
        overlay.addEventListener('click', (e) => {
            e.stopPropagation();
            this.showUpgradeModal(featureName, requiredTier);
        });
    }

    getFeatureDisplayName(featureName) {
        const displayNames = {
            'cash_flow_analysis': 'Cash Flow Analysis',
            'investment_metrics': 'Investment Metrics',
            'basic_projections_5yr': '5-Year Projections',
            'ai_insights': 'AI Insights',
            'ai_analysis': 'AI Analysis',
            'market_analysis': 'Market Analysis',
            'value_add_blueprints': 'Value-Add Blueprints',
            'break_even_analysis': 'Break-Even Analysis',
            'future_projections': 'Future Projections',
            'rent_estimate': 'Rent Estimate',
            'risk_assessment': 'Risk Assessment',
            'detailed_analysis': 'Detailed Analysis',
            'buy_hold_projections': 'Buy & Hold Projections',
            'dscr_qualification': 'DSCR Qualification',
            'mortgage_analysis': 'Mortgage Analysis',
            'advanced_projections_30yr': '30-Year Projections', 
            'sensitivity_analysis': 'Sensitivity Analysis',
            'export_pdf': 'PDF Export',
            'team_management': 'Team Management',
            'api_access': 'API Access'
        };
        
        return displayNames[featureName] || featureName.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    }

    getFeatureDescription(featureName) {
        const descriptions = {
            'investment_metrics': 'Calculate your DSCR ratio to see if you qualify for investor loans, plus cap rate and GRM analysis that banks and investors use to evaluate deals. These professional metrics help you compare properties against industry standards and identify the most profitable opportunities.',
            'break_even_analysis': 'Discover exactly what rent you need to break even, achieve 5% ROI, or hit your 10% target return. This critical analysis shows you if current market rents can support your investment goals and helps you negotiate purchase prices accordingly.',
                         'future_projections': 'Access detailed 5-10 year forecasting models based on comprehensive historical market analysis. This thorough projection system tracks equity accumulation through mortgage paydown and property appreciation with precision modeling used by institutional investors.',
            'rent_estimate': 'Get precise rental estimates based on comparable properties in your area, including detailed breakdowns by square footage and bedroom count. Access the actual comparable data that supports our rent estimates so you can confidently set competitive rental rates.',
            'ai_analysis': 'Get AI-powered risk assessment that analyzes market trends, neighborhood dynamics, and investment potential to score each property\'s likelihood of success. Our advanced algorithms evaluate hundreds of data points to provide personalized investment recommendations and identify potential red flags before you buy.',
            'market_analysis': 'Understand local market dynamics with detailed rent pressure analysis, value-add opportunity identification, and vacancy survival metrics. This comprehensive analysis reveals whether your target area is appreciating, stagnating, or declining, helping you time your investments for maximum returns.',
            'value_add_blueprints': 'Identify specific renovation and improvement opportunities that can boost property value and rental income. Our analysis reveals which upgrades provide the highest ROI and helps you prioritize improvements that maximize your investment returns.',
            'risk_assessment': 'Comprehensive risk analysis that evaluates market volatility, neighborhood trends, and property-specific factors to help you avoid costly mistakes. This analysis provides mitigation strategies and helps you build a more resilient real estate portfolio.',
                         'detailed_analysis': 'Access comprehensive market value calculations using multiple appraisal methodologies including income, sales comparison, and cost approaches. Includes detailed tax analysis with depreciation schedules, cost segregation opportunities, and advanced valuation techniques that provide the most thorough property assessment available.',
             'buy_hold_projections': 'Access ultra-detailed 30-year projections with comprehensive year-by-year analysis, precise sale timing scenarios, and thorough performance modeling. This exhaustive analysis examines every aspect of property appreciation, mortgage amortization, and cash flow patterns with institutional-level detail.',
            'cash_flow_analysis': 'Analyze your monthly cash flow with detailed income and expense breakdowns, helping you understand exactly where every dollar goes. This analysis reveals whether the property will generate positive cash flow and identifies opportunities to optimize your returns through expense management.',
                         'basic_projections_5yr': 'Access comprehensive 5-year forecasting models based on local market trends and historical data analysis. This detailed projection system provides thorough equity tracking through mortgage amortization and property appreciation patterns.',
            'expense_breakdown': 'Get detailed expense categories including property taxes, insurance, maintenance, vacancy reserves, and capital expenditures with optimization suggestions. Learn industry-standard expense ratios and identify where you can reduce costs to maximize profitability.',
            'ai_insights': 'Leverage artificial intelligence to analyze market trends, neighborhood dynamics, and investment potential with personalized recommendations based on your investment goals. Our AI evaluates hundreds of data points to identify opportunities and risks that human analysis might miss.',
                         'advanced_projections_30yr': 'Access institutional-level 30-year analysis with exhaustive property appreciation modeling, detailed mortgage amortization schedules, and comprehensive cash flow projections. This thorough analytical framework provides complete long-term performance assessment and precise exit strategy optimization.',
            'sensitivity_analysis': 'Run powerful what-if scenarios to test how changes in rent, expenses, vacancy rates, or market conditions affect your returns. This analysis helps you understand the risks and opportunities of each investment by modeling best-case, worst-case, and most-likely scenarios.',
            'export_pdf': 'Create professional property analysis reports that you can share with partners, lenders, or investors to secure funding and demonstrate your thorough due diligence. These polished reports include all charts, calculations, and projections in a presentation-ready format.'
        };
        
        return descriptions[featureName] || 'This feature provides advanced analysis capabilities to help you make better investment decisions.';
    }

    showUpgradeModal(featureName, requiredTier) {
        console.log(`🚀 Showing upgrade modal for ${featureName} (requires ${requiredTier})`);
        
        // Remove any existing modal
        const existingModal = document.getElementById('upgrade-modal');
        if (existingModal) {
            existingModal.remove();
        }
        
        const featureDisplayName = this.getFeatureDisplayName(featureName);
        
        const modalHTML = `
            <div id="upgrade-modal" class="subscription-modal" style="
                position: fixed; 
                top: 0; 
                left: 0; 
                width: 100vw; 
                height: 100vh; 
                background: rgba(0,0,0,0.7); 
                z-index: 999999; 
                display: flex; 
                align-items: center; 
                justify-content: center;
            ">
                <div class="modal-content" style="
                    background: white; 
                    border-radius: 16px; 
                    padding: 2rem; 
                    max-width: 500px; 
                    margin: 20px; 
                    box-shadow: 0 10px 40px rgba(0,0,0,0.3);
                    text-align: center;
                ">
                    <div style="margin-bottom: 1.5rem;">
                        <i class="fas fa-star" style="font-size: 3rem; color: #ffc107; margin-bottom: 1rem;"></i>
                        <h3 style="margin-bottom: 1rem; color: #495057;">Unlock ${featureDisplayName}</h3>
                        <p style="color: #6c757d; margin-bottom: 1.5rem;">
                            ${this.getFeatureDescription(featureName)}
                        </p>
                        <p style="color: #6c757d; margin-bottom: 1.5rem; font-weight: 600;">
                            Available with the ${requiredTier.charAt(0).toUpperCase() + requiredTier.slice(1)} plan. 
                            Upgrade now to access advanced property analysis tools.
                        </p>
                    </div>
                    
                    <div style="display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap;">
                        <a href="/pricing" class="btn btn-warning btn-lg" style="
                            background: linear-gradient(135deg, #ffc107 0%, #ff8c00 100%);
                            border: none;
                            padding: 12px 24px;
                            text-decoration: none;
                            border-radius: 8px;
                            color: white;
                            font-weight: 600;
                        ">
                            <i class="fas fa-rocket me-2"></i>Upgrade to ${requiredTier.charAt(0).toUpperCase() + requiredTier.slice(1)}
                        </a>
                        <button onclick="SubscriptionGates.closeUpgradeModal()" class="btn btn-secondary" style="
                            background: #6c757d;
                            border: none;
                            padding: 12px 24px;
                            border-radius: 8px;
                            color: white;
                        ">
                            Close
                        </button>
                    </div>
                </div>
            </div>
        `;
        
        // Add modal to page
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        
        // Auto-close after 8 seconds
        setTimeout(() => {
            this.closeUpgradeModal();
        }, 8000);
    }

    static closeUpgradeModal() {
        const modal = document.getElementById('upgrade-modal');
        if (modal) {
            modal.remove();
        }
    }

    // API method to check if a feature is available
    static hasFeature(featureName) {
        const gates = window.subscriptionGates;
        if (!gates || !gates.userTier) {
            return false;
        }
        
        const tierConfig = {
            'free': ['basic_property_info', 'property_photos', 'basic_rent_estimate'],
            'starter': ['basic_property_info', 'property_photos', 'basic_rent_estimate', 
                       'cash_flow_analysis', 'investment_metrics', 'basic_projections_5yr'],
            'pro': ['basic_property_info', 'property_photos', 'basic_rent_estimate',
                   'cash_flow_analysis', 'investment_metrics', 'basic_projections_5yr',
                   'ai_insights', 'advanced_projections_30yr', 'sensitivity_analysis', 'export_pdf'],
            'enterprise': ['basic_property_info', 'property_photos', 'basic_rent_estimate',
                          'cash_flow_analysis', 'investment_metrics', 'basic_projections_5yr',
                          'ai_insights', 'advanced_projections_30yr', 'sensitivity_analysis', 'export_pdf',
                          'team_management', 'api_access', 'white_label_reports']
        };
        
        const userFeatures = tierConfig[gates.userTier] || tierConfig['free'];
        return userFeatures.includes(featureName);
    }
}

// Initialize subscription gates when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    window.subscriptionGates = new SubscriptionGates();
});

// Export for use in other scripts
window.SubscriptionGates = SubscriptionGates;
