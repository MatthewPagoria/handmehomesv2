"""
Property Data Models

Comprehensive data models for handling API responses from:
- RentCast API (sale listings, rental listings, rent estimates)
- ATTOM API (property details, valuations, tax data)

These models structure and normalize data for the new results page.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

@dataclass
class PropertyOverview:
    """Main property overview data combining all API sources"""
    
    # Basic Property Information
    address: str = ""
    formatted_address: str = ""
    street_address: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    
    # Property Characteristics
    property_type: str = ""
    bedrooms: Optional[int] = None
    bathrooms: Optional[float] = None
    square_footage: Optional[int] = None
    lot_size: Optional[float] = None
    year_built: Optional[int] = None
    
    # Pricing Information
    list_price: Optional[float] = None
    estimated_value: Optional[float] = None
    price_per_sqft: Optional[float] = None
    
    # Market Information
    status: str = ""
    days_on_market: Optional[int] = None
    mls_number: str = ""
    
    # Agent Information
    listing_agent_name: str = ""
    listing_agent_phone: str = ""
    listing_agent_email: str = ""

@dataclass
class ValuationData:
    """Property valuation information from ATTOM API"""
    
    # AVM Data
    current_value: Optional[float] = None
    high_value: Optional[float] = None
    low_value: Optional[float] = None
    confidence_score: Optional[int] = None
    value_range: Optional[float] = None
    
    # Historical Values
    last_month_value: Optional[float] = None
    monthly_change: Optional[float] = None
    monthly_change_percent: Optional[float] = None
    
    # Assessment Data
    assessed_value: Optional[float] = None
    assessed_land_value: Optional[float] = None
    assessed_improvement_value: Optional[float] = None
    market_value: Optional[float] = None
    
    # Additional Metrics
    price_per_sqft: Optional[float] = None

@dataclass
class TaxInformation:
    """Tax information from ATTOM API"""
    
    tax_amount: Optional[float] = None
    tax_year: Optional[int] = None
    tax_per_sqft: Optional[float] = None
    improvement_percent: Optional[int] = None
    
    # Assessment breakdown
    total_assessed_value: Optional[float] = None
    land_assessed_value: Optional[float] = None
    improvement_assessed_value: Optional[float] = None

@dataclass
class OwnershipInformation:
    """Property ownership data from ATTOM API"""
    
    owner_type: str = ""
    owner_name: str = ""
    absentee_owner: str = ""
    mailing_address: str = ""
    corporate_indicator: str = ""
    
    # Sale History
    last_sale_date: Optional[str] = None
    last_sale_amount: Optional[float] = None
    seller_name: str = ""
    transaction_type: str = ""

@dataclass
class PropertyDetails:
    """Detailed property information from ATTOM API"""
    
    # Building Details
    construction_type: str = ""
    foundation_type: str = ""
    roof_type: str = ""
    wall_type: str = ""
    flooring_type: str = ""
    total_rooms: Optional[int] = None
    levels: Optional[int] = None
    
    # Improvements
    major_improvements_year: Optional[int] = None
    
    # Utilities
    heating: bool = False
    cooling: bool = False
    
    # Parking
    garage_type: str = ""
    parking_spaces: Optional[int] = None
    parking_size: Optional[int] = None
    
    # Lot Information
    lot_frontage: Optional[float] = None
    lot_depth: Optional[float] = None
    zoning_type: str = ""
    
    # Geographic Identifiers
    attom_id: Optional[int] = None
    fips_code: str = ""
    apn: str = ""
    census_tract: str = ""

@dataclass
class RentEstimateData:
    """Rent estimate data from RentCast API"""
    
    estimated_rent: Optional[float] = None
    rent_range_low: Optional[float] = None
    rent_range_high: Optional[float] = None
    comparable_count: Optional[int] = None
    
    # Rent Comparables
    comparables: List[Dict[str, Any]] = field(default_factory=list)

@dataclass
class MarketListings:
    """Market listings data from RentCast API"""
    
    # Sale Listings
    sale_listings: List[Dict[str, Any]] = field(default_factory=list)
    sale_listings_count: int = 0
    
    # Rental Listings
    rental_listings: List[Dict[str, Any]] = field(default_factory=list)
    rental_listings_count: int = 0

@dataclass
class ComprehensivePropertyData:
    """Complete property data combining all API sources"""
    
    # Core Data
    overview: PropertyOverview = field(default_factory=PropertyOverview)
    valuation: ValuationData = field(default_factory=ValuationData)
    tax_info: TaxInformation = field(default_factory=TaxInformation)
    ownership: OwnershipInformation = field(default_factory=OwnershipInformation)
    details: PropertyDetails = field(default_factory=PropertyDetails)
    rent_estimate: RentEstimateData = field(default_factory=RentEstimateData)
    market_listings: MarketListings = field(default_factory=MarketListings)
    
    # API Metadata
    rentcast_data: Optional[Dict[str, Any]] = None
    attom_data: Optional[Dict[str, Any]] = None
    api_calls_made: int = 0
    timestamp: Optional[float] = None
    errors: List[str] = field(default_factory=list)

class PropertyDataProcessor:
    """Process raw API data into structured models"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def process_comprehensive_data(self, rentcast_data: Dict[str, Any], attom_data: Dict[str, Any]) -> ComprehensivePropertyData:
        """
        Process data from both RentCast and ATTOM APIs into structured models
        
        Args:
            rentcast_data: Raw data from RentCast API
            attom_data: Raw data from ATTOM API
            
        Returns:
            ComprehensivePropertyData object with all structured data
        """
        self.logger.info("Processing comprehensive property data from APIs")
        
        comprehensive_data = ComprehensivePropertyData()
        comprehensive_data.rentcast_data = rentcast_data
        comprehensive_data.attom_data = attom_data
        comprehensive_data.timestamp = datetime.now().timestamp()
        
        # Process ATTOM data first (primary property details)
        if attom_data and attom_data.get("avm_data"):
            self._process_attom_data(attom_data, comprehensive_data)
        
        # Process RentCast data (market listings and rent estimates)
        if rentcast_data:
            self._process_rentcast_data(rentcast_data, comprehensive_data)
        
        # Calculate total API calls
        comprehensive_data.api_calls_made = (
            rentcast_data.get("api_calls_made", 0) + 
            attom_data.get("api_calls_made", 0)
        )
        
        # Combine errors
        comprehensive_data.errors.extend(rentcast_data.get("errors", []))
        comprehensive_data.errors.extend(attom_data.get("errors", []))
        
        self.logger.info(f"Property data processing complete. Total API calls: {comprehensive_data.api_calls_made}")
        
        return comprehensive_data
    
    def _process_attom_data(self, attom_data: Dict[str, Any], comprehensive_data: ComprehensivePropertyData):
        """Process ATTOM API data into structured models"""
        
        avm_data = attom_data.get("avm_data", {})
        
        # Property Overview
        if "address" in avm_data:
            addr = avm_data["address"]
            comprehensive_data.overview.street_address = addr.get("line1", "")
            comprehensive_data.overview.city = addr.get("locality", "")
            comprehensive_data.overview.state = addr.get("countrySubd", "")
            comprehensive_data.overview.zip_code = addr.get("postal1", "")
            comprehensive_data.overview.formatted_address = f"{comprehensive_data.overview.street_address}, {comprehensive_data.overview.city}, {comprehensive_data.overview.state} {comprehensive_data.overview.zip_code}"
        
        # Location
        if "location" in avm_data:
            loc = avm_data["location"]
            comprehensive_data.overview.latitude = loc.get("latitude")
            comprehensive_data.overview.longitude = loc.get("longitude")
        
        # Building Information
        if "building" in avm_data:
            building = avm_data["building"]
            size = building.get("size", {})
            
            comprehensive_data.overview.square_footage = size.get("livingSize")
            comprehensive_data.overview.bedrooms = building.get("rooms", {}).get("beds")
            comprehensive_data.overview.bathrooms = building.get("rooms", {}).get("bathsTotal")
            comprehensive_data.overview.year_built = building.get("summary", {}).get("yearBuilt")
            
            # Property Details
            summary = building.get("summary", {})
            comprehensive_data.details.construction_type = summary.get("wallType", "")
            comprehensive_data.details.foundation_type = summary.get("foundation", "")
            comprehensive_data.details.roof_type = summary.get("roofCover", "")
            comprehensive_data.details.levels = summary.get("levels")
            comprehensive_data.details.total_rooms = building.get("rooms", {}).get("roomsTotal")
            
            # Utilities
            comprehensive_data.details.heating = summary.get("heating") == "YES"
            comprehensive_data.details.cooling = summary.get("cooling") == "YES"
            
            # Parking
            parking = building.get("parking", {})
            comprehensive_data.details.garage_type = parking.get("garageType", "")
            comprehensive_data.details.parking_spaces = parking.get("prkgSpaces")
            comprehensive_data.details.parking_size = parking.get("prkgSize")
        
        # Lot Information
        if "lot" in avm_data:
            lot = avm_data["lot"]
            comprehensive_data.overview.lot_size = lot.get("lotSize1")
            comprehensive_data.details.lot_frontage = lot.get("frontage")
            comprehensive_data.details.lot_depth = lot.get("depth")
            comprehensive_data.details.zoning_type = lot.get("zoning", "")
        
        # Valuation Data
        if "avm" in avm_data:
            avm = avm_data["avm"]
            amount = avm.get("amount", {})
            
            comprehensive_data.valuation.current_value = amount.get("value")
            comprehensive_data.valuation.high_value = amount.get("high")
            comprehensive_data.valuation.low_value = amount.get("low")
            comprehensive_data.valuation.confidence_score = avm.get("confidence", {}).get("score")
            
            # Calculate value range
            if comprehensive_data.valuation.high_value and comprehensive_data.valuation.low_value:
                comprehensive_data.valuation.value_range = (
                    comprehensive_data.valuation.high_value - comprehensive_data.valuation.low_value
                )
        
        # Assessment Data
        if "assessment" in avm_data:
            assessment = avm_data["assessment"]
            
            comprehensive_data.valuation.assessed_value = assessment.get("assessed", {}).get("assdTtlValue")
            comprehensive_data.valuation.assessed_land_value = assessment.get("assessed", {}).get("assdLandValue")
            comprehensive_data.valuation.assessed_improvement_value = assessment.get("assessed", {}).get("assdImpValue")
            comprehensive_data.valuation.market_value = assessment.get("market", {}).get("mktTtlValue")
            
            # Tax Information
            tax = assessment.get("tax", {})
            comprehensive_data.tax_info.tax_amount = tax.get("taxAmt")
            comprehensive_data.tax_info.tax_year = tax.get("taxYear")
            
            # Calculate tax per sqft
            if comprehensive_data.tax_info.tax_amount and comprehensive_data.overview.square_footage:
                comprehensive_data.tax_info.tax_per_sqft = (
                    comprehensive_data.tax_info.tax_amount / comprehensive_data.overview.square_footage
                )
        
        # Ownership Information
        if "owner" in avm_data:
            owner = avm_data["owner"]
            
            comprehensive_data.ownership.owner_type = owner.get("type", "")
            comprehensive_data.ownership.owner_name = owner.get("name", "")
            comprehensive_data.ownership.absentee_owner = owner.get("absenteeOwner", "")
            comprehensive_data.ownership.corporate_indicator = owner.get("corporateIndicator", "")
            
            # Mailing address
            mail_addr = owner.get("mailingAddress", {})
            if mail_addr:
                comprehensive_data.ownership.mailing_address = f"{mail_addr.get('line1', '')}, {mail_addr.get('locality', '')}, {mail_addr.get('countrySubd', '')} {mail_addr.get('postal1', '')}"
        
        # Sale History
        if "sale" in avm_data:
            sale = avm_data["sale"]
            history = sale.get("history", [])
            
            if history:
                latest_sale = history[0]  # Most recent sale
                comprehensive_data.ownership.last_sale_date = latest_sale.get("saleSearchDate")
                comprehensive_data.ownership.last_sale_amount = latest_sale.get("amount", {}).get("saleAmt")
                comprehensive_data.ownership.seller_name = latest_sale.get("seller", {}).get("name", "")
                comprehensive_data.ownership.transaction_type = latest_sale.get("transactionType", {}).get("saleTransType", "")
        
        # Identifiers
        if "identifier" in avm_data:
            identifier = avm_data["identifier"]
            comprehensive_data.details.attom_id = identifier.get("attomId")
            comprehensive_data.details.fips_code = identifier.get("fips")
            comprehensive_data.details.apn = identifier.get("apn")
    
    def _process_rentcast_data(self, rentcast_data: Dict[str, Any], comprehensive_data: ComprehensivePropertyData):
        """Process RentCast API data into structured models"""
        
        # Sale Listings
        sale_listings = rentcast_data.get("sale_listings", [])
        if sale_listings:
            comprehensive_data.market_listings.sale_listings = sale_listings
            comprehensive_data.market_listings.sale_listings_count = len(sale_listings)
            
            # If we have sale listings, try to get primary property data
            for listing in sale_listings:
                if self._is_exact_match(listing, comprehensive_data.overview.formatted_address):
                    # This is our target property
                    comprehensive_data.overview.list_price = listing.get("price")
                    comprehensive_data.overview.status = listing.get("status", "")
                    comprehensive_data.overview.days_on_market = listing.get("daysOnMarket")
                    comprehensive_data.overview.mls_number = listing.get("mlsNumber", "")
                    comprehensive_data.overview.property_type = listing.get("propertyType", "")
                    
                    # Agent information
                    agent = listing.get("listingAgent", {})
                    if agent:
                        comprehensive_data.overview.listing_agent_name = agent.get("name", "")
                        comprehensive_data.overview.listing_agent_phone = agent.get("phone", "")
                        comprehensive_data.overview.listing_agent_email = agent.get("email", "")
                    
                    # Update property characteristics if not already set
                    if not comprehensive_data.overview.bedrooms:
                        comprehensive_data.overview.bedrooms = listing.get("bedrooms")
                    if not comprehensive_data.overview.bathrooms:
                        comprehensive_data.overview.bathrooms = listing.get("bathrooms")
                    if not comprehensive_data.overview.square_footage:
                        comprehensive_data.overview.square_footage = listing.get("squareFootage")
                    if not comprehensive_data.overview.year_built:
                        comprehensive_data.overview.year_built = listing.get("yearBuilt")
                    
                    break
        
        # Rental Listings
        rental_listings = rentcast_data.get("rental_listings", [])
        if rental_listings:
            comprehensive_data.market_listings.rental_listings = rental_listings
            comprehensive_data.market_listings.rental_listings_count = len(rental_listings)
        
        # Rent Estimate
        rent_estimate = rentcast_data.get("rent_estimate")
        if rent_estimate:
            comprehensive_data.rent_estimate.estimated_rent = rent_estimate.get("rent")
            comprehensive_data.rent_estimate.rent_range_low = rent_estimate.get("rentRangeLow")
            comprehensive_data.rent_estimate.rent_range_high = rent_estimate.get("rentRangeHigh")
            
            # Comparables
            comparables = rent_estimate.get("comparables", [])
            comprehensive_data.rent_estimate.comparables = comparables
            comprehensive_data.rent_estimate.comparable_count = len(comparables)
    
    def _is_exact_match(self, listing: Dict[str, Any], target_address: str) -> bool:
        """Check if a listing matches the target property address"""
        
        listing_address = listing.get("formattedAddress", "").lower()
        target_address_lower = target_address.lower()
        
        # Simple matching - could be enhanced with more sophisticated logic
        return listing_address == target_address_lower

# Global instance
property_data_processor = PropertyDataProcessor() 