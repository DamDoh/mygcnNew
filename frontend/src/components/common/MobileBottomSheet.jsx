import React, { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { X } from '@phosphor-icons/react';
import { useHapticFeedback } from '../../hooks/useHapticFeedback';

/**
 * Mobile Bottom Sheet Drawer Component
 * Slides up from bottom on mobile devices
 * Used for filters, menus, and other mobile actions
 */
export const MobileBottomSheet = ({ 
  isOpen, 
  onClose, 
  title, 
  children, 
  height = '70%',
  showClose = true,
  className = ''
}) => {
  const { t } = useTranslation();
  const sheetRef = useRef(null);
  const startY = useRef(0);
  const currentY = useRef(0);
  const isDragging = useRef(false);
  const haptics = useHapticFeedback();

  // Handle swipe down to close
  const handleTouchStart = (e) => {
    isDragging.current = true;
    startY.current = e.touches[0].clientY;
    currentY.current = startY.current;
  };

  const handleTouchMove = (e) => {
    if (!isDragging.current) return;
    currentY.current = e.touches[0].clientY;
    const deltaY = currentY.current - startY.current;
    
    // Only allow downward swipe
    if (deltaY > 0) {
      const sheet = sheetRef.current;
      if (sheet) {
        const translateY = Math.min(deltaY, 200);
        sheet.style.transform = `translateY(${translateY}px)`;
      }
    }
  };

  const handleTouchEnd = () => {
    if (!isDragging.current) return;
    isDragging.current = false;
    
    const deltaY = currentY.current - startY.current;
    const sheet = sheetRef.current;
    
    if (deltaY > 100 && sheet) {
      // Close if swiped down significantly
      haptics.light();
      sheet.style.transform = `translateY(100%)`;
      setTimeout(onClose, 300);
    } else if (sheet) {
      // Snap back to original position
      sheet.style.transform = `translateY(0)`;
    }
  };

  // Handle backdrop click
  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget) {
      haptics.light();
      onClose();
    }
  };

  // Handle escape key
  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };

    if (isOpen) {
      document.addEventListener('keydown', handleEscape);
      document.body.style.overflow = 'hidden'; // Prevent background scroll
    }

    return () => {
      document.removeEventListener('keydown', handleEscape);
      document.body.style.overflow = '';
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div 
      className="fixed inset-0 z-50 flex items-end justify-center"
      onClick={handleBackdropClick}
      role="dialog"
      aria-modal="true"
      aria-label={title || 'Bottom sheet'}
    >
      {/* Backdrop */}
      <div 
        className="absolute inset-0 bg-black/50 backdrop-blur-sm transition-opacity"
        style={{ opacity: isOpen ? 1 : 0 }}
      />
      
      {/* Bottom Sheet */}
        <div
          ref={sheetRef}
          className={`relative bg-[var(--gcn-bg-surface)] rounded-t-2xl shadow-2xl w-full max-w-md mx-4 transition-transform duration-300 ease-out flex flex-col ${className}`}
          style={{ 
            height: height,
            transform: isOpen ? 'translateY(0)' : 'translateY(100%)',
            maxHeight: '90vh',
            paddingBottom: 'calc(1rem + env(safe-area-inset-bottom, 0px))'
          }}
          onTouchStart={handleTouchStart}
          onTouchMove={handleTouchMove}
          onTouchEnd={handleTouchEnd}
        >
        {/* Drag Handle */}
        <div className="flex justify-center pt-3 pb-2">
          <div className="w-12 h-1.5 bg-slate-300 dark:bg-slate-600 rounded-full" />
        </div>
        
        {/* Header */}
        <div className="px-4 py-2 flex items-center justify-between border-b border-slate-100 dark:border-slate-700">
          <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
            {title}
          </h3>
          {showClose && (
            <button
              onClick={() => {
                haptics.light();
                onClose();
              }}
              className="h-11 w-11 flex items-center justify-center hover:bg-slate-100 dark:hover:bg-slate-700 rounded-full transition-colors"
              aria-label="Close bottom sheet"
            >
              <X size={24} />
            </button>
          )}
        </div>
        
        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4">
          {children}
        </div>
      </div>
    </div>
  );
};

/**
 * Hook to manage bottom sheet state
 */
export const useBottomSheet = () => {
  const [isOpen, setIsOpen] = React.useState(false);
  const [title, setTitle] = React.useState('');
  const [content, setContent] = React.useState(null);

  const open = (options = {}) => {
    setTitle(options.title || '');
    setContent(options.content || null);
    setIsOpen(true);
  };

  const close = () => {
    setIsOpen(false);
  };

  const toggle = (options = {}) => {
    if (isOpen) {
      close();
    } else {
      open(options);
    }
  };

  return {
    isOpen,
    title,
    content,
    open,
    close,
    toggle
  };
};
