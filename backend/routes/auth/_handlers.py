"""
Authentication Routes for GCN Backend
Handles user registration, login, OAuth, passkeys, and session management
"""
from fastapi import APIRouter, HTTPException, Depends, Response, Request
from datetime import datetime, timezone, timedelta
import uuid
import httpx
import secrets
import hashlib
import base64
import json
import re

import jwt
from pymongo.errors import DuplicateKeyError
from core.database import db
from core.two_factor import TwoFactorService
from core.config import settings
from core.auth import (
    hash_password,
    verify_password,
    create_token,
    create_refresh_token,
    validate_password_complexity,
    get_current_user,
    set_secure_cookie,
    unset_secure_cookie,
    generate_csrf_token,
    validate_csrf_token,
    create_csrf_token_pair,
    set_csrf_cookie,
)
from core.gamification import award_points
from core.cache import cache_manager, blacklist_token_mongo
from models.schemas import UserCreate, UserLogin, ChangePassword
from pydantic import BaseModel
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


# All Pydantic request/response models live in models.py and are re-exported
# here so submodules can still import them via ``from ._handlers import ...``
# during a phased migration. New code should prefer importing from .models.
from .models import (  # noqa: E402
    TwoFactorSetup,
    TwoFactorVerify,
    TwoFactorDisable,
    BackupCodesResponse,
    OAuthCallback,
    FacebookCallback,
    ForgotPasswordRequest,
    ProfileCompletion,
    PhoneLogin,
    PhoneRegister,
    PasskeyRegistrationStart,
    PasskeyRegistrationFinish,
    PasskeyLoginStart,
    PasskeyLoginFinish,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])

# Phone number validation regex (international format)
PHONE_REGEX = re.compile(r'^\+[1-9]\d{6,14}$')


COUNTRIES = [
    # A
    {"country": "Afghanistan", "code": "+93", "iso": "AF", "flag": "🇦🇫"},
    {"country": "Albania", "code": "+355", "iso": "AL", "flag": "🇦🇱"},
    {"country": "Algeria", "code": "+213", "iso": "DZ", "flag": "🇩🇿"},
    {"country": "Andorra", "code": "+376", "iso": "AD", "flag": "🇦🇩"},
    {"country": "Angola", "code": "+244", "iso": "AO", "flag": "🇦🇴"},
    {"country": "Antigua and Barbuda", "code": "+1", "iso": "AG", "flag": "🇦🇬"},
    {"country": "Argentina", "code": "+54", "iso": "AR", "flag": "🇦🇷"},
    {"country": "Armenia", "code": "+374", "iso": "AM", "flag": "🇦🇲"},
    {"country": "Australia", "code": "+61", "iso": "AU", "flag": "🇦🇺"},
    {"country": "Austria", "code": "+43", "iso": "AT", "flag": "🇦🇹"},
    {"country": "Azerbaijan", "code": "+994", "iso": "AZ", "flag": "🇦🇿"},
    # B
    {"country": "Bahamas", "code": "+1", "iso": "BS", "flag": "🇧🇸"},
    {"country": "Bahrain", "code": "+973", "iso": "BH", "flag": "🇧🇭"},
    {"country": "Bangladesh", "code": "+880", "iso": "BD", "flag": "🇧🇩"},
    {"country": "Barbados", "code": "+1", "iso": "BB", "flag": "🇧🇧"},
    {"country": "Belarus", "code": "+375", "iso": "BY", "flag": "🇧🇾"},
    {"country": "Belgium", "code": "+32", "iso": "BE", "flag": "🇧🇪"},
    {"country": "Belize", "code": "+501", "iso": "BZ", "flag": "🇧🇿"},
    {"country": "Benin", "code": "+229", "iso": "BJ", "flag": "🇧🇯"},
    {"country": "Bhutan", "code": "+975", "iso": "BT", "flag": "🇧🇹"},
    {"country": "Bolivia", "code": "+591", "iso": "BO", "flag": "🇧🇴"},
    {"country": "Bosnia and Herzegovina", "code": "+387", "iso": "BA", "flag": "🇧🇦"},
    {"country": "Botswana", "code": "+267", "iso": "BW", "flag": "🇧🇼"},
    {"country": "Brazil", "code": "+55", "iso": "BR", "flag": "🇧🇷"},
    {"country": "Brunei", "code": "+673", "iso": "BN", "flag": "🇧🇳"},
    {"country": "Bulgaria", "code": "+359", "iso": "BG", "flag": "🇧🇬"},
    {"country": "Burkina Faso", "code": "+226", "iso": "BF", "flag": "🇧🇫"},
    {"country": "Burundi", "code": "+257", "iso": "BI", "flag": "🇧🇮"},
    # C
    {"country": "Cabo Verde", "code": "+238", "iso": "CV", "flag": "🇨🇻"},
    {"country": "Cambodia", "code": "+855", "iso": "KH", "flag": "🇰🇭"},
    {"country": "Cameroon", "code": "+237", "iso": "CM", "flag": "🇨🇲"},
    {"country": "Canada", "code": "+1", "iso": "CA", "flag": "🇨🇦"},
    {"country": "Central African Republic", "code": "+236", "iso": "CF", "flag": "🇨🇫"},
    {"country": "Chad", "code": "+235", "iso": "TD", "flag": "🇹🇩"},
    {"country": "Chile", "code": "+56", "iso": "CL", "flag": "🇨🇱"},
    {"country": "China", "code": "+86", "iso": "CN", "flag": "🇨🇳"},
    {"country": "Colombia", "code": "+57", "iso": "CO", "flag": "🇨🇴"},
    {"country": "Comoros", "code": "+269", "iso": "KM", "flag": "🇰🇲"},
    {"country": "Congo (Democratic Republic of the)", "code": "+243", "iso": "CD", "flag": "🇨🇩"},
    {"country": "Congo (Republic of the)", "code": "+242", "iso": "CG", "flag": "🇨🇬"},
    {"country": "Costa Rica", "code": "+506", "iso": "CR", "flag": "🇨🇷"},
    {"country": "Croatia", "code": "+385", "iso": "HR", "flag": "🇭🇷"},
    {"country": "Cuba", "code": "+53", "iso": "CU", "flag": "🇨🇺"},
    {"country": "Cyprus", "code": "+357", "iso": "CY", "flag": "🇨🇾"},
    {"country": "Czech Republic", "code": "+420", "iso": "CZ", "flag": "🇨🇿"},
    # D
    {"country": "Denmark", "code": "+45", "iso": "DK", "flag": "🇩🇰"},
    {"country": "Djibouti", "code": "+253", "iso": "DJ", "flag": "🇩🇯"},
    {"country": "Dominica", "code": "+1", "iso": "DM", "flag": "🇩🇲"},
    {"country": "Dominican Republic", "code": "+1", "iso": "DO", "flag": "🇩🇴"},
    # E
    {"country": "Ecuador", "code": "+593", "iso": "EC", "flag": "🇪🇨"},
    {"country": "Egypt", "code": "+20", "iso": "EG", "flag": "🇪🇬"},
    {"country": "El Salvador", "code": "+503", "iso": "SV", "flag": "🇸🇻"},
    {"country": "Equatorial Guinea", "code": "+240", "iso": "GQ", "flag": "🇬🇶"},
    {"country": "Eritrea", "code": "+291", "iso": "ER", "flag": "🇪🇷"},
    {"country": "Estonia", "code": "+372", "iso": "EE", "flag": "🇪🇪"},
    {"country": "Eswatini", "code": "+268", "iso": "SZ", "flag": "🇸🇿"},
    {"country": "Ethiopia", "code": "+251", "iso": "ET", "flag": "🇪🇹"},
    # F
    {"country": "Fiji", "code": "+679", "iso": "FJ", "flag": "🇫🇯"},
    {"country": "Finland", "code": "+358", "iso": "FI", "flag": "🇫🇮"},
    {"country": "France", "code": "+33", "iso": "FR", "flag": "🇫🇷"},
    # G
    {"country": "Gabon", "code": "+241", "iso": "GA", "flag": "🇬🇦"},
    {"country": "Gambia", "code": "+220", "iso": "GM", "flag": "🇬🇲"},
    {"country": "Georgia", "code": "+995", "iso": "GE", "flag": "🇬🇪"},
    {"country": "Germany", "code": "+49", "iso": "DE", "flag": "🇩🇪"},
    {"country": "Ghana", "code": "+233", "iso": "GH", "flag": "🇬🇭"},
    {"country": "Greece", "code": "+30", "iso": "GR", "flag": "🇬🇷"},
    {"country": "Grenada", "code": "+1", "iso": "GD", "flag": "🇬🇩"},
    {"country": "Guatemala", "code": "+502", "iso": "GT", "flag": "🇬🇹"},
    {"country": "Guinea", "code": "+224", "iso": "GN", "flag": "🇬🇳"},
    {"country": "Guinea-Bissau", "code": "+245", "iso": "GW", "flag": "🇬🇼"},
    {"country": "Guyana", "code": "+592", "iso": "GY", "flag": "🇬🇾"},
    # H
    {"country": "Haiti", "code": "+509", "iso": "HT", "flag": "🇭🇹"},
    {"country": "Honduras", "code": "+504", "iso": "HN", "flag": "🇭🇳"},
    {"country": "Hungary", "code": "+36", "iso": "HU", "flag": "🇭🇺"},
    # I
    {"country": "Iceland", "code": "+354", "iso": "IS", "flag": "🇮🇸"},
    {"country": "India", "code": "+91", "iso": "IN", "flag": "🇮🇳"},
    {"country": "Indonesia", "code": "+62", "iso": "ID", "flag": "🇮🇩"},
    {"country": "Iran", "code": "+98", "iso": "IR", "flag": "🇮🇷"},
    {"country": "Iraq", "code": "+964", "iso": "IQ", "flag": "🇮🇶"},
    {"country": "Ireland", "code": "+353", "iso": "IE", "flag": "🇮🇪"},
    {"country": "Israel", "code": "+972", "iso": "IL", "flag": "🇮🇱"},
    {"country": "Italy", "code": "+39", "iso": "IT", "flag": "🇮🇹"},
    # J
    {"country": "Jamaica", "code": "+1", "iso": "JM", "flag": "🇯🇲"},
    {"country": "Japan", "code": "+81", "iso": "JP", "flag": "🇯🇵"},
    {"country": "Jordan", "code": "+962", "iso": "JO", "flag": "🇯🇴"},
    # K
    {"country": "Kazakhstan", "code": "+7", "iso": "KZ", "flag": "🇰🇿"},
    {"country": "Kenya", "code": "+254", "iso": "KE", "flag": "🇰🇪"},
    {"country": "Kiribati", "code": "+686", "iso": "KI", "flag": "🇰🇮"},
    {"country": "Korea (North)", "code": "+850", "iso": "KP", "flag": "🇰🇵"},
    {"country": "Korea (South)", "code": "+82", "iso": "KR", "flag": "🇰🇷"},
    {"country": "Kuwait", "code": "+965", "iso": "KW", "flag": "🇰🇼"},
    {"country": "Kyrgyzstan", "code": "+996", "iso": "KG", "flag": "🇰🇬"},
    # L
    {"country": "Laos", "code": "+856", "iso": "LA", "flag": "🇱🇦"},
    {"country": "Latvia", "code": "+371", "iso": "LV", "flag": "🇱🇻"},
    {"country": "Lebanon", "code": "+961", "iso": "LB", "flag": "🇱🇧"},
    {"country": "Lesotho", "code": "+266", "iso": "LS", "flag": "🇱🇸"},
    {"country": "Liberia", "code": "+231", "iso": "LR", "flag": "🇱🇷"},
    {"country": "Libya", "code": "+218", "iso": "LY", "flag": "🇱🇾"},
    {"country": "Liechtenstein", "code": "+423", "iso": "LI", "flag": "🇱🇮"},
    {"country": "Lithuania", "code": "+370", "iso": "LT", "flag": "🇱🇹"},
    {"country": "Luxembourg", "code": "+352", "iso": "LU", "flag": "🇱🇺"},
    # M
    {"country": "Madagascar", "code": "+261", "iso": "MG", "flag": "🇲🇬"},
    {"country": "Malawi", "code": "+265", "iso": "MW", "flag": "🇲🇼"},
    {"country": "Malaysia", "code": "+60", "iso": "MY", "flag": "🇲🇾"},
    {"country": "Maldives", "code": "+960", "iso": "MV", "flag": "🇲🇻"},
    {"country": "Mali", "code": "+223", "iso": "ML", "flag": "🇲🇱"},
    {"country": "Malta", "code": "+356", "iso": "MT", "flag": "🇲🇹"},
    {"country": "Marshall Islands", "code": "+692", "iso": "MH", "flag": "🇲🇭"},
    {"country": "Mauritania", "code": "+222", "iso": "MR", "flag": "🇲🇷"},
    {"country": "Mauritius", "code": "+230", "iso": "MU", "flag": "🇲🇺"},
    {"country": "Mexico", "code": "+52", "iso": "MX", "flag": "🇲🇽"},
    {"country": "Micronesia", "code": "+691", "iso": "FM", "flag": "🇫🇲"},
    {"country": "Moldova", "code": "+373", "iso": "MD", "flag": "🇲🇩"},
    {"country": "Monaco", "code": "+377", "iso": "MC", "flag": "🇲🇨"},
    {"country": "Mongolia", "code": "+976", "iso": "MN", "flag": "🇲🇳"},
    {"country": "Montenegro", "code": "+382", "iso": "ME", "flag": "🇲🇪"},
    {"country": "Morocco", "code": "+212", "iso": "MA", "flag": "🇲🇦"},
    {"country": "Mozambique", "code": "+258", "iso": "MZ", "flag": "🇲🇿"},
    {"country": "Myanmar", "code": "+95", "iso": "MM", "flag": "🇲🇲"},
    # N
    {"country": "Namibia", "code": "+264", "iso": "NA", "flag": "🇳🇦"},
    {"country": "Nauru", "code": "+674", "iso": "NR", "flag": "🇳🇷"},
    {"country": "Nepal", "code": "+977", "iso": "NP", "flag": "🇳🇵"},
    {"country": "Netherlands", "code": "+31", "iso": "NL", "flag": "🇳🇱"},
    {"country": "New Zealand", "code": "+64", "iso": "NZ", "flag": "🇳🇿"},
    {"country": "Nicaragua", "code": "+505", "iso": "NI", "flag": "🇳🇮"},
    {"country": "Niger", "code": "+227", "iso": "NE", "flag": "🇳🇪"},
    {"country": "Nigeria", "code": "+234", "iso": "NG", "flag": "🇳🇬"},
    {"country": "North Macedonia", "code": "+389", "iso": "MK", "flag": "🇲🇰"},
    {"country": "Norway", "code": "+47", "iso": "NO", "flag": "🇳🇴"},
    # O
    {"country": "Oman", "code": "+968", "iso": "OM", "flag": "🇴🇲"},
    # P
    {"country": "Pakistan", "code": "+92", "iso": "PK", "flag": "🇵🇰"},
    {"country": "Palau", "code": "+680", "iso": "PW", "flag": "🇵🇼"},
    {"country": "Palestine", "code": "+970", "iso": "PS", "flag": "🇵🇸"},
    {"country": "Panama", "code": "+507", "iso": "PA", "flag": "🇵🇦"},
    {"country": "Papua New Guinea", "code": "+675", "iso": "PG", "flag": "🇵🇬"},
    {"country": "Paraguay", "code": "+595", "iso": "PY", "flag": "🇵🇾"},
    {"country": "Peru", "code": "+51", "iso": "PE", "flag": "🇵🇪"},
    {"country": "Philippines", "code": "+63", "iso": "PH", "flag": "🇵🇭"},
    {"country": "Poland", "code": "+48", "iso": "PL", "flag": "🇵🇱"},
    {"country": "Portugal", "code": "+351", "iso": "PT", "flag": "🇵🇹"},
    # Q
    {"country": "Qatar", "code": "+974", "iso": "QA", "flag": "🇶🇦"},
    # R
    {"country": "Romania", "code": "+40", "iso": "RO", "flag": "🇷🇴"},
    {"country": "Russia", "code": "+7", "iso": "RU", "flag": "🇷🇺"},
    {"country": "Rwanda", "code": "+250", "iso": "RW", "flag": "🇷🇼"},
    # S
    {"country": "Saint Kitts and Nevis", "code": "+1", "iso": "KN", "flag": "🇰🇳"},
    {"country": "Saint Lucia", "code": "+1", "iso": "LC", "flag": "🇱🇨"},
    {"country": "Saint Vincent and the Grenadines", "code": "+1", "iso": "VC", "flag": "🇻🇨"},
    {"country": "Samoa", "code": "+685", "iso": "WS", "flag": "🇼🇸"},
    {"country": "San Marino", "code": "+378", "iso": "SM", "flag": "🇸🇲"},
    {"country": "Sao Tome and Principe", "code": "+239", "iso": "ST", "flag": "🇸🇹"},
    {"country": "Saudi Arabia", "code": "+966", "iso": "SA", "flag": "🇸🇦"},
    {"country": "Senegal", "code": "+221", "iso": "SN", "flag": "🇸🇳"},
    {"country": "Serbia", "code": "+381", "iso": "RS", "flag": "🇷🇸"},
    {"country": "Seychelles", "code": "+248", "iso": "SC", "flag": "🇸🇨"},
    {"country": "Sierra Leone", "code": "+232", "iso": "SL", "flag": "🇸🇱"},
    {"country": "Singapore", "code": "+65", "iso": "SG", "flag": "🇸🇬"},
    {"country": "Slovakia", "code": "+421", "iso": "SK", "flag": "🇸🇰"},
    {"country": "Slovenia", "code": "+386", "iso": "SI", "flag": "🇸🇮"},
    {"country": "Solomon Islands", "code": "+677", "iso": "SB", "flag": "🇸🇧"},
    {"country": "Somalia", "code": "+252", "iso": "SO", "flag": "🇸🇴"},
    {"country": "South Africa", "code": "+27", "iso": "ZA", "flag": "🇿🇦"},
    {"country": "South Sudan", "code": "+211", "iso": "SS", "flag": "🇸🇸"},
    {"country": "Spain", "code": "+34", "iso": "ES", "flag": "🇪🇸"},
    {"country": "Sri Lanka", "code": "+94", "iso": "LK", "flag": "🇱🇰"},
    {"country": "Sudan", "code": "+249", "iso": "SD", "flag": "🇸🇩"},
    {"country": "Suriname", "code": "+597", "iso": "SR", "flag": "🇸🇷"},
    {"country": "Sweden", "code": "+46", "iso": "SE", "flag": "🇸🇪"},
    {"country": "Switzerland", "code": "+41", "iso": "CH", "flag": "🇨🇭"},
    {"country": "Syria", "code": "+963", "iso": "SY", "flag": "🇸🇾"},
    # T
    {"country": "Taiwan", "code": "+886", "iso": "TW", "flag": "🇹🇼"},
    {"country": "Tajikistan", "code": "+992", "iso": "TJ", "flag": "🇹🇯"},
    {"country": "Tanzania", "code": "+255", "iso": "TZ", "flag": "🇹🇿"},
    {"country": "Thailand", "code": "+66", "iso": "TH", "flag": "🇹🇭"},
    {"country": "Timor-Leste", "code": "+670", "iso": "TL", "flag": "🇹🇱"},
    {"country": "Togo", "code": "+228", "iso": "TG", "flag": "🇹🇬"},
    {"country": "Tonga", "code": "+676", "iso": "TO", "flag": "🇹🇴"},
    {"country": "Trinidad and Tobago", "code": "+1", "iso": "TT", "flag": "🇹🇹"},
    {"country": "Tunisia", "code": "+216", "iso": "TN", "flag": "🇹🇳"},
    {"country": "Turkey", "code": "+90", "iso": "TR", "flag": "🇹🇷"},
    {"country": "Turkmenistan", "code": "+993", "iso": "TM", "flag": "🇹🇲"},
    {"country": "Tuvalu", "code": "+688", "iso": "TV", "flag": "🇹🇻"},
    # U
    {"country": "Uganda", "code": "+256", "iso": "UG", "flag": "🇺🇬"},
    {"country": "Ukraine", "code": "+380", "iso": "UA", "flag": "🇺🇦"},
    {"country": "United Arab Emirates", "code": "+971", "iso": "AE", "flag": "🇦🇪"},
    {"country": "United Kingdom", "code": "+44", "iso": "GB", "flag": "🇬🇧"},
    {"country": "United States", "code": "+1", "iso": "US", "flag": "🇺🇸"},
    {"country": "Uruguay", "code": "+598", "iso": "UY", "flag": "🇺🇾"},
    {"country": "Uzbekistan", "code": "+998", "iso": "UZ", "flag": "🇺🇿"},
    # V
    {"country": "Vanuatu", "code": "+678", "iso": "VU", "flag": "🇻🇺"},
    {"country": "Vatican City", "code": "+379", "iso": "VA", "flag": "🇻🇦"},
    {"country": "Venezuela", "code": "+58", "iso": "VE", "flag": "🇻🇪"},
    {"country": "Vietnam", "code": "+84", "iso": "VN", "flag": "🇻🇳"},
    # Y
    {"country": "Yemen", "code": "+967", "iso": "YE", "flag": "🇾🇪"},
    # Z
    {"country": "Zambia", "code": "+260", "iso": "ZM", "flag": "🇿🇲"},
    {"country": "Zimbabwe", "code": "+263", "iso": "ZW", "flag": "🇿🇼"},
]

# Create a lookup dict for quick access by ISO code
COUNTRY_LOOKUP = {c["iso"]: c for c in COUNTRIES}

# Legacy compatibility - create country_codes format from COUNTRIES
COUNTRY_CODES = [{"code": c["code"], "country": c["country"], "flag": c["flag"], "iso": c["iso"]} for c in COUNTRIES]

