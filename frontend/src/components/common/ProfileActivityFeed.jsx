import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import api from '../../lib/api';
import { UserAvatar } from './UserAvatar';
import { formatRelativeTime } from '../../lib/utils';
import {
  Lightning,
  Briefcase,
  GraduationCap,
  Sparkle,
  ThumbsUp,
  ShieldCheck,
  Handshake,
  Article,
  Trophy,
  Calendar,
  Heart,
  ChatCircle,
  Share
} from '@phosphor-icons/react';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Activity type configurations
const ACTIVITY_TYPES = {
  experience_added: {
    icon: Briefcase,
    color: 'text-blue-500',
    bgColor: 'bg-blue-100',
    verb: 'added a new position at'
  },
  education_added: {
    icon: GraduationCap,
    color: 'text-indigo-500',
    bgColor: 'bg-indigo-100',
    verb: 'added education from'
  },
  skill_added: {
    icon: Sparkle,
    color: 'text-purple-500',
    bgColor: 'bg-purple-100',
    verb: 'added a new skill:'
  },
  skill_endorsed: {
    icon: ThumbsUp,
    color: 'text-green-500',
    bgColor: 'bg-green-100',
    verb: 'received an endorsement for'
  },
  skill_verified: {
    icon: ShieldCheck,
    color: 'text-emerald-500',
    bgColor: 'bg-emerald-100',
    verb: 'had skill verified:'
  },
  connection_made: {
    icon: Handshake,
    color: 'text-amber-500',
    bgColor: 'bg-amber-100',
    verb: 'connected with'
  },
  solution_created: {
    icon: Article,
    color: 'text-cyan-500',
    bgColor: 'bg-cyan-100',
    verb: 'published a new solution:'
  },
  event_attended: {
    icon: Calendar,
    color: 'text-rose-500',
    bgColor: 'bg-rose-100',
    verb: 'attended'
  },
  badge_earned: {
    icon: Trophy,
    color: 'text-yellow-500',
    bgColor: 'bg-yellow-100',
    verb: 'earned a new badge:'
  },
  post_created: {
    icon: Article,
    color: 'text-slate-500',
    bgColor: 'bg-slate-100',
    verb: 'shared a post'
  }
};

// Single Activity Card
const ActivityCard = ({ activity }) => {
  const config = ACTIVITY_TYPES[activity.type] || {
    icon: Lightning,
    color: 'text-slate-500',
    bgColor: 'bg-slate-100',
    verb: 'had activity:'
  };
  const Icon = config.icon;

  return (
    <div className="flex gap-3 p-4 hover:bg-slate-50 rounded-lg transition-colors">
      <div className={`flex-shrink-0 w-10 h-10 rounded-full ${config.bgColor} flex items-center justify-center`}>
        <Icon size={20} weight="fill" className={config.color} />
      </div>
      
      <div className="flex-1 min-w-0">
        <p className="text-sm text-slate-700">
          <span className="font-medium text-slate-900">{activity.user_name || 'User'}</span>
          {' '}{config.verb}{' '}
          <span className="font-medium text-slate-900">{activity.target || ''}</span>
        </p>
        <p className="text-xs text-slate-500 mt-1">
          {formatRelativeTime(activity.created_at)}
        </p>
        
        {/* Preview content if available */}
        {activity.preview && (
          <p className="text-sm text-slate-600 mt-2 line-clamp-2">{activity.preview}</p>
        )}
      </div>
    </div>
  );
};

// Profile Activity Feed Component
export const ProfileActivityFeed = ({ userId }) => {
  const { t } = useTranslation();
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchActivities = async () => {
      try {
        // For now, we'll generate mock activities from the user's data
        // In production, this would be a dedicated activity log
        const [expRes, skillsRes, eduRes] = await Promise.all([
          api.get(`/profiles/${userId}/experiences`),
          api.get(`/profiles/${userId}/skills`),
          api.get(`/profiles/${userId}/education`)
        ]);

        const mockActivities = [];
        
        // Add experiences as activities
        (expRes.data.experiences || []).slice(0, 3).forEach(exp => {
          mockActivities.push({
            id: `exp-${exp.id}`,
            type: 'experience_added',
            target: exp.organization,
            preview: exp.title,
            created_at: exp.created_at
          });
        });

        // Add skills as activities
        (skillsRes.data.skills || []).slice(0, 3).forEach(skill => {
          mockActivities.push({
            id: `skill-${skill.id}`,
            type: skill.is_verified ? 'skill_verified' : 'skill_added',
            target: skill.name,
            created_at: skill.created_at
          });
          
          // Add endorsement activities
          if (skill.endorsement_count > 0) {
            mockActivities.push({
              id: `endorse-${skill.id}`,
              type: 'skill_endorsed',
              target: skill.name,
              preview: `${skill.endorsement_count} endorsements`,
              created_at: skill.created_at
            });
          }
        });

        // Add education as activities
        (eduRes.data.education || []).slice(0, 2).forEach(edu => {
          mockActivities.push({
            id: `edu-${edu.id}`,
            type: 'education_added',
            target: edu.institution,
            preview: edu.degree,
            created_at: edu.created_at
          });
        });

        // Sort by date (most recent first)
        mockActivities.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
        
        setActivities(mockActivities.slice(0, 10));
      } catch (error) {
        console.error('Failed to fetch activities:', error);
      } finally {
        setLoading(false);
      }
    };

    if (userId) {
      fetchActivities();
    }
  }, [userId]);

  if (loading) {
    return (
      <div className="gcn-card p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-slate-200 rounded w-1/4" />
          <div className="space-y-3">
            {[1, 2, 3].map(i => (
              <div key={i} className="flex gap-3">
                <div className="w-10 h-10 bg-slate-200 rounded-full" />
                <div className="flex-1 space-y-2">
                  <div className="h-4 bg-slate-200 rounded w-3/4" />
                  <div className="h-3 bg-slate-200 rounded w-1/4" />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="gcn-card overflow-hidden">
      <div className="p-4 border-b border-slate-100">
        <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
          <Lightning size={22} className="text-amber-500" />
          Recent Activity
        </h3>
      </div>
      
      {activities.length === 0 ? (
        <div className="p-8 text-center text-slate-500">
          <Lightning size={32} className="mx-auto mb-2 opacity-50" />
          <p>{t('common.noRecentActivity')}</p>
        </div>
      ) : (
        <div className="divide-y divide-slate-100">
          {activities.map(activity => (
            <ActivityCard key={activity.id} activity={activity} />
          ))}
        </div>
      )}
    </div>
  );
};

// Compact Activity Feed for sidebar
export const CompactActivityFeed = ({ userId, limit = 5 }) => {
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchActivities = async () => {
      try {
        const [skillsRes] = await Promise.all([
          api.get(`/profiles/${userId}/skills`)
        ]);

        const mockActivities = [];
        
        (skillsRes.data.skills || []).forEach(skill => {
          if (skill.endorsement_count > 0) {
            mockActivities.push({
              id: `endorse-${skill.id}`,
              type: 'skill_endorsed',
              target: skill.name,
              count: skill.endorsement_count,
              created_at: skill.created_at
            });
          }
        });

        setActivities(mockActivities.slice(0, limit));
      } catch (error) {
        console.error('Failed to fetch activities:', error);
      } finally {
        setLoading(false);
      }
    };

    if (userId) {
      fetchActivities();
    }
  }, [userId, limit]);

  if (loading || activities.length === 0) {
    return null;
  }

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-medium text-slate-500">Recent Endorsements</h4>
      {activities.map(activity => (
        <div key={activity.id} className="flex items-center gap-2 text-sm">
          <ThumbsUp size={14} className="text-green-500" />
          <span className="text-slate-600">
            <strong>{activity.count}</strong> for {activity.target}
          </span>
        </div>
      ))}
    </div>
  );
};

export default ProfileActivityFeed;
