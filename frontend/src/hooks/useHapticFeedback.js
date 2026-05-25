/**
 * Hook for haptic feedback on mobile devices
 * Provides subtle vibrations for user interactions
 */
export const useHapticFeedback = () => {
  // Check if device supports vibration
  const isSupported = 'vibrate' in navigator;

  // Different vibration patterns
  const patterns = {
    light: 10,                    // Light tap
    medium: [20, 10, 20],        // Medium tap
    heavy: [50, 20, 50],         // Heavy tap
    success: [20, 30, 20],       // Success feedback
    error: [100, 50, 100],       // Error feedback
    warning: [50, 30, 50],       // Warning feedback
    selection: 15,               // Item selection
    impact: [30, 10, 30],        // Impact feedback
  };

  /**
   * Trigger haptic feedback
   * @param {string|number|array} pattern - Pattern name or custom pattern
   */
  const trigger = (pattern = 'light') => {
    if (!isSupported) return;

    const vibrationPattern = typeof pattern === 'string' 
      ? patterns[pattern] 
      : pattern;

    if (vibrationPattern) {
      navigator.vibrate(vibrationPattern);
    }
  };

  // Specific feedback methods
  const light = () => trigger('light');
  const medium = () => trigger('medium');
  const heavy = () => trigger('heavy');
  const success = () => trigger('success');
  const error = () => trigger('error');
  const warning = () => trigger('warning');
  const selection = () => trigger('selection');
  const impact = () => trigger('impact');

  return {
    isSupported,
    trigger,
    light,
    medium,
    heavy,
    success,
    error,
    warning,
    selection,
    impact,
  };
};
