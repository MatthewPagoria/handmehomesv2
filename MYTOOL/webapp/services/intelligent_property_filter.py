import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import logging
from datetime import datetime
import json
import os

@dataclass
class PropertyScore:
    """Property scoring for intelligent filtering"""
    property_id: str
    address: str
    price: float
    sqft: int
    beds: int
    baths: float
    year_built: Optional[int]
    
    # Calculated scores
    price_per_sqft: float
    rent_potential_score: float
    cash_flow_probability: float
    market_score: float
    total_score: float
    
    # Metadata
    reasons: List[str]
    estimated_rent_range: Tuple[float, float]
    confidence: float

class IntelligentPropertyFilter:
    """
    Intelligent property filtering system that dramatically reduces RentCast API calls
    while maintaining deal quality through smart pre-screening
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Load market data and rent ratios
        self.market_data = self._load_market_data()
        
        # Scoring weights
        self.weights = {
            'price_per_sqft': 0.25,
            'rent_potential': 0.30,
            'property_age': 0.15,
            'size_efficiency': 0.20,
            'market_position': 0.10
        }
        
        # Progressive filtering thresholds
        self.filter_stages = {
            'excellent': {'min_score': 0.8, 'max_candidates': 10},
            'good': {'min_score': 0.6, 'max_candidates': 25},
            'acceptable': {'min_score': 0.4, 'max_candidates': 50},
            'last_resort': {'min_score': 0.2, 'max_candidates': 100}
        }
        
        self.logger.info("🧠 Intelligent Property Filter initialized")
    
    def filter_properties_progressive(self, properties: pd.DataFrame, 
                                    available_cash: float,
                                    down_payment_pct: float = 0.20,
                                    closing_cost_pct: float = 0.025,
                                    target_positive_deals: int = 5,
                                    max_api_calls: int = 30) -> List[Dict]:
        """
        Progressive filtering that finds the best deals with minimal API calls
        
        Args:
            properties: Raw property DataFrame
            available_cash: Available cash for investment
            down_payment_pct: Down payment percentage
            closing_cost_pct: Closing cost percentage  
            target_positive_deals: Target number of positive cash flow deals
            max_api_calls: Maximum RentCast API calls allowed
            
        Returns:
            List of top candidates requiring RentCast validation
        """
        self.logger.info(f"🎯 Starting progressive filtering: {len(properties)} properties → target {target_positive_deals} deals")
        
        # Stage 1: Basic validation and cash filtering
        valid_properties = self._apply_basic_filters(properties, available_cash, down_payment_pct, closing_cost_pct)
        self.logger.info(f"📋 After basic filtering: {len(valid_properties)} properties")
        
        if len(valid_properties) == 0:
            return []
        
        # Stage 2: Score all properties
        scored_properties = []
        for _, prop in valid_properties.iterrows():
            score = self._score_property(prop, available_cash, down_payment_pct)
            if score.total_score > 0.2:  # Minimum viable threshold
                scored_properties.append(score)
        
        # Sort by total score
        scored_properties.sort(key=lambda x: x.total_score, reverse=True)
        self.logger.info(f"🔢 Scored properties: {len(scored_properties)} above minimum threshold")
        
        # Stage 3: Progressive selection
        selected_candidates = []
        api_calls_budget = max_api_calls
        
        for stage_name, stage_config in self.filter_stages.items():
            if api_calls_budget <= 0:
                break
                
            stage_candidates = [
                p for p in scored_properties 
                if p.total_score >= stage_config['min_score'] and p not in selected_candidates
            ][:stage_config['max_candidates']]
            
            budget_for_stage = min(len(stage_candidates), api_calls_budget)
            selected_from_stage = stage_candidates[:budget_for_stage]
            
            selected_candidates.extend(selected_from_stage)
            api_calls_budget -= len(selected_from_stage)
            
            self.logger.info(f"🎯 {stage_name.upper()} stage: {len(selected_from_stage)} candidates selected")
            
            # Early exit if we have enough high-scoring candidates
            if stage_name in ['excellent', 'good'] and len(selected_candidates) >= target_positive_deals * 2:
                self.logger.info(f"✅ Early exit: {len(selected_candidates)} high-quality candidates found")
                break
        
        # Convert to required format
        final_candidates = []
        for score in selected_candidates:
            # Find original property data
            prop_data = valid_properties[
                (valid_properties['full_street_line'].str.contains(score.address.split(',')[0], na=False)) |
                (valid_properties['street'].str.contains(score.address.split(',')[0], na=False))
            ].iloc[0] if len(valid_properties) > 0 else None
            
            if prop_data is not None:
                purchase_price = score.price
                total_cash_needed = purchase_price * down_payment_pct + purchase_price * closing_cost_pct
                
                final_candidates.append({
                    'property': prop_data,
                    'purchase_price': purchase_price,
                    'total_cash_needed': total_cash_needed,
                    'score': score,
                    'estimated_rent_range': score.estimated_rent_range,
                    'confidence': score.confidence
                })
        
        self.logger.info(f"🏆 Final selection: {len(final_candidates)} candidates for RentCast validation")
        return final_candidates
    
    def _apply_basic_filters(self, properties: pd.DataFrame, available_cash: float, 
                           down_payment_pct: float, closing_cost_pct: float) -> pd.DataFrame:
        """Apply basic property validation and cash requirement filters"""
        
        # Basic property validation
        valid_mask = (
            (properties['beds'].notna() & (properties['beds'] > 0)) &
            (properties['sqft'].notna() & (properties['sqft'] > 0))
        )
        
        # Only apply property_type filter if the column exists
        if 'property_type' in properties.columns:
            valid_mask = valid_mask & (~properties['property_type'].str.lower().str.contains('land|lot|vacant', na=False))
        
        valid_properties = properties[valid_mask].copy()
        
        # Cash requirement filtering
        valid_properties['purchase_price'] = valid_properties['list_price'].fillna(valid_properties['estimated_value'])
        valid_properties = valid_properties[valid_properties['purchase_price'].notna() & (valid_properties['purchase_price'] > 0)]
        
        valid_properties['total_cash_needed'] = (
            valid_properties['purchase_price'] * down_payment_pct + 
            valid_properties['purchase_price'] * closing_cost_pct
        )
        
        # Allow 30% buffer for negotiations
        cash_filtered = valid_properties[valid_properties['total_cash_needed'] <= available_cash * 1.3]
        
        return cash_filtered
    
    def _score_property(self, prop: pd.Series, available_cash: float, down_payment_pct: float) -> PropertyScore:
        """Score individual property for investment potential"""
        
        # Extract basic data with NA handling
        price = prop.get('purchase_price', prop.get('list_price', prop.get('estimated_value', 0)))
        sqft = int(prop.get('sqft', 0)) if pd.notna(prop.get('sqft')) else 0
        beds = int(prop.get('beds', 0)) if pd.notna(prop.get('beds')) else 0
        baths = float(prop.get('full_baths', prop.get('baths', 0))) if pd.notna(prop.get('full_baths', prop.get('baths'))) else 0
        year_built = prop.get('year_built') if pd.notna(prop.get('year_built')) else None
        
        # Create address
        address = f"{prop.get('street', prop.get('full_street_line', 'Unknown'))}, {prop.get('city', '')}, {prop.get('state', '')}"
        
        # Calculate price per sqft
        price_per_sqft = price / sqft if sqft > 0 else 0
        
        # Score components
        scores = {}
        reasons = []
        
        # 1. Price per sqft score (lower is better)
        market_avg_psf = self._get_market_avg_price_per_sqft(prop.get('zip_code'), prop.get('city', ''))
        if market_avg_psf > 0:
            psf_ratio = price_per_sqft / market_avg_psf
            scores['price_per_sqft'] = max(0, 1 - (psf_ratio - 0.8) / 0.4)  # Score 1.0 at 80% of market, 0.0 at 120%
            if psf_ratio < 0.9:
                reasons.append(f"Below market price/sqft (${price_per_sqft:.0f} vs ${market_avg_psf:.0f})")
        else:
            scores['price_per_sqft'] = 0.5  # Neutral if no market data
        
        # 2. Rent potential score
        estimated_rent, confidence = self._estimate_rent_local(prop)
        rent_to_price_ratio = (estimated_rent * 12) / price if price > 0 else 0
        scores['rent_potential'] = min(1.0, rent_to_price_ratio / 0.12)  # Score 1.0 at 12% gross yield
        
        if rent_to_price_ratio > 0.10:
            reasons.append(f"Strong rent potential ({rent_to_price_ratio:.1%} gross yield)")
        
        # 3. Property age score
        current_year = datetime.now().year
        if year_built and year_built > 1900:
            age = current_year - year_built
            scores['property_age'] = max(0, 1 - age / 100)  # Linear decay over 100 years
            if age < 20:
                reasons.append(f"Newer property ({age} years old)")
        else:
            scores['property_age'] = 0.3  # Unknown age penalty
        
        # 4. Size efficiency score
        sqft_per_bed = sqft / beds if beds > 0 else 0
        ideal_sqft_per_bed = 800  # Ideal around 800 sqft per bedroom
        if sqft_per_bed > 0:
            efficiency = 1 - abs(sqft_per_bed - ideal_sqft_per_bed) / ideal_sqft_per_bed
            scores['size_efficiency'] = max(0, efficiency)
            if 600 <= sqft_per_bed <= 1000:
                reasons.append(f"Efficient layout ({sqft_per_bed:.0f} sqft/bed)")
        else:
            scores['size_efficiency'] = 0
        
        # 5. Market position score
        zip_code = prop.get('zip_code')
        scores['market_position'] = self._get_market_score(zip_code, prop.get('city', ''))
        
        # Calculate total score
        total_score = sum(scores[key] * self.weights[key] for key in scores.keys() if key in self.weights)
        
        # Estimate cash flow probability
        estimated_expenses = estimated_rent * 0.45  # 45% expense ratio
        down_payment = price * down_payment_pct
        loan_amount = price - down_payment
        estimated_mortgage = loan_amount * 0.006  # ~7% annual rate
        estimated_cash_flow = estimated_rent - estimated_mortgage - estimated_expenses
        
        cash_flow_probability = 1.0 if estimated_cash_flow > 0 else max(0, 0.5 + estimated_cash_flow / 500)
        
        # Add bonuses
        if cash_flow_probability > 0.8:
            total_score *= 1.2
            reasons.append("High cash flow probability")
        
        # Check for NA values before comparison
        if pd.notna(beds) and pd.notna(baths) and beds >= 3 and baths >= 2:
            total_score *= 1.1
            reasons.append("Family-friendly configuration")
        
        return PropertyScore(
            property_id=str(prop.get('property_id', id(prop))),
            address=address,
            price=price,
            sqft=sqft,
            beds=beds,
            baths=baths,
            year_built=year_built,
            price_per_sqft=price_per_sqft,
            rent_potential_score=scores.get('rent_potential', 0),
            cash_flow_probability=cash_flow_probability,
            market_score=scores.get('market_position', 0),
            total_score=min(1.0, total_score),  # Cap at 1.0
            reasons=reasons,
            estimated_rent_range=(estimated_rent * 0.9, estimated_rent * 1.1),
            confidence=confidence
        )
    
    def _estimate_rent_local(self, prop: pd.Series) -> Tuple[float, float]:
        """Local rent estimation using market data and property characteristics"""
        
        sqft = prop.get('sqft', 0)
        beds = prop.get('beds', 0)
        zip_code = prop.get('zip_code')
        city = prop.get('city', '').lower()
        
        # Base rent per sqft by market
        base_rent_psf = self._get_market_rent_per_sqft(zip_code, city)
        
        # Bedroom multiplier
        bed_multipliers = {1: 0.9, 2: 1.0, 3: 1.1, 4: 1.15, 5: 1.2}
        bed_multiplier = bed_multipliers.get(beds, 1.0)
        
        # Calculate base estimate
        sqft_estimate = sqft * base_rent_psf * bed_multiplier if sqft > 0 else 0
        
        # Bedroom-based estimate
        bedroom_base = self._get_market_rent_per_bedroom(zip_code, city)
        bedroom_estimate = beds * bedroom_base if beds > 0 else 0
        
        # Combine estimates
        if sqft_estimate > 0 and bedroom_estimate > 0:
            estimated_rent = (sqft_estimate + bedroom_estimate) / 2
            confidence = 0.7
        elif sqft_estimate > 0:
            estimated_rent = sqft_estimate
            confidence = 0.6
        elif bedroom_estimate > 0:
            estimated_rent = bedroom_estimate
            confidence = 0.5
        else:
            # Fallback estimate
            estimated_rent = max(800, sqft * 1.2) if sqft > 0 else beds * 400
            confidence = 0.3
        
        return max(500, estimated_rent), confidence
    
    def _get_market_rent_per_sqft(self, zip_code: Optional[str], city: str) -> float:
        """Get market rent per sqft for area"""
        
        # Market-specific rent per sqft data
        market_rates = {
            'austin': 2.1, 'dallas': 1.8, 'houston': 1.6, 'san antonio': 1.4,
            'waco': 1.2, 'killeen': 1.1, 'college station': 1.3, 'bryan': 1.2,
            'tyler': 1.1, 'longview': 1.0, 'beaumont': 1.0, 'corpus christi': 1.3,
            'mcallen': 0.9, 'brownsville': 0.8, 'laredo': 0.9, 'el paso': 1.0,
            'amarillo': 1.0, 'lubbock': 1.0, 'abilene': 1.0, 'midland': 1.4,
            'odessa': 1.2
        }
        
        city_clean = city.lower().strip()
        return market_rates.get(city_clean, 1.2)  # Default $1.20/sqft
    
    def _get_market_rent_per_bedroom(self, zip_code: Optional[str], city: str) -> float:
        """Get market rent per bedroom for area"""
        
        bedroom_rates = {
            'austin': 650, 'dallas': 550, 'houston': 500, 'san antonio': 450,
            'waco': 400, 'killeen': 380, 'college station': 420, 'bryan': 400,
            'tyler': 380, 'longview': 350, 'beaumont': 350, 'corpus christi': 450,
            'mcallen': 300, 'brownsville': 280, 'laredo': 300, 'el paso': 350,
            'amarillo': 350, 'lubbock': 350, 'abilene': 350, 'midland': 500,
            'odessa': 450
        }
        
        city_clean = city.lower().strip()
        return bedroom_rates.get(city_clean, 400)  # Default $400/bed
    
    def _get_market_avg_price_per_sqft(self, zip_code: Optional[str], city: str) -> float:
        """Get average sale price per sqft for market comparison"""
        
        price_psf_data = {
            'austin': 180, 'dallas': 150, 'houston': 130, 'san antonio': 120,
            'waco': 95, 'killeen': 85, 'college station': 110, 'bryan': 95,
            'tyler': 90, 'longview': 85, 'beaumont': 80, 'corpus christi': 120,
            'mcallen': 70, 'brownsville': 65, 'laredo': 70, 'el paso': 90,
            'amarillo': 90, 'lubbock': 90, 'abilene': 85, 'midland': 140,
            'odessa': 120
        }
        
        city_clean = city.lower().strip()
        return price_psf_data.get(city_clean, 100)  # Default $100/sqft
    
    def _get_market_score(self, zip_code: Optional[str], city: str) -> float:
        """Score market attractiveness"""
        
        # High-scoring markets for rental investments
        market_scores = {
            'austin': 0.9, 'dallas': 0.85, 'houston': 0.8, 'san antonio': 0.75,
            'waco': 0.7, 'killeen': 0.8, 'college station': 0.85, 'bryan': 0.7,
            'tyler': 0.65, 'longview': 0.6, 'beaumont': 0.6, 'corpus christi': 0.7,
            'mcallen': 0.5, 'brownsville': 0.45, 'laredo': 0.5, 'el paso': 0.6,
            'amarillo': 0.6, 'lubbock': 0.65, 'abilene': 0.6, 'midland': 0.75,
            'odessa': 0.7
        }
        
        city_clean = city.lower().strip()
        return market_scores.get(city_clean, 0.5)  # Default neutral score
    
    def _load_market_data(self) -> Dict:
        """Load market data from file or initialize defaults"""
        
        try:
            market_data_path = os.path.join(os.path.dirname(__file__), 'market_data.json')
            if os.path.exists(market_data_path):
                with open(market_data_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            self.logger.warning(f"Could not load market data: {e}")
        
        # Return default market data
        return {
            'last_updated': datetime.now().isoformat(),
            'data_source': 'internal_estimates',
            'coverage': 'texas_markets'
        }
    
    def get_filter_stats(self) -> Dict:
        """Get filtering statistics"""
        return {
            'filter_stages': self.filter_stages,
            'weights': self.weights,
            'market_coverage': len(self._get_market_rent_per_sqft.__code__.co_consts),
            'status': 'active'
        }

# Create global instance
intelligent_filter = IntelligentPropertyFilter() 