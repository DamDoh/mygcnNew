import React from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { useAuth } from '../../context/AuthContext';
import { onboardingAPI } from '../../lib/api';
import { Button } from '../ui/button';
import { toast } from 'sonner';
import {
  User,
  Lightning,
  Users,
  Sword,
  UsersThree,
  Calendar,
  ChartLineUp,
  ArrowRight,
  Check
} from '@phosphor-icons/react';

const OnboardingPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user, updateUser } = useAuth();
  const [status, setStatus] = React.useState(null);
  const [loading, setLoading] = React.useState(true);
  const [advancing, setAdvancing] = React.useState(false);

  React.useEffect(() => {
    fetchOnboardingStatus();
  }, []);

  const fetchOnboardingStatus = async () => {
    try {
      const response = await onboardingAPI.getStatus();
      setStatus(response.data);
    } catch (error) {
      console.error('Failed to fetch onboarding status:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAdvance = async () => {
    setAdvancing(true);
    try {
      const response = await onboardingAPI.advance();
      if (response.data.new_day > 7 || response.data.new_day === status?.current_day) {
        toast.success(t('toast.onboarding_complete_welcome_to_gcn'));
        navigate('/feed');
      } else {
        setStatus({ ...status, current_day: response.data.new_day });
        toast.success(t('toast.progress_saved_10_points_earned'));
      }
    } catch (error) {
      toast.error(t('toast.failed_to_advance_onboarding'));
    } finally {
      setAdvancing(false);
    }
  };

  const handleSkip = () => {
    navigate('/feed');
  };

  const steps = [
    { day: 1, title: 'Complete Your Profile', icon: User, action: '/settings', description: 'Add your headline, bio, and photo' },
    { day: 2, title: 'AI Briefing', icon: Lightning, action: '/pulse', description: 'Get your personalized pulse on global issues' },
    { day: 3, title: 'First Connection', icon: Users, action: '/network', description: 'Connect with a leader from another sector' },
    { day: 4, title: 'Join a Council Room', icon: UsersThree, action: '/council-rooms', description: 'Collaborate on global challenges' },
    { day: 5, title: 'Shadow Cabinet', icon: UsersThree, action: '/network', description: 'Find a mentor or mentee' },
    { day: 6, title: 'Your First Event', icon: Calendar, action: '/events', description: 'RSVP to an upcoming gathering' },
    { day: 7, title: 'Legacy Dashboard', icon: ChartLineUp, action: `/profile/${user?.id}`, description: 'See your initial impact metrics' }
  ];

  const currentStep = steps.find(s => s.day === status?.current_day) || steps[0];
  const Icon = currentStep.icon;

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--gcn-bg-base)]">
        <div className="animate-pulse text-slate-400">Loading your journey...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)] flex flex-col" data-testid="onboarding-page">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-11 h-11 bg-[var(--gcn-brand-primary)] rounded flex items-center justify-center">
              <span className="text-white font-bold text-2xl font-serif">G</span>
            </div>
            <span className="text-xl font-semibold text-slate-900 tracking-tight">GCN</span>
          </div>
          <Button variant="ghost" onClick={handleSkip} data-testid="skip-onboarding">
            <ArrowRight size={18} className="mr-2" />
            Skip for now
          </Button>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 flex items-center justify-center p-6">
        <div className="max-w-2xl w-full">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-center mb-12"
          >
            <span className="text-sm font-mono text-[var(--gcn-gold-accent)] uppercase tracking-[0.2em]">
              7-Day Onboarding Journey
            </span>
            <h1 className="mt-3 text-4xl font-serif font-bold text-slate-900">
              Welcome, {user?.full_name?.split(' ')[0]}
            </h1>
            <p className="mt-2 text-lg text-slate-600">
              Complete daily quests to unlock the full power of GCN
            </p>
          </motion.div>

          {/* Progress */}
          <div className="flex justify-center gap-2 mb-12">
            {steps.map((step) => (
              <div 
                key={step.day}
                className={`w-10 h-10 rounded-full flex items-center justify-center font-mono font-bold transition-all ${
                  step.day < (status?.current_day || 1)
                    ? 'bg-[var(--gcn-brand-primary)] text-white'
                    : step.day === (status?.current_day || 1)
                    ? 'bg-[var(--gcn-gold-accent)] text-slate-900 scale-110'
                    : 'bg-slate-200 text-slate-400'
                }`}
              >
                {step.day < (status?.current_day || 1) ? (
                  <Check size={18} weight="bold" />
                ) : (
                  step.day
                )}
              </div>
            ))}
          </div>

          {/* Current Task */}
          <motion.div
            key={status?.current_day}
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="gcn-card p-8"
          >
            <div className="text-center">
              <div className="w-20 h-20 mx-auto bg-amber-100 rounded-full flex items-center justify-center mb-6">
                <Icon size={40} weight="duotone" className="text-amber-600" />
              </div>
              
              <span className="text-sm font-mono text-slate-500 uppercase">Day {status?.current_day || 1}</span>
              <h2 className="mt-2 text-2xl font-serif font-bold text-slate-900">
                {currentStep.title}
              </h2>
              <p className="mt-2 text-slate-600">
                {currentStep.description}
              </p>
              
              <div className="mt-8 flex flex-col sm:flex-row gap-3 justify-center">
                <Button 
                  className="btn-gold text-base px-8 py-3"
                  onClick={() => navigate(currentStep.action)}
                  data-testid="start-task-btn"
                >
                  Start Task
                  <ArrowRight size={18} className="ml-2" />
                </Button>
                <Button 
                  variant="outline"
                  className="text-base px-8 py-3"
                  onClick={handleAdvance}
                  disabled={advancing}
                  data-testid="mark-complete-btn"
                >
                  {advancing ? 'Saving...' : 'Mark as Complete'}
                  <Check size={18} className="ml-2" />
                </Button>
              </div>
            </div>
          </motion.div>

          {/* Steps List */}
          <div className="mt-12">
            <h3 className="text-sm font-semibold text-slate-700 mb-4">Your Journey</h3>
            <div className="space-y-4">
              {steps.map((step) => {
                const StepIcon = step.icon;
                const isCompleted = step.day < (status?.current_day || 1);
                const isCurrent = step.day === (status?.current_day || 1);
                
                return (
                  <div 
                    key={step.day}
                    className={`onboarding-step ${isCurrent ? 'opacity-100' : isCompleted ? 'opacity-60' : 'opacity-40'}`}
                  >
                    <div className={`onboarding-step-marker ${
                      isCompleted ? 'completed' : isCurrent ? 'current' : 'pending'
                    }`}>
                      {isCompleted ? <Check size={16} weight="bold" /> : step.day}
                    </div>
                    <div>
                      <p className={`font-medium ${isCurrent ? 'text-slate-900' : 'text-slate-600'}`}>
                        {step.title}
                      </p>
                      <p className="text-sm text-slate-500">{step.description}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default OnboardingPage;
