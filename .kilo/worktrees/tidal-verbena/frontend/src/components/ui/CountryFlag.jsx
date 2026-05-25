import React from 'react';

// Map language codes to ISO 3166-1 alpha-2 country codes
const LANGUAGE_TO_COUNTRY_MAP = {
  ar: 'sa', // Arabic -> Saudi Arabia
  bg: 'bg', // Bulgarian -> Bulgaria
  cs: 'cz', // Czech -> Czech Republic
  de: 'de', // German -> Germany
  en: 'gb', // English -> United Kingdom
  es: 'es', // Spanish -> Spain
  fil: 'ph', // Filipino -> Philippines
  fr: 'fr', // French -> France
  ha: 'ng', // Hausa -> Nigeria
  he: 'il', // Hebrew -> Israel
  hi: 'in', // Hindi -> India
  hu: 'hu', // Hungarian -> Hungary
  kk: 'kz', // Kazakh -> Kazakhstan
  km: 'kh', // Khmer -> Cambodia
  ko: 'kr', // Korean -> South Korea
  ky: 'kg', // Kyrgyz -> Kyrgyzstan
  mn: 'mn', // Mongolian -> Mongolia
  ms: 'my', // Malay -> Malaysia
  ne: 'np', // Nepali -> Nepal
  pl: 'pl', // Polish -> Poland
  pt: 'pt', // Portuguese -> Portugal
  ro: 'ro', // Romanian -> Romania
  ru: 'ru', // Russian -> Russia
  sw: 'tz', // Swahili -> Tanzania
  tg: 'tj', // Tajik -> Tajikistan
  th: 'th', // Thai -> Thailand
  tk: 'tm', // Turkmen -> Turkmenistan
  tr: 'tr', // Turkish -> Turkey
  uk: 'ua', // Ukrainian -> Ukraine
  uz: 'uz', // Uzbek -> Uzbekistan
  vi: 'vn', // Vietnamese -> Vietnam
  yo: 'ng', // Yoruba -> Nigeria
  zh: 'cn', // Chinese -> China
  zu: 'za', // Zulu -> South Africa
};

/**
 * CountryFlag component - Displays a flag for a given language code
 * Uses flagcdn.com for flag images
 * 
 * @param {string} languageCode - ISO 639-1 language code (e.g., 'en', 'es', 'fr')
 * @param {string} size - Size variant: 'xs', 'sm', 'md', 'lg', 'xl' (default: 'md')
 * @param {string} className - Additional CSS classes
 */
export function CountryFlag({ languageCode, size = 'md', className = '' }) {
  const countryCode = LANGUAGE_TO_COUNTRY_MAP[languageCode?.toLowerCase()];
  
  if (!countryCode) {
    // Fallback to globe icon if no country code mapping exists
    return (
      <GlobeFallback size={size} className={className} />
    );
  }
  
  const sizeMap = {
    xs: 16,
    sm: 20,
    md: 24,
    lg: 32,
    xl: 48,
  };
  
  const pixelSize = sizeMap[size] || sizeMap.md;
  
  return (
    <img
      src={`https://flagcdn.com/w40/${countryCode.toLowerCase()}.png`}
      alt={`${languageCode} flag`}
      width={pixelSize}
      height={pixelSize}
      className={`rounded-full object-cover border border-gray-200 dark:border-gray-600 ${className}`}
      style={{ aspectRatio: '1/1' }}
      onError={(e) => {
        // Fallback if flag fails to load
        e.target.style.display = 'none';
        e.target.nextSibling.style.display = 'inline-flex';
      }}
    />
  );
}

/**
 * Globe fallback component for when flag is unavailable
 */
function GlobeFallback({ size, className }) {
  const sizeMap = {
    xs: 16,
    sm: 20,
    md: 24,
    lg: 32,
    xl: 48,
  };
  
  const pixelSize = sizeMap[size] || sizeMap.md;
  
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={pixelSize}
      height={pixelSize}
      viewBox="0 0 256 256"
      fill="currentColor"
      className={`inline-flex rounded-full ${className}`}
      style={{ display: 'none', aspectRatio: '1/1' }}
    >
      <path d="M128,24A104,104,0,1,0,232,128,104.11,104.11,0,0,0,128,24Zm0,192a88,88,0,1,1,88-88A88.1,88.1,0,0,1,128,216Zm72-40a8,8,0,0,1-8,8,80,80,0,0,0-64-32,8,8,0,0,1,0-16,96,96,0,0,1,72,40Zm-144,0a8,8,0,0,1-8-8,80,80,0,0,0-64-32,8,8,0,0,1,0-16,96,96,0,0,1,72,40Zm72-104a8,8,0,0,1,8-8,64,64,0,0,0-48-24,8,8,0,0,1,0-16,80,80,0,0,1,64,32A8,8,0,0,1,128,112Zm-72,0a8,8,0,0,1-8-8,64,64,0,0,0-48-24,8,8,0,0,1,0-16,80,80,0,0,1,64,32A8,8,0,0,1,56,112Z" />
    </svg>
  );
}

/**
 * Get the country code for a language code
 */
export function getCountryCode(languageCode) {
  return LANGUAGE_TO_COUNTRY_MAP[languageCode?.toLowerCase()] || null;
}

/**
 * Get all supported language codes
 */
export function getSupportedLanguages() {
  return Object.keys(LANGUAGE_TO_COUNTRY_MAP);
}

export default CountryFlag;