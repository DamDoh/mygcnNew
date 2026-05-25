/**
 * International Phone Number Validation
 * Validates phone numbers according to country-specific formats
 */

// Phone number length by country code (approximate)
const PHONE_LENGTHS = {
  '+1': 10,    // US, Canada
  '+1': 10,    // Jamaica, Bahamas, Barbados, etc.
  '+44': 10,   // UK
  '+49': 10,   // Germany
  '+33': 9,    // France
  '+61': 9,    // Australia
  '+81': 10,   // Japan
  '+82': 10,   // South Korea
  '+86': 11,   // China
  '+91': 10,    // India
  '+65': 8,     // Singapore
  '+60': 9,     // Malaysia
  '+63': 10,    // Philippines
  '+66': 9,     // Thailand
  '+62': 10,    // Indonesia
  '+84': 9,     // Vietnam
  '+55': 10,    // Brazil
  '+52': 10,    // Mexico
  '+34': 9,     // Spain
  '+351': 9,    // Portugal
  '+39': 9,     // Italy
  '+31': 9,     // Netherlands
  '+41': 9,      // Switzerland
  '+46': 9,      // Sweden
  '+47': 8,      // Norway
  '+45': 8,      // Denmark
  '+358': 8,     // Finland
  '+7': 10,      // Russia
  '+971': 9,     // UAE
  '+966': 9,     // Saudi Arabia
  '+972': 9,     // Israel
  '+27': 9,      // South Africa
  '+234': 10,    // Nigeria
  '+254': 9,     // Kenya
  '+20': 9,      // Egypt
  '+90': 10,     // Turkey
  '+55': 10,     // Argentina
  '+56': 9,      // Chile
  '+57': 10,     // Colombia
  '+51': 9,      // Peru
  '+58': 10,     // Venezuela
  '+92': 10,     // Pakistan
  '+880': 10,    // Bangladesh
  '+98': 10,     // Iran
  '+964': 10,    // Iraq
  '+93': 9,      // Afghanistan
  '+355': 9,     // Albania
  '+213': 9,     // Algeria
  '+376': 9,     // Andorra
  '+244': 9,     // Angola
  '+54': 10,     // Argentina
  '+374': 8,     // Armenia
  '+673': 7,     // Brunei
  '+855': 9,     // Cambodia
  '+237': 9,     // Cameroon
  '+225': 9,     // Ivory Coast
  '+503': 8,     // El Salvador
  '+20': 9,      // Egypt
  '+291': 9,     // Eritrea
  '+372': 9,     // Estonia
  '+251': 9,     // Ethiopia
  '+358': 8,     // Finland
  '+241': 9,     // Gabon
  '+995': 9,     // Georgia
  '+233': 9,     // Ghana
  '+224': 9,     // Guinea
  '+509': 9,     // Haiti
  '+504': 8,     // Honduras
  '+36': 9,      // Hungary
  '+354': 9,     // Iceland
  '+62': 10,     // Indonesia
  '+964': 10,    // Iraq
  '+964': 10,    // Iraq
  '+972': 9,     // Israel
  '+81': 10,     // Japan
  '+962': 9,     // Jordan
  '+7': 10,      // Kazakhstan
  '+254': 9,     // Kenya
  '+965': 8,     // Kuwait
  '+856': 9,     // Laos
  '+266': 9,     // Lesotho
  '+231': 9,     // Liberia
  '+218': 9,     // Libya
  '+370': 8,     // Lithuania
  '+352': 9,     // Luxembourg
  '+389': 8,     // North Macedonia
  '+223': 8,     // Mali
  '+356': 8,     // Malta
  '+222': 9,     // Mauritania
  '+230': 8,     // Mauritius
  '+52': 10,     // Mexico
  '+373': 8,     // Moldova
  '+976': 9,     // Mongolia
  '+212': 9,     // Morocco
  '+258': 9,     // Mozambique
  '+95': 9,      // Myanmar
  '+264': 9,     // Namibia
  '+977': 10,    // Nepal
  '+31': 9,      // Netherlands
  '+505': 8,     // Nicaragua
  '+227': 8,     // Niger
  '+234': 10,    // Nigeria
  '+47': 8,      // Norway
  '+968': 8,     // Oman
  '+92': 10,     // Pakistan
  '+507': 8,     // Panama
  '+675': 7,     // Papua New Guinea
  '+51': 9,      // Peru
  '+63': 10,     // Philippines
  '+48': 9,      // Poland
  '+351': 9,     // Portugal
  '+974': 8,     // Qatar
  '+40': 10,     // Romania
  '+7': 12,      // Russia (mobile)
  '+250': 9,     // Rwanda
  '+966': 9,     // Saudi Arabia
  '+221': 9,     // Senegal
  '+381': 9,     // Serbia
  '+248': 9,     // Seychelles
  '+232': 9,     // Sierra Leone
  '+421': 9,     // Slovakia
  '+386': 8,     // Slovenia
  '+677': 7,     // Solomon Islands
  '+252': 8,     // Somalia
  '+27': 9,      // South Africa
  '+211': 9,     // South Sudan
  '+34': 9,      // Spain
  '+94': 10,     // Sri Lanka
  '+249': 9,     // Sudan
  '+597': 9,     // Suriname
  '+46': 9,      // Sweden
  '+41': 9,      // Switzerland
  '+963': 9,     // Syria
  '+886': 9,     // Taiwan
  '+992': 9,     // Tajikistan
  '+255': 9,     // Tanzania
  '+66': 9,      // Thailand
  '+670': 9,    // Timor-Leste
  '+228': 9,     // Togo
  '+676': 7,     // Tonga
  '+1': 10,      // Trinidad & Tobago
  '+216': 8,     // Tunisia
  '+90': 10,     // Turkey
  '+993': 10,    // Turkmenistan
  '+256': 9,     // Uganda
  '+380': 9,     // Ukraine
  '+971': 9,     // UAE
  '+44': 10,     // UK
  '+1': 10,      // USA
  '+598': 9,     // Uruguay
  '+998': 9,     // Uzbekistan
  '+678': 7,     // Vanuatu
  '+58': 10,     // Venezuela
  '+84': 9,      // Vietnam
  '+967': 9,     // Yemen
  '+260': 9,     // Zambia
  '+263': 9,     // Zimbabwe
};

/**
 * Validate phone number for a given country code
 * @param {string} phone - Phone number (without country code)
 * @param {string} countryCode - Country code (e.g., "+1")
 * @returns {object} - { valid: boolean, error?: string }
 */
export function validatePhoneNumber(phone, countryCode) {
  if (!phone) {
    return { valid: false, error: 'Phone number is required' };
  }
  
  // Remove any spaces, dashes, parentheses
  const cleanPhone = phone.replace(/[\s\-\(\)\.]/g, '');
  
  // Check if it contains only digits (and leading + if passed)
  if (!/^\+?\d+$/.test(cleanPhone)) {
    return { valid: false, error: 'Phone number should contain only digits' };
  }
  
  // Get expected length for this country code
  const expectedLength = PHONE_LENGTHS[countryCode];
  
  if (!expectedLength) {
    // No specific validation for this country, just check reasonable length
    if (cleanPhone.length < 7 || cleanPhone.length > 15) {
      return { valid: false, error: 'Invalid phone number length' };
    }
    return { valid: true };
  }
  
  // Check length (with or without leading +)
  const phoneLength = cleanPhone.startsWith('+') ? cleanPhone.length - 1 : cleanPhone.length;
  
  if (phoneLength !== expectedLength) {
    return { 
      valid: false, 
      error: `Phone number should be ${expectedLength} digits for ${countryCode}` 
    };
  }
  
  return { valid: true };
}

/**
 * Format phone number for display
 * @param {string} phone - Phone number
 * @param {string} countryCode - Country code
 * @returns {string} Formatted phone number
 */
export function formatPhoneNumber(phone, countryCode) {
  if (!phone) return '';
  
  // Basic formatting: add spaces every 3-4 digits
  const clean = phone.replace(/\D/g, '');
  return `+${countryCode.replace('+', '')} ${clean}`;
}

/**
 * Get user's timezone and suggest country
 * @returns {object} - { timezone, suggestedCountry }
 */
export function getTimezoneSuggestion() {
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  
  // Map timezones to countries (simplified)
  const tzToCountry = {
    'America/New_York': 'US',
    'America/Los_Angeles': 'US',
    'America/Chicago': 'US',
    'America/Denver': 'US',
    'America/Toronto': 'CA',
    'America/Vancouver': 'CA',
    'America/Mexico_City': 'MX',
    'America/Sao_Paulo': 'BR',
    'America/Buenos_Aires': 'AR',
    'America/Bogota': 'CO',
    'Europe/London': 'GB',
    'Europe/Paris': 'FR',
    'Europe/Berlin': 'DE',
    'Europe/Rome': 'IT',
    'Europe/Madrid': 'ES',
    'Europe/Amsterdam': 'NL',
    'Europe/Brussels': 'BE',
    'Europe/Vienna': 'AT',
    'Europe/Zurich': 'CH',
    'Europe/Stockholm': 'SE',
    'Europe/Oslo': 'NO',
    'Europe/Copenhagen': 'DK',
    'Europe/Helsinki': 'FI',
    'Europe/Moscow': 'RU',
    'Europe/Kiev': 'UA',
    'Europe/Warsaw': 'PL',
    'Europe/Prague': 'CZ',
    'Europe/Budapest': 'HU',
    'Europe/Athens': 'GR',
    'Europe/Lisbon': 'PT',
    'Europe/Dublin': 'IE',
    'Asia/Dubai': 'AE',
    'Asia/Riyadh': 'SA',
    'Asia/Jerusalem': 'IL',
    'Asia/Kolkata': 'IN',
    'Asia/Singapore': 'SG',
    'Asia/Hong_Kong': 'HK',
    'Asia/Shanghai': 'CN',
    'Asia/Tokyo': 'JP',
    'Asia/Seoul': 'KR',
    'Asia/Bangkok': 'TH',
    'Asia/Jakarta': 'ID',
    'Asia/Manila': 'PH',
    'Asia/Ho_Chi_Minh': 'VN',
    'Asia/Kuala_Lumpur': 'MY',
    'Asia/Karachi': 'PK',
    'Asia/Dhaka': 'BD',
    'Asia/Tehran': 'IR',
    'Asia/Baghdad': 'IQ',
    'Asia/Kabul': 'AF',
    'Asia/Novosibirsk': 'RU',
    'Australia/Sydney': 'AU',
    'Australia/Melbourne': 'AU',
    'Australia/Perth': 'AU',
    'Australia/Brisbane': 'AU',
    'Pacific/Auckland': 'NZ',
    'Africa/Cairo': 'EG',
    'Africa/Johannesburg': 'ZA',
    'Africa/Lagos': 'NG',
    'Africa/Nairobi': 'KE',
  };
  
  return {
    timezone,
    suggestedCountry: tzToCountry[timezone] || null
  };
}

export default {
  validatePhoneNumber,
  formatPhoneNumber,
  getTimezoneSuggestion
};