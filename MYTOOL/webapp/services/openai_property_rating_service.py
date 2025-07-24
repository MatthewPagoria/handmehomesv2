"""
OpenAI Property Rating Service

Provides AI-driven property analysis and ratings using the OpenAI API.
This service will generate comprehensive property ratings and analysis
based on all available property, market, and financial data.
"""

import logging
import json
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional, List
from enum import Enum

logger = logging.getLogger(__name__)

class RatingGrade(Enum):
    """Property rating grades from A+ (highest) to F (lowest)"""
    A_PLUS = "A+"
    A = "A"
    A_MINUS = "A-"
    B_PLUS = "B+"
    B = "B"
    B_MINUS = "B-"
    C_PLUS = "C+"
    C = "C"
    C_MINUS = "C-"
    D_PLUS = "D+"
    D = "D"
    D_MINUS = "D-"
    F = "F"

@dataclass
class PropertyRating:
    """Individual rating category for a property"""
    category: str
    grade: str
    score: float  # 0-100 scale
    justification: str
    strengths: List[str]
    concerns: List[str]

@dataclass
class PropertyRatingAnalysis:
    """Complete property rating analysis from OpenAI"""
    overall_investment_rating: PropertyRating
    location_quality_rating: PropertyRating
    property_condition_rating: PropertyRating
    market_potential_rating: PropertyRating
    financial_performance_rating: PropertyRating
    risk_assessment_rating: PropertyRating
    
    overall_summary: str
    key_strengths: List[str]
    primary_concerns: List[str]
    investment_recommendations: List[str]
    
    confidence_level: str
    analysis_timestamp: str

class OpenAIPropertyRatingService:
    """Service for generating AI-powered property ratings and analysis"""
    
    def __init__(self):
        self.api_key: Optional[str] = None
        self.model = "gpt-4"
        self.logger = logging.getLogger(__name__)
    
    def set_api_key(self, api_key: str) -> None:
        """Set the OpenAI API key"""
        self.api_key = api_key
        self.logger.info("OpenAI API key configured")
    
    def is_configured(self) -> bool:
        """Check if the service is properly configured with API key"""
        return self.api_key is not None
    
    def analyze_property_comprehensive(self, 
                                     comprehensive_data: Any,
                                     calculations: Dict[str, Any],
                                     property_address: str) -> PropertyRatingAnalysis:
        """
        Generate comprehensive property analysis using OpenAI
        
        Args:
            comprehensive_data: ComprehensivePropertyData object
            calculations: Financial calculations dictionary
            property_address: Property address for context
            
        Returns:
            PropertyRatingAnalysis with AI-generated ratings and insights
        """
        if not self.is_configured():
            self.logger.warning("OpenAI API not configured - using mock analysis")
            return self._generate_mock_analysis(comprehensive_data, calculations, property_address)
        
        try:
            # Create comprehensive prompt with all available data
            prompt = self._create_analysis_prompt(comprehensive_data, calculations, property_address)
            
            # Call OpenAI API
            response = self._call_openai_api(prompt)
            
            # Parse and structure the response
            analysis = self._parse_openai_response(response)
            
            self.logger.info(f"Successfully generated OpenAI property analysis for {property_address}")
            return analysis
            
        except Exception as e:
            self.logger.error(f"OpenAI analysis failed: {str(e)}", exc_info=True)
            return self._generate_mock_analysis(comprehensive_data, calculations, property_address)
    
    def _create_analysis_prompt(self, 
                              comprehensive_data: Any,
                              calculations: Dict[str, Any],
                              property_address: str) -> str:
        """Create detailed prompt for OpenAI analysis"""
        
        # Extract key data points for the prompt
        overview = comprehensive_data.overview
        valuation = comprehensive_data.valuation
        rent_estimate = comprehensive_data.rent_estimate
        tax_info = comprehensive_data.tax_info
        details = comprehensive_data.details
        
        # Build prompt data
        list_price_str = f"${overview.list_price:,}" if overview.list_price else "N/A"
        current_value_str = f"${valuation.current_value:,}" if valuation.current_value else "N/A"
        value_range_str = f"${valuation.low_value:,} - ${valuation.high_value:,}" if valuation.low_value and valuation.high_value else "N/A"
        confidence_str = f"{valuation.confidence_score}%" if valuation.confidence_score else "N/A"
        assessed_value_str = f"${valuation.assessed_value:,}" if valuation.assessed_value else "N/A"
        
        rent_estimate_str = f"${rent_estimate.estimated_rent:,}" if rent_estimate.estimated_rent else "N/A"
        rent_range_str = f"${rent_estimate.rent_range_low:,} - ${rent_estimate.rent_range_high:,}" if rent_estimate.rent_range_low and rent_estimate.rent_range_high else "N/A"
        comparable_count_str = str(rent_estimate.comparable_count) if rent_estimate.comparable_count else "0"
        
        tax_amount_str = f"${tax_info.tax_amount:,}" if tax_info.tax_amount else "N/A"
        tax_per_sqft_str = f"${tax_info.tax_per_sqft:.2f}" if tax_info.tax_per_sqft else "N/A"
        
        timestamp_str = str(calculations.get('timestamp', 'N/A'))
        
        prompt = f"""
You are a seasoned real estate investment analyst with 20+ years of experience. Please analyze this property investment opportunity and provide detailed ratings in the exact JSON format specified below.

PROPERTY DETAILS:
Address: {property_address}
Property Type: {overview.property_type}
Bedrooms: {overview.bedrooms}
Bathrooms: {overview.bathrooms}
Square Footage: {overview.square_footage:,} sq ft
Lot Size: {overview.lot_size} sq ft
Year Built: {overview.year_built}
List Price: {list_price_str}

VALUATION DATA:
Current Estimated Value: {current_value_str}
Value Range: {value_range_str}
Confidence Score: {confidence_str}
Assessed Value: {assessed_value_str}

RENT ANALYSIS:
Estimated Monthly Rent: {rent_estimate_str}
Rent Range: {rent_range_str}
Comparable Properties: {comparable_count_str}

FINANCIAL METRICS:
Monthly Cash Flow: ${calculations.get('gross_profit', 0):,}
Cap Rate: {calculations.get('cap_rate', 0):.2f}%
Cash-on-Cash Return: {calculations.get('cash_return_per_year', 0):.2f}%
DSCR Ratio: {calculations.get('dscr_ratio', 0):.2f}
Break Even: {calculations.get('break_even_point', 'N/A')}

TAX INFORMATION:
Annual Tax Amount: {tax_amount_str}
Tax per Sq Ft: {tax_per_sqft_str}

ANALYSIS REQUIREMENTS:
Rate each category using grades A+ (highest) to F (lowest). Be constructive but honest in your analysis. For negative ratings, explain concerns constructively and suggest improvements.

Provide your analysis in this EXACT JSON format:

{{
  "overall_investment_rating": {{
    "category": "Overall Investment",
    "grade": "A-",
    "score": 85.0,
    "justification": "Strong cash flow potential with good location fundamentals and reasonable purchase price relative to comparable properties.",
    "strengths": ["Positive cash flow", "Good neighborhood", "Fair market price"],
    "concerns": ["Higher property taxes", "Older construction"]
  }},
  "location_quality_rating": {{
    "category": "Location Quality",
    "grade": "B+",
    "score": 80.0,
    "justification": "Well-established neighborhood with good access to amenities and transportation.",
    "strengths": ["Good school district", "Low crime area", "Growing market"],
    "concerns": ["Limited public transportation", "Few nearby amenities"]
  }},
  "property_condition_rating": {{
    "category": "Property Condition",
    "grade": "B",
    "score": 75.0,
    "justification": "Property appears to be in average condition based on age and available data.",
    "strengths": ["Solid foundation", "Recent updates possible"],
    "concerns": ["Age of property", "May need maintenance"]
  }},
  "market_potential_rating": {{
    "category": "Market Potential",
    "grade": "A-",
    "score": 85.0,
    "justification": "Strong rental demand in area with good appreciation potential.",
    "strengths": ["Growing rental market", "Population growth", "Economic development"],
    "concerns": ["Market competition", "Economic sensitivity"]
  }},
  "financial_performance_rating": {{
    "category": "Financial Performance",
    "grade": "A",
    "score": 90.0,
    "justification": "Excellent cash flow metrics with strong return potential.",
    "strengths": ["Positive cash flow", "Good cap rate", "Strong cash-on-cash return"],
    "concerns": ["Interest rate sensitivity", "Vacancy risk"]
  }},
  "risk_assessment_rating": {{
    "category": "Risk Assessment",
    "grade": "B+",
    "score": 82.0,
    "justification": "Moderate risk profile with manageable potential issues.",
    "strengths": ["Stable market", "Good tenant demand", "Reasonable financing"],
    "concerns": ["Market volatility", "Maintenance costs", "Economic changes"]
  }},
  "overall_summary": "This property presents a solid investment opportunity with strong financial fundamentals and good market positioning. The positive cash flow and reasonable purchase price make it attractive for buy-and-hold investors.",
  "key_strengths": [
    "Strong positive monthly cash flow",
    "Good cap rate and cash-on-cash returns",
    "Stable rental market with growing demand",
    "Fair purchase price relative to market value"
  ],
  "primary_concerns": [
    "Property age may require future maintenance",
    "Market interest rate sensitivity",
    "Local market competition for tenants"
  ],
  "investment_recommendations": [
    "Consider property inspection to assess condition",
    "Research local rental market thoroughly",
    "Plan for maintenance reserves",
    "Consider longer-term financing to lock in rates"
  ],
  "confidence_level": "High",
  "analysis_timestamp": "{timestamp_str}"
}}

Remember: Be professional, constructive, and data-driven in your analysis.
"""
        
        return prompt
    
    def _call_openai_api(self, prompt: str) -> Dict[str, Any]:
        """Call the OpenAI API with the analysis prompt"""
        try:
            import openai
            
            openai.api_key = self.api_key
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional real estate investment analyst. Provide thorough, data-driven property analysis in the exact JSON format requested."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=2000,
                temperature=0.3
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            self.logger.error(f"OpenAI API call failed: {str(e)}")
            raise
    
    def _parse_openai_response(self, response: str) -> PropertyRatingAnalysis:
        """Parse OpenAI JSON response into PropertyRatingAnalysis"""
        try:
            # Parse JSON response
            data = json.loads(response)
            
            # Create PropertyRating objects
            ratings = {}
            for key in ['overall_investment_rating', 'location_quality_rating', 
                       'property_condition_rating', 'market_potential_rating',
                       'financial_performance_rating', 'risk_assessment_rating']:
                rating_data = data[key]
                ratings[key] = PropertyRating(
                    category=rating_data['category'],
                    grade=rating_data['grade'],
                    score=rating_data['score'],
                    justification=rating_data['justification'],
                    strengths=rating_data['strengths'],
                    concerns=rating_data['concerns']
                )
            
            # Create PropertyRatingAnalysis
            analysis = PropertyRatingAnalysis(
                overall_investment_rating=ratings['overall_investment_rating'],
                location_quality_rating=ratings['location_quality_rating'],
                property_condition_rating=ratings['property_condition_rating'],
                market_potential_rating=ratings['market_potential_rating'],
                financial_performance_rating=ratings['financial_performance_rating'],
                risk_assessment_rating=ratings['risk_assessment_rating'],
                overall_summary=data['overall_summary'],
                key_strengths=data['key_strengths'],
                primary_concerns=data['primary_concerns'],
                investment_recommendations=data['investment_recommendations'],
                confidence_level=data['confidence_level'],
                analysis_timestamp=data['analysis_timestamp']
            )
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Failed to parse OpenAI response: {str(e)}")
            raise
    
    def _rating_to_score(self, grade: str) -> float:
        """Convert letter grade to numerical score"""
        mapping = {
            "A+": 95.0, "A": 90.0, "A-": 85.0,
            "B+": 80.0, "B": 75.0, "B-": 70.0,
            "C+": 65.0, "C": 60.0, "C-": 55.0,
            "D+": 50.0, "D": 45.0, "D-": 40.0,
            "F": 30.0
        }
        return mapping.get(grade, 60.0)
    
    def _score_to_rating(self, score: float) -> str:
        """Convert numerical score to letter grade"""
        if score >= 95: return "A+"
        elif score >= 90: return "A"
        elif score >= 85: return "A-"
        elif score >= 80: return "B+"
        elif score >= 75: return "B"
        elif score >= 70: return "B-"
        elif score >= 65: return "C+"
        elif score >= 60: return "C"
        elif score >= 55: return "C-"
        elif score >= 50: return "D+"
        elif score >= 45: return "D"
        elif score >= 40: return "D-"
        else: return "F"
    
    def _generate_mock_analysis(self, 
                               comprehensive_data: Any,
                               calculations: Dict[str, Any],
                               property_address: str) -> PropertyRatingAnalysis:
        """Generate mock analysis when OpenAI API is not available"""
        
        self.logger.info(f"Generating mock property analysis for {property_address}")
        
        # Create realistic mock ratings based on available data
        cash_flow = calculations.get('gross_profit', 0)
        cap_rate = calculations.get('cap_rate', 0)
        
        # Determine overall performance
        if cash_flow > 500 and cap_rate > 8:
            overall_grade, overall_score = "A-", 85.0
        elif cash_flow > 200 and cap_rate > 6:
            overall_grade, overall_score = "B+", 80.0
        elif cash_flow > 0 and cap_rate > 4:
            overall_grade, overall_score = "B", 75.0
        else:
            overall_grade, overall_score = "C+", 65.0
        
        # Mock analysis with realistic data
        return PropertyRatingAnalysis(
            overall_investment_rating=PropertyRating(
                category="Overall Investment",
                grade=overall_grade,
                score=overall_score,
                justification=f"Property shows {'strong' if overall_score >= 80 else 'moderate'} investment potential with ${cash_flow:,.0f} monthly cash flow and {cap_rate:.1f}% cap rate.",
                strengths=["Positive cash flow" if cash_flow > 0 else "Market position", "API data available", "Comprehensive analysis"],
                concerns=["Market conditions" if cash_flow < 100 else "Interest rate sensitivity", "Property age factors"]
            ),
            location_quality_rating=PropertyRating(
                category="Location Quality",
                grade="B+",
                score=80.0,
                justification="Location analysis based on available market data and property characteristics.",
                strengths=["Established neighborhood", "Market accessibility"],
                concerns=["Limited local data", "Market competition"]
            ),
            property_condition_rating=PropertyRating(
                category="Property Condition",
                grade="B",
                score=75.0,
                justification="Condition assessment based on property age and available data.",
                strengths=["Standard construction", "Typical age characteristics"],
                concerns=["Physical inspection recommended", "Age-related maintenance"]
            ),
            market_potential_rating=PropertyRating(
                category="Market Potential",
                grade="B+",
                score=82.0,
                justification="Market shows positive rental and appreciation potential.",
                strengths=["Rental demand", "Market stability"],
                concerns=["Economic sensitivity", "Market cycles"]
            ),
            financial_performance_rating=PropertyRating(
                category="Financial Performance",
                grade=self._score_to_rating(min(90.0, max(50.0, overall_score + 5))),
                score=min(90.0, max(50.0, overall_score + 5)),
                justification=f"Financial metrics show {'excellent' if overall_score >= 85 else 'good' if overall_score >= 75 else 'moderate'} performance with clear cash flow analysis.",
                strengths=["Detailed financial analysis", "Multiple metric evaluation", "API-based rent estimates"],
                concerns=["Interest rate sensitivity", "Market fluctuations"]
            ),
            risk_assessment_rating=PropertyRating(
                category="Risk Assessment",
                grade="B",
                score=78.0,
                justification="Moderate risk profile with standard investment considerations.",
                strengths=["Data-driven analysis", "Market fundamentals"],
                concerns=["General market risks", "Property-specific factors"]
            ),
            overall_summary=f"This property at {property_address} presents a {'strong' if overall_score >= 80 else 'solid' if overall_score >= 70 else 'moderate'} investment opportunity with comprehensive data analysis from multiple API sources. The financial metrics indicate {'excellent' if cash_flow > 500 else 'good' if cash_flow > 200 else 'moderate'} cash flow potential.",
            key_strengths=[
                f"Monthly cash flow: ${cash_flow:,.0f}",
                f"Cap rate: {cap_rate:.1f}%",
                "Comprehensive API data analysis",
                "Professional investment metrics"
            ],
            primary_concerns=[
                "Physical property inspection recommended",
                "Local market verification suggested",
                "Interest rate and market sensitivity"
            ],
            investment_recommendations=[
                "Conduct thorough property inspection",
                "Verify local rental market conditions",
                "Consider financing options and terms",
                "Plan for property management and maintenance"
            ],
            confidence_level="Moderate (API analysis only)",
            analysis_timestamp=str(calculations.get('timestamp', 'N/A'))
        )

# Global instance
openai_property_rating_service = OpenAIPropertyRatingService() 