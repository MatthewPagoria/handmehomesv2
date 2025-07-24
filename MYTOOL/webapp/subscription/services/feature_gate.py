"""
Feature Gate Service
===================

Advanced feature gating service for tier-based access control and
strategic upgrade conversion optimization.
"""

from typing import Dict, List, Optional, Any, Union
from decimal import Decimal
import json
import logging
from datetime import datetime
from flask import current_app, session
from ..models.user import User
from .. import SUBSCRIPTION_TIERS

# Configure logging
logger = logging.getLogger(__name__)


class FeatureGateService:
    """
    Advanced feature gating service for HandMeHomes subscription tiers.
    
    This service provides:
    - Tier-based feature access control
    - Strategic upgrade previews and teasers
    - Conversion-optimized UI components
    - Usage tracking and analytics
    """
    
    def __init__(self):
        """Initialize feature gate service"""
        self.tiers = SUBSCRIPTION_TIERS
        logger.info("🚪 Feature Gate Service initialized")
    
    # ============================================================================
    # Core Feature Access Control
    # ============================================================================
    
    def can_access_feature(self, user: User, feature: str) -> bool:
        """
        Check if user can access a specific feature based on their subscription tier.
        
        Args:
            user: User object
            feature: Feature key to check
            
        Returns:
            bool: True if user can access the feature
        """
        if not user:
            return False
        
        # Admin users have access to everything
        if user.is_admin:
            return True
        
        tier_info = self.tiers.get(user.subscription_tier, self.tiers['free'])
        
        # Check if tier has all features
        if 'all_features' in tier_info['features']:
            return True
        
        # Check specific feature
        return feature in tier_info['features']
    
    def get_user_tier_info(self, user: User) -> Dict[str, Any]:
        """Get comprehensive tier information for user"""
        if not user:
            return self.tiers['free']
        
        tier_info = self.tiers.get(user.subscription_tier, self.tiers['free'])
        
        # Add usage information
        tier_info['usage'] = {
            'searches_used': user.searches_used_this_month,
            'searches_quota': user.searches_quota,
            'searches_remaining': user.get_remaining_searches(),
            'usage_percentage': (user.searches_used_this_month / user.searches_quota * 100) if user.searches_quota > 0 else 0
        }
        
        return tier_info
    
    def get_feature_comparison(self, feature: str) -> Dict[str, Any]:
        """Get feature comparison across all tiers"""
        comparison = {}
        
        for tier_id, tier_info in self.tiers.items():
            has_feature = (
                'all_features' in tier_info['features'] or 
                feature in tier_info['features']
            )
            
            comparison[tier_id] = {
                'has_feature': has_feature,
                'tier_name': tier_info['name'],
                'tier_price': tier_info['price']
            }
        
        return comparison
    
    # ============================================================================
    # Property Analysis Results Filtering
    # ============================================================================
    
    def filter_property_results(self, results: Dict[str, Any], user: User) -> Dict[str, Any]:
        """
        Filter property analysis results based on user's subscription tier.
        
        This is the core method for implementing tier-based feature access
        with strategic upgrade prompts.
        
        Args:
            results: Property analysis results dictionary
            user: User object
            
        Returns:
            Dict: Filtered results with upgrade prompts
        """
        if not user or not results:
            return results
        
        tier = user.subscription_tier
        filtered_results = results.copy()
        
        logger.info(f"🔍 Filtering results for user {user.id} on {tier} tier")
        
        # Add tier information to results
        filtered_results['user_tier'] = tier
        filtered_results['tier_info'] = self.get_user_tier_info(user)
        filtered_results['upgrade_prompts'] = []
        
        # Apply tier-specific filtering
        if tier == 'free':
            filtered_results = self._apply_free_tier_filtering(filtered_results, user)
        elif tier == 'starter':
            filtered_results = self._apply_starter_tier_filtering(filtered_results, user)
        elif tier == 'pro':
            filtered_results = self._apply_pro_tier_filtering(filtered_results, user)
        # Enterprise tier gets everything (same as Pro for property analysis)
        
        return filtered_results
    
    def _apply_free_tier_filtering(self, results: Dict[str, Any], user: User) -> Dict[str, Any]:
        """Apply filtering for Free tier users"""
        
        # Keep basic property info
        basic_property_data = {
            'full_street_line': results.get('property_data', {}).get('full_street_line', 'N/A'),
            'city': results.get('property_data', {}).get('city', 'N/A'),
            'state': results.get('property_data', {}).get('state', 'N/A'),
            'zip_code': results.get('property_data', {}).get('zip_code', 'N/A'),
            'beds': results.get('property_data', {}).get('beds', 0),
            'full_baths': results.get('property_data', {}).get('full_baths', 0),
            'sqft': results.get('property_data', {}).get('sqft', 0),
            'year_built': results.get('property_data', {}).get('year_built', 'N/A'),
            'list_price': results.get('property_data', {}).get('list_price', 0),
            'estimated_value': results.get('property_data', {}).get('estimated_value', 0),
            'photos': results.get('property_data', {}).get('photos', [])
        }
        
        # Keep only basic rent estimate
        basic_calculations = {
            'final_estimated_rent': results.get('calculations', {}).get('final_estimated_rent', 0)
        }
        
        # Create strategic previews for advanced features
        upgrade_prompts = []
        
        # Cash Flow Analysis Preview
        if 'calculations' in results and 'gross_profit' in results['calculations']:
            monthly_profit = results['calculations'].get('gross_profit', 0)
            upgrade_prompts.append({
                'feature': 'cash_flow_analysis',
                'title': '💰 Cash Flow Analysis',
                'description': f'See detailed monthly profit breakdown (${monthly_profit:.2f}/month potential)',
                'preview_data': {
                    'monthly_profit': monthly_profit,
                    'annual_profit': monthly_profit * 12
                },
                'upgrade_tier': 'starter',
                'upgrade_price': '$19.99/month',
                'cta': 'Unlock Cash Flow Analysis',
                'locked_sections': ['expense_breakdown', 'investment_metrics']
            })
        
        # Advanced Projections Preview
        if 'calculations' in results and 'future_projections' in results['calculations']:
            future_value = results['calculations']['future_projections'].get('future_property_value_5yr', 0)
            upgrade_prompts.append({
                'feature': 'future_projections',
                'title': '📈 5-Year Investment Projections',
                'description': f'Projected property value: ${future_value:,.0f} in 5 years',
                'preview_data': {
                    'future_value_5yr': future_value,
                    'potential_equity': future_value - basic_property_data.get('list_price', 0)
                },
                'upgrade_tier': 'starter',
                'upgrade_price': '$19.99/month',
                'cta': 'See Full Projections',
                'locked_sections': ['future_projections', 'charts']
            })
        
        # AI Analysis Preview
        if 'calculations' in results and 'ai_analysis' in results['calculations']:
            ai_preview = results['calculations']['ai_analysis'][:100] + "..."
            upgrade_prompts.append({
                'feature': 'ai_analysis',
                'title': '🤖 AI Market Insights',
                'description': 'Get AI-powered investment recommendations and market analysis',
                'preview_data': {
                    'ai_preview': ai_preview
                },
                'upgrade_tier': 'pro',
                'upgrade_price': '$49.99/month',
                'cta': 'Unlock AI Analysis',
                'locked_sections': ['ai_analysis', 'market_insights']
            })
        
        # Replace full results with filtered data
        results['property_data'] = basic_property_data
        results['calculations'] = basic_calculations
        results['upgrade_prompts'] = upgrade_prompts
        results['features_available'] = ['basic_info', 'rent_estimate']
        results['features_locked'] = ['cash_flow', 'projections', 'ai_analysis', 'advanced_metrics']
        
        return results
    
    def _apply_starter_tier_filtering(self, results: Dict[str, Any], user: User) -> Dict[str, Any]:
        """Apply filtering for Starter tier users"""
        
        # Starter tier gets cash flow analysis but limited projections
        allowed_calculations = {
            'final_estimated_rent': results.get('calculations', {}).get('final_estimated_rent', 0),
            'estimated_monthly_mortgage': results.get('calculations', {}).get('estimated_monthly_mortgage', 0),
            'estimated_monthly_expenses': results.get('calculations', {}).get('estimated_monthly_expenses', 0),
            'gross_profit': results.get('calculations', {}).get('gross_profit', 0),
            'gross_profit_per_year': results.get('calculations', {}).get('gross_profit_per_year', 0),
            'dscr_ratio': results.get('calculations', {}).get('dscr_ratio', 0),
        }
        
        # Include basic expense breakdown
        if 'expense_breakdown' in results.get('calculations', {}):
            allowed_calculations['expense_breakdown'] = results['calculations']['expense_breakdown']
        
        # Include basic investment metrics
        if 'investment_metrics' in results.get('calculations', {}):
            basic_metrics = results['calculations']['investment_metrics'].copy()
            allowed_calculations['investment_metrics'] = basic_metrics
        
        # Create strategic previews for Pro features
        upgrade_prompts = []
        
        # Advanced Projections Preview (limit to 1-year, tease 30-year)
        if 'future_projections' in results.get('calculations', {}):
            projections = results['calculations']['future_projections']
            
            # Limit to 1-year data
            limited_projections = projections.copy()
            if 'years_data' in limited_projections:
                limited_projections['years_data'] = limited_projections['years_data'][:2]  # 0 and 1 year
                limited_projections['property_values'] = limited_projections['property_values'][:2]
                limited_projections['rent_values'] = limited_projections['rent_values'][:2]
                limited_projections['loan_balances'] = limited_projections['loan_balances'][:2]
            
            allowed_calculations['future_projections'] = limited_projections
            
            # Tease full 30-year projections
            future_value_10yr = projections.get('future_property_value_10yr', 0)
            upgrade_prompts.append({
                'feature': 'extended_projections',
                'title': '📊 30-Year Investment Analysis',
                'description': f'See complete 30-year projections. 10-year value: ${future_value_10yr:,.0f}',
                'preview_data': {
                    'future_value_10yr': future_value_10yr,
                    'total_roi_10yr': ((future_value_10yr - results.get('property_data', {}).get('list_price', 0)) / results.get('property_data', {}).get('list_price', 1)) * 100
                },
                'upgrade_tier': 'pro',
                'upgrade_price': '$49.99/month',
                'cta': 'Unlock 30-Year Analysis',
                'locked_sections': ['extended_projections', 'advanced_charts']
            })
        
        # AI Analysis Preview
        if 'ai_analysis' in results.get('calculations', {}):
            ai_preview = results['calculations']['ai_analysis'][:150] + "..."
            upgrade_prompts.append({
                'feature': 'ai_analysis',
                'title': '🧠 Advanced AI Insights',
                'description': 'Get comprehensive AI market analysis and investment recommendations',
                'preview_data': {
                    'ai_preview': ai_preview,
                    'features': ['Market trend analysis', 'Comparable sales insights', 'Investment risk assessment', 'Personalized recommendations']
                },
                'upgrade_tier': 'pro',
                'upgrade_price': '$49.99/month',
                'cta': 'Unlock AI Analysis',
                'locked_sections': ['ai_analysis', 'market_insights', 'risk_assessment']
            })
        
        # Advanced Metrics Preview
        if 'investment_metrics' in results.get('calculations', {}):
            metrics = results['calculations']['investment_metrics']
            upgrade_prompts.append({
                'feature': 'advanced_metrics',
                'title': '📈 Advanced Investment Metrics',
                'description': 'IRR, NPV, Sensitivity Analysis, and 15+ advanced metrics',
                'preview_data': {
                    'available_metrics': ['Internal Rate of Return (IRR)', 'Net Present Value (NPV)', 'Cash-on-Cash Return', 'Equity Multiple', 'Sensitivity Analysis'],
                    'current_metrics': len(metrics.keys()) if isinstance(metrics, dict) else 0
                },
                'upgrade_tier': 'pro',
                'upgrade_price': '$49.99/month',
                'cta': 'Unlock Advanced Metrics',
                'locked_sections': ['advanced_metrics', 'sensitivity_analysis']
            })
        
        # Update results
        results['calculations'] = allowed_calculations
        results['upgrade_prompts'] = upgrade_prompts
        results['features_available'] = ['basic_info', 'rent_estimate', 'cash_flow', 'basic_expenses', 'basic_projections']
        results['features_locked'] = ['ai_analysis', 'advanced_metrics', 'extended_projections', 'sensitivity_analysis']
        
        return results
    
    def _apply_pro_tier_filtering(self, results: Dict[str, Any], user: User) -> Dict[str, Any]:
        """Apply filtering for Pro tier users (gets everything)"""
        
        # Pro tier gets all features - no filtering needed
        results['features_available'] = ['all_features']
        results['features_locked'] = []
        results['upgrade_prompts'] = []
        
        # Add success message for Pro users
        results['tier_message'] = {
            'type': 'success',
            'title': '🚀 Pro Analysis Complete',
            'message': 'You have access to all property analysis features including AI insights, advanced metrics, and 30-year projections.'
        }
        
        return results
    
    # ============================================================================
    # Upgrade Prompt Generation
    # ============================================================================
    
    def generate_upgrade_prompt(self, user: User, feature: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Generate a strategic upgrade prompt for a specific feature.
        
        Args:
            user: User object
            feature: Feature being accessed
            context: Additional context for personalization
            
        Returns:
            Dict: Upgrade prompt configuration
        """
        if not user or user.subscription_tier == 'pro':
            return {}
        
        current_tier = user.subscription_tier
        tier_info = self.tiers[current_tier]
        
        # Determine target tier
        if current_tier == 'free':
            target_tier = 'starter'
        else:  # starter
            target_tier = 'pro'
        
        target_info = self.tiers[target_tier]
        
        # Feature-specific prompts
        prompt_config = self._get_feature_prompt_config(feature, current_tier, target_tier, context)
        
        # Add user-specific data
        prompt_config.update({
            'current_tier': current_tier,
            'target_tier': target_tier,
            'current_price': tier_info['price'],
            'target_price': target_info['price'],
            'user_usage': {
                'searches_used': user.searches_used_this_month,
                'searches_quota': user.searches_quota,
                'usage_percentage': (user.searches_used_this_month / user.searches_quota * 100) if user.searches_quota > 0 else 0
            },
            'upgrade_savings': self._calculate_upgrade_value(user, target_tier, context)
        })
        
        return prompt_config
    
    def _get_feature_prompt_config(self, feature: str, current_tier: str, target_tier: str, 
                                  context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get feature-specific prompt configuration"""
        
        context = context or {}
        
        prompts = {
            'cash_flow_analysis': {
                'title': '💰 Unlock Cash Flow Analysis',
                'description': 'See detailed monthly profit breakdown and expense analysis',
                'benefits': [
                    'Monthly profit/loss calculations',
                    'Detailed expense breakdown',
                    'ROI and cash-on-cash return',
                    'Break-even analysis'
                ],
                'urgency': 'See if this property will make you money every month',
                'cta': f'Upgrade to {target_tier.title()} - ${self.tiers[target_tier]["price"]}/month'
            },
            'future_projections': {
                'title': '📈 Unlock Future Projections',
                'description': 'See 5-30 year investment projections and growth potential',
                'benefits': [
                    '30-year property value projections',
                    'Rent growth forecasting',
                    'Equity building timeline',
                    'Interactive projection charts'
                ],
                'urgency': 'Discover your long-term wealth building potential',
                'cta': f'Upgrade to {target_tier.title()} - ${self.tiers[target_tier]["price"]}/month'
            },
            'ai_analysis': {
                'title': '🤖 Unlock AI Market Insights',
                'description': 'Get AI-powered investment recommendations and market analysis',
                'benefits': [
                    'AI investment recommendations',
                    'Market trend analysis',
                    'Comparable sales insights',
                    'Risk assessment and scoring'
                ],
                'urgency': 'Let AI help you make smarter investment decisions',
                'cta': f'Upgrade to Pro - ${self.tiers["pro"]["price"]}/month'
            },
            'advanced_metrics': {
                'title': '📊 Unlock Advanced Metrics',
                'description': 'Access professional-grade investment analysis tools',
                'benefits': [
                    'Internal Rate of Return (IRR)',
                    'Net Present Value (NPV)',
                    'Sensitivity analysis',
                    '15+ advanced calculations'
                ],
                'urgency': 'Analyze like a professional real estate investor',
                'cta': f'Upgrade to Pro - ${self.tiers["pro"]["price"]}/month'
            }
        }
        
        return prompts.get(feature, {
            'title': f'🔓 Unlock {feature.replace("_", " ").title()}',
            'description': f'Access advanced {feature.replace("_", " ")} features',
            'benefits': ['Advanced analysis', 'Professional insights', 'Better decisions'],
            'urgency': 'Upgrade for complete property analysis',
            'cta': f'Upgrade to {target_tier.title()} - ${self.tiers[target_tier]["price"]}/month'
        })
    
    def _calculate_upgrade_value(self, user: User, target_tier: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Calculate personalized upgrade value proposition"""
        
        current_tier_info = self.tiers[user.subscription_tier]
        target_tier_info = self.tiers[target_tier]
        
        # Calculate search value
        additional_searches = target_tier_info['searches_per_month'] - current_tier_info['searches_per_month']
        search_value = additional_searches * 0.20  # Assuming $0.20 per search cost
        
        # Calculate potential savings
        monthly_cost = target_tier_info['price']
        potential_monthly_savings = search_value - monthly_cost
        
        return {
            'additional_searches': additional_searches,
            'search_value': search_value,
            'monthly_cost': monthly_cost,
            'potential_monthly_savings': potential_monthly_savings,
            'annual_value': potential_monthly_savings * 12,
            'break_even_searches': int(monthly_cost / 0.20) if monthly_cost > 0 else 0
        }
    
    # ============================================================================
    # Usage Tracking and Analytics
    # ============================================================================
    
    def track_feature_access(self, user: User, feature: str, access_granted: bool, 
                           context: Dict[str, Any] = None) -> None:
        """Track feature access for analytics"""
        
        tracking_data = {
            'user_id': user.id if user else None,
            'user_tier': user.subscription_tier if user else 'anonymous',
            'feature': feature,
            'access_granted': access_granted,
            'timestamp': datetime.utcnow().isoformat(),
            'context': context or {}
        }
        
        # Store in session for later analytics processing
        if 'feature_access_log' not in session:
            session['feature_access_log'] = []
        
        session['feature_access_log'].append(tracking_data)
        
        # Log for immediate monitoring
        status = "granted" if access_granted else "denied"
        logger.info(f"🔍 Feature access {status}: {feature} for user {user.id if user else 'anonymous'} ({user.subscription_tier if user else 'anonymous'})")
    
    def get_conversion_opportunities(self, user: User) -> List[Dict[str, Any]]:
        """Get strategic conversion opportunities for user"""
        
        if not user or user.subscription_tier == 'pro':
            return []
        
        opportunities = []
        
        # Usage-based opportunities
        usage_percentage = (user.searches_used_this_month / user.searches_quota * 100) if user.searches_quota > 0 else 0
        
        if usage_percentage > 80:
            opportunities.append({
                'type': 'usage_limit',
                'priority': 'high',
                'title': 'You\'re almost out of searches!',
                'description': f'You\'ve used {user.searches_used_this_month} of {user.searches_quota} searches this month.',
                'action': 'Upgrade for more searches',
                'urgency': 'Only a few searches left'
            })
        
        # Feature access opportunities
        feature_access_log = session.get('feature_access_log', [])
        denied_features = [log['feature'] for log in feature_access_log if not log['access_granted']]
        
        if denied_features:
            most_requested = max(set(denied_features), key=denied_features.count)
            opportunities.append({
                'type': 'feature_access',
                'priority': 'medium',
                'title': f'You\'ve tried to access {most_requested.replace("_", " ")} multiple times',
                'description': 'Upgrade to unlock this feature and analyze properties like a pro.',
                'action': 'Unlock all features',
                'urgency': 'Stop missing out on insights'
            })
        
        # Time-based opportunities
        if user.subscription_tier == 'free' and user.total_searches_all_time >= 10:
            opportunities.append({
                'type': 'engagement',
                'priority': 'medium',
                'title': 'You\'re clearly serious about real estate investing',
                'description': f'You\'ve analyzed {user.total_searches_all_time} properties. Upgrade for professional tools.',
                'action': 'Upgrade to Starter',
                'urgency': 'Take your investing to the next level'
            })
        
        return opportunities
    
    # ============================================================================
    # Template Helpers
    # ============================================================================
    
    def render_upgrade_prompt(self, prompt_config: Dict[str, Any], template_type: str = 'modal') -> str:
        """Render upgrade prompt HTML"""
        
        if not prompt_config:
            return ""
        
        if template_type == 'modal':
            return self._render_modal_prompt(prompt_config)
        elif template_type == 'inline':
            return self._render_inline_prompt(prompt_config)
        elif template_type == 'banner':
            return self._render_banner_prompt(prompt_config)
        else:
            return self._render_modal_prompt(prompt_config)
    
    def _render_modal_prompt(self, config: Dict[str, Any]) -> str:
        """Render modal upgrade prompt"""
        
        benefits_html = ""
        if 'benefits' in config:
            benefits_html = "<ul class='upgrade-benefits'>"
            for benefit in config['benefits']:
                benefits_html += f"<li>✓ {benefit}</li>"
            benefits_html += "</ul>"
        
        return f"""
        <div class="upgrade-modal" id="upgrade-modal-{config.get('feature', 'default')}">
            <div class="upgrade-modal-content">
                <div class="upgrade-modal-header">
                    <h3>{config.get('title', 'Upgrade Required')}</h3>
                    <button class="close-modal" onclick="closeUpgradeModal()">&times;</button>
                </div>
                <div class="upgrade-modal-body">
                    <p class="upgrade-description">{config.get('description', '')}</p>
                    {benefits_html}
                    <div class="upgrade-urgency">
                        <strong>{config.get('urgency', '')}</strong>
                    </div>
                </div>
                <div class="upgrade-modal-footer">
                    <button class="btn btn-secondary" onclick="closeUpgradeModal()">Maybe Later</button>
                    <button class="btn btn-primary" onclick="upgradeNow('{config.get('target_tier', 'starter')}')">{config.get('cta', 'Upgrade Now')}</button>
                </div>
            </div>
        </div>
        """
    
    def _render_inline_prompt(self, config: Dict[str, Any]) -> str:
        """Render inline upgrade prompt"""
        
        return f"""
        <div class="upgrade-prompt-inline">
            <div class="upgrade-prompt-content">
                <h4>{config.get('title', 'Upgrade Required')}</h4>
                <p>{config.get('description', '')}</p>
                <button class="btn btn-upgrade" onclick="upgradeNow('{config.get('target_tier', 'starter')}')">{config.get('cta', 'Upgrade Now')}</button>
            </div>
        </div>
        """
    
    def _render_banner_prompt(self, config: Dict[str, Any]) -> str:
        """Render banner upgrade prompt"""
        
        return f"""
        <div class="upgrade-banner">
            <div class="upgrade-banner-content">
                <span class="upgrade-banner-text">{config.get('urgency', config.get('description', ''))}</span>
                <button class="btn btn-banner-upgrade" onclick="upgradeNow('{config.get('target_tier', 'starter')}')">{config.get('cta', 'Upgrade')}</button>
            </div>
        </div>
        """
    
    # ============================================================================
    # Administrative Methods
    # ============================================================================
    
    def get_feature_usage_analytics(self, date_range_days: int = 30) -> Dict[str, Any]:
        """Get feature usage analytics for admin dashboard"""
        
        # This would typically query a proper analytics database
        # For now, return simulated data structure
        
        return {
            'period_days': date_range_days,
            'total_feature_requests': 1250,
            'access_granted': 890,
            'access_denied': 360,
            'conversion_rate': 28.6,  # Percentage of denied access that led to upgrades
            'top_requested_features': [
                {'feature': 'ai_analysis', 'requests': 245, 'conversion_rate': 35.2},
                {'feature': 'future_projections', 'requests': 198, 'conversion_rate': 31.8},
                {'feature': 'advanced_metrics', 'requests': 156, 'conversion_rate': 28.9},
                {'feature': 'cash_flow_analysis', 'requests': 134, 'conversion_rate': 42.1}
            ],
            'tier_distribution': {
                'free': {'users': 1250, 'feature_requests': 450},
                'starter': {'users': 340, 'feature_requests': 520},
                'pro': {'users': 180, 'feature_requests': 280}
            }
        }
    
    def update_tier_features(self, tier: str, features: List[str]) -> bool:
        """Update features for a subscription tier"""
        
        if tier not in self.tiers:
            return False
        
        self.tiers[tier]['features'] = features
        logger.info(f"🔧 Updated features for {tier} tier: {features}")
        
        return True


# Initialize the feature gate service instance
feature_gate_service = FeatureGateService()
