import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { profileAPI, connectionsAPI, solutionsAPI } from '../../lib/api';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { ProfileShareMeta } from '../common/ShareMeta';
import { ShareButton } from '../common/ShareButton';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { toast } from 'sonner';
import {
  ArrowLeft,
  MapPin,
  Globe,
  LinkedinLogo,
  Briefcase,
  Buildings,
  Users,
  Lightbulb,
  Trophy,
  CalendarCheck,
  Certificate,
  UserPlus,
  Check,
  Clock,
  House,
  Pencil
} from '@phosphor-icons/react';

const PublicProfilePage = () => {
  const { userId } = useParams();
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { user: currentUser, isLoggedIn } = useAuth();
  
  const [profile, setProfile] = useState(null);
  const [solutions, setSolutions] = useState([]);
  const [connectionStatus, setConnectionStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [connectLoading, setConnectLoading] = useState(false);

  const isOwnProfile = currentUser?.id === userId;

  useEffect(() => {
    fetchProfile();
  }, [userId]);

  const fetchProfile = async () => {
    setLoading(true);
    try {
      // Fetch public profile
      const profileRes = await profileAPI.getPublicProfile(userId);
      setProfile(profileRes.data);
      
      // Fetch user's solutions
      const solutionsRes = await solutionsAPI.list({ contributor_id: userId, limit: 3 });
      setSolutions(solutionsRes.data.solutions || []);
      
      // Check connection status if logged in
      if (isLoggedIn && !isOwnProfile) {
        try {
          const statusRes = await connectionsAPI.getStatus(userId);
          setConnectionStatus(statusRes.data.status);
        } catch (e) {
          setConnectionStatus(null);
        }
      }
    } catch (error) {
      console.error('Failed to fetch profile:', error);
      toast.error(t('toast.profile_not_found'));
      navigate('/');
    } finally {
      setLoading(false);
    }
  };

  const handleConnect = async () => {
    if (!isLoggedIn) {
      navigate('/login');
      return;
    }
    
    setConnectLoading(true);
    try {
      await connectionsAPI.sendRequest(userId);
      setConnectionStatus('pending');
      toast.success(t('toast.connection_request_sent'));
    } catch (error) {
      toast.error(t('toast.failed_to_send_connection_request'));
    } finally {
      setConnectLoading(false);
    }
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

  if (!profile) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Navigation />
        <div className="max-w-4xl mx-auto px-4 py-12 text-center">
          <h1 className="text-2xl font-bold text-slate-900">Profile Not Found</h1>
          <p className="text-slate-600 mt-2">This profile may be private or doesn't exist.</p>
          <Button onClick={() => navigate('/')} className="mt-6">
            <House size={18} className="mr-2" />
            Go Home
          </Button>
        </div>
      </div>
    );
  }

  const stats = [
    { label: 'Connections', value: profile.connections_count || 0, icon: Users },
    { label: 'Solutions', value: profile.solutions_count || 0, icon: Lightbulb },
    { label: 'Impact Points', value: profile.gamification?.total_points || 0, icon: Trophy },
    { label: 'Events Attended', value: profile.events_attended || 0, icon: CalendarCheck }
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      <Navigation />
      
      {/* Meta tags for sharing */}
      <ProfileShareMeta user={profile} />
      
      <main className="max-w-4xl mx-auto px-4 py-8">
        {/* Back button */}
        <button
          onClick={() => navigate(-1)}
          className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-6"
        >
          <ArrowLeft size={20} />
          <span>{t('common.back')}</span>
        </button>

        {/* Profile Header */}
        <div className="gcn-card overflow-hidden">
          {/* Cover gradient */}
          <div className="h-32 bg-gradient-to-r from-[var(--gcn-brand-primary)] to-[#1a4480]" />
          
          <div className="px-6 pb-6">
            {/* Avatar */}
            <div className="flex flex-col sm:flex-row sm:items-end gap-4 -mt-16">
              <UserAvatar 
                name={profile.full_name} 
                sector={profile.sector}
                size="xl"
                className="ring-4 ring-white"
              />
              
              <div className="flex-1 sm:pb-2">
                <div className="flex flex-wrap items-center gap-2">
                  <h1 className="text-2xl font-bold text-slate-900">{profile.full_name}</h1>
                  <SectorBadge sector={profile.sector} size="small" />
                </div>
                
                {profile.title && (
                  <p className="text-slate-600 mt-1 flex items-center gap-2">
                    <Briefcase size={16} />
                    {profile.title}
                    {profile.organization && (
                      <>
                        <span className="text-slate-400">at</span>
                        <Buildings size={16} />
                        {profile.organization}
                      </>
                    )}
                  </p>
                )}
                
                {profile.location && (
                  <p className="text-slate-500 text-sm mt-1 flex items-center gap-1">
                    <MapPin size={14} />
                    {profile.location}
                  </p>
                )}
              </div>
              
              {/* Actions */}
              <div className="flex gap-2 sm:pb-2">
                {isOwnProfile ? (
                  <Button onClick={() => navigate('/settings')} variant="outline">
                    <Pencil size={18} className="mr-2" />
                    Edit Profile
                  </Button>
                ) : (
                  <>
                    {connectionStatus === 'connected' ? (
                      <Badge className="bg-green-100 text-green-700 px-4 py-2">
                        <Check size={16} className="mr-1" />
                        Connected
                      </Badge>
                    ) : connectionStatus === 'pending' ? (
                      <Badge className="bg-amber-100 text-amber-700 px-4 py-2">
                        <Clock size={16} className="mr-1" />
                        Pending
                      </Badge>
                    ) : (
                      <Button 
                        onClick={handleConnect}
                        disabled={connectLoading}
                        className="bg-[var(--gcn-brand-primary)]"
                      >
                        <UserPlus size={18} className="mr-2" />
                        {connectLoading ? 'Sending...' : 'Connect'}
                      </Button>
                    )}
                  </>
                )}
                
                <ShareButton
                  title={profile.full_name}
                  description={`${profile.title || ''} ${profile.organization ? `at ${profile.organization}` : ''}`}
                  url={`/profile/${profile.id}`}
                />
              </div>
            </div>
            
            {/* Bio */}
            {profile.bio && (
              <p className="mt-6 text-slate-700 leading-relaxed">{profile.bio}</p>
            )}
            
            {/* Links */}
            <div className="flex flex-wrap gap-4 mt-4">
              {profile.linkedin_url && (
                <a 
                  href={profile.linkedin_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-1.5 text-sm text-[#0077B5] hover:underline"
                >
                  <LinkedinLogo size={18} weight="fill" />
                  LinkedIn Profile
                </a>
              )}
              {profile.website_url && (
                <a 
                  href={profile.website_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-1.5 text-sm text-slate-600 hover:underline"
                >
                  <Globe size={18} />
                  Website
                </a>
              )}
            </div>
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
          {stats.map((stat) => (
            <div key={stat.label} className="gcn-card p-4 text-center">
              <stat.icon size={24} className="mx-auto text-[var(--gcn-brand-primary)] mb-2" />
              <p className="text-2xl font-bold text-slate-900">{stat.value.toLocaleString()}</p>
              <p className="text-xs text-slate-500">{stat.label}</p>
            </div>
          ))}
        </div>

        {/* Badges & Achievements */}
        {profile.gamification?.badges?.length > 0 && (
          <div className="gcn-card p-6 mt-6">
            <h2 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
              <Certificate size={20} className="text-[#D4AF37]" />
              Achievements
            </h2>
            <div className="flex flex-wrap gap-2">
              {profile.gamification.badges.map((badge, index) => (
                <Badge 
                  key={index}
                  className="bg-amber-50 text-amber-700 border-amber-200"
                >
                  🏆 {badge}
                </Badge>
              ))}
            </div>
          </div>
        )}

        {/* Solutions */}
        {solutions.length > 0 && (
          <div className="gcn-card p-6 mt-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-slate-900 flex items-center gap-2">
                <Lightbulb size={20} className="text-green-600" />
                Living Solutions
              </h2>
              <Link 
                to={`/solutions?contributor=${userId}`}
                className="text-sm text-[var(--gcn-brand-primary)] hover:underline"
              >
                View all
              </Link>
            </div>
            <div className="space-y-3">
              {solutions.map((solution) => (
                <Link
                  key={solution.id}
                  to={`/solutions/${solution.id}`}
                  className="block p-3 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors"
                >
                  <h3 className="font-medium text-slate-900">{solution.title}</h3>
                  <p className="text-sm text-slate-500 mt-1 line-clamp-2">
                    {solution.problem_statement}
                  </p>
                  <div className="flex items-center gap-4 mt-2 text-xs text-slate-400">
                    <span>{solution.contributors?.length || 0} {t('solutions.contributors')}</span>
                    <span>{solution.endorsements_count || 0} {t('solutions.endorsements')}</span>
                  </div>
                </Link>
              ))}
            </div>
          </div>
        )}

        {/* CTA for non-logged in users */}
        {!isLoggedIn && (
          <div className="gcn-card p-8 mt-6 text-center bg-gradient-to-r from-[var(--gcn-brand-primary)] to-[#1a4480] text-white">
            <h2 className="text-xl font-bold mb-2">Join the Global Council of Nations</h2>
            <p className="text-blue-100 mb-6">
              Connect with {profile.full_name} and thousands of other global transformation leaders.
            </p>
            <Button 
              onClick={() => navigate('/register')}
              className="bg-[#D4AF37] text-[var(--gcn-brand-primary)] hover:bg-[#c9a430]"
            >
              Apply for Membership
            </Button>
          </div>
        )}
      </main>
    </div>
  );
};

export default PublicProfilePage;
