import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useHapticFeedback } from './useHapticFeedback';

/**
 * Hook to implement iOS-style swipe-to-go-back gesture
 * Works on touch devices for detail pages
 */
export const useSwipeToGoBack = (enabled = true) => {
  const navigate = useNavigate();
  const haptics = useHapticFeedback();

  useEffect(() => {
    if (!enabled) return;

    let touchStartX = 0;
    let touchStartY = 0;
    let isSwiping = false;
    const SWIPE_THRESHOLD = 50; // Minimum horizontal swipe distance
    const SWIPE_CANCEL_THRESHOLD = 10; // Maximum vertical movement

    const handleTouchStart = (e) => {
      // Only trigger on touch devices and when at the start of the gesture
      if (e.touches.length !== 1) return;
      
      touchStartX = e.touches[0].clientX;
      touchStartY = e.touches[0].clientY;
      isSwiping = true;
    };

    const handleTouchMove = (e) => {
      if (!isSwiping || e.touches.length !== 1) return;

      const touchX = e.touches[0].clientX;
      const touchY = e.touches[0].clientY;
      const deltaX = touchX - touchStartX;
      const deltaY = touchY - touchStartY;

      // Cancel swipe if vertical movement is too large
      if (Math.abs(deltaY) > SWIPE_CANCEL_THRESHOLD) {
        isSwiping = false;
        return;
      }

      // Only trigger for left-to-right swipes (going back)
      if (deltaX > 0 && deltaX < SWIPE_THRESHOLD) {
        // Add visual feedback - could add a translucent overlay here
        e.preventDefault();
      }
    };

    const handleTouchEnd = (e) => {
      if (!isSwiping) return;

      const touchX = e.changedTouches[0].clientX;
      const deltaX = touchX - touchStartX;

      // Trigger navigation back if swipe threshold met
      if (deltaX > SWIPE_THRESHOLD) {
        haptics.light();
        navigate(-1);
      }

      isSwiping = false;
    };

    // Only add listeners on touch devices
    const isTouchDevice = 'ontouchstart' in window || navigator.maxTouchPoints > 0;
    
    if (isTouchDevice) {
      document.addEventListener('touchstart', handleTouchStart, { passive: true });
      document.addEventListener('touchmove', handleTouchMove, { passive: false });
      document.addEventListener('touchend', handleTouchEnd, { passive: true });
    }

    return () => {
      if (isTouchDevice) {
        document.removeEventListener('touchstart', handleTouchStart);
        document.removeEventListener('touchmove', handleTouchMove);
        document.removeEventListener('touchend', handleTouchEnd);
      }
    };
  }, [navigate, enabled]);
};
