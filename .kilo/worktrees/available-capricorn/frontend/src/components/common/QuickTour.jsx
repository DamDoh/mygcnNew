import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import api from '../../lib/api';
import {
  House,
  Lightbulb,
  UsersThree,
  Scales,
  Sword,
  Lightning,
  Sparkle,
  ArrowRight,
  ArrowLeft,
  X,
  Trophy,
  Check,
  RocketLaunch
} from '@phosphor-icons/react';

const TOUR_STEPS = [
  {
    id: 'welcome',
    icon: RocketLaunch,
    color: 'from-amber-500 to-orange-600',
    accentColor: 'text-amber-400',
    bgPattern: 'radial-gradient(circle at 20% 80%, rgba(251,191,36,0.15) 0%, transparent 50%)',
  },
  {
    id: 'feed',
    icon: House,
    color: 'from-emerald-500 to-teal-600',
    accentColor: 'text-emerald-400',
    navHighlight: 'nav-feed',
    bgPattern: 'radial-gradient(circle at 80% 20%, rgba(16,185,129,0.15) 0%, transparent 50%)',
  },
  {
    id: 'solutions',
    icon: Lightbulb,
    color: 'from-blue-500 to-indigo-600',
    accentColor: 'text-blue-400',
    navHighlight: 'nav-solutions',
    bgPattern: 'radial-gradient(circle at 20% 50%, rgba(59,130,246,0.15) 0%, transparent 50%)',
  },
  {
    id: 'councilRooms',
    icon: UsersThree,
    color: 'from-violet-500 to-purple-600',
    accentColor: 'text-violet-400',
    navHighlight: 'nav-council rooms',
    bgPattern: 'radial-gradient(circle at 80% 80%, rgba(139,92,246,0.15) 0%, transparent 50%)',
  },
  {
    id: 'consensus',
    icon: Scales,
    color: 'from-cyan-500 to-blue-600',
    accentColor: 'text-cyan-400',
    bgPattern: 'radial-gradient(circle at 50% 20%, rgba(6,182,212,0.15) 0%, transparent 50%)',
  },
  {
    id: 'pulse',
    icon: Lightning,
    color: 'from-amber-500 to-yellow-600',
    accentColor: 'text-amber-400',
    bgPattern: 'radial-gradient(circle at 70% 30%, rgba(245,158,11,0.15) 0%, transparent 50%)',
  },
  {
    id: 'complete',
    icon: Sparkle,
    color: 'from-amber-500 to-orange-600',
    accentColor: 'text-amber-400',
    bgPattern: 'radial-gradient(circle at 50% 50%, rgba(251,191,36,0.2) 0%, transparent 60%)',
  },
];

const TOUR_CONTENT = null; // Content comes from i18n

export const QuickTour = () => {
  const { t } = useTranslation();
  const { user, updateUser } = useAuth();
  const navigate = useNavigate();
  const [isVisible, setIsVisible] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [isAnimating, setIsAnimating] = useState(false);
  const [tourChecked, setTourChecked] = useState(false);
  const containerRef = useRef(null);

  useEffect(() => {
    if (!user || tourChecked) return;

    const checkTourStatus = async () => {
      try {
        const res = await api.get('/gamification/tour-status');
        if (!res.data.tour_completed) {
          setTimeout(() => setIsVisible(true), 1500);
        }
      } catch {
        // If endpoint fails, don't block the user
      }
      setTourChecked(true);
    };

    checkTourStatus();
  }, [user, tourChecked]);

  const goNext = useCallback(() => {
    if (isAnimating) return;
    setIsAnimating(true);
    setTimeout(() => {
      setCurrentStep(prev => Math.min(prev + 1, TOUR_STEPS.length - 1));
      setIsAnimating(false);
    }, 300);
  }, [isAnimating]);

  const goPrev = useCallback(() => {
    if (isAnimating) return;
    setIsAnimating(true);
    setTimeout(() => {
      setCurrentStep(prev => Math.max(prev - 1, 0));
      setIsAnimating(false);
    }, 300);
  }, [isAnimating]);

  const completeTour = useCallback(async () => {
    try {
      await api.post('/gamification/tour-complete');
      updateUser({ tour_completed: true });
    } catch {
      // Silently handle
    }
    setIsVisible(false);
  }, [updateUser]);

  const dismissTour = useCallback(async () => {
    await completeTour();
  }, [completeTour]);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (!isVisible) return;
      if (e.key === 'ArrowRight' || e.key === 'Enter') {
        if (currentStep === TOUR_STEPS.length - 1) completeTour();
        else goNext();
      }
      if (e.key === 'ArrowLeft') goPrev();
      if (e.key === 'Escape') dismissTour();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isVisible, currentStep, goNext, goPrev, completeTour, dismissTour]);

  if (!isVisible) return null;

  const step = TOUR_STEPS[currentStep];
  const stepId = step.id;
  const StepIcon = step.icon;
  const isLast = currentStep === TOUR_STEPS.length - 1;
  const isFirst = currentStep === 0;
  const progress = ((currentStep + 1) / TOUR_STEPS.length) * 100;

  return (
    <div
      className="fixed inset-0 z-[9999] flex items-center justify-center"
      data-testid="quick-tour-overlay"
      ref={containerRef}
    >
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm"
        onClick={dismissTour}
      />

      {/* Tour Card */}
      <div
        className={`relative w-full max-w-lg mx-4 rounded-3xl overflow-hidden shadow-2xl transition-all duration-300 ${
          isAnimating ? 'opacity-0 scale-95' : 'opacity-100 scale-100'
        }`}
        style={{ background: step.bgPattern }}
        data-testid="quick-tour-card"
      >
        {/* Top gradient bar */}
        <div className={`h-1.5 bg-gradient-to-r ${step.color}`} />

        {/* Close button */}
        <button
          onClick={dismissTour}
          className="absolute top-4 right-4 p-2 rounded-full text-slate-400 hover:text-white hover:bg-white/10 transition-colors z-10"
          data-testid="quick-tour-close"
        >
          <X size={20} />
        </button>

        {/* Content */}
        <div className="bg-slate-900 px-8 pt-8 pb-6">
          {/* Step counter */}
          <div className="flex items-center gap-2 mb-6">
            {TOUR_STEPS.map((_, idx) => (
              <div
                key={idx}
                className={`h-1 rounded-full transition-all duration-500 ${
                  idx <= currentStep
                    ? `bg-gradient-to-r ${step.color} ${idx === currentStep ? 'flex-[2]' : 'flex-1'}`
                    : 'bg-slate-700 flex-1'
                }`}
              />
            ))}
          </div>

          {/* Icon */}
          <div className={`inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-br ${step.color} mb-5 shadow-lg`}>
            <StepIcon size={32} weight="duotone" className="text-white" />
          </div>

          {/* Text */}
          <p className={`text-sm font-semibold tracking-wide uppercase ${step.accentColor} mb-1`}>
            {t(`tour.${stepId}.subtitle`)}
          </p>
          <h2 className="text-2xl font-serif font-bold text-white mb-3 leading-tight">
            {t(`tour.${stepId}.title`)}
          </h2>
          <p className="text-slate-400 text-base leading-relaxed mb-8">
            {t(`tour.${stepId}.description`)}
          </p>

          {/* Feature highlights for specific steps */}
          {step.id === 'councilRooms' && (
            <div className="flex gap-3 mb-6">
              {(t('tour.councilRooms.features', { returnObjects: true }) || []).map(feat => (
                <span key={feat} className="px-3 py-1 rounded-full bg-violet-500/15 text-violet-300 text-xs font-medium border border-violet-500/20">
                  {feat}
                </span>
              ))}
            </div>
          )}

          {step.id === 'consensus' && (
            <div className="flex gap-3 mb-6">
              {(t('tour.consensus.features', { returnObjects: true }) || []).map(feat => (
                <span key={feat} className="px-3 py-1 rounded-full bg-cyan-500/15 text-cyan-300 text-xs font-medium border border-cyan-500/20">
                  {feat}
                </span>
              ))}
            </div>
          )}

          {step.id === 'complete' && (
            <div className="flex items-center gap-3 mb-6 p-3 rounded-xl bg-amber-500/10 border border-amber-500/20">
              <Trophy size={24} weight="fill" className="text-amber-400 flex-shrink-0" />
              <div>
                <p className="text-amber-300 text-sm font-semibold">{t('tour.tourComplete')}</p>
                <p className="text-amber-400/70 text-xs">{t('tour.pointsEarned')}</p>
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex items-center justify-between">
            <div>
              {!isFirst && (
                <button
                  onClick={goPrev}
                  className="flex items-center gap-1.5 text-slate-400 hover:text-white text-sm font-medium transition-colors"
                  data-testid="quick-tour-prev"
                >
                  <ArrowLeft size={16} />
                  {t('tour.back')}
                </button>
              )}
              {isFirst && (
                <button
                  onClick={dismissTour}
                  className="text-slate-500 hover:text-slate-300 text-sm transition-colors"
                  data-testid="quick-tour-skip"
                >
                  {t('tour.skipTour')}
                </button>
              )}
            </div>

            <button
              onClick={isLast ? completeTour : goNext}
              className={`flex items-center gap-2 px-6 py-2.5 rounded-full bg-gradient-to-r ${step.color} text-white font-semibold text-sm shadow-lg hover:shadow-xl transition-all hover:scale-[1.02] active:scale-[0.98]`}
              data-testid="quick-tour-next"
            >
              {isLast ? (
                <>
                  <Check size={18} weight="bold" />
                  {t(`tour.${stepId}.cta`)}
                </>
              ) : (
                <>
                  {t(`tour.${stepId}.cta`)}
                  <ArrowRight size={16} />
                </>
              )}
            </button>
          </div>
        </div>

        {/* Progress bar */}
        <div className="h-0.5 bg-slate-800">
          <div
            className={`h-full bg-gradient-to-r ${step.color} transition-all duration-500 ease-out`}
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>
    </div>
  );
};

export default QuickTour;
