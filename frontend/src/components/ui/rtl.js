import React from 'react';
import { useTranslation } from 'react-i18next';

/**
 * RTL-aware wrapper component that automatically applies RTL styling
 * @param {Object} props - Component props
 * @param {ReactNode} props.children - Child components
 * @param {string} props.className - Additional CSS classes
 * @param {boolean} props.forceRTL - Force RTL layout regardless of language
 * @param {boolean} props.forceLTR - Force LTR layout regardless of language
 */
export const RTLContainer = ({
  children,
  className = '',
  forceRTL = false,
  forceLTR = false,
  ...props
}) => {
  const { i18n } = useTranslation();

  // Determine direction
  let direction = 'ltr';
  if (forceRTL) {
    direction = 'rtl';
  } else if (forceLTR) {
    direction = 'ltr';
  } else {
    // Check if current language is RTL
    const rtlLanguages = ['ar', 'he'];
    direction = rtlLanguages.includes(i18n.language) ? 'rtl' : 'ltr';
  }

  const rtlClasses = direction === 'rtl' ? 'rtl' : 'ltr';
  const combinedClassName = `${rtlClasses} ${className}`.trim();

  return (
    <div
      dir={direction}
      className={combinedClassName}
      {...props}
    >
      {children}
    </div>
  );
};

/**
 * RTL-aware text component that handles text alignment automatically
 */
export const RTLText = ({
  children,
  align = 'auto', // 'auto', 'left', 'right', 'center'
  className = '',
  ...props
}) => {
  const { i18n } = useTranslation();

  const rtlLanguages = ['ar', 'he'];
  const isRTL = rtlLanguages.includes(i18n.language);

  let textAlign = align;
  if (align === 'auto') {
    textAlign = isRTL ? 'right' : 'left';
  }

  const alignClass = {
    left: 'text-left',
    right: 'text-right',
    center: 'text-center',
    justify: 'text-justify'
  }[textAlign] || 'text-left';

  return (
    <span
      className={`${alignClass} ${className}`.trim()}
      {...props}
    >
      {children}
    </span>
  );
};

/**
 * RTL-aware flex container
 */
export const RTLFlex = ({
  children,
  direction = 'row',
  reverse = false,
  className = '',
  ...props
}) => {
  const { i18n } = useTranslation();

  const rtlLanguages = ['ar', 'he'];
  const isRTL = rtlLanguages.includes(i18n.language);

  // Auto-reverse for RTL languages
  const shouldReverse = reverse || (isRTL && direction === 'row');

  const flexDirection = shouldReverse ? `${direction}-reverse` : direction;

  const flexClasses = {
    row: 'flex-row',
    'row-reverse': 'flex-row-reverse',
    col: 'flex-col',
    'col-reverse': 'flex-col-reverse'
  };

  const flexClass = flexClasses[flexDirection] || 'flex-row';

  return (
    <div
      className={`flex ${flexClass} ${className}`.trim()}
      {...props}
    >
      {children}
    </div>
  );
};

/**
 * RTL-aware spacing utilities
 */
export const RTLSpacing = ({
  children,
  className = '',
  ...props
}) => {
  const { i18n } = useTranslation();

  const rtlLanguages = ['ar', 'he'];
  const isRTL = rtlLanguages.includes(i18n.language);

  // Convert LTR spacing to RTL spacing
  let rtlClassName = className;
  if (isRTL) {
    rtlClassName = className
      .replace(/\bml-\d+\b/g, (match) => match.replace('ml-', 'mr-'))
      .replace(/\bmr-\d+\b/g, (match) => match.replace('mr-', 'ml-'))
      .replace(/\bpl-\d+\b/g, (match) => match.replace('pl-', 'pr-'))
      .replace(/\bpr-\d+\b/g, (match) => match.replace('pr-', 'pl-'))
      .replace(/\bleft-\d+\b/g, (match) => match.replace('left-', 'right-'))
      .replace(/\bright-\d+\b/g, (match) => match.replace('right-', 'left-'));
  }

  return (
    <div
      className={rtlClassName}
      {...props}
    >
      {children}
    </div>
  );
};

/**
 * RTL-aware icon positioning
 */
export const RTLIcon = ({
  children,
  position = 'left', // 'left', 'right', 'auto'
  className = '',
  ...props
}) => {
  const { i18n } = useTranslation();

  const rtlLanguages = ['ar', 'he'];
  const isRTL = rtlLanguages.includes(i18n.language);

  let iconPosition = position;
  if (position === 'auto') {
    iconPosition = isRTL ? 'right' : 'left';
  }

  const positionClass = {
    left: 'order-first',
    right: 'order-last'
  }[iconPosition] || 'order-first';

  const marginClass = {
    left: 'mr-2',
    right: 'ml-2'
  }[iconPosition] || 'mr-2';

  return (
    <span
      className={`${positionClass} ${marginClass} ${className}`.trim()}
      {...props}
    >
      {children}
    </span>
  );
};

/**
 * RTL-aware button with icon
 */
export const RTLButton = ({
  children,
  icon,
  iconPosition = 'left',
  className = '',
  ...props
}) => {
  const { i18n } = useTranslation();

  const rtlLanguages = ['ar', 'he'];
  const isRTL = rtlLanguages.includes(i18n.language);

  let actualIconPosition = iconPosition;
  if (iconPosition === 'auto') {
    actualIconPosition = isRTL ? 'right' : 'left';
  }

  return (
    <button
      className={`flex items-center gap-2 ${className}`.trim()}
      {...props}
    >
      {actualIconPosition === 'left' && icon}
      {children}
      {actualIconPosition === 'right' && icon}
    </button>
  );
};

/**
 * RTL-aware input with icon
 */
export const RTLInput = ({
  icon,
  iconPosition = 'left',
  className = '',
  ...props
}) => {
  const { i18n } = useTranslation();

  const rtlLanguages = ['ar', 'he'];
  const isRTL = rtlLanguages.includes(i18n.language);

  let actualIconPosition = iconPosition;
  if (iconPosition === 'auto') {
    actualIconPosition = isRTL ? 'right' : 'left';
  }

  const paddingClass = actualIconPosition === 'left' ? 'pl-10 pr-3' : 'pr-10 pl-3';
  const iconClass = actualIconPosition === 'left' ? 'left-3' : 'right-3';

  return (
    <div className="relative">
      <input
        className={`w-full ${paddingClass} py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${className}`.trim()}
        dir={isRTL ? 'rtl' : 'ltr'}
        {...props}
      />
      {icon && (
        <div className={`absolute top-1/2 transform -translate-y-1/2 ${iconClass} text-gray-400`}>
          {icon}
        </div>
      )}
    </div>
  );
};

/**
 * RTL-aware card component
 */
export const RTLCard = ({
  children,
  className = '',
  ...props
}) => {
  const { i18n } = useTranslation();

  const rtlLanguages = ['ar', 'he'];
  const isRTL = rtlLanguages.includes(i18n.language);

  return (
    <div
      className={`bg-white border border-gray-200 rounded-lg shadow-sm ${className}`.trim()}
      dir={isRTL ? 'rtl' : 'ltr'}
      {...props}
    >
      {children}
    </div>
  );
};

/**
 * RTL-aware navigation component
 */
export const RTLNav = ({
  children,
  className = '',
  ...props
}) => {
  const { i18n } = useTranslation();

  const rtlLanguages = ['ar', 'he'];
  const isRTL = rtlLanguages.includes(i18n.language);

  return (
    <nav
      className={`flex items-center ${isRTL ? 'flex-row-reverse' : 'flex-row'} ${className}`.trim()}
      dir={isRTL ? 'rtl' : 'ltr'}
      {...props}
    >
      {children}
    </nav>
  );
};

/**
 * Hook to get RTL-aware styling utilities
 */
export const useRTL = () => {
  const { i18n } = useTranslation();

  const rtlLanguages = ['ar', 'he'];
  const isRTL = rtlLanguages.includes(i18n.language);

  return {
    isRTL,
    direction: isRTL ? 'rtl' : 'ltr',
    textAlign: isRTL ? 'right' : 'left',
    flexDirection: isRTL ? 'row-reverse' : 'row',
    marginStart: isRTL ? 'ml' : 'mr',
    marginEnd: isRTL ? 'mr' : 'ml',
    paddingStart: isRTL ? 'pl' : 'pr',
    paddingEnd: isRTL ? 'pr' : 'pl',
    borderStart: isRTL ? 'border-l' : 'border-r',
    borderEnd: isRTL ? 'border-r' : 'border-l',
    // Utility functions
    getSpacingClass: (ltrClass, rtlClass) => isRTL ? rtlClass : ltrClass,
    getIconPosition: (position) => position === 'auto' ? (isRTL ? 'right' : 'left') : position,
  };
};

export default RTLContainer;