import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { profileAPI } from '../../lib/api';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { ShareButton } from '../common/ShareButton';
import { ImpactShareMeta } from '../common/ShareMeta';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { toast } from 'sonner';
import {
  ArrowLeft,
  DownloadSimple,
  ShareNetwork,
  Trophy,
  Users,
  Lightbulb,
  CalendarCheck,
  Sparkle,
  Image,
  QrCode
} from '@phosphor-icons/react';
import { useNavigate } from 'react-router-dom';

const API_BASE = process.env.REACT_APP_BACKEND_URL || '';

const ImpactStoryPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAuth();
  
  const [impactData, setImpactData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    if (user?.id) {
      fetchImpactData();
    }
  }, [user?.id]);

  const fetchImpactData = async () => {
    try {
      const res = await profileAPI.getImpactDashboard(user.id);
      setImpactData(res.data);
    } catch (error) {
      console.error('Failed to fetch impact data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadCard = async () => {
    setGenerating(true);
    try {
      const response = await fetch(`${API_BASE}/api/og/impact/${user.id}`);
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      
      const link = document.createElement('a');
      link.href = url;
      link.download = `GCN_Impact_${user.full_name.replace(/\s+/g, '_')}.png`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      
      toast.success(t('impactStory.cardDownloaded'));
    } catch (error) {
      toast.error(t(t('toast.errors_generic'), 'Failed to generate impact card'));
    } finally {
      setGenerating(false);
    }
  };

  // Calculate impact narrative
  const generateNarrative = () => {
    if (!impactData) return '';
    
    const points = impactData.gamification?.total_points || 0;
    const solutions = impactData.solutions_count || 0;
    const connections = impactData.connections_count || 0;
    const events = impactData.events_attended || 0;
    
    let narrative = `In ${new Date().getFullYear()}, ${user?.full_name} `;
    
    const achievements = [];
    if (solutions > 0) {
      achievements.push(`contributed to ${solutions} living solution${solutions > 1 ? 's' : ''}`);
    }
    if (connections > 0) {
      achievements.push(`connected with ${connections} global leader${connections > 1 ? 's' : ''}`);
    }
    if (events > 0) {
      achievements.push(`attended ${events} GCN event${events > 1 ? 's' : ''}`);
    }
    
    if (achievements.length > 0) {
      narrative += achievements.join(', ');
      narrative += `. This work earned ${points.toLocaleString()} impact points.`;
    } else {
      narrative += `began their journey with the Global Council of Nations.`;
    }
    
    return narrative;
  };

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

  const stats = [
    {
      label: t('impactStory.solutionsContributed'),
      value: impactData?.solutions_count || 0,
      icon: Lightbulb,
      color: 'text-green-500',
      bgColor: 'bg-green-50'
    },
    {
      label: t('impactStory.eventsAttended'),
      value: impactData?.events_attended || 0,
      icon: CalendarCheck,
      color: 'text-blue-500',
      bgColor: 'bg-blue-50'
    },
    {
      label: t('impactStory.leadersConnected'),
      value: impactData?.connections_count || 0,
      icon: Users, 
      color: 'text-purple-500',
      bgColor: 'bg-purple-50'
    },
    {
      label: t('impactStory.impactPoints'),
      value: impactData?.gamification?.total_points || 0,
      icon: Trophy,
      color: 'text-[#D4AF37]',
      bgColor: 'bg-amber-50'
    },
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      <Navigation />
      
      <ImpactShareMeta user={user} />
      
      <main className="max-w-4xl mx-auto px-4 py-8">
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
                <Sparkle size={28} className="text-[#D4AF37]" />
                {t('impactStory.title')}
              </h1>
              <p className="text-slate-600 mt-1">
                {t('impactStory.shareJourney')}
              </p>
            </div>
            
            <div className="flex gap-2">
              <Button 
                variant="outline" 
                onClick={handleDownloadCard}
                disabled={generating}
              >
                {generating ? (
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-current mr-2" />
                ) : (
                  <DownloadSimple size={18} className="mr-2" />
                )}
                {t('impactStory.downloadCard')}
              </Button>
              <ShareButton
                title={`${user?.full_name}'s Impact Story`}
                description={generateNarrative()}
                url={`/u/${user?.id}/impact`}
              />
            </div>
          </div>
        </div>

        {/* Impact Card Preview */}
        <div className="gcn-card overflow-hidden mb-6">
          <div className="bg-gradient-to-r from-[var(--gcn-brand-primary)] to-[#1a4480] p-6 text-white">
            <div className="flex items-center justify-between mb-4">
              <Badge className="bg-[#D4AF37] text-[var(--gcn-brand-primary)]">
                {t('impactStory.title').toUpperCase()}
              </Badge>
              <span className="text-sm opacity-80">{new Date().getFullYear()}</span>
            </div>
            
            <div className="flex items-center gap-4">
              <UserAvatar 
                name={user?.full_name} 
                sector={user?.sector}
                size="large"
                className="ring-4 ring-white/20"
              />
              <div>
                <h2 className="text-2xl font-bold">{user?.full_name}</h2>
                <p className="text-blue-100 flex items-center gap-2">
                  {user?.title}
                  {user?.organization && (
                    <>
                      <span>at</span>
                      {user?.organization}
                    </>
                  )}
                </p>
              </div>
            </div>
          </div>
          
          {/* Stats Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-px bg-slate-200">
            {stats.map((stat) => (
              <div key={stat.label} className="bg-white p-4 text-center">
                <stat.icon size={28} className={`mx-auto ${stat.color} mb-2`} />
                <p className="text-2xl font-bold text-slate-900">
                  {stat.value.toLocaleString()}
                </p>
                <p className="text-xs text-slate-500">{stat.label}</p>
              </div>
            ))}
          </div>
          
          {/* Narrative */}
          <div className="p-6 bg-slate-50 border-t">
            <p className="text-slate-700 text-center italic">
              "{generateNarrative()}"
            </p>
          </div>
          
          {/* Footer */}
          <div className="px-6 py-4 bg-white border-t flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 bg-[var(--gcn-brand-primary)] rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-sm">G</span>
              </div>
              <span className="text-sm text-slate-600">
                {t('impactStory.verifiedBy')}
              </span>
            </div>
            <SectorBadge sector={user?.sector} size="small" />
          </div>
        </div>

        {/* Badges & Achievements */}
        {impactData?.gamification?.badges?.length > 0 && (
          <div className="gcn-card p-6 mb-6">
            <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
              <Trophy size={20} className="text-[#D4AF37]" />
              {t('impactStory.achievementsEarned')}
            </h3>
            <div className="flex flex-wrap gap-3">
              {impactData.gamification.badges.map((badge, index) => (
                <div 
                  key={index}
                  className="flex items-center gap-2 px-4 py-2 bg-amber-50 border border-amber-200 rounded-full"
                >
                  <span className="text-lg">🏆</span>
                  <span className="font-medium text-amber-800">{badge}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* QR Code for sharing */}
        <div className="gcn-card p-6 text-center">
          <QrCode size={40} className="mx-auto text-slate-400 mb-4" />
          <h3 className="font-semibold text-slate-900 mb-2">{t('impactStory.shareYourStory')}</h3>
          <p className="text-sm text-slate-500 mb-4">
            {t('impactStory.shareDescription')}
          </p>
          <div className="flex justify-center gap-3">
            <Button
              onClick={handleDownloadCard}
              className="bg-[var(--gcn-brand-primary)]"
            >
              <Image size={18} className="mr-2" />
              {t('impactStory.downloadAsImage')}
            </Button>
          </div>
        </div>
      </main>
    </div>
  );
};

export default ImpactStoryPage;
