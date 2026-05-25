import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { 
  FileText, 
  Shield, 
  Cookie, 
  Warning,
  CheckCircle,
  Clock,
  Globe,
  CaretLeft,
  CaretRight,
  Scroll,
  Lock,
  Eye,
  Keyboard,
  Mouse,
  X
} from '@phosphor-icons/react';
import api from '../../lib/api';

// Constants for scroll tracking
const SCROLL_CHECK_INTERVAL = 100; // ms between scroll position checks
const MIN_SCROLL_TIME = 2000; // Minimum time user must spend at bottom (ms)
const SCROLL_TOLERANCE = 50; // pixels tolerance for scroll end detection
const MANIPULATION_THRESHOLD = 150; // pixels that indicate programmatic scrolling
const MIN_READING_TIME = 3000; // Minimum total time on page (ms)
const MIN_MOUSE_EVENTS = 5; // Minimum mouse movements required
const MIN_KEYBOARD_EVENTS = 0; // Optional keyboard interaction

// Session validation keys
const POLICY_SESSION_KEY = 'gcn_policy_session_';
const POLICY_ACCEPTED_KEY = 'gcn_policy_accepted_';
const FINGERPRINT_KEY = 'gcn_device_fingerprint';

export function PolicyAcceptancePage({ onComplete }) {
  const { t } = useTranslation();
  const [pendingPolicies, setPendingPolicies] = useState([]);
  const [currentPolicyIndex, setCurrentPolicyIndex] = useState(0);
  const [currentPolicy, setCurrentPolicy] = useState(null);
  const [loading, setLoading] = useState(true);
  const [accepting, setAccepting] = useState(false);
  const [allAccepted, setAllAccepted] = useState(false);
  
  // Scroll tracking state
  const [scrollProgress, setScrollProgress] = useState(0);
  const [hasScrolledToEnd, setHasScrolledToEnd] = useState(false);
  const [canAccept, setCanAccept] = useState(false);
  const [scrollTimeAtBottom, setScrollTimeAtBottom] = useState(0);
  const [readingTime, setReadingTime] = useState(0);
  const [estimatedReadTime, setEstimatedReadTime] = useState(0);
  
  // Behavioral verification state
  const [mouseMovements, setMouseMovements] = useState(0);
  const [keyboardInteractions, setKeyboardInteractions] = useState(0);
  const [isWindowFocused, setIsWindowFocused] = useState(true);
  const [hasGivenConsent, setHasGivenConsent] = useState(false);
  
  // Anti-cheat state
  const [isManipulationDetected, setIsManipulationDetected] = useState(false);
  const contentRef = useRef(null);
  const lastScrollTop = useRef(0);
  const lastScrollTime = useRef(0);
  const scrollVelocity = useRef(0);
  const scrollDirection = useRef(0);
  const lastDirectionChange = useRef(Date.now());
  const totalScrollEvents = useRef(0);
  const startTimeRef = useRef(null);
  const mouseMoveCount = useRef(0);
  const keyPressCount = useRef(0);
  const pageStartTime = useRef(null);
  
  // Confirmation modal
  const [showConfirmModal, setShowConfirmModal] = useState(false);
  
  // Generate device fingerprint
  const generateFingerprint = useCallback(() => {
    const stored = localStorage.getItem(FINGERPRINT_KEY);
    if (stored) return stored;
    
    const fp = {
      id: crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).substr(2, 9),
      userAgent: navigator.userAgent,
      screenWidth: window.screen.width,
      screenHeight: window.screen.height,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      language: navigator.language,
      platform: navigator.platform,
      createdAt: Date.now()
    };
    
    localStorage.setItem(FINGERPRINT_KEY, JSON.stringify(fp));
    return JSON.stringify(fp);
  }, []);

  // Calculate estimated reading time based on content length
  const calculateEstimatedReadTime = useCallback((content) => {
    if (!content) return 60; // Default 60 seconds
    const wordCount = content.replace(/<[^>]*>/g, '').split(/\s+/).length;
    const wordsPerMinute = 200; // Average reading speed
    const seconds = Math.ceil((wordCount / wordsPerMinute) * 60);
    return Math.max(30, Math.min(300, seconds)); // Between 30s and 5min
  }, []);

  // Mouse movement tracking
  const handleMouseMove = useCallback((e) => {
    if (isManipulationDetected) return;
    mouseMoveCount.current++;
    setMouseMovements(mouseMoveCount.current);
  }, [isManipulationDetected]);

  // Keyboard interaction tracking
  const handleKeyPress = useCallback((e) => {
    if (isManipulationDetected) return;
    // Only count purposeful key presses (not scrolling)
    if (!['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Space'].includes(e.key)) {
      keyPressCount.current++;
      setKeyboardInteractions(keyPressCount.current);
    }
  }, [isManipulationDetected]);

  // Focus detection
  useEffect(() => {
    const handleFocus = () => setIsWindowFocused(true);
    const handleBlur = () => setIsWindowFocused(false);
    
    window.addEventListener('focus', handleFocus);
    window.addEventListener('blur', handleBlur);
    
    return () => {
      window.removeEventListener('focus', handleFocus);
      window.removeEventListener('blur', handleBlur);
    };
  }, []);

  // Reading time tracker
  useEffect(() => {
    if (!currentPolicy || loading) return;
    
    pageStartTime.current = Date.now();
    setEstimatedReadTime(calculateEstimatedReadTime(currentPolicy.content));
    
    const interval = setInterval(() => {
      if (pageStartTime.current) {
        setReadingTime(Date.now() - pageStartTime.current);
      }
    }, 1000);
    
    return () => clearInterval(interval);
  }, [currentPolicy, loading, calculateEstimatedReadTime]);

  // Track reading progress
  useEffect(() => {
    if (!currentPolicy) return;
    
    const content = contentRef.current;
    if (!content) return;
    
    content.addEventListener('mousemove', handleMouseMove);
    content.addEventListener('keypress', handleKeyPress);
    
    return () => {
      content.removeEventListener('mousemove', handleMouseMove);
      content.removeEventListener('keypress', handleKeyPress);
    };
  }, [currentPolicy, handleMouseMove, handleKeyPress]);

  // Comprehensive acceptance validation
  const validateAcceptance = useCallback(() => {
    const timeOnPage = Date.now() - (pageStartTime.current || Date.now());
    
    const checks = {
      scrollComplete: scrollProgress >= 100,
      timeAtBottom: scrollTimeAtBottom > 0 && (Date.now() - scrollTimeAtBottom) >= MIN_SCROLL_TIME,
      readingTime: timeOnPage >= Math.max(MIN_READING_TIME, estimatedReadTime * 1000 * 0.5), // At least 50% of estimated time
      mouseMovement: mouseMovements >= MIN_MOUSE_EVENTS,
      windowFocused: isWindowFocused,
      noManipulation: !isManipulationDetected,
      consentGiven: hasGivenConsent
    };
    
    return Object.values(checks).every(Boolean);
  }, [scrollProgress, scrollTimeAtBottom, estimatedReadTime, mouseMovements, isWindowFocused, isManipulationDetected, hasGivenConsent]);

  // Update canAccept when validation conditions change
  useEffect(() => {
    setCanAccept(validateAcceptance());
  }, [validateAcceptance]);

  // Validate session on mount
  useEffect(() => {
    generateFingerprint();
    loadPendingPolicies();
  }, []);

  // Track scroll position and detect manipulation
  const handleScroll = useCallback((e) => {
    if (!contentRef.current || isManipulationDetected) return;
    
    const element = contentRef.current;
    const scrollTop = element.scrollTop;
    const scrollHeight = element.scrollHeight;
    const clientHeight = element.clientHeight;
    
    // Calculate scroll progress
    const maxScroll = scrollHeight - clientHeight;
    const progress = maxScroll > 0 ? (scrollTop / maxScroll) * 100 : 0;
    setScrollProgress(Math.min(100, Math.max(0, progress)));
    
    const now = Date.now();
    
    // Anti-cheat: Detect rapid scrolling that indicates programmatic manipulation
    if (lastScrollTime.current > 0) {
      const timeDiff = now - lastScrollTime.current;
      const scrollDiff = Math.abs(scrollTop - lastScrollTop.current);
      
      // Calculate scroll velocity
      if (timeDiff > 0) {
        const velocity = scrollDiff / timeDiff;
        scrollVelocity.current = velocity;
        
        // Detect unnatural scrolling patterns
        if (velocity > 5 && scrollDiff > MANIPULATION_THRESHOLD) {
          // Very fast scroll in a single frame - likely programmatic
          setIsManipulationDetected(true);
          setCanAccept(false);
          setHasScrolledToEnd(false);
          return;
        }
      }
      
      // Detect direction changes that are too frequent
      const newDirection = scrollTop > lastScrollTop.current ? 1 : (scrollTop < lastScrollTop.current ? -1 : 0);
      if (newDirection !== 0 && newDirection !== scrollDirection.current) {
        const timeSinceDirectionChange = now - lastDirectionChange.current;
        if (timeSinceDirectionChange < 100) {
          // Direction changed too quickly - likely manipulation
          setIsManipulationDetected(true);
          setCanAccept(false);
          setHasScrolledToEnd(false);
          return;
        }
        scrollDirection.current = newDirection;
        lastDirectionChange.current = now;
      }
    }
    
    lastScrollTop.current = scrollTop;
    lastScrollTime.current = now;
    totalScrollEvents.current++;
    
    // Check if user has reached the bottom
    const isAtBottom = scrollTop >= (maxScroll - SCROLL_TOLERANCE);
    
    if (isAtBottom) {
      // Start tracking time at bottom
      if (!hasScrolledToEnd) {
        setHasScrolledToEnd(true);
        setScrollTimeAtBottom(Date.now());
        startTimeRef.current = now;
      }
      
      // Check if user has spent minimum time at bottom
      const timeAtBottom = now - scrollTimeAtBottom.current;
      if (timeAtBottom >= MIN_SCROLL_TIME && !isManipulationDetected) {
        // Also verify reasonable number of scroll events (not instant jump)
        if (totalScrollEvents.current > 10) {
          setCanAccept(true);
        }
      }
    } else {
      // Reset if user scrolls back up
      setHasScrolledToEnd(false);
      setCanAccept(false);
      setScrollTimeAtBottom(0);
    }
  }, [hasScrolledToEnd, isManipulationDetected, scrollTimeAtBottom]);

  // Prevent programmatic scroll manipulation
  useEffect(() => {
    const element = contentRef.current;
    if (!element) return;
    
    // Override scroll methods
    const originalScrollTo = element.scrollTo;
    element.scrollTo = function(...args) {
      // Allow smooth scrolling but flag it
      console.warn('Programmatic scroll detected');
      setIsManipulationDetected(true);
      setCanAccept(false);
      // Still allow it but mark as suspicious
      return originalScrollTo.apply(this, args);
    };
    
    // Prevent scroll chaining
    const handleWheel = (e) => {
      if (isManipulationDetected) {
        e.preventDefault();
        return false;
      }
    };
    
    element.addEventListener('wheel', handleWheel, { passive: false });
    
    return () => {
      element.removeEventListener('wheel', handleWheel);
      element.scrollTo = originalScrollTo;
    };
  }, [isManipulationDetected]);

  // Reset scroll state when policy changes
  useEffect(() => {
    setScrollProgress(0);
    setHasScrolledToEnd(false);
    setCanAccept(false);
    setScrollTimeAtBottom(0);
    setIsManipulationDetected(false);
    totalScrollEvents.current = 0;
    lastScrollTop.current = 0;
    lastScrollTime.current = 0;
    scrollVelocity.current = 0;
    scrollDirection.current = 0;
    validateSession();
  }, [currentPolicyIndex, currentPolicy]);

  const loadPendingPolicies = async () => {
    try {
      const response = await api.get('/compliance/pending');
      setPendingPolicies(response.data || []);
      
      if (response.data && response.data.length > 0) {
        await loadPolicyContent(response.data[0].document_id);
      } else {
        setAllAccepted(true);
      }
    } catch (error) {
      console.error('Failed to load pending policies:', error);
    }
    setLoading(false);
  };

  const loadPolicyContent = async (documentId) => {
    try {
      const response = await api.get(`/compliance/documents/${documentId}`);
      setCurrentPolicy(response.data);
    } catch (error) {
      console.error('Failed to load policy content:', error);
    }
  };

  const handleAccept = async () => {
    // Validate comprehensive acceptance requirements
    if (!canAccept || isManipulationDetected) {
      console.error('Cannot accept: requirements not met or manipulation detected');
      return;
    }
    
    setAccepting(true);
    try {
      // Get device fingerprint
      const fingerprint = generateFingerprint();
      
      await api.post('/compliance/accept', {
        document_id: currentPolicy.id,
        accept: true,
        // Additional verification data
        verification_data: {
          fingerprint: fingerprint,
          scroll_depth: scrollProgress,
          time_on_page: readingTime,
          mouse_movements: mouseMovements,
          window_focused: isWindowFocused,
          consent_given: hasGivenConsent
        }
      });

      // Persist acceptance in localStorage
      const acceptedKey = POLICY_ACCEPTED_KEY + currentPolicy.id;
      localStorage.setItem(acceptedKey, JSON.stringify({
        acceptedAt: Date.now(),
        version: currentPolicy.version,
        sessionId: sessionStorage.getItem(POLICY_SESSION_KEY + currentPolicy.id),
        fingerprint: fingerprint,
        consentTimestamp: Date.now()
      }));

      // Move to next policy
      if (currentPolicyIndex < pendingPolicies.length - 1) {
        const nextIndex = currentPolicyIndex + 1;
        setCurrentPolicyIndex(nextIndex);
        await loadPolicyContent(pendingPolicies[nextIndex].document_id);
      } else {
        setAllAccepted(true);
        if (onComplete) onComplete();
      }
    } catch (error) {
      console.error('Failed to accept policy:', error);
    }
    setAccepting(false);
  };

  const handleAcceptAll = async () => {
    // Accept all requires scrolling through all policies sequentially
    // For simplicity, require the current policy's scroll completion
    if (!canAccept || isManipulationDetected) {
      console.error('Cannot accept all: scroll requirements not met or manipulation detected');
      return;
    }
    
    setAccepting(true);
    try {
      for (const policy of pendingPolicies) {
        await api.post('/compliance/accept', {
          document_id: policy.document_id,
          accept: true
        });
        
        // Persist each acceptance
        const acceptedKey = POLICY_ACCEPTED_KEY + policy.document_id;
        localStorage.setItem(acceptedKey, JSON.stringify({
          acceptedAt: Date.now(),
          version: policy.version
        }));
      }
      setAllAccepted(true);
      if (onComplete) onComplete();
    } catch (error) {
      console.error('Failed to accept policies:', error);
    }
    setAccepting(false);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-amber-500" />
      </div>
    );
  }

  if (allAccepted) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center p-4">
        <div className="text-center max-w-md">
          <div className="w-20 h-20 bg-emerald-500/20 rounded-full flex items-center justify-center mx-auto mb-6">
            <CheckCircle size={40} className="text-emerald-400" />
          </div>
          <h1 className="text-2xl font-bold text-white mb-2">All Caught Up!</h1>
          <p className="text-slate-400">You have accepted all required policies.</p>
        </div>
      </div>
    );
  }

  const policyTypeIcons = {
    terms_of_service: FileText,
    privacy_policy: Shield,
    cookie_policy: Cookie,
    acceptable_use: Warning
  };

  const policyTypeLabels = {
    terms_of_service: 'Terms of Service',
    privacy_policy: 'Privacy Policy',
    cookie_policy: 'Cookie Policy',
    acceptable_use: 'Acceptable Use Policy'
  };

  const currentPending = pendingPolicies[currentPolicyIndex];
  const Icon = currentPolicy ? policyTypeIcons[currentPolicy.document_type] || FileText : FileText;

  return (
    <div className="min-h-screen bg-slate-900 flex flex-col">
      {/* Header */}
      <div className="bg-slate-800/50 border-b border-white/10 p-4">
        <div className="max-w-4xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-amber-500/20 rounded-lg">
              <Shield size={24} className="text-amber-400" />
            </div>
            <div>
              <h1 className="text-lg font-semibold text-white">Policy Acceptance Required</h1>
              <p className="text-sm text-slate-400">{pendingPolicies.length} policy(ies) need your attention</p>
            </div>
          </div>
          
          {/* Progress */}
          <div className="flex items-center gap-2">
            {pendingPolicies.map((_, idx) => (
              <div
                key={idx}
                className={`w-3 h-3 rounded-full transition-colors ${
                  idx <= currentPolicyIndex ? 'bg-amber-500' : 'bg-slate-600'
                }`}
              />
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto">
        <div className="max-w-4xl mx-auto p-6">
          {currentPolicy && (
            <div className="bg-slate-800/50 border border-white/10 rounded-2xl overflow-hidden">
              {/* Policy Header */}
              <div className="p-6 border-b border-white/10">
                <div className="flex items-center gap-3 mb-2">
                  <Icon size={28} className="text-amber-400" />
                  <h2 className="text-xl font-semibold text-white">{currentPolicy.title}</h2>
                </div>
                <div className="flex items-center gap-4 text-sm text-slate-400">
                  <span className="flex items-center gap-1">
                    <Clock size={14} />
                    Version {currentPolicy.version}
                  </span>
                  {currentPolicy.effective_date && (
                    <span>Effective: {new Date(currentPolicy.effective_date).toLocaleDateString()}</span>
                  )}
                </div>
                
                {currentPending?.changelog && (
                  <div className="mt-4 p-3 bg-amber-500/10 border border-amber-500/20 rounded-lg">
                    <h4 className="text-sm font-medium text-amber-400 mb-1">What's New</h4>
                    <p className="text-sm text-slate-300">{currentPending.changelog}</p>
                  </div>
                )}
              </div>

              {/* Policy Content */}
              <div className="relative">
                {/* Scroll Progress Bar */}
                <div className="sticky top-0 z-10 bg-slate-800 border-b border-white/10 px-6 py-2">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="text-slate-400 flex items-center gap-1">
                      <Scroll size={12} />
                      Scroll to read
                    </span>
                    <span className={`font-medium ${canAccept ? 'text-emerald-400' : 'text-amber-400'}`}>
                      {canAccept ? '✓ Ready to accept' : `${Math.round(scrollProgress)}%`}
                    </span>
                  </div>
                  <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
                    <div 
                      className={`h-full transition-all duration-200 ${canAccept ? 'bg-emerald-500' : 'bg-amber-500'}`}
                      style={{ width: `${scrollProgress}%` }}
                    />
                  </div>
                  {isManipulationDetected && (
                    <div className="mt-2 p-2 bg-red-500/20 border border-red-500/30 rounded text-xs text-red-400 flex items-center gap-2">
                      <Lock size={12} />
                      Unusual scrolling detected. Please scroll manually to continue.
                    </div>
                  )}
                </div>
                
                {/* Policy Content Area */}
                <div 
                  ref={contentRef}
                  onScroll={handleScroll}
                  className="p-6 max-h-[400px] overflow-y-auto"
                  style={{ scrollBehavior: 'auto' }}
                >
                  <div 
                    className="prose prose-invert max-w-none"
                    dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(currentPolicy.content) }}
                  />
                </div>
                
                {/* Bottom indicator */}
                {!canAccept && !isManipulationDetected && (
                  <div className="px-6 py-3 bg-slate-800 border-t border-white/10 text-center">
                    <p className="text-sm text-slate-400">
                      {!hasScrolledToEnd 
                        ? '↓ Scroll to the bottom to enable acceptance'
                        : `Please wait ${Math.ceil((MIN_SCROLL_TIME - (Date.now() - scrollTimeAtBottom))/1000)}s more...`
                      }
                    </p>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Footer */}
      <div className="bg-slate-800/50 border-t border-white/10 p-4">
        <div className="max-w-4xl mx-auto">
          {/* Reading Progress */}
          <div className="mb-4 flex items-center justify-between text-xs text-slate-400">
            <div className="flex items-center gap-4">
              <span className="flex items-center gap-1">
                <Clock size={12} />
                Time: {Math.floor(readingTime / 1000)}s / {estimatedReadTime}s
              </span>
              <span className="flex items-center gap-1">
                <Mouse size={12} />
                Movements: {mouseMovements}
              </span>
              {!isWindowFocused && (
                <span className="text-red-400 flex items-center gap-1">
                  <Eye size={12} />
                  Window not focused
                </span>
              )}
            </div>
          </div>
          
          {/* Consent Checkbox */}
          <div className="mb-4 flex items-start gap-3 p-3 bg-slate-900/50 rounded-lg border border-white/10">
            <input
              type="checkbox"
              id="consent-checkbox"
              checked={hasGivenConsent}
              onChange={(e) => setHasGivenConsent(e.target.checked)}
              className="mt-1 w-5 h-5 rounded border-white/20 bg-slate-900 text-amber-500 focus:ring-amber-500"
            />
            <label htmlFor="consent-checkbox" className="text-sm text-slate-300 cursor-pointer">
              I have read and understand the {currentPolicy?.title || 'policy'} and agree to be bound by its terms. 
              I acknowledge that this constitutes a legally binding agreement.
            </label>
          </div>
          
          {/* Navigation and Accept */}
          <div className="flex items-center justify-between">
            <button
              onClick={() => {
                if (currentPolicyIndex > 0) {
                  const prevIndex = currentPolicyIndex - 1;
                  setCurrentPolicyIndex(prevIndex);
                  loadPolicyContent(pendingPolicies[prevIndex].document_id);
                }
              }}
              disabled={currentPolicyIndex === 0}
              className="px-4 py-2 text-slate-400 hover:text-white disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
            >
              <CaretLeft size={18} />
              Previous
            </button>

            <div className="flex items-center gap-3">
              {currentPolicyIndex < pendingPolicies.length - 1 ? (
                <>
                  <button
                    onClick={() => {
                      const nextIndex = currentPolicyIndex + 1;
                      setCurrentPolicyIndex(nextIndex);
                      loadPolicyContent(pendingPolicies[nextIndex].document_id);
                    }}
                    className="px-4 py-2 text-slate-400 hover:text-white flex items-center gap-2"
                  >
                    Skip for now
                    <CaretRight size={18} />
                  </button>
                  <button
                    onClick={() => setShowConfirmModal(true)}
                    disabled={!canAccept || accepting || isManipulationDetected}
                    className="px-6 py-3 bg-amber-500 hover:bg-amber-600 text-slate-900 font-medium rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                  >
                    <CheckCircle size={18} />
                    {accepting ? 'Accepting...' : 'Accept'}
                  </button>
                </>
              ) : (
                <>
                  {pendingPolicies.length > 1 && (
                    <button
                      onClick={() => setShowConfirmModal(true)}
                      disabled={!canAccept || accepting || isManipulationDetected}
                      className="px-4 py-2 text-amber-400 hover:text-amber-300 disabled:opacity-50"
                    >
                      Accept all at once
                    </button>
                  )}
                  <button
                    onClick={() => setShowConfirmModal(true)}
                    disabled={!canAccept || accepting || isManipulationDetected}
                    className="px-6 py-3 bg-amber-500 hover:bg-amber-600 text-slate-900 font-medium rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                  >
                    <CheckCircle size={18} />
                    {accepting ? 'Accepting...' : 'Accept & Continue'}
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Confirmation Modal */}
      {showConfirmModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
          <div className="w-full max-w-md bg-slate-800 rounded-2xl border border-white/10 shadow-2xl">
            <div className="p-6">
              <div className="flex items-center justify-center mb-4">
                <div className="w-16 h-16 bg-amber-500/20 rounded-full flex items-center justify-center">
                  <Shield size={32} className="text-amber-400" />
                </div>
              </div>
              <h3 className="text-xl font-semibold text-white text-center mb-2">
                Confirm Policy Acceptance
              </h3>
              <p className="text-slate-400 text-center mb-6">
                By clicking "I Accept", you acknowledge that you have read, understood, and agree to be bound by the {currentPolicy?.title || 'policy'}.
              </p>
              
              <div className="space-y-3 mb-6">
                <div className="flex items-center gap-2 text-sm text-slate-300">
                  <CheckCircle size={16} className="text-emerald-400" />
                  I have read the entire document
                </div>
                <div className="flex items-center gap-2 text-sm text-slate-300">
                  <CheckCircle size={16} className="text-emerald-400" />
                  I understand this creates a legally binding agreement
                </div>
                <div className="flex items-center gap-2 text-sm text-slate-300">
                  <CheckCircle size={16} className="text-emerald-400" />
                  I agree to the terms and conditions
                </div>
              </div>
              
              <div className="flex gap-3">
                <button
                  onClick={() => setShowConfirmModal(false)}
                  className="flex-1 px-4 py-3 border border-white/20 text-slate-300 rounded-lg hover:bg-white/5 transition-colors"
                >
                  Go Back
                </button>
                <button
                  onClick={() => {
                    setShowConfirmModal(false);
                    handleAccept();
                  }}
                  className="flex-1 px-4 py-3 bg-amber-500 hover:bg-amber-600 text-slate-900 font-medium rounded-lg transition-colors"
                >
                  I Accept
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// Simple component to display policies publicly (non-acceptance)
export function PolicyViewerPage({ documentType }) {
  const { t } = useTranslation();
  const [policy, setPolicy] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadPolicy();
  }, [documentType]);

  const loadPolicy = async () => {
    try {
      const response = await api.get(`/compliance/public/${documentType}`);
      setPolicy(response.data);
    } catch (err) {
      setError('Policy not found');
    }
    setLoading(false);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-amber-500" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <div className="text-center">
          <Warning size={48} className="mx-auto mb-4 text-slate-400" />
          <p className="text-slate-400">{error}</p>
        </div>
      </div>
    );
  }

  const policyTypeLabels = {
    terms_of_service: 'Terms of Service',
    privacy_policy: 'Privacy Policy',
    cookie_policy: 'Cookie Policy',
    acceptable_use: 'Acceptable Use Policy'
  };

  const policyTypeIcons = {
    terms_of_service: FileText,
    privacy_policy: Shield,
    cookie_policy: Cookie,
    acceptable_use: Warning
  };

  const Icon = policyTypeIcons[documentType] || FileText;

  return (
    <div className="min-h-screen bg-slate-950" data-testid={`policy-page-${documentType}`}>
      {/* Header Bar */}
      <div className="sticky top-0 z-10 bg-slate-900/95 backdrop-blur-xl border-b border-white/8">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-amber-500/15 rounded-xl border border-amber-500/20">
              <Icon size={20} className="text-amber-400" weight="duotone" />
            </div>
            <div>
              <h1 className="text-lg font-semibold text-white">{policy?.title || policyTypeLabels[documentType]}</h1>
              <div className="flex items-center gap-3 text-xs text-slate-500">
                <span className="flex items-center gap-1"><Clock size={12} /> Version {policy?.version}</span>
                <span>Last updated: {policy?.updated_at ? new Date(policy.updated_at).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' }) : 'N/A'}</span>
              </div>
            </div>
          </div>
          <a
            href="/"
            className="text-sm text-slate-400 hover:text-white transition-colors flex items-center gap-1"
          >
            <Globe size={14} />
            Back to GCN
          </a>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-4xl mx-auto px-6 py-8">
        <div className="bg-slate-900/50 border border-white/8 rounded-2xl overflow-hidden">
          <div className="p-8 sm:p-10">
            <div className="policy-content">
              <div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(policy?.content) }} />
            </div>
          </div>
        </div>

        {/* Footer nav */}
        <div className="mt-8 flex flex-wrap items-center justify-center gap-4 text-sm">
          {[
            { type: 'terms_of_service', label: 'Terms of Service', path: '/terms' },
            { type: 'privacy_policy', label: 'Privacy Policy', path: '/privacy' },
            { type: 'cookie_policy', label: 'Cookie Policy', path: '/cookies' },
            { type: 'acceptable_use', label: 'Acceptable Use', path: '/acceptable-use' },
          ].map(link => (
            <a
              key={link.type}
              href={link.path}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                link.type === documentType
                  ? 'bg-amber-500/15 text-amber-400 border border-amber-500/25'
                  : 'text-slate-500 hover:text-slate-300 hover:bg-white/5'
              }`}
            >
              {link.label}
            </a>
          ))}
        </div>

        <p className="text-center text-xs text-slate-600 mt-6">
          &copy; {new Date().getFullYear()} Global Council of Nations. All rights reserved.
        </p>
      </div>

      <style>{`
        .policy-content h2 {
          font-size: 1.25rem;
          font-weight: 600;
          color: #f1f5f9;
          margin-top: 2rem;
          margin-bottom: 0.75rem;
          padding-bottom: 0.5rem;
          border-bottom: 1px solid rgba(255,255,255,0.06);
        }
        .policy-content h2:first-child {
          margin-top: 0;
        }
        .policy-content h3 {
          font-size: 1rem;
          font-weight: 600;
          color: #e2e8f0;
          margin-top: 1.5rem;
          margin-bottom: 0.5rem;
        }
        .policy-content p {
          color: #94a3b8;
          font-size: 0.9375rem;
          line-height: 1.75;
          margin-bottom: 0.75rem;
        }
        .policy-content ul {
          list-style: none;
          padding-left: 0;
          margin-bottom: 1rem;
        }
        .policy-content ul li {
          color: #94a3b8;
          font-size: 0.9375rem;
          line-height: 1.75;
          padding-left: 1.25rem;
          position: relative;
          margin-bottom: 0.375rem;
        }
        .policy-content ul li::before {
          content: '';
          position: absolute;
          left: 0;
          top: 0.65em;
          width: 5px;
          height: 5px;
          border-radius: 50%;
          background: #d4af37;
          opacity: 0.6;
        }
        .policy-content strong {
          color: #e2e8f0;
          font-weight: 600;
        }
        .policy-content a {
          color: #d4af37;
          text-decoration: underline;
          text-underline-offset: 2px;
        }
        .policy-content a:hover {
          color: #fbbf24;
        }
      `}</style>
    </div>
  );
}

// Component to check compliance status and show pending count
export function ComplianceStatusWidget() {
  const { t } = useTranslation();
  const [pendingCount, setPendingCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [showAcceptance, setShowAcceptance] = useState(false);

  useEffect(() => {
    checkCompliance();
  }, []);

  const checkCompliance = async () => {
    try {
      const response = await api.get('/compliance/pending');
      setPendingCount(response.data?.length || 0);
    } catch (error) {
      console.error('Failed to check compliance:', error);
    }
    setLoading(false);
  };

  if (loading || pendingCount === 0) return null;

  return (
    <>
      <button
        onClick={() => setShowAcceptance(true)}
        className="fixed bottom-4 right-4 z-50 px-4 py-3 bg-amber-500 hover:bg-amber-600 text-slate-900 font-medium rounded-full shadow-lg flex items-center gap-2 animate-pulse"
      >
        <Shield size={18} />
        Accept Policies ({pendingCount})
      </button>

      {showAcceptance && (
        <div className="fixed inset-0 z-50">
          <PolicyAcceptancePage onComplete={() => setShowAcceptance(false)} />
        </div>
      )}
    </>
  );
}