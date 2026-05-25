/**
 * Accessibility Audit Service
 * WCAG 2.1 AA compliance checking and automated accessibility testing
 */

import logger from './logger';

class AccessibilityAudit {
  constructor() {
    this.violations = [];
    this.auditResults = {
      critical: 0,
      serious: 0,
      moderate: 0,
      minor: 0,
    };
  }

  /**
   * Run comprehensive accessibility audit
   * @returns {Object} Audit results
   */
  async runAudit() {
    logger.info('Starting accessibility audit...');
    this.violations = [];
    this.auditResults = {
      critical: 0,
      serious: 0,
      moderate: 0,
      minor: 0,
    };

    // Run various checks
    this.checkColorContrast();
    this.checkARIA();
    this.checkKeyboardNavigation();
    this.checkFocusManagement();
    this.checkSemanticHTML();
    this.checkImages();
    this.checkForms();
    this.checkHeadings();
    this.checkLandmarks();

    // Log results
    this.logResults();

    return {
      violations: this.violations,
      summary: this.auditResults,
      passed: this.auditResults.critical === 0 && this.auditResults.serious === 0,
    };
  }

  /**
   * Check color contrast ratios
   */
  checkColorContrast() {
    const elements = document.querySelectorAll('*');
    
    elements.forEach((element) => {
      const style = window.getComputedStyle(element);
      const bgColor = style.backgroundColor;
      const color = style.color;

      // Skip transparent backgrounds
      if (bgColor === 'rgba(0, 0, 0, 0)' || bgColor === 'transparent') {
        return;
      }

      // Skip elements without text
      if (!element.textContent || element.textContent.trim() === '') {
        return;
      }

      // Check contrast ratio (simplified - in production use a proper library)
      const contrastRatio = this.calculateContrastRatio(color, bgColor);
      
      // WCAG AA requires 4.5:1 for normal text, 3:1 for large text
      const fontSize = parseFloat(style.fontSize);
      const fontWeight = style.fontWeight;
      const isLargeText = fontSize >= 18 || (fontSize >= 14 && fontWeight >= 700);
      const requiredRatio = isLargeText ? 3 : 4.5;

      if (contrastRatio < requiredRatio) {
        this.addViolation({
          id: `contrast-${Date.now()}-${Math.random()}`,
          impact: 'serious',
          description: `Insufficient color contrast ratio: ${contrastRatio.toFixed(2)}:1 (required: ${requiredRatio}:1)`,
          help: 'Ensure text has sufficient contrast against its background',
          helpUrl: 'https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html',
          element: element.tagName,
          fix: `Increase color contrast to at least ${requiredRatio}:1`,
        });
      }
    });
  }

  /**
   * Calculate contrast ratio between two colors
   * @param {string} color1 - First color
   * @param {string} color2 - Second color
   * @returns {number} Contrast ratio
   */
  calculateContrastRatio(color1, color2) {
    const lum1 = this.getLuminance(color1);
    const lum2 = this.getLuminance(color2);
    const brightest = Math.max(lum1, lum2);
    const darkest = Math.min(lum1, lum2);
    return (brightest + 0.05) / (darkest + 0.05);
  }

  /**
   * Get relative luminance of a color
   * @param {string} color - CSS color
   * @returns {number} Luminance value
   */
  getLuminance(color) {
    // Parse RGB values
    const rgb = this.parseColor(color);
    if (!rgb) return 0;

    const [r, g, b] = rgb.map((c) => {
      c /= 255;
      return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    });

    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }

  /**
   * Parse CSS color to RGB
   * @param {string} color - CSS color
   * @returns {Array|null} RGB values
   */
  parseColor(color) {
    // Handle rgb/rgba
    const rgbMatch = color.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
    if (rgbMatch) {
      return [parseInt(rgbMatch[1]), parseInt(rgbMatch[2]), parseInt(rgbMatch[3])];
    }

    const rgbaMatch = color.match(/rgba\((\d+),\s*(\d+),\s*(\d+),\s*[\d.]+\)/);
    if (rgbaMatch) {
      return [parseInt(rgbaMatch[1]), parseInt(rgbaMatch[2]), parseInt(rgbaMatch[3])];
    }

    // Handle hex
    const hexMatch = color.match(/#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i);
    if (hexMatch) {
      return [
        parseInt(hexMatch[1], 16),
        parseInt(hexMatch[2], 16),
        parseInt(hexMatch[3], 16),
      ];
    }

    return null;
  }

  /**
   * Check ARIA attributes
   */
  checkARIA() {
    // Check for ARIA attributes on interactive elements
    const interactiveElements = document.querySelectorAll(
      'button, a, input, select, textarea, [role="button"], [role="link"], [role="checkbox"], [role="radio"]'
    );

    interactiveElements.forEach((element) => {
      // Check for missing aria-label on icon-only buttons
      if (
        element.tagName === 'BUTTON' &&
        !element.textContent?.trim() &&
        !element.getAttribute('aria-label') &&
        !element.querySelector('[aria-label]')
      ) {
        this.addViolation({
          id: `aria-${Date.now()}-${Math.random()}`,
          impact: 'critical',
          description: 'Interactive element missing accessible name',
          help: 'Add aria-label or visible text content to button',
          helpUrl: 'https://www.w3.org/WAI/WCAG21/Understanding/name-role-value.html',
          element: element.tagName,
          fix: 'Add aria-label attribute with descriptive text',
        });
      }

      // Check for invalid ARIA roles
      const role = element.getAttribute('role');
      if (role && !this.isValidRole(role)) {
        this.addViolation({
          id: `aria-role-${Date.now()}-${Math.random()}`,
          impact: 'serious',
          description: `Invalid ARIA role: ${role}`,
          help: 'Use valid ARIA roles',
          helpUrl: 'https://www.w3.org/TR/wai-aria-1.1/#roles',
          element: element.tagName,
          fix: `Replace role="${role}" with a valid ARIA role`,
        });
      }
    });
  }

  /**
   * Check if ARIA role is valid
   * @param {string} role - ARIA role
   * @returns {boolean} Is valid
   */
  isValidRole(role) {
    const validRoles = [
      'button', 'link', 'checkbox', 'radio', 'switch', 'tab', 'tablist',
      'dialog', 'alert', 'banner', 'complementary', 'contentinfo', 'main',
      'navigation', 'region', 'search', 'form', 'img', 'list', 'listitem',
      'menu', 'menubar', 'menuitem', 'progressbar', 'scrollbar', 'slider',
      'spinbutton', 'table', 'grid', 'tree', 'tooltip',
    ];
    return validRoles.includes(role);
  }

  /**
   * Check keyboard navigation
   */
  checkKeyboardNavigation() {
    const focusableElements = document.querySelectorAll(
      'a[href], button, input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );

    focusableElements.forEach((element) => {
      const tabIndex = element.getAttribute('tabindex');
      
      // Check for positive tabindex (bad practice)
      if (tabIndex && parseInt(tabIndex) > 0) {
        this.addViolation({
          id: `keyboard-${Date.now()}-${Math.random()}`,
          impact: 'moderate',
          description: 'Positive tabindex disrupts natural tab order',
          help: 'Use tabindex="0" or tabindex="-1" instead of positive values',
          helpUrl: 'https://www.w3.org/WAI/WCAG21/Understanding/focus-order.html',
          element: element.tagName,
          fix: 'Change tabindex to 0 or -1',
        });
      }
    });
  }

  /**
   * Check focus management
   */
  checkFocusManagement() {
    // Check for visible focus indicators
    const focusableElements = document.querySelectorAll('button, a, input, select, textarea');
    
    focusableElements.forEach((element) => {
      const style = window.getComputedStyle(element);
      const outline = style.outline;
      const outlineWidth = style.outlineWidth;
      
      // Check if element has visible focus indicator
      if (outline === 'none' || outlineWidth === '0px') {
        // Check for alternative focus indicators (box-shadow, border)
        const boxShadow = style.boxShadow;
        const border = style.border;
        
        if (!boxShadow || boxShadow === 'none') {
          this.addViolation({
            id: `focus-${Date.now()}-${Math.random()}`,
            impact: 'moderate',
            description: 'Element missing visible focus indicator',
            help: 'Ensure all interactive elements have visible focus indicators',
            helpUrl: 'https://www.w3.org/WAI/WCAG21/Understanding/focus-visible.html',
            element: element.tagName,
            fix: 'Add visible focus indicator (outline, box-shadow, or border)',
          });
        }
      }
    });
  }

  /**
   * Check semantic HTML
   */
  checkSemanticHTML() {
    // Check for misuse of div/span for interactive elements
    const divs = document.querySelectorAll('div[onclick], div[role="button"]');
    divs.forEach((div) => {
      this.addViolation({
        id: `semantic-${Date.now()}-${Math.random()}`,
        impact: 'serious',
        description: 'Using div as button is not semantic',
        help: 'Use button element instead of div for interactive elements',
        helpUrl: 'https://www.w3.org/WAI/WCAG21/Understanding/name-role-value.html',
        element: 'div',
        fix: 'Replace div with button element',
      });
    });
  }

  /**
   * Check images for alt text
   */
  checkImages() {
    const images = document.querySelectorAll('img');
    
    images.forEach((img) => {
      const alt = img.getAttribute('alt');
      
      if (alt === null) {
        this.addViolation({
          id: `image-${Date.now()}-${Math.random()}`,
          impact: 'critical',
          description: 'Image missing alt attribute',
          help: 'Add alt attribute to describe image content',
          helpUrl: 'https://www.w3.org/WAI/WCAG21/Understanding/text-alternatives.html',
          element: 'img',
          fix: 'Add alt="description" attribute',
        });
      } else if (alt === '' && !img.closest('[role="presentation"]')) {
        // Decorative images should have role="presentation"
        this.addViolation({
          id: `image-decorative-${Date.now()}-${Math.random()}`,
          impact: 'moderate',
          description: 'Decorative image missing role="presentation"',
          help: 'Add role="presentation" to decorative images with empty alt',
          helpUrl: 'https://www.w3.org/WAI/WCAG21/Understanding/text-alternatives.html',
          element: 'img',
          fix: 'Add role="presentation" attribute',
        });
      }
    });
  }

  /**
   * Check forms for accessibility
   */
  checkForms() {
    const inputs = document.querySelectorAll('input, select, textarea');
    
    inputs.forEach((input) => {
      const type = input.type;
      const id = input.id;
      
      // Skip hidden inputs
      if (type === 'hidden') return;
      
      // Check for associated label
      const hasLabel = 
        input.getAttribute('aria-label') ||
        input.getAttribute('aria-labelledby') ||
        (id && document.querySelector(`label[for="${id}"]`)) ||
        input.closest('label');
      
      if (!hasLabel) {
        this.addViolation({
          id: `form-${Date.now()}-${Math.random()}`,
          impact: 'critical',
          description: 'Form input missing label',
          help: 'Associate input with label using for/id or aria-label',
          helpUrl: 'https://www.w3.org/WAI/WCAG21/Understanding/labels-or-instructions.html',
          element: input.tagName,
          fix: 'Add label element or aria-label attribute',
        });
      }
    });
  }

  /**
   * Check heading structure
   */
  checkHeadings() {
    const headings = document.querySelectorAll('h1, h2, h3, h4, h5, h6');
    let lastLevel = 0;
    
    headings.forEach((heading, index) => {
      const level = parseInt(heading.tagName[1]);
      
      // Check for skipped heading levels (except for first heading)
      if (index > 0 && level > lastLevel + 1) {
        this.addViolation({
          id: `heading-${Date.now()}-${Math.random()}`,
          impact: 'moderate',
          description: `Heading level skipped: h${lastLevel} to h${level}`,
          help: 'Do not skip heading levels',
          helpUrl: 'https://www.w3.org/WAI/WCAG21/Understanding/headings-and-labels.html',
          element: heading.tagName,
          fix: `Use h${lastLevel + 1} instead of h${level}`,
        });
      }
      
      lastLevel = level;
    });
  }

  /**
   * Check landmark regions
   */
  checkLandmarks() {
    const landmarks = document.querySelectorAll(
      '[role="banner"], [role="navigation"], [role="main"], [role="complementary"], [role="contentinfo"]'
    );
    
    // Check for main landmark
    const mainLandmark = document.querySelector('[role="main"], main');
    if (!mainLandmark) {
      this.addViolation({
        id: `landmark-${Date.now()}-${Math.random()}`,
        impact: 'serious',
        description: 'Missing main landmark',
        help: 'Add main landmark to identify primary content',
        helpUrl: 'https://www.w3.org/WAI/WCAG21/Understanding/info-and-relationships.html',
        element: 'body',
        fix: 'Add <main> element or role="main" to primary content',
      });
    }
  }

  /**
   * Add violation to results
   * @param {Object} violation - Violation details
   */
  addViolation(violation) {
    this.violations.push(violation);
    this.auditResults[violation.impact]++;
  }

  /**
   * Log audit results
   */
  logResults() {
    logger.info('Accessibility Audit Results:');
    logger.info(`Critical: ${this.auditResults.critical}`);
    logger.info(`Serious: ${this.auditResults.serious}`);
    logger.info(`Moderate: ${this.auditResults.moderate}`);
    logger.info(`Minor: ${this.auditResults.minor}`);
    
    if (this.violations.length > 0) {
      logger.info('\nViolations:');
      this.violations.forEach((v) => {
        logger.info(`  [${v.impact.toUpperCase()}] ${v.description}`);
      });
    }
  }

  /**
   * Check specific element for accessibility
   * @param {Element} element - Element to check
   * @returns {Array} Violations for element
   */
  checkElement(element) {
    const violations = [];
    
    // Check color contrast
    const style = window.getComputedStyle(element);
    if (element.textContent?.trim()) {
      const contrastRatio = this.calculateContrastRatio(style.color, style.backgroundColor);
      if (contrastRatio < 4.5) {
        violations.push({
          type: 'color-contrast',
          message: `Low contrast ratio: ${contrastRatio.toFixed(2)}:1`,
        });
      }
    }
    
    // Check for aria-label on interactive elements
    if (
      element.tagName === 'BUTTON' &&
      !element.textContent?.trim() &&
      !element.getAttribute('aria-label')
    ) {
      violations.push({
        type: 'aria-label',
        message: 'Button missing aria-label',
      });
    }
    
    return violations;
  }

  /**
   * Fix common accessibility issues automatically
   */
  autoFix() {
    // Add aria-label to icon-only buttons
    document.querySelectorAll('button').forEach((button) => {
      if (
        !button.textContent?.trim() &&
        !button.getAttribute('aria-label') &&
        !button.querySelector('[aria-label]')
      ) {
        const title = button.getAttribute('title');
        if (title) {
          button.setAttribute('aria-label', title);
        }
      }
    });
    
    logger.info('Auto-fix applied to common accessibility issues');
  }
}

// Singleton instance
export const accessibilityAudit = new AccessibilityAudit();

// React hook for accessibility checking
export function useAccessibilityCheck(elementRef) {
  React.useEffect(() => {
    if (elementRef?.current) {
      const violations = accessibilityAudit.checkElement(elementRef.current);
      if (violations.length > 0) {
        logger.warn('Accessibility violations found:', violations);
      }
    }
  }, [elementRef]);
}

// Higher-order component for accessibility checking
export function withAccessibilityCheck(WrappedComponent) {
  const ComponentWithAccessibility = (props) => {
    const ref = React.useRef();
    useAccessibilityCheck(ref);
    return <WrappedComponent ref={ref} {...props} />;
  };

  ComponentWithAccessibility.displayName = 
    `WithAccessibilityCheck(${WrappedComponent.displayName || WrappedComponent.name || 'Component'})`;

  return ComponentWithAccessibility;
}
