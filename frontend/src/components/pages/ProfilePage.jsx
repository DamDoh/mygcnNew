import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { profileAPI, connectionsAPI } from '../../lib/api';
import { formatDate, SECTORS, getTrustTier, formatNumber } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { useSwipeToGoBack } from '../../hooks/useSwipeToGoBack';
import { SectorBadge } from '../common/SectorBadge';
import { TrustScoreBadge } from '../common/TrustScoreBadge';
import { ExperienceSection } from '../common/ExperienceSection';
import { SkillsSection } from '../common/SkillsSection';
import { EducationSection } from '../common/EducationSection';
import { ProfileActivityFeed } from '../common/ProfileActivityFeed';
import { RecommendationsSection } from '../common/RecommendationsSection';
import { ProfileAnalyticsSection } from '../common/ProfileAnalyticsSection';
import { Button } from '../ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import { Progress } from '../ui/progress';
import { toast } from 'sonner';
import {
  MapPin,
  LinkedinLogo,
  Globe,
  Calendar,
  Trophy,
  Article,
  Handshake,
  ChartLineUp,
  PencilSimple,
  UserPlus,
  CheckCircle,
  Star,
  Medal,
  Users,
  Lightning,
  Buildings,
  GraduationCap,
  Translate,
  Sparkle,
  Briefcase,
  Quotes
} from '@phosphor-icons/react';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const ProfilePage = () => {
  const { userId: rawUserId } = useParams();
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { user: currentUser } = useAuth();
  // Resolve "me" alias to the currently-logged-in user's id
  const userId = (rawUserId === 'me' || !rawUserId) ? currentUser?.id : rawUserId;
  const [profile, setProfile] = useState(null);
  const [impactData, setImpactData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState(false);

  const isOwnProfile = currentUser?.id === userId;

  useEffect(() => {
    if (userId) fetchProfile();
  }, [userId]);

  // Record profile view when visiting someone else's profile
  useEffect(() => {
    if (userId && currentUser?.id && userId !== currentUser.id) {
      profileAPI.recordView(userId).catch(() => {
        // Silent fail - view tracking is non-critical
      });
    }
  }, [userId, currentUser?.id]);

  const fetchProfile = async () => {
    try {
      const [profileRes, impactRes] = await Promise.all([
        profileAPI.get(userId),
        profileAPI.getImpactDashboard(userId)
      ]);
      setProfile(profileRes.data);
      setImpactData(impactRes.data);
    } catch (error) {
      console.error('Failed to fetch profile:', error);
      toast.error(t('toast.profile_not_found'));
      navigate('/feed');
    } finally {
      setLoading(false);
    }
  };

  const handleConnect = async () => {
    setConnecting(true);
    try {
      await connectionsAPI.request({ target_user_id: userId });
      toast.success(t('toast.connection_request_sent'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_send_request'));
    } finally {
      setConnecting(false);
    }
  };

  // Enable swipe-to-go-back on mobile for profile pages
  useSwipeToGoBack(userId !== currentUser?.id);

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--gcn-bg-base)]">
        <Navigation />
        <div className="max-w-5xl mx-auto px-4 py-8">
          <div className="animate-pulse space-y-4">
            <div className="h-48 bg-slate-200 rounded" />
            <div className="h-32 bg-slate-100 rounded" />
          </div>
        </div>
      </div>
    );
  }

  const sectorInfo = SECTORS[profile?.sector] || {};
  const trustTier = getTrustTier(profile?.trust_score || 0);

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="profile-page">
      <Navigation />
      
      <main className="max-w-5xl mx-auto px-2 sm:px-4 py-6 md:py-8">
        {/* Hero Section */}
        <div className="gcn-card overflow-hidden">
          {/* Cover Photo */}
          <div className="h-56 relative overflow-hidden">
            {profile?.cover_storage_path ? (
              <img 
                src={`${API_URL}/api/profiles/${profile.id}/cover?t=${Date.now()}`}
                alt={t('profile.coverPhotoAlt')}
                className="w-full h-full object-cover"
                onError={(e) => {
                  e.target.style.display = 'none';
                  e.target.parentElement.style.backgroundColor = sectorInfo.color || '#0F2C59';
                }}
              />
            ) : (
              <div 
                className="w-full h-full"
                style={{ 
                  backgroundColor: sectorInfo.color || '#0F2C59',
                  backgroundImage: 'linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(0,0,0,0.2) 100%)'
                }}
              />
            )}
            <div className="absolute bottom-0 left-0 right-0 h-32 bg-gradient-to-t from-black/40 to-transparent" />
          </div>
          
          {/* Profile Info */}
          <div className="px-6 pb-6">
            <div className="flex flex-col sm:flex-row sm:items-end gap-4 -mt-20 relative">
              <div className="profile-avatar-ring">
                <div className="w-36 h-36 rounded-2xl border-4 border-white overflow-hidden bg-white shadow-xl">
                  {profile?.avatar_storage_path ? (
                    <img 
                      src={`${API_URL}/api/profiles/${profile.id}/avatar?t=${Date.now()}`}
                      alt={profile?.full_name}
                      className="w-full h-full object-cover"
                      onError={(e) => {
                        e.target.style.display = 'none';
                      }}
                    />
                  ) : (
                    <UserAvatar user={profile} size="xl" />
                  )}
                </div>
              </div>
              
              <div className="flex-1 sm:pb-2">
                <div className="flex flex-wrap items-center gap-3">
                  <h1 className="text-2xl font-serif font-bold text-slate-900">{profile?.full_name}</h1>
                  {profile?.is_verified && (
                    <CheckCircle size={24} weight="fill" className="text-blue-500" />
                  )}
                  <TrustScoreBadge score={profile?.trust_score || 0} />
                </div>
                <p className="text-slate-600 mt-1">{profile?.headline}</p>
                
                <div className="flex flex-wrap items-center gap-4 mt-3 text-sm text-slate-500">
                  {profile?.city && profile?.country && (
                    <span className="flex items-center gap-1">
                      <MapPin size={16} />
                      {profile.city}, {profile.country}
                    </span>
                  )}
                  <span className="flex items-center gap-1">
                    <Calendar size={16} />
                    {t('profile.memberSince')} {formatDate(profile?.created_at)}
                  </span>
                </div>
              </div>
              
              <div className="flex gap-2">
                {isOwnProfile ? (
                  <Button 
                    variant="outline"
                    onClick={() => navigate('/settings')}
                    data-testid="edit-profile-btn"
                  >
                    <PencilSimple size={18} className="mr-1.5" />
                    {t('profile.editProfile')}
                  </Button>
                ) : (
                  <Button 
                    className="btn-primary"
                    onClick={handleConnect}
                    disabled={connecting}
                    data-testid="connect-btn"
                  >
                    <UserPlus size={18} className="mr-1.5" />
                    {connecting ? t('common.loading') : t('profile.connect')}
                  </Button>
                )}
              </div>
            </div>
            
            {/* Sector & Links */}
            <div className="flex flex-wrap items-center gap-3 mt-6 pt-6 border-t border-slate-100">
              <SectorBadge sector={profile?.sector} size="large" showName />
              
              {profile?.linkedin_url && (
                <a 
                  href={profile.linkedin_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-1 text-sm text-slate-500 hover:text-blue-600"
                >
                  <LinkedinLogo size={18} />
                  LinkedIn
                </a>
              )}
              {profile?.website_url && (
                <a 
                  href={profile.website_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-1 text-sm text-slate-500 hover:text-[var(--gcn-brand-primary)]"
                >
                  <Globe size={18} />
                  {t('profile.website')}
                </a>
              )}
            </div>
          </div>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
          <StatCard 
            icon={Handshake}
            value={profile?.connections_count || 0}
            label="Connections"
            color="text-blue-600"
          />
          <StatCard 
            icon={Article}
            value={profile?.solutions_count || 0}
            label="Solutions"
            color="text-purple-600"
          />
          <StatCard 
            icon={Calendar}
            value={profile?.events_attended || 0}
            label={t('profile.eventsAttended')}
            color="text-green-600"
          />
          <StatCard 
            icon={Lightning}
            value={profile?.impact_points || 0}
            label={t('profile.impactPoints')}
            color="text-amber-600"
          />
        </div>

        {/* Tabs Content */}
        <Tabs defaultValue="about" className="mt-6">
          <TabsList className="w-full justify-start bg-white border border-slate-200">
            <TabsTrigger value="about" data-testid="tab-about">{t('profile.about')}</TabsTrigger>
            <TabsTrigger value="experience" data-testid="tab-experience">
              <Briefcase size={16} className="mr-1.5" />
              {t('profile.experience')}
            </TabsTrigger>
            <TabsTrigger value="skills" data-testid="tab-skills">
              <Sparkle size={16} className="mr-1.5" />
              {t('profile.skills')}
            </TabsTrigger>
            <TabsTrigger value="activity" data-testid="tab-activity">
              <Lightning size={16} className="mr-1.5" />
              {t('profile.activity')}
            </TabsTrigger>
            <TabsTrigger value="recommendations" data-testid="tab-recommendations">
              <Quotes size={16} className="mr-1.5" />
              {t('profile.recommendations')}
            </TabsTrigger>
            {isOwnProfile && (
              <TabsTrigger value="analytics" data-testid="tab-analytics">
                <ChartLineUp size={16} className="mr-1.5" />
                {t('profile.analytics')}
              </TabsTrigger>
            )}
            <TabsTrigger value="impact" data-testid="tab-impact">{t('nav.impact')}</TabsTrigger>
            <TabsTrigger value="badges" data-testid="tab-badges">{t('nav.badges')}</TabsTrigger>
          </TabsList>
          
          {/* Experience Tab */}
          <TabsContent value="experience" className="mt-4 space-y-6">
            <ExperienceSection userId={userId} isOwner={isOwnProfile} />
            <EducationSection userId={userId} isOwner={isOwnProfile} />
          </TabsContent>
          
          {/* Skills Tab */}
          <TabsContent value="skills" className="mt-4">
            <SkillsSection userId={userId} isOwner={isOwnProfile} />
          </TabsContent>
          
          {/* Activity Tab */}
          <TabsContent value="activity" className="mt-4">
            <ProfileActivityFeed userId={userId} />
          </TabsContent>
          
          {/* Recommendations Tab */}
          <TabsContent value="recommendations" className="mt-4">
            <RecommendationsSection userId={userId} isOwner={isOwnProfile} />
          </TabsContent>
          
          {/* Analytics Tab (Owner Only) */}
          {isOwnProfile && (
            <TabsContent value="analytics" className="mt-4">
              <ProfileAnalyticsSection userId={userId} />
            </TabsContent>
          )}
          
          <TabsContent value="about" className="mt-4">
            <div className="grid md:grid-cols-3 gap-6">
              {/* Main About Section */}
              <div className="md:col-span-2 space-y-6">
                <div className="gcn-card p-6">
                  <h2 className="font-serif font-bold text-xl text-slate-900 mb-4">{t('profile.about')}</h2>
                  {profile?.bio ? (
                    <p className="text-slate-600 leading-relaxed whitespace-pre-wrap">{profile.bio}</p>
                  ) : (
                    <p className="text-slate-400 italic">{t('profile.noBio')}</p>
                  )}
                </div>

                {/* Achievements */}
                {profile?.achievements && (
                  <div className="gcn-card p-6">
                    <h3 className="font-semibold text-slate-900 mb-3 flex items-center gap-2">
                      <Trophy size={20} className="text-amber-500" />
                      {t('profile.keyAchievements')}
                    </h3>
                    <p className="text-slate-600 whitespace-pre-wrap">{profile.achievements}</p>
                  </div>
                )}

                {/* Expertise Tags */}
                {profile?.expertise && profile.expertise.length > 0 && (
                  <div className="gcn-card p-6">
                    <h3 className="font-semibold text-slate-900 mb-3 flex items-center gap-2">
                      <Sparkle size={20} className="text-purple-500" />
                      {t('profile.areasOfExpertise')}
                    </h3>
                    <div className="flex flex-wrap gap-2">
                      {profile.expertise.map((item, index) => (
                        <span 
                          key={index}
                          className="px-3 py-1.5 bg-[var(--gcn-brand-primary)]/10 text-[var(--gcn-brand-primary)] rounded-full text-sm font-medium"
                        >
                          {item}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Sidebar */}
              <div className="space-y-6">
                {/* Professional Info Card */}
                <div className="gcn-card p-6">
                  <h3 className="font-semibold text-slate-900 mb-4">{t('profile.professionalInfo')}</h3>
                  <div className="space-y-4">
                    {profile?.organization && (
                      <div className="flex items-start gap-3">
                        <Buildings size={18} className="text-slate-400 mt-0.5" />
                        <div>
                          <p className="text-sm text-slate-500">{t('profile.organization')}</p>
                          <p className="font-medium text-slate-900">{profile.organization}</p>
                        </div>
                      </div>
                    )}
                    {profile?.position && (
                      <div className="flex items-start gap-3">
                        <Trophy size={18} className="text-slate-400 mt-0.5" />
                        <div>
                          <p className="text-sm text-slate-500">{t('profile.position')}</p>
                          <p className="font-medium text-slate-900">{profile.position}</p>
                        </div>
                      </div>
                    )}
                    {profile?.education && (
                      <div className="flex items-start gap-3">
                        <GraduationCap size={18} className="text-slate-400 mt-0.5" />
                        <div>
                          <p className="text-sm text-slate-500">Education</p>
                          <p className="font-medium text-slate-900">{profile.education}</p>
                        </div>
                      </div>
                    )}
                    {profile?.languages && profile.languages.length > 0 && (
                      <div className="flex items-start gap-3">
                        <Translate size={18} className="text-slate-400 mt-0.5" />
                        <div>
                          <p className="text-sm text-slate-500">Languages</p>
                          <p className="font-medium text-slate-900">{profile.languages.join(', ')}</p>
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                {/* Profile Completeness */}
                <div className="gcn-card p-6">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-slate-700">{t('profile.profileCompleteness')}</span>
                    <span className="font-mono text-sm text-slate-600">{profile?.profile_completeness || 0}%</span>
                  </div>
                  <Progress value={profile?.profile_completeness || 0} className="h-2" />
                {profile?.profile_completeness < 100 && (
                  <p className="mt-2 text-xs text-slate-500">
                    Complete your profile to unlock more features and connections.
                  </p>
                )}
                </div>
              </div>
            </div>
          </TabsContent>
          
          <TabsContent value="impact" className="mt-4">
            <div className="gcn-card p-6">
              <h2 className="font-serif font-bold text-xl text-slate-900 mb-4 flex items-center gap-2">
                <ChartLineUp size={24} weight="duotone" className="text-[var(--gcn-brand-primary)]" />
                Legacy Dashboard
              </h2>
              
              {impactData ? (
                <div className="space-y-6">
                  {/* Impact Metrics */}
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="impact-stat">
                      <div className="impact-stat-value">{impactData.impact_metrics?.solutions_authored || 0}</div>
                      <div className="impact-stat-label">{t('profile.solutionsAuthored')}</div>
                    </div>
                    <div className="impact-stat">
                      <div className="impact-stat-value">{impactData.impact_metrics?.events_attended || 0}</div>
                      <div className="impact-stat-label">{t('profile.eventsAttended')}</div>
                    </div>
                    <div className="impact-stat">
                      <div className="impact-stat-value">{impactData.impact_metrics?.milestones_completed || 0}</div>
                      <div className="impact-stat-label">{t('profile.milestones')}</div>
                    </div>
                    <div className="impact-stat">
                      <div className="impact-stat-value">{impactData.impact_metrics?.connections || 0}</div>
                      <div className="impact-stat-label">Connections</div>
                    </div>
                  </div>
                  
                  {/* Recent Activity */}
                  <div>
                    <h3 className="font-semibold text-slate-700 mb-3">Recent Points Earned</h3>
                    {impactData.points_history?.length > 0 ? (
                      <div className="space-y-2">
                        {impactData.points_history.slice(0, 5).map((entry, idx) => (
                          <div key={idx} className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
                            <div>
                              <span className="text-sm text-slate-700 capitalize">
                                {entry.action_type?.replace(/_/g, ' ')}
                              </span>
                              <span className="text-xs text-slate-400 ml-2">
                                {formatDate(entry.earned_at)}
                              </span>
                            </div>
                            <span className="font-mono text-sm font-semibold text-green-600">
                              +{entry.points_earned}
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-slate-400">No activity yet.</p>
                    )}
                  </div>
                </div>
              ) : (
                <p className="text-slate-400">Loading impact data...</p>
              )}
            </div>
          </TabsContent>
          
          <TabsContent value="badges" className="mt-4">
            <div className="gcn-card p-6">
              <h2 className="font-serif font-bold text-xl text-slate-900 mb-4 flex items-center gap-2">
                <Trophy size={24} weight="duotone" className="text-amber-500" />
                Badges Earned
              </h2>
              
              {profile?.badges?.length > 0 ? (
                <div className="badge-grid">
                  {profile.badges.map((badge) => (
                    <BadgeItem key={badge} badge={badge} />
                  ))}
                </div>
              ) : (
                <p className="text-slate-400">No badges earned yet. Start contributing to earn badges!</p>
              )}
            </div>
          </TabsContent>
        </Tabs>
      </main>
    </div>
  );
};

const StatCard = ({ icon: Icon, value, label, color }) => (
  <div className="gcn-card p-4 text-center" data-testid={`stat-${label.toLowerCase()}`}>
    <Icon size={28} weight="duotone" className={`mx-auto ${color}`} />
    <div className="mt-2 font-mono text-2xl font-bold text-slate-900">{formatNumber(value)}</div>
    <div className="text-xs text-slate-500 uppercase tracking-wider">{label}</div>
  </div>
);

const BadgeItem = ({ badge }) => {
  const { t } = useTranslation();
  const badgeInfo = {
    newcomer: { nameKey: 'badges.newcomer', name: 'Newcomer', icon: Star, color: 'text-yellow-500' },
    centurion: { nameKey: 'badges.centurion', name: 'Centurion', icon: Medal, color: 'text-purple-500' },
    thought_leader: { nameKey: 'badges.thoughtLeader', name: 'Thought Leader', icon: Lightning, color: 'text-blue-500' },
    networker: { nameKey: 'badges.networker', name: 'Networker', icon: Users, color: 'text-green-500' },
    connector: { nameKey: 'badges.connector', name: 'Connector', icon: Handshake, color: 'text-teal-500' },
    council_member: { nameKey: 'badges.councilMember', name: 'Council', icon: Trophy, color: 'text-amber-500' },
  };
  
  const info = badgeInfo[badge] || { name: badge, icon: Star, color: 'text-slate-400' };
  const Icon = info.icon;
  const badgeName = info.nameKey ? t(info.nameKey, info.name) : info.name;

  return (
    <div className="badge-item" data-testid={`badge-${badge}`}>
      <Icon size={32} weight="duotone" className={info.color} />
      <span className="mt-2 text-xs font-medium text-slate-600 text-center">{badgeName}</span>
    </div>
  );
};

export default ProfilePage;
