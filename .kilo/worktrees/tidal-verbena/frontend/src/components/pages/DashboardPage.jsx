import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { profileAPI } from '../../lib/api';
import { ProfileAnalyticsSection } from '../common/ProfileAnalyticsSection';
import { Navigation } from '../common/Navigation';
import { Button } from '../ui/button';
import { Card } from '../ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import {
  ChartLineUp,
  Eye,
  Users,
  Trophy,
  Target,
  Sparkle,
  Calendar,
  Briefcase,
  GraduationCap,
  Star,
  Article,
  Handshake,
  Pulse,
  ChartBar,
  Globe,
  Clock,
  ArrowRight
} from '@phosphor-icons/react';
import './DashboardPage.css';

const DashboardPage = () => {
  const { user: currentUser } = useAuth();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [analytics, setAnalytics] = useState(null);
  const [impactData, setImpactData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    if (currentUser?.id) {
      fetchDashboardData();
    }
  }, [currentUser?.id]);

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      const [analyticsRes, impactRes] = await Promise.all([
        profileAPI.getAnalytics(currentUser.id, 30),
        profileAPI.getImpactDashboard(currentUser.id)
      ]);
      setAnalytics(analyticsRes.data);
      setImpactData(impactRes.data);
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const StatCard = ({ icon: Icon, label, value, subValue, trend, color = 'text-slate-600', bgColor = 'bg-slate-50' }) => (
    <Card className="p-6 hover:shadow-md transition-all duration-300 border-0">
      <div className="flex items-start justify-between">
        <div className={`p-3 rounded-xl ${bgColor}`}>
          <Icon size={24} className={color} weight="fill" />
        </div>
        {trend !== undefined && (
          <span className={`text-xs font-medium flex items-center gap-0.5 ${
            trend >= 0 ? 'text-green-600' : 'text-red-600'
          }`}>
            {trend >= 0 ? <ChartLineUp size={14} /> : <ArrowRight size={14} className="rotate-180" />}
            {Math.abs(trend)}%
          </span>
        )}
      </div>
      <div className="mt-4">
        <p className="text-2xl font-bold text-slate-900">{value}</p>
        <p className="text-sm text-slate-500 mt-1">{label}</p>
        {subValue && <p className="text-xs text-slate-400 mt-1">{subValue}</p>}
      </div>
    </Card>
  );

  const AchievementBadge = ({ icon: Icon, title, description, unlocked, progress }) => (
    <div className={`p-4 rounded-xl border-2 ${unlocked ? 'border-amber-200 bg-amber-50' : 'border-slate-200 bg-slate-50'}`}>
      <div className="flex items-center gap-3">
        <div className={`p-2 rounded-lg ${unlocked ? 'bg-amber-100' : 'bg-slate-200'}`}>
          <Icon size={24} className={unlocked ? 'text-amber-600' : 'text-slate-400'} weight="fill" />
        </div>
        <div className="flex-1">
          <h4 className={`font-medium ${unlocked ? 'text-slate-900' : 'text-slate-500'}`}>{title}</h4>
          <p className="text-xs text-slate-500">{description}</p>
        </div>
        {progress !== undefined && (
          <div className="text-right">
            <p className="text-sm font-medium text-slate-900">{progress}%</p>
            <div className="w-16 h-1 bg-slate-200 rounded-full mt-1">
              <div className="h-full bg-amber-500 rounded-full" style={{ width: `${progress}%` }} />
            </div>
          </div>
        )}
      </div>
    </div>
  );

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--gcn-bg-base)]">
        <div className="p-6 pt-20">
          <div className="animate-pulse space-y-6">
            <div className="h-8 w-48 bg-slate-200 rounded"></div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {[1, 2, 3, 4].map(i => (
                <div key={i} className="h-24 bg-slate-200 rounded-xl"></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (!currentUser) {
    return <div className="min-h-screen bg-[var(--gcn-bg-base)]">Loading...</div>;
  }

  const profileViews = analytics?.views?.total || 0;
  const uniqueViewers = analytics?.views?.unique_viewers || 0;
  const recommendationsReceived = analytics?.recommendations?.total_received || 0;
  const impactPoints = impactData?.impact_points || 0;
  const solutionsCount = impactData?.solutions_count || 0;
  const eventsAttended = impactData?.events_attended || 0;
  const connectionsCount = impactData?.connections_count || 0;

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]">
      
      <div className="dashboard-container">
        {/* Header */}
        <div className="dashboard-header">
          <div>
            <h1 className="dashboard-title">My Dashboard</h1>
            <p className="dashboard-subtitle">Track your impact and engagement on GCN</p>
          </div>
          <Button 
            variant="outline" 
            onClick={() => navigate('/profile/' + currentUser.id)}
            className="dashboard-profile-btn"
          >
            View Full Profile
            <ArrowRight size={16} className="ml-2" />
          </Button>
        </div>

        {/* Overview Stats */}
        <div className="dashboard-section">
          <h2 className="section-title">Overview</h2>
          <div className="stats-grid">
            <StatCard
              icon={Eye}
              label="Profile Views"
              value={profileViews}
              subValue={`${uniqueViewers} unique`}
              color="text-blue-600"
              bgColor="bg-blue-50"
            />
            <StatCard
              icon={Users}
              label="Connections"
              value={connectionsCount}
              color="text-green-600"
              bgColor="bg-green-50"
            />
            <StatCard
              icon={Trophy}
              label="Impact Points"
              value={impactPoints}
              color="text-purple-600"
              bgColor="bg-purple-50"
            />
            <StatCard
              icon={Trophy}
              label="Recommendations"
              value={recommendationsReceived}
              color="text-amber-600"
              bgColor="bg-amber-50"
            />
          </div>
        </div>

        {/* Tabs */}
        <div className="dashboard-section">
          <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
            <TabsList className="dashboard-tabs-list">
              <TabsTrigger value="overview">Overview</TabsTrigger>
              <TabsTrigger value="analytics">Analytics</TabsTrigger>
              <TabsTrigger value="achievements">Achievements</TabsTrigger>
              <TabsTrigger value="activity">Pulse</TabsTrigger>
            </TabsList>

            <TabsContent value="overview" className="mt-6">
              <div className="grid md:grid-cols-2 gap-6">
                {/* Quick Stats */}
                <Card className="p-6 border-0">
                  <h3 className="text-lg font-semibold text-slate-900 mb-4 flex items-center gap-2">
                    <Pulse size={20} className="text-cyan-500" />
                    Quick Stats
                  </h3>
                  <div className="space-y-4">
                    <div className="flex justify-between items-center py-3 border-b border-slate-100">
                      <span className="text-slate-600">Solutions Posted</span>
                      <span className="font-medium text-slate-900">{solutionsCount}</span>
                    </div>
                    <div className="flex justify-between items-center py-3 border-b border-slate-100">
                      <span className="text-slate-600">Events Attended</span>
                      <span className="font-medium text-slate-900">{eventsAttended}</span>
                    </div>
                    <div className="flex justify-between items-center py-3 border-b border-slate-100">
                      <span className="text-slate-600">Active Connections</span>
                      <span className="font-medium text-slate-900">{connectionsCount}</span>
                    </div>
                    <div className="flex justify-between items-center py-3">
                      <span className="text-slate-600">Total Impact Points</span>
                      <span className="font-medium text-slate-900">{impactPoints}</span>
                    </div>
                  </div>
                </Card>

                {/* Recent Pulse */}
                <Card className="p-6 border-0">
                  <h3 className="text-lg font-semibold text-slate-900 mb-4 flex items-center gap-2">
                    <Clock size={20} className="text-purple-500" />
                    Recent Pulse
                  </h3>
                  <div className="space-y-3">
                    {impactData?.recent_activity?.slice(0, 5).map((activity, i) => (
                      <div key={i} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                        <div className="w-2 h-2 bg-cyan-500 rounded-full"></div>
                        <div className="flex-1">
                          <p className="text-sm text-slate-900">{activity.action}</p>
                          <p className="text-xs text-slate-500">{activity.time}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              </div>
            </TabsContent>

            <TabsContent value="analytics" className="mt-6">
              <ProfileAnalyticsSection userId={currentUser.id} />
            </TabsContent>

            <TabsContent value="achievements" className="mt-6">
              <div className="grid md:grid-cols-2 gap-6">
                <AchievementBadge
                  icon={Trophy}
                  title="First Connection"
                  description="Connect with your first peer"
                  unlocked={connectionsCount > 0}
                  progress={Math.min((connectionsCount / 5) * 100, 100)}
                />
                <AchievementBadge
                  icon={Article}
                  title="Thought Leader"
                  description="Post your first solution"
                  unlocked={solutionsCount > 0}
                  progress={Math.min((solutionsCount / 3) * 100, 100)}
                />
                <AchievementBadge
                  icon={Globe}
                  title="Global Citizen"
                  description="Attend an international event"
                  unlocked={eventsAttended > 0}
                  progress={Math.min((eventsAttended / 2) * 100, 100)}
                />
                <AchievementBadge
                  icon={Star}
                  title="Impact Maker"
                  description="Reach 100 impact points"
                  unlocked={impactPoints >= 100}
                  progress={Math.min((impactPoints / 100) * 100, 100)}
                />
                <AchievementBadge
                  icon={Handshake}
                  title="Network Builder"
                  description="Build 10+ connections"
                  unlocked={connectionsCount >= 10}
                  progress={Math.min((connectionsCount / 10) * 100, 100)}
                />
                <AchievementBadge
                  icon={Sparkle}
                  title="Engagement Champion"
                  description="Get 50+ profile views"
                  unlocked={profileViews >= 50}
                  progress={Math.min((profileViews / 50) * 100, 100)}
                />
              </div>
            </TabsContent>

            <TabsContent value="activity" className="mt-6">
              <Card className="border-0">
                <div className="p-6">
                  <h3 className="text-lg font-semibold text-slate-900 mb-4 flex items-center gap-2">
                    <ChartBar size={20} className="text-green-500" />
                    Engagement Timeline
                  </h3>
                  {analytics?.views?.by_day?.length > 0 ? (
                    <div className="space-y-4">
                      {analytics.views.by_day.slice(-10).map((day, i) => (
                        <div key={i} className="flex items-center gap-4 p-3 bg-slate-50 rounded-lg">
                          <div className="w-20 text-sm text-slate-500">{day.date}</div>
                          <div className="flex-1">
                            <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
                              <div 
                                className="h-full bg-gradient-to-r from-cyan-500 to-blue-500" 
                                style={{ width: `${Math.min((day.views / Math.max(...analytics.views.by_day.map(d => d.views))) * 100, 100)}%` }}
                              ></div>
                            </div>
                          </div>
                          <div className="w-12 text-right font-medium text-slate-900">{day.views}</div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-center py-8 text-slate-500">
                      <p>No activity data yet</p>
                      <p className="text-sm mt-1">Share your profile to get started</p>
                    </div>
                  )}
                </div>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      </div>

    </div>
  );
};

export default DashboardPage;