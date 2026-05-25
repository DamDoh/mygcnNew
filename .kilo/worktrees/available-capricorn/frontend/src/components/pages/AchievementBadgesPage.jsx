import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Navigation } from '../common/Navigation';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { toast } from 'sonner';
import {
  ArrowLeft,
  Trophy,
  Medal,
  Star,
  Lightning,
  Crown,
  Users,
  Lightbulb,
  CalendarCheck,
  Handshake,
  Rocket,
  Target,
  Fire,
  Heart,
  Shield,
  Certificate,
  Sparkle,
  Lock
} from '@phosphor-icons/react';
import api from '../../lib/api';

// Badge definitions with metadata
const BADGE_DEFINITIONS = {
  // Referral badges
  'Connector': {
    nameKey: 'badges.connector',
    icon: Users,
    color: 'from-blue-500 to-blue-600',
    bgColor: 'bg-blue-100',
    textColor: 'text-blue-700',
    descriptionKey: 'badges.invited3Leaders',
    description: 'Invited 3 leaders to GCN',
    category: 'Referral',
    rarity: 'Common'
  },
  'Ambassador': {
    nameKey: 'badges.ambassador',
    icon: Star,
    color: 'from-purple-500 to-purple-600',
    bgColor: 'bg-purple-100',
    textColor: 'text-purple-700',
    descriptionKey: 'badges.invited10Leaders',
    description: 'Invited 10 leaders to GCN',
    category: 'Referral',
    rarity: 'Uncommon'
  },
  'Champion': {
    nameKey: 'badges.champion',
    icon: Medal,
    color: 'from-amber-500 to-amber-600',
    bgColor: 'bg-amber-100',
    textColor: 'text-amber-700',
    descriptionKey: 'badges.invited25Leaders',
    description: 'Invited 25 leaders to GCN',
    category: 'Referral',
    rarity: 'Rare'
  },
  'Luminary': {
    nameKey: 'badges.luminary',
    icon: Lightning,
    color: 'from-orange-500 to-orange-600',
    bgColor: 'bg-orange-100',
    textColor: 'text-orange-700',
    descriptionKey: 'badges.invited50Leaders',
    description: 'Invited 50 leaders to GCN',
    category: 'Referral',
    rarity: 'Epic'
  },
  'Founding Circle': {
    nameKey: 'badges.foundingCircle',
    icon: Crown,
    color: 'from-red-500 to-red-600',
    bgColor: 'bg-red-100',
    textColor: 'text-red-700',
    descriptionKey: 'badges.invited100Leaders',
    description: 'Invited 100 leaders to GCN',
    category: 'Referral',
    rarity: 'Legendary'
  },
  
  // Solution badges
  'First Solution': {
    nameKey: 'badges.firstSolution',
    icon: Lightbulb,
    color: 'from-green-500 to-green-600',
    bgColor: 'bg-green-100',
    textColor: 'text-green-700',
    descriptionKey: 'badges.firstSolutionDesc',
    description: 'Contributed to your first Living Solution',
    category: 'Solutions',
    rarity: 'Common'
  },
  'Problem Solver': {
    nameKey: 'badges.problemSolver',
    icon: Target,
    color: 'from-teal-500 to-teal-600',
    bgColor: 'bg-teal-100',
    textColor: 'text-teal-700',
    descriptionKey: 'badges.problemSolverDesc',
    description: 'Contributed to 5 Living Solutions',
    category: 'Solutions',
    rarity: 'Uncommon'
  },
  'Visionary': {
    icon: Rocket,
    color: 'from-indigo-500 to-indigo-600',
    bgColor: 'bg-indigo-100',
    textColor: 'text-indigo-700',
    description: 'Contributed to 10 Living Solutions',
    category: 'Solutions',
    rarity: 'Rare'
  },
  
  // Network badges
  'Networker': {
    icon: Handshake,
    color: 'from-cyan-500 to-cyan-600',
    bgColor: 'bg-cyan-100',
    textColor: 'text-cyan-700',
    description: 'Connected with 10 leaders',
    category: 'Network',
    rarity: 'Common'
  },
  'Bridge Builder': {
    icon: Users,
    color: 'from-sky-500 to-sky-600',
    bgColor: 'bg-sky-100',
    textColor: 'text-sky-700',
    description: 'Connected with 50 leaders',
    category: 'Network',
    rarity: 'Uncommon'
  },
  'Global Connector': {
    icon: Shield,
    color: 'from-violet-500 to-violet-600',
    bgColor: 'bg-violet-100',
    textColor: 'text-violet-700',
    description: 'Connected with 100 leaders',
    category: 'Network',
    rarity: 'Rare'
  },
  
  // Event badges
  'Summit Attendee': {
    icon: CalendarCheck,
    color: 'from-pink-500 to-pink-600',
    bgColor: 'bg-pink-100',
    textColor: 'text-pink-700',
    description: 'Attended your first GCN event',
    category: 'Events',
    rarity: 'Common'
  },
  'Event Regular': {
    icon: Fire,
    color: 'from-rose-500 to-rose-600',
    bgColor: 'bg-rose-100',
    textColor: 'text-rose-700',
    description: 'Attended 5 GCN events',
    category: 'Events',
    rarity: 'Uncommon'
  },
  
  // Special badges
  'Early Adopter': {
    icon: Sparkle,
    color: 'from-yellow-400 to-amber-500',
    bgColor: 'bg-yellow-100',
    textColor: 'text-yellow-700',
    description: 'Joined GCN in its founding year',
    category: 'Special',
    rarity: 'Legendary'
  },
  'Philanthropist': {
    icon: Heart,
    color: 'from-red-400 to-pink-500',
    bgColor: 'bg-red-100',
    textColor: 'text-red-700',
    description: 'Supported multiple global causes',
    category: 'Special',
    rarity: 'Epic'
  },
};

const RARITY_COLORS = {
  'Common': 'border-slate-300 bg-slate-50',
  'Uncommon': 'border-green-300 bg-green-50',
  'Rare': 'border-blue-300 bg-blue-50',
  'Epic': 'border-purple-300 bg-purple-50',
  'Legendary': 'border-amber-400 bg-amber-50'
};

const RARITY_TEXT = {
  'Common': 'text-slate-600',
  'Uncommon': 'text-green-600',
  'Rare': 'text-blue-600',
  'Epic': 'text-purple-600',
  'Legendary': 'text-amber-600'
};

const BadgeCard = ({ name, definition, earned = false, earnedAt = null }) => {
  const { t } = useTranslation();
  const Icon = definition.icon;
  const badgeName = definition.nameKey ? t(definition.nameKey, name) : name;
  const badgeDesc = definition.descriptionKey ? t(definition.descriptionKey) : definition.description;
  
  return (
    <div 
      className={`relative p-4 rounded-xl border-2 transition-all ${
        earned 
          ? `${RARITY_COLORS[definition.rarity]} hover:shadow-lg` 
          : 'border-slate-200 bg-slate-50 opacity-60'
      }`}
    >
      {/* Rarity indicator */}
      <div className="absolute top-2 right-2">
        <span className={`text-xs font-medium ${RARITY_TEXT[definition.rarity]}`}>
          {definition.rarity}
        </span>
      </div>
      
      {/* Badge icon */}
      <div className={`w-16 h-16 mx-auto rounded-full bg-gradient-to-br ${definition.color} flex items-center justify-center shadow-lg ${!earned && 'grayscale'}`}>
        {earned ? (
          <Icon size={32} weight="fill" className="text-white" />
        ) : (
          <Lock size={24} className="text-white/70" />
        )}
      </div>
      
      {/* Badge info */}
      <div className="mt-4 text-center">
        <h3 className={`font-semibold ${earned ? 'text-slate-900' : 'text-slate-500'}`}>
          {badgeName}
        </h3>
        <p className="text-xs text-slate-500 mt-1">
          {badgeDesc}
        </p>
        <Badge className={`mt-2 ${definition.bgColor} ${definition.textColor} text-xs`}>
          {definition.category}
        </Badge>
        
        {earned && earnedAt && (
          <p className="text-xs text-slate-400 mt-2">
            Earned {new Date(earnedAt).toLocaleDateString()}
          </p>
        )}
      </div>
    </div>
  );
};

const AchievementBadgesPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAuth();
  
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [earnedBadges, setEarnedBadges] = useState([]);
  const [loading, setLoading] = useState(true);

  const categories = ['All', 'Referral', 'Solutions', 'Network', 'Events', 'Special'];

  useEffect(() => {
    // Get earned badges from user data
    if (user?.gamification?.badges) {
      setEarnedBadges(user.gamification.badges);
    }
    setLoading(false);
  }, [user]);

  const filteredBadges = Object.entries(BADGE_DEFINITIONS).filter(([name, def]) => 
    selectedCategory === 'All' || def.category === selectedCategory
  );

  const earnedCount = filteredBadges.filter(([name]) => earnedBadges.includes(name)).length;
  const totalCount = filteredBadges.length;

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Navigation />
        <div className="flex items-center justify-center h-[60vh]">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[var(--gcn-brand-primary)]" />
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Navigation />
      
      <main className="max-w-6xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-4"
          >
            <ArrowLeft size={20} />
            <span>{t('common.back')}</span>
          </button>
          
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-serif font-bold text-slate-900 flex items-center gap-3">
                <Trophy size={28} className="text-[#D4AF37]" />
                {t('achievements.title')}
              </h1>
              <p className="text-slate-600 mt-1">
                {t('achievements.subtitle')}
              </p>
            </div>
            
            <div className="text-right">
              <p className="text-3xl font-bold text-[var(--gcn-brand-primary)]">
                {earnedBadges.length}
              </p>
              <p className="text-sm text-slate-500">{t('achievements.badgesEarned')}</p>
            </div>
          </div>
        </div>

        {/* Progress */}
        <div className="gcn-card p-6 mb-6">
          <div className="flex items-center justify-between mb-3">
            <span className="font-medium text-slate-900">{t('achievements.collectionProgress')}</span>
            <span className="text-sm text-slate-500">
              {earnedCount} / {totalCount} {t('achievements.badges')}
            </span>
          </div>
          <div className="h-3 bg-slate-100 rounded-full overflow-hidden">
            <div 
              className="h-full bg-gradient-to-r from-[var(--gcn-brand-primary)] to-[#D4AF37] rounded-full transition-all duration-500"
              style={{ width: `${(earnedCount / totalCount) * 100}%` }}
            />
          </div>
        </div>

        {/* Category Filter */}
        <div className="flex flex-wrap gap-2 mb-6">
          {categories.map((category) => (
            <Button
              key={category}
              variant={selectedCategory === category ? 'default' : 'outline'}
              size="sm"
              onClick={() => setSelectedCategory(category)}
              className={selectedCategory === category ? 'bg-[var(--gcn-brand-primary)]' : ''}
            >
              {category}
            </Button>
          ))}
        </div>

        {/* Badges Grid */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {filteredBadges.map(([name, definition]) => (
            <BadgeCard
              key={name}
              name={name}
              definition={definition}
              earned={earnedBadges.includes(name)}
            />
          ))}
        </div>

        {/* Legend */}
        <div className="mt-8 gcn-card p-6">
          <h3 className="font-semibold text-slate-900 mb-4">Rarity Levels</h3>
          <div className="flex flex-wrap gap-4">
            {Object.entries(RARITY_COLORS).map(([rarity, color]) => (
              <div key={rarity} className="flex items-center gap-2">
                <div className={`w-4 h-4 rounded border-2 ${color}`} />
                <span className={`text-sm ${RARITY_TEXT[rarity]}`}>{rarity}</span>
              </div>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
};

export default AchievementBadgesPage;
