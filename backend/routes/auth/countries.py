"""Country lists for phone country code selectors."""
from ._handlers import router, COUNTRY_CODES, COUNTRIES  # noqa: F401


@router.get("/country-codes")
async def get_country_codes():
    """Get list of supported country codes for phone login"""
    return {"country_codes": COUNTRY_CODES}


@router.get("/countries")
async def get_countries():
    """Get full list of all countries for registration country selection"""
    return {"countries": COUNTRIES}


# ==================== 2FA Endpoints ====================

