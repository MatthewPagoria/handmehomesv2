"""
DEPRECATED: logic.py

This module contained scraping-based analysis functions that have been
replaced by the new API-based system.

Use webapp.services.api_property_analyzer instead.
"""

import os
import sys

def run_full_analysis(address):
    """
    DEPRECATED: This function has been replaced by API-based analysis.
    """
    return {
        "error": "DEPRECATED: This function has been replaced by API-based analysis. Use the new Flask web interface.",
        "message": "All scraping functionality has been removed for legal compliance.",
        "redirect": "Use webapp.services.api_property_analyzer.analyze_property_with_apis() instead"
    }