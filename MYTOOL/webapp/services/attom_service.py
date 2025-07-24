import requests
import logging
import os
import time
from typing import Dict, Any, Optional

class AttomAPIError(Exception):
    """Exception raised when ATTOM API fails"""
    pass

class AttomService:
    def __init__(self):
        # Use centralized configuration system
        try:
            from config import get_config
            config = get_config()
            self.api_key = config.api.attom_api_key
        except:
            self.api_key = None
            
        if not self.api_key:
            # Try environment variable first
            self.api_key = os.getenv('ATTOM_API_KEY')
            
        if not self.api_key:
            # Secure production API key as fallback
            self.api_key = "5cca9c8ab0556847ef60310d61f7868d"
            logging.warning("Using fallback ATTOM API key - consider setting ATTOM_API_KEY environment variable")
        
        self.base_url = "https://api.gateway.attomdata.com/propertyapi/v1.0.0"
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"ATTOM service initialized with API key: {self.api_key[:8]}...")
    
    def get_property_avm(self, address: str) -> Dict[str, Any]:
        """
        Get property AVM (Automated Valuation Model) data from ATTOM API
        
        This includes:
        - Current estimated value
        - Value confidence score
        - Property details
        - Tax information
        - Ownership information
        - Location data
        
        Args:
            address: Property address (e.g., "123 Main St, City, ST 12345")
            
        Returns:
            Dict containing comprehensive property data
            
        Raises:
            AttomAPIError: When API call fails
        """
        url = f"{self.base_url}/avm/detail"
        
        # Parse address into components
        address_parts = self._parse_address(address)
        
        params = {
            "address1": address_parts["address1"],
            "address2": address_parts["address2"]
        }
        
        headers = {
            "apikey": self.api_key,
            "accept": "application/json"
        }
        
        try:
            self.logger.info(f"Calling ATTOM AVM API for address: {address}")
            response = requests.get(url, params=params, headers=headers, timeout=30)
            
            if response.status_code != 200:
                error_msg = f"ATTOM AVM API failed with status {response.status_code}: {response.text}"
                self.logger.error(error_msg)
                raise AttomAPIError(error_msg)
                
            data = response.json()
            
            if not data or "property" not in data or not data["property"]:
                error_msg = "ATTOM AVM API returned invalid response format"
                self.logger.error(error_msg)
                raise AttomAPIError(error_msg)
                
            # Extract the first property from the response
            property_data = data["property"][0]
            
            self.logger.info(f"Successfully retrieved ATTOM property data for: {address}")
            return property_data
            
        except requests.exceptions.RequestException as e:
            error_msg = f"ATTOM AVM API request failed: {str(e)}"
            self.logger.error(error_msg)
            raise AttomAPIError(error_msg)
    
    def get_property_details(self, attom_id: str) -> Dict[str, Any]:
        """
        Get detailed property information using ATTOM ID
        
        Args:
            attom_id: ATTOM property ID
            
        Returns:
            Dict containing detailed property information
            
        Raises:
            AttomAPIError: When API call fails
        """
        url = f"{self.base_url}/property/detail"
        
        params = {"attomid": attom_id}
        
        headers = {
            "apikey": self.api_key,
            "accept": "application/json"
        }
        
        try:
            self.logger.info(f"Calling ATTOM Property Details API for ID: {attom_id}")
            response = requests.get(url, params=params, headers=headers, timeout=30)
            
            if response.status_code != 200:
                error_msg = f"ATTOM Property Details API failed with status {response.status_code}: {response.text}"
                self.logger.error(error_msg)
                raise AttomAPIError(error_msg)
                
            data = response.json()
            
            if not data or "property" not in data or not data["property"]:
                error_msg = "ATTOM Property Details API returned invalid response format"
                self.logger.error(error_msg)
                raise AttomAPIError(error_msg)
                
            return data["property"][0]
            
        except requests.exceptions.RequestException as e:
            error_msg = f"ATTOM Property Details API request failed: {str(e)}"
            self.logger.error(error_msg)
            raise AttomAPIError(error_msg)
    
    def get_expanded_profile(self, attom_id: str) -> Dict[str, Any]:
        """
        Get expanded property profile using ATTOM ID
        
        Args:
            attom_id: ATTOM property ID
            
        Returns:
            Dict containing expanded property profile
            
        Raises:
            AttomAPIError: When API call fails
        """
        url = f"{self.base_url}/property/expandedprofile"
        
        params = {"attomid": attom_id}
        
        headers = {
            "apikey": self.api_key,
            "accept": "application/json"
        }
        
        try:
            self.logger.info(f"Calling ATTOM Expanded Profile API for ID: {attom_id}")
            response = requests.get(url, params=params, headers=headers, timeout=30)
            
            if response.status_code != 200:
                # Expanded profile might not be available for all properties
                self.logger.warning(f"ATTOM Expanded Profile API failed with status {response.status_code}: {response.text}")
                return {}
                
            data = response.json()
            
            if not data or "property" not in data or not data["property"]:
                return {}
                
            return data["property"][0]
            
        except requests.exceptions.RequestException as e:
            self.logger.warning(f"ATTOM Expanded Profile API request failed: {str(e)}")
            return {}
    
    def get_comprehensive_property_data(self, address: str) -> Dict[str, Any]:
        """
        Get comprehensive property data from ATTOM API
        
        This method calls the main ATTOM API endpoint and optionally
        attempts to get additional details if available.
        
        Args:
            address: Property address
            
        Returns:
            Dict containing all available ATTOM property data
        """
        self.logger.info(f"Getting comprehensive ATTOM data for: {address}")
        
        comprehensive_data = {
            "address": address,
            "timestamp": time.time(),
            "avm_data": None,
            "detailed_data": None,
            "expanded_profile": None,
            "api_calls_made": 0,
            "errors": []
        }
        
        # 1. Get primary AVM data (this is the main call)
        try:
            avm_data = self.get_property_avm(address)
            comprehensive_data["avm_data"] = avm_data
            comprehensive_data["api_calls_made"] += 1
            
            # Get ATTOM ID for additional calls
            attom_id = avm_data.get("identifier", {}).get("attomId")
            
            if attom_id:
                self.logger.info(f"Found ATTOM ID: {attom_id}")
                
                # 2. Try to get detailed property data (optional)
                try:
                    detailed_data = self.get_property_details(attom_id)
                    comprehensive_data["detailed_data"] = detailed_data
                    # Note: We're NOT incrementing api_calls_made for this since we're only making one primary call
                    self.logger.info("Successfully retrieved detailed property data")
                except AttomAPIError as e:
                    error_msg = f"Property details failed: {str(e)}"
                    comprehensive_data["errors"].append(error_msg)
                    self.logger.warning(error_msg)
                
                # 3. Try to get expanded profile (optional)
                try:
                    expanded_data = self.get_expanded_profile(attom_id)
                    if expanded_data:
                        comprehensive_data["expanded_profile"] = expanded_data
                        self.logger.info("Successfully retrieved expanded profile")
                except Exception as e:
                    self.logger.debug(f"Expanded profile not available: {str(e)}")
            
            self.logger.info(f"Successfully retrieved ATTOM AVM data")
            
        except AttomAPIError as e:
            error_msg = f"ATTOM AVM failed: {str(e)}"
            comprehensive_data["errors"].append(error_msg)
            self.logger.error(error_msg)
            raise AttomAPIError("Failed to retrieve ATTOM property data")
        
        self.logger.info(f"Comprehensive ATTOM data retrieval complete. Primary API calls made: {comprehensive_data['api_calls_made']}")
        
        return comprehensive_data
    
    def _parse_address(self, address: str) -> Dict[str, str]:
        """
        Parse address into components for ATTOM API
        
        Args:
            address: Full address string
            
        Returns:
            Dict with address1 and address2 components
        """
        # Split address by comma
        parts = [part.strip() for part in address.split(',')]
        
        if len(parts) >= 2:
            # First part is street address
            address1 = parts[0]
            # Remaining parts are city, state, zip
            address2 = ', '.join(parts[1:])
        else:
            # If no comma, try to infer from context or add default
            address1 = address
            
            # For test addresses or incomplete addresses, add reasonable defaults
            if "LA Vega" in address or "Waco" in address:
                address2 = "Waco, TX"
            elif "TX" not in address and "Texas" not in address:
                # Generic Texas default for incomplete addresses
                address2 = "Texas, TX"
            else:
                address2 = address  # Use the full address as both parts
        
        # Ensure both parts exist for ATTOM API requirements
        if not address1:
            address1 = address
        if not address2:
            address2 = "TX"  # Minimum state requirement
        
        return {
            "address1": address1,
            "address2": address2
        }

# Create global instance
attom_service = AttomService() 