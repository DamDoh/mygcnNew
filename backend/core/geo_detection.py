"""
Geo-detection for regional compliance requirements
Determines user location for serving appropriate regional terms
"""
import logging
from typing import Optional, Dict
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Country code to region mapping for compliance
REGION_MAPPING = {
    # European Union
    'AT': 'EU',  # Austria
    'BE': 'EU',  # Belgium
    'BG': 'EU',  # Bulgaria
    'HR': 'EU',  # Croatia
    'CY': 'EU',  # Cyprus
    'CZ': 'EU',  # Czech Republic
    'DK': 'EU',  # Denmark
    'EE': 'EU',  # Estonia
    'FI': 'EU',  # Finland
    'FR': 'EU',  # France
    'DE': 'EU',  # Germany
    'GR': 'EU',  # Greece
    'HU': 'EU',  # Hungary
    'IE': 'EU',  # Ireland
    'IT': 'EU',  # Italy
    'LV': 'EU',  # Latvia
    'LT': 'EU',  # Lithuania
    'LU': 'EU',  # Luxembourg
    'MT': 'EU',  # Malta
    'NL': 'EU',  # Netherlands
    'PL': 'EU',  # Poland
    'PT': 'EU',  # Portugal
    'RO': 'EU',  # Romania
    'SK': 'EU',  # Slovakia
    'SI': 'EU',  # Slovenia
    'ES': 'EU',  # Spain
    'SE': 'EU',  # Sweden
    
    # Other regions
    'US': 'US',
    'GB': 'GB',
    'CA': 'CA',
    'AU': 'AU',
    'JP': 'JP',
    'NZ': 'AU',
    'CH': 'EU',  # Switzerland - close to EU
    'NO': 'EU',  # Norway - EEA
    'IS': 'EU',  # Iceland - EEA
    'LI': 'EU',  # Liechtenstein - EEA
}

# GDPR Countries (EU + related)
GDPR_COUNTRIES = {'EU', 'GB', 'CH', 'NO', 'IS', 'LI'}

# Countries with specific data protection laws
SPECIFIC_LAWS = {
    'US': 'CCPA',  # California Consumer Privacy Act
    'CA': 'PIPEDA',  # Personal Information Protection and Electronic Documents Act
    'GB': 'UK_GDPR',  # UK GDPR
    'JP': 'APPI',  # Act on Protection of Personal Information
    'AU': 'Privacy_Act',  # Australian Privacy Act
}

# Country names
COUNTRY_NAMES = {
    'US': 'United States',
    'GB': 'United Kingdom',
    'CA': 'Canada',
    'AU': 'Australia',
    'DE': 'Germany',
    'FR': 'France',
    'JP': 'Japan',
    'IT': 'Italy',
    'ES': 'Spain',
    'NL': 'Netherlands',
    'BE': 'Belgium',
    'SE': 'Sweden',
    'NO': 'Norway',
    'CH': 'Switzerland',
    'AT': 'Austria',
    'IE': 'Ireland',
    'PL': 'Poland',
    'PT': 'Portugal',
    'DK': 'Denmark',
    'FI': 'Finland',
    'GR': 'Greece',
    'CZ': 'Czech Republic',
    'HU': 'Hungary',
    'RO': 'Romania',
    'SK': 'Slovakia',
    'BG': 'Bulgaria',
    'HR': 'Croatia',
    'SI': 'Slovenia',
    'EE': 'Estonia',
    'LV': 'Latvia',
    'LT': 'Lithuania',
    'CY': 'Cyprus',
    'MT': 'Malta',
    'LU': 'Luxembourg',
    'IS': 'Iceland',
    'LI': 'Liechtenstein',
    'NZ': 'New Zealand',
}


@dataclass
class UserLocation:
    """User's detected location for compliance purposes"""
    country_code: str
    region: str
    is_gdpr: bool
    specific_law: Optional[str]
    country_name: str


class GeoDetector:
    """Detects user location for regional compliance"""
    
    # Default fallback region
    DEFAULT_REGION = 'US'
    
    @staticmethod
    def detect_from_ip(ip_address: str) -> Optional[UserLocation]:
        """
        Detect user location from IP address.
        In production, would use a service like MaxMind or ipapi.
        For now, returns None to use default.
        """
        # In production, integrate with IP geolocation service
        # Example: maxmind, ipapi, ipstack, etc.
        return None
    
    @staticmethod
    def detect_from_country_code(country_code: str) -> Optional[UserLocation]:
        """Create location from country code"""
        if not country_code:
            return None
            
        region = REGION_MAPPING.get(country_code.upper())
        if not region:
            region = 'US'  # Default
        
        is_gdpr = region in GDPR_COUNTRIES
        specific_law = SPECIFIC_LAWS.get(country_code.upper())
        country_name = COUNTRY_NAMES.get(country_code.upper(), country_code)
        
        return UserLocation(
            country_code=country_code.upper(),
            region=region,
            is_gdpr=is_gdpr,
            specific_law=specific_law,
            country_name=country_name
        )
    
    @staticmethod
    def get_compliance_requirements(region: str) -> Dict:
        """Get compliance requirements for a region"""
        requirements = {
            'requires_consent': True,
            'requires_explicit_consent': False,
            'has_data_portability': False,
            'has_right_to_delete': True,
            'has_right_to_access': True,
            'requires_privacy_policy': True,
            'cookie_consent_required': False,
            'age_verification_required': False,
            'data_retention_period': 365,  # days
        }
        
        if region == 'EU':
            requirements.update({
                'requires_explicit_consent': True,
                'has_data_portability': True,
                'cookie_consent_required': True,
                'age_verification_required': True,
                'data_retention_period': 730,  # 2 years for GDPR
            })
        elif region == 'US':
            requirements.update({
                'cookie_consent_required': True,  # CCPA
                'age_verification_required': True,  # COPPA for kids
            })
        elif region == 'GB':
            requirements.update({
                'requires_explicit_consent': True,
                'has_data_portability': True,
                'cookie_consent_required': True,
                'age_verification_required': True,
            })
        elif region == 'CA':
            requirements.update({
                'requires_explicit_consent': True,
                'cookie_consent_required': True,
                'data_retention_period': 547,  # PIPEDA recommendation
            })
        
        return requirements
    
    @staticmethod
    def get_region_for_document(document_region: Optional[str], user_location: Optional[UserLocation]) -> Optional[str]:
        """
        Determine which document version to serve based on region.
        Returns the region code of the document to use.
        """
        if not document_region:
            return None  # Global document
        
        if not user_location:
            return None  # Fall back to global
        
        # Exact match
        if document_region == user_location.country_code:
            return document_region
        
        # Region match (e.g., EU document for any EU country)
        if document_region == user_location.region:
            return document_region
        
        # Fall back to global
        return None


# Helper function for quick detection
def detect_user_region(country_code: str = None, ip_address: str = None) -> UserLocation:
    """Quick function to detect user region"""
    # Try IP first if no country code
    if not country_code and ip_address:
        location = GeoDetector.detect_from_ip(ip_address)
        if location:
            return location
    
    # Use provided country code
    if country_code:
        location = GeoDetector.detect_from_country_code(country_code)
        if location:
            return location
    
    # Return default
    return UserLocation(
        country_code='US',
        region='US',
        is_gdpr=False,
        specific_law=None,
        country_name='United States'
    )