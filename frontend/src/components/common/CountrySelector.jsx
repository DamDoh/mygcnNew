import React, { useState, useEffect, useRef, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { Input } from '../ui/input';
import { Button } from '../ui/button';
import { ScrollArea } from '../ui/scroll-area';
import { Globe, CaretDown, Check, X } from '@phosphor-icons/react';
import api from '../../lib/api';

// HighlightMatch component - highlights search query matches in text
function HighlightMatch({ text, query }) {
  if (!query || !text) return text;
  
  const parts = text.split(new RegExp(`(${escapeRegExp(query)})`, 'gi'));
  
  return (
    <>
      {parts.map((part, i) =>
        part.toLowerCase() === query.toLowerCase() ? (
          <mark key={i} className="bg-yellow-200 text-yellow-900 px-0.5 rounded font-semibold">
            {part}
          </mark>
        ) : (
          part
        )
      )}
    </>
  );
}

// Escape special regex characters
function escapeRegExp(string) {
  return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// Comprehensive list of countries as fallback
const FALLBACK_COUNTRIES = [
  { country: "United States", code: "+1", iso: "US", flag: "🇺🇸" },
  { country: "United Kingdom", code: "+44", iso: "GB", flag: "🇬🇧" },
  { country: "Canada", code: "+1", iso: "CA", flag: "🇨🇦" },
  { country: "Australia", code: "+61", iso: "AU", flag: "🇦🇺" },
  { country: "Germany", code: "+49", iso: "DE", flag: "🇩🇪" },
  { country: "France", code: "+33", iso: "FR", flag: "🇫🇷" },
  { country: "Japan", code: "+81", iso: "JP", flag: "🇯🇵" },
  { country: "India", code: "+91", iso: "IN", flag: "🇮🇳" },
  { country: "Brazil", code: "+55", iso: "BR", flag: "🇧🇷" },
  { country: "Mexico", code: "+52", iso: "MX", flag: "🇲🇽" },
  { country: "Singapore", code: "+65", iso: "SG", flag: "🇸🇬" },
  { country: "South Korea", code: "+82", iso: "KR", flag: "🇰🇷" },
  { country: "China", code: "+86", iso: "CN", flag: "🇨🇳" },
  { country: "Italy", code: "+39", iso: "IT", flag: "🇮🇹" },
  { country: "Spain", code: "+34", iso: "ES", flag: "🇪🇸" },
  { country: "Netherlands", code: "+31", iso: "NL", flag: "🇳🇱" },
  { country: "Switzerland", code: "+41", iso: "CH", flag: "🇨🇭" },
  { country: "Sweden", code: "+46", iso: "SE", flag: "🇸🇪" },
  { country: "Norway", code: "+47", iso: "NO", flag: "🇳🇴" },
  { country: "Denmark", code: "+45", iso: "DK", flag: "🇩🇰" },
  { country: "Finland", code: "+358", iso: "FI", flag: "🇫🇮" },
  { country: "Belgium", code: "+32", iso: "BE", flag: "🇧🇪" },
  { country: "Austria", code: "+43", iso: "AT", flag: "🇦🇹" },
  { country: "Ireland", code: "+353", iso: "IE", flag: "🇮🇪" },
  { country: "New Zealand", code: "+64", iso: "NZ", flag: "🇳🇿" },
  { country: "Portugal", code: "+351", iso: "PT", flag: "🇵🇹" },
  { country: "Poland", code: "+48", iso: "PL", flag: "🇵🇱" },
  { country: "Russia", code: "+7", iso: "RU", flag: "🇷🇺" },
  { country: "Ukraine", code: "+380", iso: "UA", flag: "🇺🇦" },
  { country: "South Africa", code: "+27", iso: "ZA", flag: "🇿🇦" },
  { country: "Nigeria", code: "+234", iso: "NG", flag: "🇳🇬" },
  { country: "Kenya", code: "+254", iso: "KE", flag: "🇰🇪" },
  { country: "Egypt", code: "+20", iso: "EG", flag: "🇪🇬" },
  { country: "UAE", code: "+971", iso: "AE", flag: "🇦🇪" },
  { country: "Saudi Arabia", code: "+966", iso: "SA", flag: "🇸🇦" },
  { country: "Israel", code: "+972", iso: "IL", flag: "🇮🇱" },
  { country: "Turkey", code: "+90", iso: "TR", flag: "🇹🇷" },
  { country: "Argentina", code: "+54", iso: "AR", flag: "🇦🇷" },
  { country: "Chile", code: "+56", iso: "CL", flag: "🇨🇱" },
  { country: "Colombia", code: "+57", iso: "CO", flag: "🇨🇴" },
  { country: "Peru", code: "+51", iso: "PE", flag: "🇵🇪" },
  { country: "Venezuela", code: "+58", iso: "VE", flag: "🇻🇪" },
  { country: "Malaysia", code: "+60", iso: "MY", flag: "🇲🇾" },
  { country: "Thailand", code: "+66", iso: "TH", flag: "🇹🇭" },
  { country: "Indonesia", code: "+62", iso: "ID", flag: "🇮🇩" },
  { country: "Philippines", code: "+63", iso: "PH", flag: "🇵🇭" },
  { country: "Vietnam", code: "+84", iso: "VN", flag: "🇻🇳" },
  { country: "Pakistan", code: "+92", iso: "PK", flag: "🇵🇰" },
  { country: "Bangladesh", code: "+880", iso: "BD", flag: "🇧🇩" },
  { country: "Iran", code: "+98", iso: "IR", flag: "🇮🇷" },
  { country: "Iraq", code: "+964", iso: "IQ", flag: "🇮🇶" },
  { country: "Afghanistan", code: "+93", iso: "AF", flag: "🇦🇫" },
  { country: "Albania", code: "+355", iso: "AL", flag: "🇦🇱" },
  { country: "Algeria", code: "+213", iso: "DZ", flag: "🇩🇿" },
  { country: "Andorra", code: "+376", iso: "AD", flag: "🇦🇩" },
  { country: "Angola", code: "+244", iso: "AO", flag: "🇦🇴" },
  { country: "Antigua and Barbuda", code: "+1", iso: "AG", flag: "🇦🇬" },
  { country: "Armenia", code: "+374", iso: "AM", flag: "🇦🇲" },
  { country: "Azerbaijan", code: "+994", iso: "AZ", flag: "🇦🇿" },
  { country: "Bahamas", code: "+1", iso: "BS", flag: "🇧🇸" },
  { country: "Bahrain", code: "+973", iso: "BH", flag: "🇧🇭" },
  { country: "Barbados", code: "+1", iso: "BB", flag: "🇧🇧" },
  { country: "Belarus", code: "+375", iso: "BY", flag: "🇧🇾" },
  { country: "Belize", code: "+501", iso: "BZ", flag: "🇧🇿" },
  { country: "Benin", code: "+229", iso: "BJ", flag: "🇧🇯" },
  { country: "Bhutan", code: "+975", iso: "BT", flag: "🇧🇹" },
  { country: "Bolivia", code: "+591", iso: "BO", flag: "🇧🇴" },
  { country: "Bosnia and Herzegovina", code: "+387", iso: "BA", flag: "🇧🇦" },
  { country: "Botswana", code: "+267", iso: "BW", flag: "🇧🇼" },
  { country: "Brunei", code: "+673", iso: "BN", flag: "🇧🇳" },
  { country: "Bulgaria", code: "+359", iso: "BG", flag: "🇧🇬" },
  { country: "Burkina Faso", code: "+226", iso: "BF", flag: "🇧🇫" },
  { country: "Burundi", code: "+257", iso: "BI", flag: "🇧🇮" },
  { country: "Cabo Verde", code: "+238", iso: "CV", flag: "🇨🇻" },
  { country: "Cambodia", code: "+855", iso: "KH", flag: "🇰🇭" },
  { country: "Cameroon", code: "+237", iso: "CM", flag: "🇨🇲" },
  { country: "Central African Republic", code: "+236", iso: "CF", flag: "🇨🇫" },
  { country: "Chad", code: "+235", iso: "TD", flag: "🇹🇩" },
  { country: "Comoros", code: "+269", iso: "KM", flag: "��🇲" },
  { country: "Costa Rica", code: "+506", iso: "CR", flag: "🇨🇷" },
  { country: "Croatia", code: "+385", iso: "HR", flag: "🇭🇷" },
  { country: "Cuba", code: "+53", iso: "CU", flag: "🇨🇺" },
  { country: "Cyprus", code: "+357", iso: "CY", flag: "🇨🇾" },
  { country: "Czech Republic", code: "+420", iso: "CZ", flag: "🇨🇿" },
  { country: "Djibouti", code: "+253", iso: "DJ", flag: "🇩🇯" },
  { country: "Dominica", code: "+1", iso: "DM", flag: "🇩🇲" },
  { country: "Dominican Republic", code: "+1", iso: "DO", flag: "🇩🇴" },
  { country: "Ecuador", code: "+593", iso: "EC", flag: "🇪🇨" },
  { country: "El Salvador", code: "+503", iso: "SV", flag: "🇸🇻" },
  { country: "Equatorial Guinea", code: "+240", iso: "GQ", flag: "🇬🇶" },
  { country: "Eritrea", code: "+291", iso: "ER", flag: "🇪🇷" },
  { country: "Estonia", code: "+372", iso: "EE", flag: "🇪🇪" },
  { country: "Eswatini", code: "+268", iso: "SZ", flag: "🇸🇿" },
  { country: "Ethiopia", code: "+251", iso: "ET", flag: "🇪🇹" },
  { country: "Fiji", code: "+679", iso: "FJ", flag: "🇫🇯" },
  { country: "Gabon", code: "+241", iso: "GA", flag: "🇬🇦" },
  { country: "Gambia", code: "+220", iso: "GM", flag: "🇬🇲" },
  { country: "Georgia", code: "+995", iso: "GE", flag: "🇬🇪" },
  { country: "Ghana", code: "+233", iso: "GH", flag: "🇬🇭" },
  { country: "Greece", code: "+30", iso: "GR", flag: "🇬🇷" },
  { country: "Grenada", code: "+1", iso: "GD", flag: "🇬🇩" },
  { country: "Guatemala", code: "+502", iso: "GT", flag: "🇬🇹" },
  { country: "Guinea", code: "+224", iso: "GN", flag: "🇬🇳" },
  { country: "Guinea-Bissau", code: "+245", iso: "GW", flag: "🇬🇼" },
  { country: "Guyana", code: "+592", iso: "GY", flag: "🇬🇾" },
  { country: "Haiti", code: "+509", iso: "HT", flag: "🇭🇹" },
  { country: "Honduras", code: "+504", iso: "HN", flag: "🇭🇳" },
  { country: "Hungary", code: "+36", iso: "HU", flag: "🇭🇺" },
  { country: "Iceland", code: "+354", iso: "IS", flag: "🇮🇸" },
  { country: "Jamaica", code: "+1", iso: "JM", flag: "🇯🇲" },
  { country: "Jordan", code: "+962", iso: "JO", flag: "🇯🇴" },
  { country: "Kazakhstan", code: "+7", iso: "KZ", flag: "🇰🇿" },
  { country: "Kiribati", code: "+686", iso: "KI", flag: "🇰🇮" },
  { country: "Kuwait", code: "+965", iso: "KW", flag: "🇰🇼" },
  { country: "Kyrgyzstan", code: "+996", iso: "KG", flag: "🇰🇬" },
  { country: "Laos", code: "+856", iso: "LA", flag: "🇱🇦" },
  { country: "Latvia", code: "+371", iso: "LV", flag: "🇱🇻" },
  { country: "Lebanon", code: "+961", iso: "LB", flag: "🇱🇧" },
  { country: "Lesotho", code: "+266", iso: "LS", flag: "🇱🇸" },
  { country: "Liberia", code: "+231", iso: "LR", flag: "🇱🇷" },
  { country: "Libya", code: "+218", iso: "LY", flag: "🇱🇾" },
  { country: "Liechtenstein", code: "+423", iso: "LI", flag: "🇱🇮" },
  { country: "Lithuania", code: "+370", iso: "LT", flag: "🇱🇹" },
  { country: "Luxembourg", code: "+352", iso: "LU", flag: "🇱🇺" },
  { country: "Madagascar", code: "+261", iso: "MG", flag: "🇲🇬" },
  { country: "Malawi", code: "+265", iso: "MW", flag: "🇲🇼" },
  { country: "Maldives", code: "+960", iso: "MV", flag: "🇲🇻" },
  { country: "Mali", code: "+223", iso: "ML", flag: "🇲🇱" },
  { country: "Malta", code: "+356", iso: "MT", flag: "🇲🇹" },
  { country: "Marshall Islands", code: "+692", iso: "MH", flag: "🇲🇭" },
  { country: "Mauritania", code: "+222", iso: "MR", flag: "🇲🇷" },
  { country: "Mauritius", code: "+230", iso: "MU", flag: "🇲🇺" },
  { country: "Micronesia", code: "+691", iso: "FM", flag: "🇫🇲" },
  { country: "Moldova", code: "+373", iso: "MD", flag: "🇲🇩" },
  { country: "Monaco", code: "+377", iso: "MC", flag: "🇲🇨" },
  { country: "Mongolia", code: "+976", iso: "MN", flag: "🇲🇳" },
  { country: "Montenegro", code: "+382", iso: "ME", flag: "🇲🇪" },
  { country: "Morocco", code: "+212", iso: "MA", flag: "🇲🇦" },
  { country: "Mozambique", code: "+258", iso: "MZ", flag: "🇲🇿" },
  { country: "Myanmar", code: "+95", iso: "MM", flag: "🇲🇲" },
  { country: "Namibia", code: "+264", iso: "NA", flag: "🇳🇦" },
  { country: "Nauru", code: "+674", iso: "NR", flag: "🇳🇷" },
  { country: "Nepal", code: "+977", iso: "NP", flag: "🇳🇵" },
  { country: "Nicaragua", code: "+505", iso: "NI", flag: "🇳🇮" },
  { country: "Niger", code: "+227", iso: "NE", flag: "🇳🇪" },
  { country: "North Korea", code: "+850", iso: "KP", flag: "🇰🇵" },
  { country: "North Macedonia", code: "+389", iso: "MK", flag: "🇲🇰" },
  { country: "Oman", code: "+968", iso: "OM", flag: "🇴🇲" },
  { country: "Palau", code: "+680", iso: "PW", flag: "🇵🇼" },
  { country: "Palestine", code: "+970", iso: "PS", flag: "🇵🇸" },
  { country: "Panama", code: "+507", iso: "PA", flag: "🇵🇦" },
  { country: "Papua New Guinea", code: "+675", iso: "PG", flag: "🇵🇬" },
  { country: "Paraguay", code: "+595", iso: "PY", flag: "🇵🇾" },
  { country: "Qatar", code: "+974", iso: "QA", flag: "🇶🇦" },
  { country: "Romania", code: "+40", iso: "RO", flag: "🇷🇴" },
  { country: "Rwanda", code: "+250", iso: "RW", flag: "🇷🇼" },
  { country: "Saint Kitts and Nevis", code: "+1", iso: "KN", flag: "🇰🇳" },
  { country: "Saint Lucia", code: "+1", iso: "LC", flag: "🇱🇨" },
  { country: "Saint Vincent and the Grenadines", code: "+1", iso: "VC", flag: "🇻🇨" },
  { country: "Samoa", code: "+685", iso: "WS", flag: "🇼🇸" },
  { country: "San Marino", code: "+378", iso: "SM", flag: "🇸🇲" },
  { country: "Sao Tome and Principe", code: "+239", iso: "ST", flag: "🇸🇹" },
  { country: "Senegal", code: "+221", iso: "SN", flag: "🇸🇳" },
  { country: "Serbia", code: "+381", iso: "RS", flag: "🇷🇸" },
  { country: "Seychelles", code: "+248", iso: "SC", flag: "🇸🇨" },
  { country: "Sierra Leone", code: "+232", iso: "SL", flag: "🇸🇱" },
  { country: "Slovakia", code: "+421", iso: "SK", flag: "🇸🇰" },
  { country: "Slovenia", code: "+386", iso: "SI", flag: "🇸🇮" },
  { country: "Solomon Islands", code: "+677", iso: "SB", flag: "🇸🇧" },
  { country: "Somalia", code: "+252", iso: "SO", flag: "🇸🇴" },
  { country: "South Sudan", code: "+211", iso: "SS", flag: "🇸🇸" },
  { country: "Sri Lanka", code: "+94", iso: "LK", flag: "🇱🇰" },
  { country: "Sudan", code: "+249", iso: "SD", flag: "🇸🇩" },
  { country: "Suriname", code: "+597", iso: "SR", flag: "🇸🇷" },
  { country: "Syria", code: "+963", iso: "SY", flag: "🇸🇾" },
  { country: "Taiwan", code: "+886", iso: "TW", flag: "🇹🇼" },
  { country: "Tajikistan", code: "+992", iso: "TJ", flag: "🇹🇯" },
  { country: "Tanzania", code: "+255", iso: "TZ", flag: "🇹🇿" },
  { country: "Timor-Leste", code: "+670", iso: "TL", flag: "🇹🇱" },
  { country: "Togo", code: "+228", iso: "TG", flag: "🇹🇬" },
  { country: "Tonga", code: "+676", iso: "TO", flag: "🇹🇴" },
  { country: "Trinidad and Tobago", code: "+1", iso: "TT", flag: "🇹🇹" },
  { country: "Tunisia", code: "+216", iso: "TN", flag: "🇹🇳" },
  { country: "Turkmenistan", code: "+993", iso: "TM", flag: "🇹🇲" },
  { country: "Tuvalu", code: "+688", iso: "TV", flag: "🇹🇻" },
  { country: "Uganda", code: "+256", iso: "UG", flag: "🇺🇬" },
  { country: "Uruguay", code: "+598", iso: "UY", flag: "🇺🇾" },
  { country: "Uzbekistan", code: "+998", iso: "UZ", flag: "🇺🇿" },
  { country: "Vanuatu", code: "+678", iso: "VU", flag: "🇻🇺" },
  { country: "Vatican City", code: "+379", iso: "VA", flag: "🇻🇦" },
  { country: "Yemen", code: "+967", iso: "YE", flag: "🇾🇪" },
  { country: "Zambia", code: "+260", iso: "ZM", flag: "🇿🇲" },
  { country: "Zimbabwe", code: "+263", iso: "ZW", flag: "🇿🇼" },
];

/**
 * CountrySelector - Comprehensive country selector with search functionality
 * Used for registration form to allow users worldwide to select their country
 * 
 * @param {string} value - Current selected country ISO code
 * @param {function} onChange - Callback when country is selected
 * @param {string} placeholder - Placeholder text
 * @param {string} className - Additional CSS classes
 */
export function CountrySelector({ value, onChange, placeholder, className = '' }) {
  const { t } = useTranslation();
  const [isOpen, setIsOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [countries, setCountries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [focusedIndex, setFocusedIndex] = useState(-1);
  const dropdownRef = useRef(null);
  const inputRef = useRef(null);
  const listRef = useRef(null);
  const focusedItemRef = useRef(null);

  // Timezone to country mapping for auto-detection
  const getCountryFromTimezone = () => {
    try {
      const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
      const tzMap = {
        'America/New_York': 'US', 'America/Los_Angeles': 'US', 'America/Chicago': 'US',
        'America/Toronto': 'CA', 'America/Vancouver': 'CA', 'America/Mexico_City': 'MX',
        'Europe/London': 'GB', 'Europe/Paris': 'FR', 'Europe/Berlin': 'DE',
        'Europe/Rome': 'IT', 'Europe/Madrid': 'ES', 'Europe/Amsterdam': 'NL',
        'Asia/Dubai': 'AE', 'Asia/Singapore': 'SG', 'Asia/Hong_Kong': 'HK',
        'Asia/Shanghai': 'CN', 'Asia/Tokyo': 'JP', 'Asia/Seoul': 'KR',
        'Asia/Kolkata': 'IN', 'Asia/Bangkok': 'TH', 'Asia/Jakarta': 'ID',
        'Australia/Sydney': 'AU', 'Australia/Melbourne': 'AU', 'Pacific/Auckland': 'NZ',
      };
      return tzMap[tz] || null;
    } catch {
      return null;
    }
  };

  // Fetch countries from API
  useEffect(() => {
    const fetchCountries = async () => {
      try {
        const response = await api.get('/auth/countries');
        if (response.data?.countries) {
          setCountries(response.data.countries);
          // Auto-detect country if none selected
          const detectedIso = getCountryFromTimezone();
          if (detectedIso && !value) {
            const detected = response.data.countries.find(c => c.iso === detectedIso);
            if (detected) onChange(detectedIso, detected);
          }
        } else {
          setCountries(FALLBACK_COUNTRIES);
        }
      } catch (error) {
        console.error('Failed to fetch countries:', error);
        setCountries(FALLBACK_COUNTRIES);
      } finally {
        setLoading(false);
      }
    };
    fetchCountries();
  }, []);

  // Filter countries based on search
  const filteredCountries = useMemo(() => {
    if (!search) return countries;
    const searchLower = search.toLowerCase();
    return countries.filter(c => 
      c.country.toLowerCase().includes(searchLower) ||
      c.iso.toLowerCase().includes(searchLower) ||
      c.code.includes(search)
    );
  }, [countries, search]);

  // Find selected country
  const selectedCountry = useMemo(() => {
    return countries.find(c => c.iso === value) || countries.find(c => c.iso === value?.toUpperCase());
  }, [countries, value]);

  // Reset focused index when search or filtered countries change
  useEffect(() => {
    setFocusedIndex(-1);
  }, [search, filteredCountries.length]);

  // Scroll focused item into view
  useEffect(() => {
    if (focusedIndex >= 0 && focusedItemRef.current) {
      focusedItemRef.current.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }
  }, [focusedIndex]);

  // Type-ahead search ref for debouncing keystrokes
  const typeAheadRef = useRef({ timer: null, query: '' });

  // Handle keyboard navigation
  const handleKeyDown = (e) => {
    const itemCount = filteredCountries.length;
    
    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        setFocusedIndex(prev => (prev < itemCount - 1 ? prev + 1 : prev));
        break;
      case 'ArrowUp':
        e.preventDefault();
        setFocusedIndex(prev => (prev > 0 ? prev - 1 : 0));
        break;
      case 'Home':
        e.preventDefault();
        setFocusedIndex(0);
        break;
      case 'End':
        e.preventDefault();
        setFocusedIndex(itemCount - 1);
        break;
      case 'PageDown':
        e.preventDefault();
        setFocusedIndex(prev => Math.min(prev + 10, itemCount - 1));
        break;
      case 'PageUp':
        e.preventDefault();
        setFocusedIndex(prev => Math.max(prev - 10, 0));
        break;
      case 'Enter':
        e.preventDefault();
        if (focusedIndex >= 0 && focusedIndex < itemCount) {
          handleSelect(filteredCountries[focusedIndex]);
        }
        break;
      case 'Escape':
        e.preventDefault();
        setIsOpen(false);
        setSearch('');
        setFocusedIndex(-1);
        break;
      case 'Tab':
        // Close dropdown on tab and reset focus
        setIsOpen(false);
        setSearch('');
        setFocusedIndex(-1);
        break;
      default:
        // Type-ahead: when search is empty, typing letters jumps to next match
        if (!search && e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
          const char = e.key.toLowerCase();
          clearTimeout(typeAheadRef.current.timer);
          
          // Build type-ahead query from recent keystrokes
          const newQuery = (typeAheadRef.current.query + char).slice(-3);
          typeAheadRef.current.query = newQuery;
          
          // Find first country starting with query
          const matchIndex = filteredCountries.findIndex(c =>
            c.country.toLowerCase().startsWith(newQuery) ||
            c.iso.toLowerCase().startsWith(newQuery)
          );
          
          if (matchIndex !== -1) {
            setFocusedIndex(matchIndex);
          }
          
          // Reset query after 1.5 seconds of inactivity
          typeAheadRef.current.timer = setTimeout(() => {
            typeAheadRef.current.query = '';
          }, 1500);
        }
    }
  };

  // Handle click outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsOpen(false);
        setSearch('');
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Handle selection
  const handleSelect = (country) => {
    onChange(country.iso, country);
    setIsOpen(false);
    setSearch('');
    setFocusedIndex(-1);
  };

  // Scroll to selected item when dropdown opens
  useEffect(() => {
    if (isOpen && value) {
      const selectedIdx = filteredCountries.findIndex(c => c.iso === value || c.iso === value?.toUpperCase());
      if (selectedIdx !== -1) {
        setFocusedIndex(selectedIdx);
      }
    }
  }, [isOpen, value, filteredCountries]);

  // Handle clear
  const handleClear = (e) => {
    e.stopPropagation();
    onChange('', null);
  };

  return (
    <div className={`relative ${className}`} ref={dropdownRef}>
      {/* Trigger Button */}
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-4 py-3 border-2 border-slate-200 rounded-xl bg-white hover:border-slate-300 transition-colors text-left"
        data-testid="country-selector"
      >
        {selectedCountry ? (
          <div className="flex items-center gap-3">
            <span className="text-2xl">{selectedCountry.flag}</span>
            <span className="font-medium">{selectedCountry.country}</span>
          </div>
        ) : (
          <span className="text-slate-400">
            {placeholder || t('auth.selectCountry')}
          </span>
        )}
        <CaretDown 
          size={18} 
          className={`text-slate-400 transition-transform ${isOpen ? 'rotate-180' : ''}`} 
        />
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div className="absolute top-full left-0 right-0 mt-2 bg-white border-2 border-slate-200 rounded-xl shadow-lg z-50">
          {/* Search Input */}
          <div className="p-3 border-b border-slate-200">
            <Input
              ref={inputRef}
              type="text"
              placeholder={t('auth.searchCountry', { defaultValue: 'Search country...' })}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={handleKeyDown}
              className="pl-10"
              autoFocus
            />
          </div>

          {/* Countries List */}
          <ScrollArea className="max-h-72" ref={listRef}>
            {loading ? (
              <div className="p-4 text-center text-slate-500">
                {t('common.loading', { defaultValue: 'Loading...' })}
              </div>
            ) : filteredCountries.length === 0 ? (
              <div className="p-4 text-center text-slate-500">
                {t('auth.noCountriesFound', { defaultValue: 'No countries found' })}
              </div>
            ) : (
              <div className="py-2">
                {filteredCountries.map((country, index) => (
                  <button
                    key={country.iso}
                    type="button"
                    onClick={() => handleSelect(country)}
                    onMouseEnter={() => setFocusedIndex(index)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        handleSelect(country);
                      }
                    }}
                    className={`w-full flex items-center gap-3 px-4 py-2.5 text-left transition-colors ${
                      value === country.iso
                        ? 'bg-emerald-50 text-emerald-900'
                        : focusedIndex === index
                          ? 'bg-blue-50 text-blue-900'
                          : 'hover:bg-slate-50 text-slate-700'
                    }`}
                    ref={index === focusedIndex ? focusedItemRef : null}
                    tabIndex={-1}
                  >
                    <span className="text-2xl">{country.flag}</span>
                    <span className="flex-1 font-medium">
                      {search ? (
                        <HighlightMatch text={country.country} query={search} />
                      ) : (
                        country.country
                      )}
                    </span>
                    <span className="text-sm text-slate-500">{country.code}</span>
                    {value === country.iso && (
                      <Check size={18} className="text-emerald-600" />
                    )}
                  </button>
                ))}
              </div>
            )}
          </ScrollArea>
        </div>
      )}
    </div>
  );
}

/**
 * PhoneCountrySelector - Country selector optimized for phone number input
 * Shows country flag and code, returns country code for phone validation
 * 
 * @param {string} value - Current selected country code (e.g., "+1", "+44")
 * @param {function} onChange - Callback with country code
 * @param {string} className - Additional CSS classes
 */
export function PhoneCountrySelector({ value, onChange, className = '' }) {
  const { t } = useTranslation();
  const [isOpen, setIsOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [countries, setCountries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [focusedIndex, setFocusedIndex] = useState(-1);
  const dropdownRef = useRef(null);
  const inputRef = useRef(null);
  const listRef = useRef(null);
  const focusedItemRef = useRef(null);
  const typeAheadRef = useRef({ timer: null, query: '' });

  // Fetch countries from API
  useEffect(() => {
    const fetchCountries = async () => {
      try {
        const response = await api.get('/auth/countries');
        if (response.data?.countries) {
          setCountries(response.data.countries);
        } else {
          setCountries(FALLBACK_COUNTRIES);
        }
      } catch (error) {
        console.error('Failed to fetch countries:', error);
        setCountries(FALLBACK_COUNTRIES);
      } finally {
        setLoading(false);
      }
    };
    fetchCountries();
  }, []);

  // Filter countries based on search
  const filteredCountries = useMemo(() => {
    if (!search) return countries;
    const searchLower = search.toLowerCase();
    return countries.filter(c => 
      c.country.toLowerCase().includes(searchLower) ||
      c.code.includes(search)
    );
  }, [countries, search]);

  // Find selected country
  const selectedCountry = useMemo(() => {
    return countries.find(c => c.code === value);
  }, [countries, value]);

  // Reset focused index when search or filtered countries change
  useEffect(() => {
    setFocusedIndex(-1);
  }, [search, filteredCountries.length]);

  // Scroll focused item into view
  useEffect(() => {
    if (focusedIndex >= 0 && focusedItemRef.current) {
      focusedItemRef.current.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }
  }, [focusedIndex]);

  // Scroll to selected item when dropdown opens
  useEffect(() => {
    if (isOpen && value) {
      const selectedIdx = filteredCountries.findIndex(c => c.code === value);
      if (selectedIdx !== -1) {
        setFocusedIndex(selectedIdx);
      }
    }
  }, [isOpen, value, filteredCountries]);

  // Handle keyboard navigation
  const handleKeyDown = (e) => {
    const itemCount = filteredCountries.length;
    
    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        setFocusedIndex(prev => (prev < itemCount - 1 ? prev + 1 : prev));
        break;
      case 'ArrowUp':
        e.preventDefault();
        setFocusedIndex(prev => (prev > 0 ? prev - 1 : 0));
        break;
      case 'Home':
        e.preventDefault();
        setFocusedIndex(0);
        break;
      case 'End':
        e.preventDefault();
        setFocusedIndex(itemCount - 1);
        break;
      case 'PageDown':
        e.preventDefault();
        setFocusedIndex(prev => Math.min(prev + 10, itemCount - 1));
        break;
      case 'PageUp':
        e.preventDefault();
        setFocusedIndex(prev => Math.max(prev - 10, 0));
        break;
      case 'Enter':
        e.preventDefault();
        if (focusedIndex >= 0 && focusedIndex < itemCount) {
          handleSelect(filteredCountries[focusedIndex]);
        }
        break;
      case 'Escape':
        e.preventDefault();
        setIsOpen(false);
        setSearch('');
        setFocusedIndex(-1);
        break;
      case 'Tab':
        // Close dropdown on tab and reset focus
        setIsOpen(false);
        setSearch('');
        setFocusedIndex(-1);
        break;
      default:
        // Type-ahead: when search is empty, typing letters jumps to next match
        if (!search && e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
          const char = e.key.toLowerCase();
          clearTimeout(typeAheadRef.current.timer);
          
          // Build type-ahead query from recent keystrokes
          const newQuery = (typeAheadRef.current.query + char).slice(-3);
          typeAheadRef.current.query = newQuery;
          
          // Find first country starting with query
          const matchIndex = filteredCountries.findIndex(c =>
            c.country.toLowerCase().startsWith(newQuery) ||
            c.code.toLowerCase().startsWith(newQuery)
          );
          
          if (matchIndex !== -1) {
            setFocusedIndex(matchIndex);
          }
          
          // Reset query after 1.5 seconds of inactivity
          typeAheadRef.current.timer = setTimeout(() => {
            typeAheadRef.current.query = '';
          }, 1500);
        }
    }
  };

  // Handle click outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsOpen(false);
        setSearch('');
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Handle selection
  const handleSelect = (country) => {
    onChange(country.code, country);
    setIsOpen(false);
    setSearch('');
    setFocusedIndex(-1);
  };

  return (
    <div className={`relative ${className}`} ref={dropdownRef}>
      {/* Trigger Button */}
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 px-3 py-3 border-2 border-slate-200 rounded-xl bg-white hover:border-slate-300 transition-colors min-w-[100px]"
        data-testid="phone-country-selector"
      >
        {selectedCountry ? (
          <>
            <span className="text-xl">{selectedCountry.flag}</span>
            <span className="text-sm font-medium">{selectedCountry.code}</span>
          </>
        ) : (
          <>
            <Globe size={20} className="text-slate-400" />
            <CaretDown size={14} className="text-slate-400" />
          </>
        )}
        <CaretDown 
          size={14} 
          className={`text-slate-400 transition-transform ${isOpen ? 'rotate-180' : ''}`} 
        />
      </button>

      {/* Dropdown */}
      {isOpen && (
         <div className="absolute top-full left-0 mt-1 w-72 max-w-[85vw] sm:w-80 bg-white border-2 border-slate-200 rounded-xl shadow-lg z-50">
          {/* Search Input */}
          <div className="p-2 border-b border-slate-200">
            <Input
              ref={inputRef}
              type="text"
              placeholder={t('auth.searchCountry', { defaultValue: 'Search country...' })}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={handleKeyDown}
              className="h-11 text-sm"
              autoFocus
              data-testid="country-search-input"
            />
          </div>

          {/* Countries List */}
          <ScrollArea className="max-h-72" ref={listRef}>
            {loading ? (
              <div className="p-3 text-center text-sm text-slate-500">
                {t('common.loading', { defaultValue: 'Loading...' })}
              </div>
            ) : filteredCountries.length === 0 ? (
              <div className="p-3 text-center text-sm text-slate-500">
                {t('auth.noCountriesFound', { defaultValue: 'No countries found' })}
              </div>
            ) : (
              <div className="py-1">
                {filteredCountries.map((country, index) => (
                  <button
                    key={country.iso}
                    type="button"
                    onClick={() => handleSelect(country)}
                    onMouseEnter={() => setFocusedIndex(index)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        handleSelect(country);
                      }
                    }}
                    className={`w-full flex items-center gap-3 px-3 py-2 text-left transition-colors ${
                      value === country.code
                        ? 'bg-emerald-50 text-emerald-900'
                        : focusedIndex === index
                          ? 'bg-blue-50 text-blue-900'
                          : 'hover:bg-slate-50 text-slate-700'
                    }`}
                    ref={index === focusedIndex ? focusedItemRef : null}
                    tabIndex={-1}
                  >
                    <span className="text-xl">{country.flag}</span>
                    <span className="flex-1 text-sm font-medium">
                      {search ? (
                        <HighlightMatch text={country.country} query={search} />
                      ) : (
                        country.country
                      )}
                    </span>
                    <span className="text-sm text-slate-500">{country.code}</span>
                    {value === country.code && (
                      <Check size={16} className="text-emerald-600" />
                    )}
                  </button>
                ))}
              </div>
            )}
          </ScrollArea>
        </div>
      )}
    </div>
  );
}

export default CountrySelector;