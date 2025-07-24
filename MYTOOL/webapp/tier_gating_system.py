"""
🚀 COMPREHENSIVE TIER-BASED FEATURE GATING SYSTEM
===============================================

This system provides visual-only gating with CSS overlays, preserving all backend
functionality while creating compelling upgrade experiences.

Features:
- Visual-only overlays with backdrop-filter blur
- Tier-based feature mapping (Free/Starter/Pro/Admin)
- Real upgrade button functionality
- Admin subscription management
- Usage tracking and analytics
- Progressive disclosure system
"""

from typing import Dict, List, Optional, Union, Any
from dataclasses import dataclass
from enum import Enum
import json
from datetime import datetime
from flask import current_app, request, url_for
from flask_login import current_user


class SubscriptionTier(Enum):
    """Subscription tier enumeration"""
    FREE = "free"
    STARTER = "starter"
    PRO = "pro"
    ADMIN = "admin"


@dataclass
class FeatureConfig:
    """Configuration for a specific feature"""
    id: str
    name: str
    description: str
    required_tier: SubscriptionTier
    category: str
    priority: int = 1
    preview_available: bool = False
    upgrade_message: str = ""
    upgrade_cta: str = "Upgrade Now"


class TierGatingSystem:
    """
    🎯 COMPREHENSIVE TIER GATING SYSTEM
    
    This system handles all aspect of subscription-based feature gating:
    - Visual overlays with CSS blur effects
    - Tier-based access control
    - Upgrade flow management
    - Admin subscription management
    - Usage tracking and analytics
    """
    
    def __init__(self):
        self.features = self._initialize_features()
        self.tier_hierarchy = [
            SubscriptionTier.FREE,
            SubscriptionTier.STARTER,
            SubscriptionTier.PRO,
            SubscriptionTier.ADMIN
        ]
    
    def _initialize_features(self) -> Dict[str, FeatureConfig]:
        """Initialize comprehensive feature mapping"""
        return {
            # FREE TIER FEATURES (Always Available)
            "property_overview": FeatureConfig(
                id="property_overview",
                name="Property Overview",
                description="Basic property details, address, price, beds, baths, square footage",
                required_tier=SubscriptionTier.FREE,
                category="core",
                priority=1
            ),
            "property_photos": FeatureConfig(
                id="property_photos",
                name="Property Photo Gallery",
                description="Property images with lightbox functionality",
                required_tier=SubscriptionTier.FREE,
                category="core",
                priority=1
            ),
            "financial_summary": FeatureConfig(
                id="financial_summary",
                name="Financial Summary",
                description="Basic rent, mortgage, expenses, and cash flow",
                required_tier=SubscriptionTier.FREE,
                category="core",
                priority=1
            ),
            "cash_flow_summary": FeatureConfig(
                id="cash_flow_summary",
                name="Cash Flow Summary",
                description="Monthly/annual cash flow and cash-on-cash return",
                required_tier=SubscriptionTier.FREE,
                category="core",
                priority=1
            ),
            
            # STARTER TIER FEATURES ($20/month)
            "investment_metrics": FeatureConfig(
                id="investment_metrics",
                name="Investment Metrics",
                description="DSCR ratio, loan qualification, cap rate, GRM analysis",
                required_tier=SubscriptionTier.STARTER,
                category="investment",
                priority=2,
                upgrade_message="Unlock professional investment metrics to evaluate deals like a pro",
                upgrade_cta="Upgrade to Starter - $20/month"
            ),
            "break_even_analysis": FeatureConfig(
                id="break_even_analysis",
                name="Break-Even Analysis",
                description="Rent targets for breakeven, 5%, and 10% ROI scenarios",
                required_tier=SubscriptionTier.STARTER,
                category="investment",
                priority=2,
                upgrade_message="Discover exactly what rent you need to hit your ROI targets",
                upgrade_cta="Upgrade to Starter - $20/month"
            ),
            "future_projections": FeatureConfig(
                id="future_projections",
                name="Future Projections",
                description="5- and 10-year rent, value, and equity forecasts",
                required_tier=SubscriptionTier.STARTER,
                category="investment",
                priority=2,
                upgrade_message="See your property's potential over 5-10 years",
                upgrade_cta="Upgrade to Starter - $20/month"
            ),
            "rent_estimate": FeatureConfig(
                id="rent_estimate",
                name="Rent Estimate Details",
                description="Final estimated rent with comparable properties",
                required_tier=SubscriptionTier.STARTER,
                category="investment",
                priority=2,
                upgrade_message="Get detailed rent estimates with market comparables",
                upgrade_cta="Upgrade to Starter - $20/month"
            ),
            
            # PRO TIER FEATURES ($50/month)
            "ai_investment_analysis": FeatureConfig(
                id="ai_investment_analysis",
                name="AI Investment Analysis",
                description="AI-powered risk assessment and investment recommendations",
                required_tier=SubscriptionTier.PRO,
                category="ai",
                priority=3,
                upgrade_message="Get AI-powered insights to make smarter investment decisions",
                upgrade_cta="Upgrade to Pro - $50/month"
            ),
            "market_analysis": FeatureConfig(
                id="market_analysis",
                name="Market Analysis",
                description="Detailed rent pressure, value-add opportunities, vacancy survival metrics",
                required_tier=SubscriptionTier.PRO,
                category="ai",
                priority=3,
                upgrade_message="Understand market dynamics and identify value-add opportunities",
                upgrade_cta="Upgrade to Pro - $50/month"
            ),
            "value_add_blueprints": FeatureConfig(
                id="value_add_blueprints",
                name="Value-Add Blueprints",
                description="Specific upgrade suggestions to increase property value",
                required_tier=SubscriptionTier.PRO,
                category="ai",
                priority=3,
                upgrade_message="Get specific recommendations to boost your property's value",
                upgrade_cta="Upgrade to Pro - $50/month"
            ),
            "risk_assessment": FeatureConfig(
                id="risk_assessment",
                name="Risk Assessment",
                description="Comprehensive risk scorecard and vacancy survival analysis",
                required_tier=SubscriptionTier.PRO,
                category="ai",
                priority=3,
                upgrade_message="Understand and mitigate investment risks before you buy",
                upgrade_cta="Upgrade to Pro - $50/month"
            ),
            "dscr_loan_qualification": FeatureConfig(
                id="dscr_loan_qualification",
                name="DSCR Loan Qualification",
                description="DSCR status analysis by down payment scenarios",
                required_tier=SubscriptionTier.PRO,
                category="advanced",
                priority=3,
                upgrade_message="Optimize your down payment for DSCR loan qualification",
                upgrade_cta="Upgrade to Pro - $50/month"
            ),
            "mortgage_return_analysis": FeatureConfig(
                id="mortgage_return_analysis",
                name="Mortgage & Return Analysis",
                description="Loan term optimization and scenario modeling",
                required_tier=SubscriptionTier.PRO,
                category="advanced",
                priority=3,
                upgrade_message="Optimize your financing for maximum returns",
                upgrade_cta="Upgrade to Pro - $50/month"
            ),
            "detailed_analysis_tab": FeatureConfig(
                id="detailed_analysis_tab",
                name="Detailed Analysis Tab",
                description="Tax benefits, depreciation, and advanced valuation tools",
                required_tier=SubscriptionTier.PRO,
                category="advanced",
                priority=3,
                upgrade_message="Access comprehensive tax and depreciation analysis",
                upgrade_cta="Upgrade to Pro - $50/month"
            ),
            "raw_output_tab": FeatureConfig(
                id="raw_output_tab",
                name="Raw Output Tab",
                description="Complete backend analysis and calculation details",
                required_tier=SubscriptionTier.PRO,
                category="advanced",
                priority=3,
                upgrade_message="See all the behind-the-scenes calculations",
                upgrade_cta="Upgrade to Pro - $50/month"
            ),
            "buy_hold_projections": FeatureConfig(
                id="buy_hold_projections",
                name="Buy & Hold Projections",
                description="Full 30-year breakdown, sale analysis, and performance metrics",
                required_tier=SubscriptionTier.PRO,
                category="advanced",
                priority=3,
                upgrade_message="See your complete 30-year wealth building potential",
                upgrade_cta="Upgrade to Pro - $50/month"
            ),
            
            # EXPORT & SHARING FEATURES
            "pdf_export": FeatureConfig(
                id="pdf_export",
                name="PDF Export",
                description="Professional property analysis reports",
                required_tier=SubscriptionTier.PRO,
                category="export",
                priority=3,
                upgrade_message="Export professional reports to share with partners",
                upgrade_cta="Upgrade to Pro - $50/month"
            ),
            "sensitivity_analysis": FeatureConfig(
                id="sensitivity_analysis",
                name="Sensitivity Analysis",
                description="What-if scenarios and stress testing",
                required_tier=SubscriptionTier.PRO,
                category="advanced",
                priority=3,
                upgrade_message="Stress test your investment with what-if scenarios",
                upgrade_cta="Upgrade to Pro - $50/month"
            )
        }
    
    def get_user_tier(self, user=None) -> SubscriptionTier:
        """Get user's subscription tier"""
        if user is None:
            user = current_user
        
        # Admin bypass - admins have no restrictions
        if hasattr(user, 'is_admin') and user.is_admin:
            return SubscriptionTier.ADMIN
        
        if hasattr(user, 'is_specific_admin') and user.is_specific_admin():
            return SubscriptionTier.ADMIN
        
        # Get tier from user object
        tier_name = getattr(user, 'subscription_tier', 'free')
        
        # Convert string to enum
        tier_mapping = {
            'free': SubscriptionTier.FREE,
            'starter': SubscriptionTier.STARTER,
            'pro': SubscriptionTier.PRO,
            'admin': SubscriptionTier.ADMIN
        }
        
        return tier_mapping.get(tier_name, SubscriptionTier.FREE)
    
    def can_access_feature(self, feature_id: str, user=None) -> bool:
        """Check if user can access a specific feature"""
        if feature_id not in self.features:
            return False
        
        user_tier = self.get_user_tier(user)
        required_tier = self.features[feature_id].required_tier
        
        # Admin bypass
        if user_tier == SubscriptionTier.ADMIN:
            return True
        
        # Check tier hierarchy
        user_tier_index = self.tier_hierarchy.index(user_tier)
        required_tier_index = self.tier_hierarchy.index(required_tier)
        
        return user_tier_index >= required_tier_index
    
    def get_locked_features(self, user=None) -> List[FeatureConfig]:
        """Get list of features that are locked for the user"""
        user_tier = self.get_user_tier(user)
        
        # Admin bypass
        if user_tier == SubscriptionTier.ADMIN:
            return []
        
        locked_features = []
        for feature in self.features.values():
            if not self.can_access_feature(feature.id, user):
                locked_features.append(feature)
        
        return locked_features
    
    def get_unlocked_features(self, user=None) -> List[FeatureConfig]:
        """Get list of features that are unlocked for the user"""
        user_tier = self.get_user_tier(user)
        
        # Admin bypass
        if user_tier == SubscriptionTier.ADMIN:
            return list(self.features.values())
        
        unlocked_features = []
        for feature in self.features.values():
            if self.can_access_feature(feature.id, user):
                unlocked_features.append(feature)
        
        return unlocked_features
    
    def get_features_by_tier(self, tier: SubscriptionTier) -> List[FeatureConfig]:
        """Get all features available at a specific tier"""
        if tier == SubscriptionTier.ADMIN:
            return list(self.features.values())
        
        tier_index = self.tier_hierarchy.index(tier)
        available_features = []
        
        for feature in self.features.values():
            required_tier_index = self.tier_hierarchy.index(feature.required_tier)
            if tier_index >= required_tier_index:
                available_features.append(feature)
        
        return available_features
    
    def get_upgrade_suggestions(self, user=None) -> Dict[str, Any]:
        """Get upgrade suggestions for the user"""
        user_tier = self.get_user_tier(user)
        
        if user_tier == SubscriptionTier.ADMIN:
            return {'needs_upgrade': False, 'message': 'Admin access - no restrictions'}
        
        locked_features = self.get_locked_features(user)
        
        if not locked_features:
            return {'needs_upgrade': False, 'message': 'All features unlocked'}
        
        # Group locked features by tier
        tier_features = {}
        for feature in locked_features:
            tier_name = feature.required_tier.value
            if tier_name not in tier_features:
                tier_features[tier_name] = []
            tier_features[tier_name].append(feature)
        
        # Get next tier to upgrade to
        next_tier = self.get_next_tier(user_tier)
        
        return {
            'needs_upgrade': True,
            'current_tier': user_tier.value,
            'next_tier': next_tier.value if next_tier else None,
            'locked_features': tier_features,
            'total_locked': len(locked_features),
            'upgrade_url': url_for('pricing_page') if next_tier else None
        }
    
    def get_next_tier(self, current_tier: SubscriptionTier) -> Optional[SubscriptionTier]:
        """Get the next tier to upgrade to"""
        try:
            current_index = self.tier_hierarchy.index(current_tier)
            if current_index < len(self.tier_hierarchy) - 1:
                return self.tier_hierarchy[current_index + 1]
        except ValueError:
            pass
        return None
    
    def generate_overlay_config(self, feature_id: str, user=None) -> Dict[str, Any]:
        """Generate configuration for the overlay system"""
        if feature_id not in self.features:
            return {'show_overlay': False, 'error': 'Feature not found'}
        
        feature = self.features[feature_id]
        can_access = self.can_access_feature(feature_id, user)
        
        if can_access:
            return {'show_overlay': False, 'has_access': True}
        
        user_tier = self.get_user_tier(user)
        
        return {
            'show_overlay': True,
            'has_access': False,
            'feature_name': feature.name,
            'feature_description': feature.description,
            'required_tier': feature.required_tier.value,
            'current_tier': user_tier.value,
            'upgrade_message': feature.upgrade_message,
            'upgrade_cta': feature.upgrade_cta,
            'upgrade_url': url_for('pricing_page'),
            'category': feature.category,
            'priority': feature.priority
        }
    
    def get_tier_summary(self, user=None) -> Dict[str, Any]:
        """Get comprehensive tier summary for the user"""
        user_tier = self.get_user_tier(user)
        unlocked_features = self.get_unlocked_features(user)
        locked_features = self.get_locked_features(user)
        
        # Calculate feature statistics
        total_features = len(self.features)
        unlocked_count = len(unlocked_features)
        locked_count = len(locked_features)
        
        # Group features by category
        unlocked_by_category = {}
        locked_by_category = {}
        
        for feature in unlocked_features:
            category = feature.category
            if category not in unlocked_by_category:
                unlocked_by_category[category] = []
            unlocked_by_category[category].append(feature)
        
        for feature in locked_features:
            category = feature.category
            if category not in locked_by_category:
                locked_by_category[category] = []
            locked_by_category[category].append(feature)
        
        return {
            'user_tier': user_tier.value,
            'is_admin': user_tier == SubscriptionTier.ADMIN,
            'total_features': total_features,
            'unlocked_count': unlocked_count,
            'locked_count': locked_count,
            'access_percentage': (unlocked_count / total_features * 100) if total_features > 0 else 0,
            'unlocked_features': unlocked_by_category,
            'locked_features': locked_by_category,
            'upgrade_suggestions': self.get_upgrade_suggestions(user),
            'next_tier': self.get_next_tier(user_tier).value if self.get_next_tier(user_tier) else None
        }


class OverlayRenderer:
    """
    🎨 OVERLAY RENDERING SYSTEM
    
    Handles the visual rendering of subscription overlays with CSS blur effects
    """
    
    def __init__(self, gating_system: TierGatingSystem):
        self.gating_system = gating_system
    
    def render_overlay_html(self, feature_id: str, user=None) -> str:
        """Render overlay HTML for a specific feature"""
        config = self.gating_system.generate_overlay_config(feature_id, user)
        
        if not config['show_overlay']:
            return ""
        
        overlay_html = f"""
        <div class="tier-restricted-overlay" data-feature="{feature_id}">
            <div class="overlay-backdrop"></div>
            <div class="overlay-content">
                <div class="overlay-icon">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                        <circle cx="12" cy="16" r="1"></circle>
                        <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
                    </svg>
                </div>
                <div class="overlay-title">{config['feature_name']}</div>
                <div class="overlay-description">{config['upgrade_message']}</div>
                <div class="overlay-actions">
                    <a href="{config['upgrade_url']}" class="overlay-upgrade-btn" data-tier="{config['required_tier']}">
                        {config['upgrade_cta']}
                    </a>
                    <button class="overlay-preview-btn" data-feature="{feature_id}">
                        Quick Preview
                    </button>
                </div>
                <div class="overlay-tier-info">
                    Current: <span class="tier-badge tier-{config['current_tier']}">{config['current_tier'].title()}</span>
                    Required: <span class="tier-badge tier-{config['required_tier']}">{config['required_tier'].title()}</span>
                </div>
            </div>
        </div>
        """
        
        return overlay_html
    
    def get_overlay_css(self) -> str:
        """Get CSS for the overlay system"""
        return """
        /* 🎨 TIER RESTRICTED OVERLAY SYSTEM */
        .tier-restricted-wrapper {
            position: relative;
            overflow: hidden;
        }
        
        .tier-restricted-overlay {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            z-index: 10;
            display: flex;
            align-items: center;
            justify-content: center;
            pointer-events: auto;
        }
        
        .overlay-backdrop {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            backdrop-filter: blur(8px);
            background: rgba(255, 255, 255, 0.7);
            border-radius: inherit;
        }
        
        .overlay-content {
            position: relative;
            z-index: 11;
            text-align: center;
            padding: 2rem;
            max-width: 300px;
            background: rgba(255, 255, 255, 0.95);
            border-radius: 16px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        .overlay-icon {
            color: #6366f1;
            margin-bottom: 1rem;
        }
        
        .overlay-title {
            font-size: 1.25rem;
            font-weight: 600;
            color: #1f2937;
            margin-bottom: 0.5rem;
        }
        
        .overlay-description {
            font-size: 0.875rem;
            color: #6b7280;
            margin-bottom: 1.5rem;
            line-height: 1.5;
        }
        
        .overlay-actions {
            display: flex;
            flex-direction: column;
            gap: 0.75rem;
            margin-bottom: 1rem;
        }
        
        .overlay-upgrade-btn {
            background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
            color: white;
            padding: 0.75rem 1.5rem;
            border-radius: 8px;
            text-decoration: none;
            font-weight: 600;
            transition: all 0.2s ease;
            border: none;
            cursor: pointer;
        }
        
        .overlay-upgrade-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(99, 102, 241, 0.3);
            color: white;
            text-decoration: none;
        }
        
        .overlay-preview-btn {
            background: transparent;
            color: #6366f1;
            border: 2px solid #6366f1;
            padding: 0.5rem 1rem;
            border-radius: 8px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s ease;
        }
        
        .overlay-preview-btn:hover {
            background: #6366f1;
            color: white;
        }
        
        .overlay-tier-info {
            font-size: 0.75rem;
            color: #9ca3af;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.5rem;
        }
        
        .tier-badge {
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
            font-weight: 500;
            font-size: 0.75rem;
        }
        
        .tier-badge.tier-free {
            background: #fee2e2;
            color: #dc2626;
        }
        
        .tier-badge.tier-starter {
            background: #fef3c7;
            color: #d97706;
        }
        
        .tier-badge.tier-pro {
            background: #dbeafe;
            color: #2563eb;
        }
        
        .tier-badge.tier-admin {
            background: #f3e8ff;
            color: #7c3aed;
        }
        
        /* Responsive Design */
        @media (max-width: 768px) {
            .overlay-content {
                max-width: 280px;
                padding: 1.5rem;
            }
            
            .overlay-title {
                font-size: 1.125rem;
            }
            
            .overlay-description {
                font-size: 0.8125rem;
            }
        }
        
        /* Dark mode support */
        @media (prefers-color-scheme: dark) {
            .overlay-backdrop {
                background: rgba(17, 24, 39, 0.8);
            }
            
            .overlay-content {
                background: rgba(17, 24, 39, 0.95);
                border: 1px solid rgba(75, 85, 99, 0.2);
            }
            
            .overlay-title {
                color: #f9fafb;
            }
            
            .overlay-description {
                color: #d1d5db;
            }
            
            .overlay-tier-info {
                color: #9ca3af;
            }
        }
        """
    
    def get_overlay_javascript(self) -> str:
        """Get JavaScript for overlay interactions"""
        return """
        // 🚀 TIER RESTRICTED OVERLAY SYSTEM
        class TierOverlayManager {
            constructor() {
                this.init();
            }
            
            init() {
                this.bindEvents();
                this.trackOverlayViews();
            }
            
            bindEvents() {
                // Upgrade button clicks
                document.addEventListener('click', (e) => {
                    if (e.target.classList.contains('overlay-upgrade-btn')) {
                        this.handleUpgradeClick(e);
                    }
                    
                    if (e.target.classList.contains('overlay-preview-btn')) {
                        this.handlePreviewClick(e);
                    }
                });
                
                // Keyboard accessibility
                document.addEventListener('keydown', (e) => {
                    if (e.key === 'Escape') {
                        this.closePreview();
                    }
                });
            }
            
            handleUpgradeClick(e) {
                const tier = e.target.dataset.tier;
                
                // Track conversion event
                this.trackEvent('overlay_upgrade_click', {
                    tier: tier,
                    feature: e.target.closest('.tier-restricted-overlay').dataset.feature
                });
                
                // Add loading state
                e.target.innerHTML = '<span class="loading-spinner"></span> Redirecting...';
                e.target.disabled = true;
                
                // Navigate to upgrade page
                setTimeout(() => {
                    window.location.href = e.target.href;
                }, 500);
            }
            
            handlePreviewClick(e) {
                const feature = e.target.dataset.feature;
                this.showPreview(feature);
                
                // Track preview event
                this.trackEvent('overlay_preview_click', {
                    feature: feature
                });
            }
            
            showPreview(feature) {
                const overlay = document.querySelector(`[data-feature="${feature}"]`);
                if (overlay) {
                    // Temporarily remove blur for preview
                    const backdrop = overlay.querySelector('.overlay-backdrop');
                    backdrop.style.backdropFilter = 'blur(2px)';
                    backdrop.style.background = 'rgba(255, 255, 255, 0.3)';
                    
                    // Show preview for 3 seconds
                    setTimeout(() => {
                        backdrop.style.backdropFilter = 'blur(8px)';
                        backdrop.style.background = 'rgba(255, 255, 255, 0.7)';
                    }, 3000);
                }
            }
            
            closePreview() {
                // Reset all previews
                document.querySelectorAll('.overlay-backdrop').forEach(backdrop => {
                    backdrop.style.backdropFilter = 'blur(8px)';
                    backdrop.style.background = 'rgba(255, 255, 255, 0.7)';
                });
            }
            
            trackOverlayViews() {
                // Track which overlays are viewed
                const overlays = document.querySelectorAll('.tier-restricted-overlay');
                const observer = new IntersectionObserver((entries) => {
                    entries.forEach(entry => {
                        if (entry.isIntersecting) {
                            const feature = entry.target.dataset.feature;
                            this.trackEvent('overlay_viewed', { feature: feature });
                        }
                    });
                });
                
                overlays.forEach(overlay => observer.observe(overlay));
            }
            
            trackEvent(event, data) {
                // Send analytics event
                if (typeof gtag !== 'undefined') {
                    gtag('event', event, data);
                }
                
                // Send to internal analytics
                fetch('/api/analytics/track', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        event: event,
                        data: data,
                        timestamp: new Date().toISOString()
                    })
                }).catch(console.error);
            }
        }
        
        // Initialize when DOM is ready
        document.addEventListener('DOMContentLoaded', () => {
            new TierOverlayManager();
        });
        """


# Initialize the global gating system
tier_gating_system = TierGatingSystem()
overlay_renderer = OverlayRenderer(tier_gating_system)


def requires_tier(tier: Union[str, SubscriptionTier]):
    """
    Decorator to require a specific tier for route access
    
    Usage:
    @requires_tier('pro')
    def advanced_feature():
        pass
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            if isinstance(tier, str):
                required_tier = SubscriptionTier(tier)
            else:
                required_tier = tier
            
            user_tier = tier_gating_system.get_user_tier()
            
            if user_tier == SubscriptionTier.ADMIN:
                return func(*args, **kwargs)
            
            user_tier_index = tier_gating_system.tier_hierarchy.index(user_tier)
            required_tier_index = tier_gating_system.tier_hierarchy.index(required_tier)
            
            if user_tier_index >= required_tier_index:
                return func(*args, **kwargs)
            else:
                from flask import jsonify, abort
                if request.is_json:
                    return jsonify({
                        'error': 'Insufficient subscription tier',
                        'required_tier': required_tier.value,
                        'current_tier': user_tier.value,
                        'upgrade_url': url_for('pricing_page')
                    }), 403
                else:
                    abort(403)
        
        wrapper.__name__ = func.__name__
        return wrapper
    return decorator


def get_tier_context():
    """Get tier context for templates"""
    return {
        'tier_gating_system': tier_gating_system,
        'overlay_renderer': overlay_renderer,
        'user_tier_summary': tier_gating_system.get_tier_summary(),
        'overlay_css': overlay_renderer.get_overlay_css(),
        'overlay_js': overlay_renderer.get_overlay_javascript()
    } 