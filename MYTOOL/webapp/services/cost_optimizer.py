import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from decimal import Decimal
import json
import os
from enum import Enum

class APIProvider(Enum):
    RENTCAST = "rentcast"
    HOMEHARVEST = "homeharvest"
    OPENAI = "openai"

@dataclass
class CostEvent:
    """Individual cost tracking event"""
    timestamp: datetime
    provider: APIProvider
    operation: str
    cost: Decimal
    user_id: str
    search_id: str
    metadata: Dict
    success: bool = True

@dataclass
class CostBudget:
    """Cost budget configuration"""
    daily_limit: Decimal
    search_limit: Decimal
    emergency_limit: Decimal
    provider_limits: Dict[str, Decimal]

@dataclass
class CostSummary:
    """Cost summary for reporting"""
    total_cost: Decimal
    api_calls: int
    cost_per_call: Decimal
    savings_vs_baseline: Decimal
    efficiency_ratio: float

class CostOptimizer:
    """
    Advanced cost optimization service that tracks API usage,
    implements budget controls, and optimizes spending
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Cost tracking
        self.cost_events: List[CostEvent] = []
        self.daily_costs: Dict[str, Decimal] = {}
        
        # API costs (per call)
        self.api_costs = {
            APIProvider.RENTCAST: Decimal('0.08'),
            APIProvider.HOMEHARVEST: Decimal('0.02'),
            APIProvider.OPENAI: Decimal('0.03')
        }
        
        # Budget configurations
        self.default_budget = CostBudget(
            daily_limit=Decimal('50.00'),
            search_limit=Decimal('5.00'),
            emergency_limit=Decimal('10.00'),
            provider_limits={
                'rentcast': Decimal('30.00'),
                'homeharvest': Decimal('10.00'),
                'openai': Decimal('10.00')
            }
        )
        
        # Optimization targets
        self.target_metrics = {
            'max_cost_per_search': Decimal('3.00'),
            'min_deals_found': 3,
            'max_api_calls_per_search': 25,
            'target_cost_reduction': 0.85  # 85% reduction target
        }
        
        self.logger.info("💰 Cost Optimizer initialized with smart budgeting")
    
    def start_search_session(self, user_id: str, search_type: str = 'zip_search') -> str:
        """Start a new search session with cost tracking"""
        search_id = f"{search_type}_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Check daily budget
        today = datetime.now().date().isoformat()
        daily_spent = self.daily_costs.get(today, Decimal('0'))
        
        if daily_spent >= self.default_budget.daily_limit:
            self.logger.warning(f"Daily budget exceeded: ${daily_spent} >= ${self.default_budget.daily_limit}")
            raise CostBudgetExceeded(f"Daily budget of ${self.default_budget.daily_limit} exceeded")
        
        self.logger.info(f"🎯 Started search session: {search_id} (daily spent: ${daily_spent})")
        return search_id
    
    def can_afford_api_call(self, provider: APIProvider, search_id: str, 
                           operation: str = 'standard') -> Tuple[bool, str]:
        """Check if we can afford another API call within budget"""
        
        # Get search costs so far
        search_costs = self._get_search_costs(search_id)
        call_cost = self.api_costs[provider]
        
        # Check search budget
        if search_costs + call_cost > self.default_budget.search_limit:
            return False, f"Search budget exceeded: ${search_costs + call_cost} > ${self.default_budget.search_limit}"
        
        # Check daily budget
        today = datetime.now().date().isoformat()
        daily_spent = self.daily_costs.get(today, Decimal('0'))
        if daily_spent + call_cost > self.default_budget.daily_limit:
            return False, f"Daily budget exceeded: ${daily_spent + call_cost} > ${self.default_budget.daily_limit}"
        
        # Check provider-specific budget
        provider_key = provider.value
        provider_spent = self._get_provider_daily_costs(provider)
        provider_limit = self.default_budget.provider_limits.get(provider_key, Decimal('20.00'))
        
        if provider_spent + call_cost > provider_limit:
            return False, f"Provider budget exceeded: ${provider_spent + call_cost} > ${provider_limit}"
        
        return True, "Within budget"
    
    def record_api_call(self, provider: APIProvider, search_id: str, user_id: str,
                       operation: str = 'standard', success: bool = True,
                       metadata: Optional[Dict] = None) -> CostEvent:
        """Record an API call and its cost"""
        
        cost = self.api_costs[provider]
        
        event = CostEvent(
            timestamp=datetime.now(),
            provider=provider,
            operation=operation,
            cost=cost,
            user_id=user_id,
            search_id=search_id,
            metadata=metadata or {},
            success=success
        )
        
        # Record the event
        self.cost_events.append(event)
        
        # Update daily costs
        today = datetime.now().date().isoformat()
        if today not in self.daily_costs:
            self.daily_costs[today] = Decimal('0')
        self.daily_costs[today] += cost
        
        self.logger.info(f"💳 API call recorded: {provider.value} ${cost} ({operation}) - Search: {search_id}")
        
        return event
    
    def get_optimization_recommendations(self, search_id: str) -> Dict:
        """Get cost optimization recommendations for a search"""
        
        search_events = [e for e in self.cost_events if e.search_id == search_id]
        
        if not search_events:
            return {'recommendations': [], 'status': 'no_data'}
        
        total_cost = sum(e.cost for e in search_events)
        api_calls = len(search_events)
        
        recommendations = []
        
        # Cost per call analysis
        if api_calls > 0:
            avg_cost_per_call = total_cost / api_calls
            if avg_cost_per_call > Decimal('0.10'):
                recommendations.append({
                    'type': 'cost_reduction',
                    'priority': 'high',
                    'message': f'High cost per call: ${avg_cost_per_call:.3f}. Consider pre-filtering.',
                    'potential_savings': f'${(avg_cost_per_call - Decimal("0.05")) * api_calls:.2f}'
                })
        
        # Volume analysis
        if api_calls > self.target_metrics['max_api_calls_per_search']:
            excess_calls = api_calls - self.target_metrics['max_api_calls_per_search']
            recommendations.append({
                'type': 'volume_reduction',
                'priority': 'high',
                'message': f'{excess_calls} excess API calls. Implement progressive filtering.',
                'potential_savings': f'${excess_calls * self.api_costs[APIProvider.RENTCAST]:.2f}'
            })
        
        # Search cost analysis
        if total_cost > self.target_metrics['max_cost_per_search']:
            recommendations.append({
                'type': 'search_budget',
                'priority': 'medium',
                'message': f'Search cost ${total_cost} exceeds target ${self.target_metrics["max_cost_per_search"]}',
                'potential_savings': f'${total_cost - self.target_metrics["max_cost_per_search"]:.2f}'
            })
        
        return {
            'recommendations': recommendations,
            'total_cost': float(total_cost),
            'api_calls': api_calls,
            'efficiency_score': self._calculate_efficiency_score(search_events)
        }
    
    def get_progressive_budget(self, search_id: str, stage: str) -> Dict:
        """Get budget allocation for progressive filtering stages"""
        
        # Budget allocation by stage
        stage_budgets = {
            'excellent': {'max_cost': Decimal('1.50'), 'max_calls': 10},
            'good': {'max_cost': Decimal('2.50'), 'max_calls': 20},
            'acceptable': {'max_cost': Decimal('4.00'), 'max_calls': 35},
            'last_resort': {'max_cost': Decimal('5.00'), 'max_calls': 50}
        }
        
        current_costs = self._get_search_costs(search_id)
        current_calls = len([e for e in self.cost_events if e.search_id == search_id])
        
        stage_config = stage_budgets.get(stage, stage_budgets['acceptable'])
        
        remaining_budget = max(Decimal('0'), stage_config['max_cost'] - current_costs)
        remaining_calls = max(0, stage_config['max_calls'] - current_calls)
        
        return {
            'stage': stage,
            'current_cost': float(current_costs),
            'current_calls': current_calls,
            'remaining_budget': float(remaining_budget),
            'remaining_calls': remaining_calls,
            'budget_utilization': float(current_costs / stage_config['max_cost'] * 100),
            'can_proceed': remaining_budget > Decimal('0') and remaining_calls > 0
        }
    
    def calculate_cost_efficiency(self, search_id: str, deals_found: int) -> Dict:
        """Calculate cost efficiency metrics for a search"""
        
        search_events = [e for e in self.cost_events if e.search_id == search_id]
        total_cost = sum(e.cost for e in search_events)
        api_calls = len(search_events)
        
        # Calculate baseline cost (if we called RentCast for every property)
        baseline_cost = Decimal('50.00')  # Assume 500+ properties * $0.08 without filtering
        
        cost_savings = baseline_cost - total_cost
        savings_percentage = float(cost_savings / baseline_cost * 100) if baseline_cost > 0 else 0
        
        # Cost per deal found
        cost_per_deal = total_cost / deals_found if deals_found > 0 else total_cost
        
        # Efficiency score (0-1, higher is better)
        efficiency_score = min(1.0, float(cost_savings / baseline_cost * 2)) if baseline_cost > 0 else 0
        
        return {
            'total_cost': float(total_cost),
            'baseline_cost': float(baseline_cost),
            'cost_savings': float(cost_savings),
            'savings_percentage': savings_percentage,
            'api_calls': api_calls,
            'deals_found': deals_found,
            'cost_per_deal': float(cost_per_deal),
            'efficiency_score': efficiency_score,
            'grade': self._get_efficiency_grade(efficiency_score)
        }
    
    def get_daily_cost_summary(self, date: Optional[str] = None) -> Dict:
        """Get daily cost summary"""
        
        if date is None:
            date = datetime.now().date().isoformat()
        
        daily_events = [
            e for e in self.cost_events 
            if e.timestamp.date().isoformat() == date
        ]
        
        total_cost = sum(e.cost for e in daily_events)
        
        # Group by provider
        provider_costs = {}
        for event in daily_events:
            provider = event.provider.value
            if provider not in provider_costs:
                provider_costs[provider] = {'cost': Decimal('0'), 'calls': 0}
            provider_costs[provider]['cost'] += event.cost
            provider_costs[provider]['calls'] += 1
        
        return {
            'date': date,
            'total_cost': float(total_cost),
            'total_calls': len(daily_events),
            'budget_utilization': float(total_cost / self.default_budget.daily_limit * 100),
            'provider_breakdown': {
                k: {'cost': float(v['cost']), 'calls': v['calls']} 
                for k, v in provider_costs.items()
            },
            'remaining_budget': float(self.default_budget.daily_limit - total_cost)
        }
    
    def export_cost_analysis(self, search_id: str) -> Dict:
        """Export detailed cost analysis for a search"""
        
        search_events = [e for e in self.cost_events if e.search_id == search_id]
        
        return {
            'search_id': search_id,
            'total_events': len(search_events),
            'cost_breakdown': [
                {
                    'timestamp': e.timestamp.isoformat(),
                    'provider': e.provider.value,
                    'operation': e.operation,
                    'cost': float(e.cost),
                    'success': e.success,
                    'metadata': e.metadata
                }
                for e in search_events
            ],
            'summary': self.calculate_cost_efficiency(search_id, 
                                                    len([e for e in search_events if e.success])),
            'recommendations': self.get_optimization_recommendations(search_id)
        }
    
    def _get_search_costs(self, search_id: str) -> Decimal:
        """Get total costs for a search"""
        return sum(e.cost for e in self.cost_events if e.search_id == search_id)
    
    def _get_provider_daily_costs(self, provider: APIProvider) -> Decimal:
        """Get daily costs for a specific provider"""
        today = datetime.now().date()
        return sum(
            e.cost for e in self.cost_events 
            if e.provider == provider and e.timestamp.date() == today
        )
    
    def _calculate_efficiency_score(self, events: List[CostEvent]) -> float:
        """Calculate efficiency score for a set of events"""
        if not events:
            return 0.0
        
        total_cost = sum(e.cost for e in events)
        success_rate = sum(1 for e in events if e.success) / len(events)
        
        # Efficiency = (Success Rate) / (Cost per Call)
        avg_cost_per_call = total_cost / len(events)
        efficiency = success_rate / float(avg_cost_per_call) if avg_cost_per_call > 0 else 0
        
        return min(1.0, efficiency)
    
    def _get_efficiency_grade(self, score: float) -> str:
        """Convert efficiency score to letter grade"""
        if score >= 0.9:
            return 'A+'
        elif score >= 0.8:
            return 'A'
        elif score >= 0.7:
            return 'B+'
        elif score >= 0.6:
            return 'B'
        elif score >= 0.5:
            return 'C+'
        elif score >= 0.4:
            return 'C'
        else:
            return 'D'

class CostBudgetExceeded(Exception):
    """Raised when cost budget is exceeded"""
    pass

# Global instance
cost_optimizer = CostOptimizer() 