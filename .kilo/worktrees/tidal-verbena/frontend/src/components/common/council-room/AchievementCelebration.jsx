import React, { useState, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';
import AchievementBadge from './AchievementBadge';
import { Button } from '@/components/ui/button';
import { Trophy, X, Confetti } from '@phosphor-icons/react';

const AchievementCelebration = ({ achievements = [], onClose, duration = 5000 }) => {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isVisible, setIsVisible] = useState(true);

  useEffect(() => {
    if (achievements.length === 0) return;

    // Auto-advance through achievements
    const interval = setInterval(() => {
      if (currentIndex < achievements.length - 1) {
        setCurrentIndex(prev => prev + 1);
      } else {
        // Close after showing all
        setTimeout(() => {
          setIsVisible(false);
          onClose?.();
        }, 2000);
        clearInterval(interval);
      }
    }, duration);

    return () => clearInterval(interval);
  }, [achievements.length, currentIndex, duration, onClose]);

  if (achievements.length === 0) return null;

  const currentAchievement = achievements[currentIndex];
  const progress = currentAchievement?.target > 0 
    ? Math.min(100, Math.round((currentAchievement.progress / currentAchievement.target) * 100))
    : 100;

  // Create portal for modal
  return createPortal(
    <AnimatePresence>
      {isVisible && (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
          {/* Backdrop with blur */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="absolute inset-0 bg-black/60 backdrop-blur-sm"
            onClick={() => {
              setIsVisible(false);
              onClose?.();
            }}
          />

          {/* Confetti effect */}
          <div className="absolute inset-0 pointer-events-none">
            <Confetti className="w-full h-full opacity-30" />
          </div>

          {/* Celebration card */}
          <motion.div
            initial={{ scale: 0.5, opacity: 0, y: 50 }}
            animate={{ scale: 1, opacity: 1, y: 0 }}
            exit={{ scale: 0.5, opacity: 0, y: -50 }}
            transition={{ type: "spring", stiffness: 300, damping: 20 }}
            className="relative bg-white rounded-2xl shadow-2xl p-8 max-w-md w-full mx-4 text-center overflow-hidden"
          >
            {/* Background gradient */}
            <div className="absolute inset-0 bg-gradient-to-br from-yellow-50 via-orange-50 to-amber-50" />
            <div className="absolute top-0 left-0 right-0 h-24 bg-gradient-to-b from-yellow-400/20 to-transparent" />

            {/* Close button */}
            <button
              onClick={() => {
                setIsVisible(false);
                onClose?.();
              }}
              className="absolute top-4 right-4 text-slate-400 hover:text-slate-600 transition-colors"
            >
              <X size={24} />
            </button>

            {/* Content */}
            <div className="relative z-10">
              {/* Trophy icon */}
              <motion.div
                initial={{ rotate: -180, opacity: 0 }}
                animate={{ rotate: 0, opacity: 1 }}
                transition={{ delay: 0.2, type: "spring" }}
                className="w-20 h-20 mx-auto mb-4 bg-gradient-to-br from-yellow-400 to-orange-500 rounded-full flex items-center justify-center shadow-lg"
              >
                <Trophy size={40} className="text-white" />
              </motion.div>

              {/* Title */}
              <motion.h2
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="text-2xl font-bold text-slate-900 mb-2"
              >
                Achievement Unlocked!
              </motion.h2>

              {/* Achievement name */}
              <motion.div
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.4 }}
              >
                <div className="flex justify-center mb-4">
                  <AchievementBadge
                    achievement={currentAchievement}
                    size="xl"
                    showProgress={false}
                  />
                </div>
                <h3 className="text-xl font-semibold text-slate-800">
                  {currentAchievement?.name}
                </h3>
                <p className="text-slate-500 mt-1">
                  {currentAchievement?.description}
                </p>
              </motion.div>

              {/* Points and tier */}
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.5 }}
                className="flex items-center justify-center gap-4 mt-6"
              >
                <div className={`px-4 py-1 rounded-full text-sm font-medium ${
                  currentAchievement?.tier === 'gold' 
                    ? 'bg-yellow-100 text-yellow-800' 
                    : currentAchievement?.tier === 'silver'
                    ? 'bg-slate-100 text-slate-800'
                    : 'bg-amber-100 text-amber-800'
                }`}>
                  {currentAchievement?.tier?.toUpperCase()}
                </div>
                <div className="text-yellow-600 font-bold text-lg">
                  +{currentAchievement?.points || 0} pts
                </div>
              </motion.div>

              {/* Progress bar (if applicable) */}
              {currentAchievement?.target > 0 && !currentAchievement?.completed && (
                <motion.div
                  initial={{ opacity: 0, width: 0 }}
                  animate={{ opacity: 1, width: '100%' }}
                  transition={{ delay: 0.6 }}
                  className="mt-4"
                >
                  <div className="flex justify-between text-xs text-slate-500 mb-1">
                    <span>{t('common.progress')}</span>
                    <span>{currentAchievement?.progress}/{currentAchievement?.target}</span>
                  </div>
                  <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${progress}%` }}
                      transition={{ delay: 0.7, duration: 0.5 }}
                      className="h-full bg-gradient-to-r from-yellow-400 to-orange-500"
                    />
                  </div>
                </motion.div>
              )}

              {/* Progress indicator */}
              <div className="flex justify-center gap-1 mt-6">
                {achievements.map((_, idx) => (
                  <div
                    key={idx}
                    className={`w-2 h-2 rounded-full transition-colors ${
                      idx === currentIndex 
                        ? 'bg-yellow-500' 
                        : idx < currentIndex 
                        ? 'bg-green-500' 
                        : 'bg-slate-300'
                    }`}
                  />
                ))}
              </div>

              {achievements.length > 1 && (
                <p className="text-xs text-slate-400 mt-2">
                  {currentIndex + 1} of {achievements.length} achievements
                </p>
              )}
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>,
    document.body
  );
};

export default AchievementCelebration;