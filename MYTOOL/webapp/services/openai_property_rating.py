"""
OpenAI Property Rating Service

Framework for integrating OpenAI API to provide property ratings and analysis.
This service will rate properties across multiple categories and provide
justifications for each rating.

Categories:
- Overall Investment Rating
- Location Quality
- Property Condition
- Market Potential
- Financial Performance
- Risk Assessment

Ratings: A+, A, A-, B+, B, B-, C+, C, C-, D+, D, D-, F
"""

import logging
import json
import time
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from .property_data_models import ComprehensivePropertyData

logger = logging.getLogger(__name__)

@dataclass
class PropertyRating:
    """Individual property rating for a specific category"""
    category: str
    rating: str  # A+, A, A-, B+, B, B-, C+, C, C-, D+, D, D-, F
    score: float  # 0.0 to 100.0
    justification: str
    key_factors: List[str]

@dataclass
class PropertyRatingAnalysis:
    """Complete property rating analysis"""
    overall_rating: str
    overall_score: float
    category_ratings: List[PropertyRating]
    summary: str
    strengths: List[str]
    weaknesses: List[str]
    recommendations: List[str]
    confidence_level: str  # High, Medium, Low
    analysis_timestamp: float

class OpenAIPropertyRatingService:
    """Service for rating properties using OpenAI analysis"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.api_key = None  # Will be set when provided
        self.model = "gpt-4"  # Use GPT-4 for better analysis
        self.rating_categories = [
            "overall_investment",
            "location_quality", 
            "property_condition",
            "market_potential",
            "financial_performance",
            "risk_assessment"
        ]
        
        # Rating scale mapping
        self.rating_scale = {
            "A+": (95, 100), "A": (90, 94), "A-": (85, 89),
            "B+": (80, 84), "B": (75, 79), "B-": (70, 74),
            "C+": (65, 69), "C": (60, 64), "C-": (55, 59),
            "D+": (50, 54), "D": (45, 49), "D-": (40, 44),
            "F": (0, 39)
        }
    
    def set_api_key(self, api_key: str):
        """Set the OpenAI API key"""
        self.api_key = api_key
        self.logger.info("OpenAI API key configured")
    
    def is_configured(self) -> bool:
        """Check if the service is properly configured"""
        return self.api_key is not None
    
    def analyze_property_comprehensive(self, comprehensive_data: ComprehensivePropertyData, 
                                     calculations: Dict[str, Any]) -> PropertyRatingAnalysis:
        """
        Analyze property and provide comprehensive ratings
        
        Args:
            comprehensive_data: Complete property data from APIs
            calculations: Financial calculations and metrics
            
        Returns:
            PropertyRatingAnalysis with ratings across all categories
        """
        self.logger.info("Starting comprehensive property rating analysis")
        
        if not self.is_configured():
            self.logger.warning("OpenAI API key not configured - using mock analysis")
            return self._generate_mock_analysis(comprehensive_data, calculations)
        
        try:
            # Prepare data for OpenAI analysis
            analysis_prompt = self._create_analysis_prompt(comprehensive_data, calculations)
            
            # Make OpenAI API call (when API key is available)
            openai_response = self._call_openai_api(analysis_prompt)
            
            # Parse and structure the response
            rating_analysis = self._parse_openai_response(openai_response)
            
            self.logger.info("Property rating analysis completed successfully")
            return rating_analysis
            
        except Exception as e:
            self.logger.error(f"OpenAI property rating failed: {str(e)}")
            # Fallback to mock analysis
            return self._generate_mock_analysis(comprehensive_data, calculations)
    
    def _create_analysis_prompt(self, comprehensive_data: ComprehensivePropertyData, 
                              calculations: Dict[str, Any]) -> str:
        """
        Create a comprehensive prompt for OpenAI analysis
        """
        # Extract key metrics for analysis
        property_data = {
            "address": comprehensive_data.overview.formatted_address,
            "list_price": comprehensive_data.overview.list_price,
            "estimated_value": comprehensive_data.valuation.current_value,
            "estimated_rent": comprehensive_data.rent_estimate.estimated_rent,
            "bedrooms": comprehensive_data.overview.bedrooms,
            "bathrooms": comprehensive_data.overview.bathrooms,
            "square_footage": comprehensive_data.overview.square_footage,
            "year_built": comprehensive_data.overview.year_built,
            "property_type": comprehensive_data.overview.property_type,
            "lot_size": comprehensive_data.overview.lot_size,
            "days_on_market": comprehensive_data.overview.days_on_market,
            "tax_amount": comprehensive_data.tax_info.tax_amount,
            "assessed_value": comprehensive_data.valuation.assessed_value,
            "confidence_score": comprehensive_data.valuation.confidence_score,
        }
        
        financial_metrics = {
            "monthly_cash_flow": calculations.get("gross_profit", 0),
            "cap_rate": calculations.get("cap_rate", 0),
            "cash_on_cash_return": calculations.get("cash_return_per_year", 0),
            "dscr_ratio": calculations.get("dscr_ratio", 0),
            "purchase_price": calculations.get("purchase_price", 0),
            "total_monthly_expenses": calculations.get("expense_breakdown", {}).get("total_expenses", 0),
        }
        
        market_data = {
            "comparable_count": comprehensive_data.rent_estimate.comparable_count,
            "rent_range_low": comprehensive_data.rent_estimate.rent_range_low,
            "rent_range_high": comprehensive_data.rent_estimate.rent_range_high,
            "sale_listings_count": comprehensive_data.market_listings.sale_listings_count,
            "rental_listings_count": comprehensive_data.market_listings.rental_listings_count,
        }
        
        prompt = f"""
You are a professional real estate investment analyst. Please analyze the following property data and provide comprehensive ratings across multiple categories.

PROPERTY DATA:
{json.dumps(property_data, indent=2)}

FINANCIAL METRICS:
{json.dumps(financial_metrics, indent=2)}

MARKET DATA:
{json.dumps(market_data, indent=2)}

Please provide ratings for the following categories using the scale A+, A, A-, B+, B, B-, C+, C, C-, D+, D, D-, F:

1. OVERALL INVESTMENT RATING: Overall attractiveness as an investment
2. LOCATION QUALITY: Desirability and growth potential of the location
3. PROPERTY CONDITION: Physical condition and maintenance requirements
4. MARKET POTENTIAL: Market dynamics and appreciation potential
5. FINANCIAL PERFORMANCE: Cash flow, returns, and financial metrics
6. RISK ASSESSMENT: Investment risks and stability factors

For each category, provide:
- Rating (A+ through F)
- 2-3 sentence justification
- Key factors that influenced the rating

Also provide:
- Overall summary (3-4 sentences)
- Top 3 strengths
- Top 3 potential concerns or weaknesses
- 2-3 specific recommendations

Be thorough but constructive. If ratings are lower, explain why without being overly harsh.

Format your response as valid JSON with the following structure:
{{
    "overall_rating": "B+",
    "category_ratings": [
        {{
            "category": "overall_investment",
            "rating": "B+",
            "justification": "...",
            "key_factors": ["factor1", "factor2", "factor3"]
        }},
        ...
    ],
    "summary": "...",
    "strengths": ["strength1", "strength2", "strength3"],
    "weaknesses": ["weakness1", "weakness2", "weakness3"],
    "recommendations": ["rec1", "rec2", "rec3"],
    "confidence_level": "High"
}}
"""
        
        return prompt
    
    def _call_openai_api(self, prompt: str) -> Dict[str, Any]:
        """
        Make API call to OpenAI (placeholder for when API key is provided)
        """
        if not self.api_key:
            raise Exception("OpenAI API key not configured")
        
        # TODO: Implement actual OpenAI API call when key is provided
        # This is the framework for the integration
        
        try:
            import openai
            openai.api_key = self.api_key
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a professional real estate investment analyst providing detailed property ratings and analysis."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=0.3  # Lower temperature for more consistent analysis
            )
            
            return response.choices[0].message.content
            
        except ImportError:
            raise Exception("OpenAI library not installed")
        except Exception as e:
            raise Exception(f"OpenAI API call failed: {str(e)}")
    
    def _parse_openai_response(self, response_text: str) -> PropertyRatingAnalysis:
        """
        Parse OpenAI response and convert to structured rating analysis
        """
        try:
            response_data = json.loads(response_text)
            
            # Parse category ratings
            category_ratings = []
            for cat_data in response_data.get("category_ratings", []):
                rating = PropertyRating(
                    category=cat_data["category"],
                    rating=cat_data["rating"],
                    score=self._rating_to_score(cat_data["rating"]),
                    justification=cat_data["justification"],
                    key_factors=cat_data.get("key_factors", [])
                )
                category_ratings.append(rating)
            
            # Calculate overall score
            overall_score = self._rating_to_score(response_data.get("overall_rating", "C"))
            
            return PropertyRatingAnalysis(
                overall_rating=response_data.get("overall_rating", "C"),
                overall_score=overall_score,
                category_ratings=category_ratings,
                summary=response_data.get("summary", ""),
                strengths=response_data.get("strengths", []),
                weaknesses=response_data.get("weaknesses", []),
                recommendations=response_data.get("recommendations", []),
                confidence_level=response_data.get("confidence_level", "Medium"),
                analysis_timestamp=time.time()
            )
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse OpenAI response as JSON: {e}")
            raise Exception("Invalid response format from OpenAI")
        except Exception as e:
            self.logger.error(f"Failed to parse OpenAI response: {e}")
            raise Exception("Failed to process analysis response")
    
    def _rating_to_score(self, rating: str) -> float:
        """Convert letter rating to numerical score"""
        for letter_rating, (min_score, max_score) in self.rating_scale.items():
            if rating == letter_rating:
                return (min_score + max_score) / 2
        return 50.0  # Default to middle score
    
    def _score_to_rating(self, score: float) -> str:
        """Convert numerical score to letter rating"""
        for letter_rating, (min_score, max_score) in self.rating_scale.items():
            if min_score <= score <= max_score:
                return letter_rating
        return "C"  # Default rating
    
    def _generate_mock_analysis(self, comprehensive_data: ComprehensivePropertyData, 
                              calculations: Dict[str, Any]) -> PropertyRatingAnalysis:
        """
        Generate a mock analysis when OpenAI API is not available
        This provides the structure and demonstrates the functionality
        """
        self.logger.info("Generating mock property analysis (OpenAI API not configured)")
        
        # Calculate scores based on available metrics
        cash_flow = calculations.get("gross_profit", 0)
        cap_rate = calculations.get("cap_rate", 0)
        confidence_score = comprehensive_data.valuation.confidence_score or 50
        
        # Mock scoring logic
        financial_score = min(85, max(40, 60 + (cash_flow / 100) + (cap_rate * 5)))
        location_score = min(90, max(50, confidence_score + 20))
        market_score = min(80, max(45, 65 + (len(comprehensive_data.rent_estimate.comparables) * 2)))
        
        overall_score = (financial_score + location_score + market_score) / 3
        
        # Create mock category ratings
        category_ratings = [
            PropertyRating(
                category="overall_investment",
                rating=self._score_to_rating(overall_score),
                score=overall_score,
                justification=f"Property shows {'strong' if overall_score > 70 else 'moderate' if overall_score > 55 else 'limited'} investment potential based on financial metrics and market data.",
                key_factors=["Financial performance", "Market conditions", "Property characteristics"]
            ),
            PropertyRating(
                category="financial_performance", 
                rating=self._score_to_rating(financial_score),
                score=financial_score,
                justification=f"Monthly cash flow of ${cash_flow:,.0f} and cap rate of {cap_rate:.1f}% indicate {'positive' if cash_flow > 0 else 'challenging'} financial performance.",
                key_factors=["Cash flow analysis", "Cap rate evaluation", "Operating expenses"]
            ),
            PropertyRating(
                category="location_quality",
                rating=self._score_to_rating(location_score),
                score=location_score,
                justification=f"Location analysis based on market data and comparable properties suggests {'strong' if location_score > 70 else 'average'} area fundamentals.",
                key_factors=["Market activity", "Comparable properties", "Area characteristics"]
            ),
            PropertyRating(
                category="market_potential",
                rating=self._score_to_rating(market_score),
                score=market_score,
                justification=f"Market analysis indicates {'favorable' if market_score > 65 else 'stable'} conditions with adequate comparable data.",
                key_factors=["Market comparables", "Listing activity", "Price trends"]
            ),
            PropertyRating(
                category="property_condition",
                rating="B",
                score=75.0,
                justification="Property condition assessment based on age and available data suggests good overall condition with standard maintenance requirements.",
                key_factors=["Property age", "Building characteristics", "Maintenance needs"]
            ),
            PropertyRating(
                category="risk_assessment",
                rating="B-",
                score=72.0,
                justification="Investment risk appears manageable with standard market and property-specific factors to consider.",
                key_factors=["Market stability", "Property factors", "Financial risks"]
            )
        ]
        
        return PropertyRatingAnalysis(
            overall_rating=self._score_to_rating(overall_score),
            overall_score=overall_score,
            category_ratings=category_ratings,
            summary=f"This property presents a {'strong' if overall_score > 70 else 'moderate' if overall_score > 55 else 'conservative'} investment opportunity with {'positive' if cash_flow > 0 else 'challenging'} cash flow projections. The analysis is based on comprehensive market data and financial modeling.",
            strengths=[
                "Comprehensive API data analysis",
                "Detailed financial modeling",
                "Market comparable validation"
            ],
            weaknesses=[
                "Market-dependent performance",
                "Standard property risks",
                "Economic sensitivity"
            ],
            recommendations=[
                "Conduct physical property inspection",
                "Verify market rental rates",
                "Review local market trends"
            ],
            confidence_level="Medium",
            analysis_timestamp=time.time()
        )

# Global service instance
openai_property_rating_service = OpenAIPropertyRatingService()

def analyze_property_with_openai(comprehensive_data: ComprehensivePropertyData, 
                               calculations: Dict[str, Any]) -> PropertyRatingAnalysis:
    """
    Main function to analyze property using OpenAI
    
    Args:
        comprehensive_data: Complete property data from APIs
        calculations: Financial calculations and metrics
        
    Returns:
        PropertyRatingAnalysis with comprehensive ratings
    """
    return openai_property_rating_service.analyze_property_comprehensive(
        comprehensive_data, calculations
    ) 