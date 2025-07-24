import requests
import logging
import os
from typing import Dict, Any, Optional, List
import time

class RentCastAPIError(Exception):
    """Exception raised when RentCast API fails"""
    pass

class RentCastService:
    def __init__(self):
        # Use centralized configuration system
        try:
            from config import get_config
            config = get_config()
            self.api_key = config.api.rentcast_api_key
            if not self.api_key:
                # Secure production API key
                self.api_key = "8c4d243a0f674dc79d39fe5c623f0642"
        except ImportError:
            # If config system not available, use environment variable
            self.api_key = os.getenv('RENTCAST_API_KEY', "8c4d243a0f674dc79d39fe5c623f0642")
        
        self.base_url = "https://api.rentcast.io/v1"
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"RentCast service initialized with API key: {self.api_key[:8]}...")
    
    def get_sale_listings(self, address: str, limit: int = 10, offset: int = 0) -> Dict[str, Any]:
        """
        Get sale listings from RentCast API
        
        Args:
            address: Property address to search near
            limit: Maximum number of listings to return
            offset: Number of listings to skip
            
        Returns:
            Dict containing sale listings data
            
        Raises:
            RentCastAPIError: When API call fails
        """
        url = f"{self.base_url}/listings/sale"
        
        params = {
            "address": address,
            "limit": limit,
            "offset": offset
        }
        
        headers = {
            "X-Api-Key": self.api_key,
            "accept": "application/json"
        }
        
        try:
            self.logger.info(f"Calling RentCast Sale Listings API for address: {address}")
            response = requests.get(url, params=params, headers=headers, timeout=30)
            
            if response.status_code != 200:
                error_msg = f"RentCast Sale Listings API failed with status {response.status_code}: {response.text}"
                self.logger.error(error_msg)
                raise RentCastAPIError(error_msg)
                
            data = response.json()
            
            # Return the data even if empty - let the caller handle validation
            return data if data else []
            
        except requests.exceptions.RequestException as e:
            error_msg = f"RentCast Sale Listings API request failed: {str(e)}"
            self.logger.error(error_msg)
            raise RentCastAPIError(error_msg)
    
    def get_rental_listings(self, address: str, limit: int = 10, offset: int = 0) -> Dict[str, Any]:
        """
        Get rental listings from RentCast API
        
        Args:
            address: Property address to search near
            limit: Maximum number of listings to return
            offset: Number of listings to skip
            
        Returns:
            Dict containing rental listings data
            
        Raises:
            RentCastAPIError: When API call fails
        """
        url = f"{self.base_url}/listings/rental/long-term"
        
        params = {
            "address": address,
            "limit": limit,
            "offset": offset
        }
        
        headers = {
            "X-Api-Key": self.api_key,
            "accept": "application/json"
        }
        
        try:
            self.logger.info(f"Calling RentCast Rental Listings API for address: {address}")
            response = requests.get(url, params=params, headers=headers, timeout=30)
            
            if response.status_code != 200:
                error_msg = f"RentCast Rental Listings API failed with status {response.status_code}: {response.text}"
                self.logger.error(error_msg)
                raise RentCastAPIError(error_msg)
                
            data = response.json()
            
            # Return the data even if empty - let the caller handle validation
            return data if data else []
            
        except requests.exceptions.RequestException as e:
            error_msg = f"RentCast Rental Listings API request failed: {str(e)}"
            self.logger.error(error_msg)
            raise RentCastAPIError(error_msg)

    def get_rent_estimate(self, address: str, property_type: str = "Single Family", 
                         bedrooms: Optional[int] = None, bathrooms: Optional[int] = None, 
                         square_footage: Optional[int] = None, comp_count: int = 10) -> Dict[str, Any]:
        """
        Get rent estimate from RentCast API
        
        Args:
            address: Property address
            property_type: Type of property
            bedrooms: Number of bedrooms
            bathrooms: Number of bathrooms  
            square_footage: Square footage
            comp_count: Number of comparable properties to include
            
        Returns:
            Dict containing rent estimate and comparable properties
            
        Raises:
            RentCastAPIError: When API call fails
        """
        url = f"{self.base_url}/avm/rent/long-term"
        
        params = {
            "address": address,
            "propertyType": property_type,
            "compCount": comp_count
        }
        
        if bedrooms is not None:
            params["bedrooms"] = str(bedrooms)
        if bathrooms is not None:
            params["bathrooms"] = str(bathrooms)
        if square_footage is not None:
            params["squareFootage"] = str(square_footage)
            
        headers = {
            "X-Api-Key": self.api_key,
            "accept": "application/json"
        }
        
        try:
            self.logger.info(f"Calling RentCast Rent Estimate API for address: {address}")
            response = requests.get(url, params=params, headers=headers, timeout=30)
            
            if response.status_code != 200:
                error_msg = f"RentCast Rent Estimate API failed with status {response.status_code}: {response.text}"
                self.logger.error(error_msg)
                raise RentCastAPIError(error_msg)
                
            data = response.json()
            
            if not data or "rent" not in data:
                error_msg = "RentCast Rent Estimate API returned invalid response format"
                self.logger.error(error_msg)
                raise RentCastAPIError(error_msg)
                
            return data
            
        except requests.exceptions.RequestException as e:
            error_msg = f"RentCast Rent Estimate API request failed: {str(e)}"
            self.logger.error(error_msg)
            raise RentCastAPIError(error_msg)
    
    def get_comprehensive_property_data(self, address: str) -> Dict[str, Any]:
        """
        Get comprehensive property data from all RentCast endpoints
        
        This method calls all 3 RentCast API endpoints:
        1. Sale listings
        2. Rental listings  
        3. Rent estimate with comparables
        
        Args:
            address: Property address
            
        Returns:
            Dict containing all available data from RentCast APIs
        """
        self.logger.info(f"Getting comprehensive RentCast data for: {address}")
        
        comprehensive_data = {
            "address": address,
            "timestamp": time.time(),
            "sale_listings": None,
            "rental_listings": None,
            "rent_estimate": None,
            "api_calls_made": 0,
            "errors": []
        }
        
        # 1. Get sale listings
        try:
            sale_data = self.get_sale_listings(address, limit=10)
            comprehensive_data["sale_listings"] = sale_data
            comprehensive_data["api_calls_made"] += 1
            self.logger.info(f"Successfully retrieved sale listings: {len(sale_data) if isinstance(sale_data, list) else 'N/A'} properties")
        except RentCastAPIError as e:
            error_msg = f"Sale listings failed: {str(e)}"
            comprehensive_data["errors"].append(error_msg)
            self.logger.warning(error_msg)
        
        # 2. Get rental listings
        try:
            rental_data = self.get_rental_listings(address, limit=10)
            comprehensive_data["rental_listings"] = rental_data
            comprehensive_data["api_calls_made"] += 1
            self.logger.info(f"Successfully retrieved rental listings: {len(rental_data) if isinstance(rental_data, list) else 'N/A'} properties")
        except RentCastAPIError as e:
            error_msg = f"Rental listings failed: {str(e)}"
            comprehensive_data["errors"].append(error_msg)
            self.logger.warning(error_msg)
        
        # 3. Get rent estimate with comparables
        try:
            rent_data = self.get_rent_estimate(address, comp_count=15)
            comprehensive_data["rent_estimate"] = rent_data
            comprehensive_data["api_calls_made"] += 1
            self.logger.info(f"Successfully retrieved rent estimate: ${rent_data.get('rent', 'N/A')}")
        except RentCastAPIError as e:
            error_msg = f"Rent estimate failed: {str(e)}"
            comprehensive_data["errors"].append(error_msg)
            self.logger.warning(error_msg)
        
        self.logger.info(f"Comprehensive RentCast data retrieval complete. API calls made: {comprehensive_data['api_calls_made']}")
        
        if comprehensive_data["api_calls_made"] == 0:
            raise RentCastAPIError("All RentCast API calls failed")
        
        return comprehensive_data

rentcast_service = RentCastService()
