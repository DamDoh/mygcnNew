import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import AchievementBadge from './AchievementBadge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import api from '../../../lib/api';
import { toast } from 'sonner';
import { Trophy, Medal, Crown, Funnel, Sparkle } from '@phosphor-icons/react';

const AchievementPanel = ({ userId, compact = false, showHeader = true }) => {
  const { t } = useTranslation();
  const [achievements, setAchievements] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all'); // all, completed, in_progress

  useEffect(() => {
    fetchAchievements();
  }, [userId]);

  const fetchAchievements = async () => {
    try {
      const response = await api.get('/engagement/achievements');
      setAchievements(response.data.achievements || []);
    } catch (error) {
      console.error('Failed to fetch achievements:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchCategories = async () => {
    try {
      const response = await api.get('/engagement/achievements/categories');
      setCategories(response.data.categories || []);
    } catch (error) {
      console.error('Failed to fetch categories:', error);
    }
  };

  const filteredAchievements = achievements.filter(a => {
    if (filter === 'completed') return a.completed;
    if (filter === 'in_progress') return !a.completed && a.progress > 0;
    return true;
  });

  const completedCount = achievements.filter(a => a.completed).length;
  const totalPoints = achievements
    .filter(a => a.completed)
    .reduce((sum, a) => sum + (a.points || 0), 0);

  const tierStats = {
    gold: achievements.filter(a => a.completed && a.tier === 'gold').length,
    silver: achievements.filter(a => a.completed && a.tier === 'silver').length,
    bronze: achievements.filter(a => a.completed && a.tier === 'bronze').length,
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="animate-spin w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  if (compact) {
    // Compact view - just show badges
    return (
      <div className="flex flex-wrap gap-2">
        {achievements
          .filter(a => a.completed)
          .slice(0, 6)
          .map(achievement => (
            <AchievementBadge
              key={achievement.id}
              achievement={achievement}
              size="sm"
              showProgress={false}
            />
          ))}
        {achievements.filter(a => a.completed).length > 6 && (
          <div className="w-8 h-8 rounded-full bg-slate-100 flex items-center justify-center text-xs text-slate-600">
            +{achievements.filter(a => a.completed).length - 6}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6">
      {showHeader && (
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-yellow-400 to-orange-500 rounded-lg flex items-center justify-center">
              <Trophy size={24} className="text-white" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-900">Achievements</h2>
              <p className="text-sm text-slate-500">
                {completedCount} of {achievements.length} unlocked • {totalPoints} points
              </p>
            </div>
          </div>

          {/* Tier stats */}
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1 text-yellow-600">
              <Crown size={16} />
              <span className="text-sm font-medium">{tierStats.gold}</span>
            </div>
            <div className="flex items-center gap-1 text-slate-500">
              <Medal size={16} />
              <span className="text-sm font-medium">{tierStats.silver}</span>
            </div>
            <div className="flex items-center gap-1 text-amber-600">
              <Medal size={16} />
              <span className="text-sm font-medium">{tierStats.bronze}</span>
            </div>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="flex items-center gap-2 mb-4">
        <Funnel size={16} className="text-slate-400" />
        <Button
          size="sm"
          variant={filter === 'all' ? 'default' : 'ghost'}
          onClick={() => setFilter('all')}
          className="text-xs"
        >
          All ({achievements.length})
        </Button>
        <Button
          size="sm"
          variant={filter === 'completed' ? 'default' : 'ghost'}
          onClick={() => setFilter('completed')}
          className="text-xs"
        >
          <Sparkle size={14} className="mr-1" />
          Unlocked ({completedCount})
        </Button>
        <Button
          size="sm"
          variant={filter === 'in_progress' ? 'default' : 'ghost'}
          onClick={() => setFilter('in_progress')}
          className="text-xs"
        >
          In Progress ({achievements.filter(a => !a.completed && a.progress > 0).length})
        </Button>
      </div>

      {/* Achievement grid */}
      <div className="grid grid-cols-4 sm:grid-cols-5 md:grid-cols-6 lg:grid-cols-8 gap-4">
        {filteredAchievements.map(achievement => (
          <div key={achievement.id} className="flex flex-col items-center">
            <AchievementBadge
              achievement={achievement}
              size="lg"
              showProgress={true}
            />
            <span className="text-xs text-center mt-2 text-slate-600 font-medium truncate w-full">
              {achievement.name}
            </span>
            <span className="text-xs text-slate-400">
              {achievement.progress}/{achievement.target}
            </span>
          </div>
        ))}
      </div>

      {filteredAchievements.length === 0 && (
        <div className="text-center py-8 text-slate-400">
          <Trophy size={48} className="mx-auto mb-2 opacity-50" />
          <p>No achievements found</p>
        </div>
      )}
    </div>
  );
};

export default AchievementPanel;