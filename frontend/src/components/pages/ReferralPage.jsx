import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { ShareButton } from '../common/ShareButton';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Input } from '../ui/input';
import { toast } from 'sonner';
import {
  ArrowLeft,
  Users,
  Trophy,
  Gift,
  Copy,
  Check,
  ShareNetwork,
  QrCode,
  Medal,
  Crown,
  Star,
  Lightning,
  UserPlus,
  Clock,
  CheckCircle
} from '@phosphor-icons/react';
import api from '../../lib/api';

const API_BASE = process.env.REACT_APP_BACKEND_URL || '';

const ReferralPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAuth();
  
  const [referralData, setReferralData] = useState(null);
  const [stats, setStats] = useState(null);
  const [leaderboard, setLeaderboard] = useState([]);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    fetchReferralData();
  }, []);

  const fetchReferralData = async () => {
    try {
      const [codeRes, statsRes, leaderboardRes] = await Promise.all([
        api.get('/referrals/my-code'),
        api.get('/referrals/stats'),
        api.get('/referrals/leaderboard')
      ]);
      
      setReferralData(codeRes.data);
      setStats(statsRes.data);
      setLeaderboard(leaderboardRes.data.leaderboard || []);
    } catch (error) {
      console.error('Failed to fetch referral data:', error);
      toast.error(t('toast.failed_to_load_referral_data'));
    } finally {
      setLoading(false);
    }
  };

  const handleCopyLink = async () => {
    if (referralData?.referral_link) {
      await navigator.clipboard.writeText(referralData.referral_link);
      setCopied(true);
      toast.success(t('toast.referral_link_copied'));
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleCopyCode = async () => {
    if (referralData?.code) {
      await navigator.clipboard.writeText(referralData.code);
      toast.success(t('toast.referral_code_copied'));
    }
  };

  // Milestone progress
  const milestones = [
    { count: 3, badge: "Connector", icon: UserPlus, color: "text-blue-500" },
    { count: 10, badge: "Ambassador", icon: Star, color: "text-purple-500" },
    { count: 25, badge: "Champion", icon: Medal, color: "text-amber-500" },
    { count: 50, badge: "Luminary", icon: Lightning, color: "text-orange-500" },
    { count: 100, badge: "Founding Circle", icon: Crown, color: "text-red-500" }
  ];

  const getCurrentMilestone = () => {
    const successful = stats?.successful_referrals || 0;
    for (let i = milestones.length - 1; i >= 0; i--) {
      if (successful >= milestones[i].count) {
        return i;
      }
    }
    return -1;
  };

  const getNextMilestone = () => {
    const successful = stats?.successful_referrals || 0;
    for (const milestone of milestones) {
      if (successful < milestone.count) {
        return milestone;
      }
    }
    return null;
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

  const currentMilestoneIndex = getCurrentMilestone();
  const nextMilestone = getNextMilestone();
  const progressToNext = nextMilestone 
    ? ((stats?.successful_referrals || 0) / nextMilestone.count) * 100 
    : 100;

  return (
    <div className="min-h-screen bg-slate-50">
      <Navigation />
      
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
                <Gift size={28} className="text-[#D4AF37]" />
                {t('referral.title')}
              </h1>
              <p className="text-slate-600 mt-1">
                {t('referral.subtitle')}
              </p>
            </div>
          </div>
        </div>

        {/* Referral Link Card */}
        <div className="gcn-card p-6 mb-6 bg-gradient-to-r from-[var(--gcn-brand-primary)] to-[#1a4480] text-white">
          <h2 className="text-lg font-semibold mb-4">{t('referral.yourReferralLink')}</h2>
          
          <div className="flex gap-3">
            <div className="flex-1 bg-white/10 backdrop-blur rounded-lg p-3 flex items-center">
              <Input
                value={referralData?.referral_link || ''}
                readOnly
                className="bg-transparent border-none text-white placeholder:text-white/50 focus-visible:ring-0"
              />
            </div>
            <Button
              onClick={handleCopyLink}
              className="bg-[#D4AF37] text-[var(--gcn-brand-primary)] hover:bg-[#c9a430]"
            >
              {copied ? <Check size={18} /> : <Copy size={18} />}
            </Button>
            <ShareButton
              title={t('referral.joinGcn')}
              description="Join the Global Council of Nations - the action-network for global transformation leaders"
              url={referralData?.referral_link}
              variant="secondary"
              className="bg-white/10 text-white hover:bg-white/20 border-white/20"
            />
          </div>
          
          <div className="flex items-center gap-4 mt-4 text-white/80 text-sm">
            <span>Code: <button onClick={handleCopyCode} className="font-mono font-bold text-[#D4AF37] hover:underline">{referralData?.code}</button></span>
            <span>•</span>
            <span>{t('common.shareThisLink')}</span>
          </div>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="gcn-card p-4 text-center">
            <Users size={24} className="mx-auto text-blue-500 mb-2" />
            <p className="text-2xl font-bold text-slate-900">{stats?.total_referrals || 0}</p>
            <p className="text-xs text-slate-500">{t('referral.totalInvites')}</p>
          </div>
          <div className="gcn-card p-4 text-center">
            <CheckCircle size={24} className="mx-auto text-green-500 mb-2" />
            <p className="text-2xl font-bold text-slate-900">{stats?.successful_referrals || 0}</p>
            <p className="text-xs text-slate-500">{t('referral.successful')}</p>
          </div>
          <div className="gcn-card p-4 text-center">
            <Clock size={24} className="mx-auto text-amber-500 mb-2" />
            <p className="text-2xl font-bold text-slate-900">{stats?.pending_referrals || 0}</p>
            <p className="text-xs text-slate-500">{t('referral.pending')}</p>
          </div>
          <div className="gcn-card p-4 text-center">
            <Trophy size={24} className="mx-auto text-[#D4AF37] mb-2" />
            <p className="text-2xl font-bold text-slate-900">{(stats?.total_points_earned || 0).toLocaleString()}</p>
            <p className="text-xs text-slate-500">{t('referral.pointsEarned')}</p>
          </div>
        </div>

        {/* Progress to Next Milestone */}
        {nextMilestone && (
          <div className="gcn-card p-6 mb-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-slate-900">Next Milestone</h3>
              <Badge className="bg-purple-100 text-purple-700">
                {nextMilestone.badge}
              </Badge>
            </div>
            
            <div className="flex items-center gap-4">
              <nextMilestone.icon size={40} className={nextMilestone.color} />
              <div className="flex-1">
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-slate-600">
                    {stats?.successful_referrals || 0} of {nextMilestone.count} referrals
                  </span>
                  <span className="font-medium text-slate-900">
                    {nextMilestone.count - (stats?.successful_referrals || 0)} to go
                  </span>
                </div>
                <div className="h-3 bg-slate-100 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-gradient-to-r from-[var(--gcn-brand-primary)] to-[#D4AF37] rounded-full transition-all duration-500"
                    style={{ width: `${Math.min(progressToNext, 100)}%` }}
                  />
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Milestones */}
        <div className="gcn-card p-6 mb-6">
          <h3 className="font-semibold text-slate-900 mb-4">Milestones</h3>
          
          <div className="space-y-4">
            {milestones.map((milestone, index) => {
              const achieved = index <= currentMilestoneIndex;
              const Icon = milestone.icon;
              
              return (
                <div 
                  key={milestone.count}
                  className={`flex items-center gap-4 p-3 rounded-lg ${
                    achieved ? 'bg-green-50 border border-green-200' : 'bg-slate-50'
                  }`}
                >
                  <div className={`p-2 rounded-full ${achieved ? 'bg-green-100' : 'bg-slate-200'}`}>
                    <Icon size={24} className={achieved ? 'text-green-600' : 'text-slate-400'} />
                  </div>
                  <div className="flex-1">
                    <p className={`font-medium ${achieved ? 'text-green-700' : 'text-slate-700'}`}>
                      {milestone.badge}
                    </p>
                    <p className="text-sm text-slate-500">
                      Invite {milestone.count} leaders
                    </p>
                  </div>
                  {achieved ? (
                    <Badge className="bg-green-100 text-green-700">
                      <Check size={14} className="mr-1" />
                      Achieved
                    </Badge>
                  ) : (
                    <Badge variant="outline" className="text-slate-500">
                      {milestone.count - (stats?.successful_referrals || 0)} more
                    </Badge>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* Recent Referrals */}
        {stats?.referred_users?.length > 0 && (
          <div className="gcn-card p-6 mb-6">
            <h3 className="font-semibold text-slate-900 mb-4">Your Referrals</h3>
            
            <div className="space-y-3">
              {stats.referred_users.map((ref) => (
                <div key={ref.id} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                  <UserAvatar 
                    name={ref.user?.full_name || 'User'} 
                    sector={ref.user?.sector}
                    size="small"
                  />
                  <div className="flex-1">
                    <p className="font-medium text-slate-900">{ref.user?.full_name}</p>
                    <p className="text-xs text-slate-500">
                      Joined {new Date(ref.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <Badge className={
                    ref.status === 'completed' 
                      ? 'bg-green-100 text-green-700' 
                      : 'bg-amber-100 text-amber-700'
                  }>
                    {ref.status === 'completed' ? 'Completed' : 'Pending'}
                  </Badge>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Leaderboard */}
        {leaderboard.length > 0 && (
          <div className="gcn-card p-6">
            <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
              <Crown size={20} className="text-[#D4AF37]" />
              Top Referrers
            </h3>
            
            <div className="space-y-2">
              {leaderboard.slice(0, 10).map((entry, index) => {
                const isCurrentUser = entry.user_id === user?.id;
                
                return (
                  <div 
                    key={entry.user_id}
                    className={`flex items-center gap-3 p-3 rounded-lg ${
                      isCurrentUser ? 'bg-amber-50 border border-amber-200' : 'bg-slate-50'
                    }`}
                  >
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-sm ${
                      index === 0 ? 'bg-[#D4AF37] text-white' :
                      index === 1 ? 'bg-slate-400 text-white' :
                      index === 2 ? 'bg-amber-600 text-white' :
                      'bg-slate-200 text-slate-600'
                    }`}>
                      {index + 1}
                    </div>
                    <div className="flex-1">
                      <p className="font-medium text-slate-900 flex items-center gap-2">
                        {entry.user?.full_name}
                        {isCurrentUser && <Badge className="text-xs">You</Badge>}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="font-bold text-slate-900">{entry.successful_referrals}</p>
                      <p className="text-xs text-slate-500">referrals</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </main>
    </div>
  );
};

export default ReferralPage;
