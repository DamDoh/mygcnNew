import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import api from '../../../lib/api';
import { UserAvatar } from '../UserAvatar';
import { Button } from '../../ui/button';
import { Progress } from '../../ui/progress';
import {
  ChartBar,
  Users,
  TrendUp,
  CheckCircle,
  Clock,
  Warning,
  Download,
  Calendar,
  Target,
  ChatCircle,
  ThumbsUp
} from '@phosphor-icons/react';

const AnalyticsDashboard = ({ roomId, canManage }) => {
  const { t } = useTranslation();
  const [dashboard, setDashboard] = useState(null);
  const [participation, setParticipation] = useState([]);
  const [engagement, setEngagement] = useState([]);
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  
  useEffect(() => {
    fetchDashboard();
    fetchParticipation();
    fetchEngagement();
    fetchProgress();
  }, [roomId]);
  
  const fetchDashboard = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/analytics/dashboard`);
      setDashboard(response.data);
    } catch (error) {
      console.error('Failed to fetch dashboard:', error);
    } finally {
      setLoading(false);
    }
  };
  
  const fetchParticipation = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/analytics/participation?period=weekly`);
      setParticipation(response.data.participation_metrics || []);
    } catch (error) {
      console.error('Failed to fetch participation:', error);
    }
  };
  
  const fetchEngagement = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/analytics/engagement`);
      setEngagement(response.data.engagement_scores || []);
    } catch (error) {
      console.error('Failed to fetch engagement:', error);
    }
  };
  
  const fetchProgress = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/analytics/progress`);
      setProgress(response.data);
    } catch (error) {
      console.error('Failed to fetch progress:', error);
    }
  };
  
  const handleExport = async (format = 'json') => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/analytics/export?format=${format}`);
      // In a real app, we'd trigger a download
      toast.success(`Report exported in ${format.toUpperCase()} format`);
    } catch (error) {
      toast.error(t('toast.failed_to_export_report'));
    }
  };
  
  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="animate-spin w-6 h-6 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full"></div>
      </div>
    );
  }
  
  return (
    <div className="space-y-6">
      {/* Tab Navigation */}
      <div className="flex items-center gap-2 border-b border-slate-200 pb-2">
        <button
          onClick={() => setActiveTab('overview')}
          className={`px-4 py-2 text-sm font-medium rounded-lg ${
            activeTab === 'overview'
              ? 'bg-[var(--gcn-brand-primary)] text-white'
              : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <ChartBar size={16} className="inline mr-2" />
          {t('councilRooms.analytics.overview')}
        </button>
        <button
          onClick={() => setActiveTab('participation')}
          className={`px-4 py-2 text-sm font-medium rounded-lg ${
            activeTab === 'participation'
              ? 'bg-[var(--gcn-brand-primary)] text-white'
              : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <Users size={16} className="inline mr-2" />
          {t('councilRooms.analytics.participation')}
        </button>
        <button
          onClick={() => setActiveTab('engagement')}
          className={`px-4 py-2 text-sm font-medium rounded-lg ${
            activeTab === 'engagement'
              ? 'bg-[var(--gcn-brand-primary)] text-white'
              : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <TrendUp size={16} className="inline mr-2" />
          {t('councilRooms.analytics.engagement')}
        </button>
        <button
          onClick={() => setActiveTab('progress')}
          className={`px-4 py-2 text-sm font-medium rounded-lg ${
            activeTab === 'progress'
              ? 'bg-[var(--gcn-brand-primary)] text-white'
              : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <Target size={16} className="inline mr-2" />
          {t('councilRooms.analytics.progress')}
        </button>
      </div>
      
      {/* Overview Tab */}
      {activeTab === 'overview' && dashboard && (
        <div className="space-y-6">
          {/* Stats Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-blue-100 rounded-lg">
                  <Users size={20} className="text-blue-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">
                    {dashboard.overview.total_members}
                  </p>
                  <p className="text-sm text-slate-500">{t('common.members')}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-green-100 rounded-lg">
                  <CheckCircle size={20} className="text-green-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">
                    {dashboard.overview.completed_tasks}
                  </p>
                  <p className="text-sm text-slate-500">{t('common.completed')}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-amber-100 rounded-lg">
                  <Clock size={20} className="text-amber-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">
                    {dashboard.overview.overdue_tasks}
                  </p>
                  <p className="text-sm text-slate-500">{t('common.overdue')}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-purple-100 rounded-lg">
                  <ChatCircle size={20} className="text-purple-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">
                    {dashboard.overview.total_messages}
                  </p>
                  <p className="text-sm text-slate-500">{t('common.messages')}</p>
                </div>
              </div>
            </div>
          </div>
          
          {/* Progress Section */}
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h3 className="font-semibold text-slate-900 mb-4">{t('councilRooms.analytics.overallProgress')}</h3>
            <div className="flex items-center gap-4">
              <Progress 
                value={dashboard.overview.progress_percentage} 
                className="flex-1 h-3"
              />
              <span className="text-lg font-bold text-slate-900">
                {dashboard.overview.progress_percentage}%
              </span>
            </div>
            <div className="grid grid-cols-3 gap-4 mt-4 text-center">
              <div>
                <p className="text-2xl font-bold text-slate-900">
                  {dashboard.overview.total_tasks}
                </p>
                <p className="text-sm text-slate-500">{t('common.totalTasks')}</p>
              </div>
              <div>
                <p className="text-2xl font-bold text-green-600">
                  {dashboard.overview.completed_tasks}
                </p>
                <p className="text-sm text-slate-500">{t('common.completed')}</p>
              </div>
              <div>
                <p className="text-2xl font-bold text-amber-600">
                  {dashboard.overview.total_tasks - dashboard.overview.completed_tasks}
                </p>
                <p className="text-sm text-slate-500">{t('common.remaining')}</p>
              </div>
            </div>
          </div>
          
          {/* Upcoming Meetings & Top Contributors */}
          <div className="grid md:grid-cols-2 gap-4">
            <div className="bg-white rounded-xl border border-slate-200 p-6">
              <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
                <Calendar size={18} />
                Upcoming Meetings
              </h3>
              {dashboard.upcoming_meetings?.length > 0 ? (
                <div className="space-y-3">
                  {dashboard.upcoming_meetings.slice(0, 3).map((meeting) => (
                    <div key={meeting.id} className="p-3 bg-slate-50 rounded-lg">
                      <p className="font-medium text-slate-900">{meeting.title}</p>
                      <p className="text-sm text-slate-500">
                        {new Date(meeting.scheduled_at).toLocaleDateString()}
                      </p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-slate-400 text-center py-4">{t('councilRooms.analytics.noUpcomingMeetings')}</p>
              )}
            </div>
            
            <div className="bg-white rounded-xl border border-slate-200 p-6">
              <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
                <ThumbsUp size={18} />
                Top Contributors
              </h3>
              {dashboard.top_contributors?.length > 0 ? (
                <div className="space-y-3">
                  {dashboard.top_contributors.map((contributor, index) => (
                    <div key={contributor.user_id} className="flex items-center gap-3">
                      <span className="w-6 h-6 rounded-full bg-[var(--gcn-brand-primary)] text-white text-sm flex items-center justify-center">
                        {index + 1}
                      </span>
                      <div className="w-8 h-8 rounded-full bg-slate-200 overflow-hidden">
                        {contributor.avatar_url ? (
                          <img src={contributor.avatar_url} alt="" className="w-full h-full object-cover" />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center text-slate-500 text-xs">
                            {contributor.user_name?.charAt(0)}
                          </div>
                        )}
                      </div>
                      <div className="flex-1">
                        <p className="font-medium text-slate-900">{contributor.user_name}</p>
                      </div>
                      <span className="text-sm text-slate-500">
                        {contributor.messages} messages
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-slate-400 text-center py-4">{t('councilRooms.analytics.noContributorsYet')}</p>
              )}
            </div>
          </div>
          
          {/* Export Button */}
          {canManage && (
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => handleExport('json')}>
                <Download size={16} className="mr-2" />
                Export JSON
              </Button>
              <Button variant="outline" onClick={() => handleExport('csv')}>
                <Download size={16} className="mr-2" />
                Export CSV
              </Button>
            </div>
          )}
        </div>
      )}
      
      {/* Participation Tab */}
      {activeTab === 'participation' && (
        <div className="space-y-4">
          <h3 className="font-semibold text-slate-900">{t('councilRooms.analytics.memberParticipation')}</h3>
          {participation.length === 0 ? (
            <p className="text-slate-400 text-center py-8">{t('councilRooms.analytics.noParticipationData')}</p>
          ) : (
            <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
              <table className="w-full">
                <thead className="bg-slate-50">
                  <tr>
                    <th className="px-4 py-3 text-left text-sm font-medium text-slate-600">{t('common.member')}</th>
                    <th className="px-4 py-3 text-left text-sm font-medium text-slate-600">
                      <ChatCircle size={14} className="inline mr-1" />
                      {t('analytics.messages')}
                    </th>
                    <th className="px-4 py-3 text-left text-sm font-medium text-slate-600">
                      <CheckCircle size={14} className="inline mr-1" />
                      Tasks
                    </th>
                    <th className="px-4 py-3 text-left text-sm font-medium text-slate-600">
                      <ThumbsUp size={14} className="inline mr-1" />
                      Votes
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {participation.map((member) => (
                    <tr key={member.user_id} className="hover:bg-slate-50">
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <div className="w-8 h-8 rounded-full bg-slate-200 overflow-hidden">
                            {member.avatar_url ? (
                              <img src={member.avatar_url} alt="" className="w-full h-full object-cover" />
                            ) : (
                              <div className="w-full h-full flex items-center justify-center text-slate-500 text-xs">
                                {member.user_name?.charAt(0)}
                              </div>
                            )}
                          </div>
                          <span className="font-medium text-slate-900">{member.user_name}</span>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-slate-600">{member.messages_sent}</td>
                      <td className="px-4 py-3 text-slate-600">{member.tasks_completed}</td>
                      <td className="px-4 py-3 text-slate-600">{member.decisions_voted}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
      
      {/* Engagement Tab */}
      {activeTab === 'engagement' && (
        <div className="space-y-4">
          <h3 className="font-semibold text-slate-900">{t('councilRooms.analytics.engagementScores')}</h3>
          {engagement.length === 0 ? (
            <p className="text-slate-400 text-center py-8">{t('councilRooms.analytics.noEngagementData')}</p>
          ) : (
            <div className="space-y-3">
              {engagement.map((member, index) => (
                <div
                  key={member.user_id}
                  className="bg-white rounded-xl border border-slate-200 p-4"
                >
                  <div className="flex items-center gap-4">
                    <span className={`w-8 h-8 rounded-full flex items-center justify-center text-white font-bold ${
                      index === 0 ? 'bg-amber-500' :
                      index === 1 ? 'bg-slate-400' :
                      index === 2 ? 'bg-amber-700' :
                      'bg-slate-200 text-slate-600'
                    }`}>
                      {index + 1}
                    </span>
                    <div className="w-10 h-10 rounded-full bg-slate-200 overflow-hidden">
                      {member.avatar_url ? (
                        <img src={member.avatar_url} alt="" className="w-full h-full object-cover" />
                      ) : (
                        <div className="w-full h-full flex items-center justify-center text-slate-500">
                          {member.user_name?.charAt(0)}
                        </div>
                      )}
                    </div>
                    <div className="flex-1">
                      <p className="font-medium text-slate-900">{member.user_name}</p>
                      <p className="text-sm text-slate-500">{member.role}</p>
                    </div>
                    <div className="text-right">
                      <p className="text-2xl font-bold text-[var(--gcn-brand-primary)]">
                        {member.score}
                      </p>
                      <p className="text-xs text-slate-500">points</p>
                    </div>
                  </div>
                  {/* Breakdown */}
                  <div className="grid grid-cols-6 gap-2 mt-3 pt-3 border-t border-slate-100">
                    <div className="text-center">
                      <p className="text-xs text-slate-500">{t('common.messages')}</p>
                      <p className="font-medium text-slate-700">{member.breakdown?.messages || 0}</p>
                    </div>
                    <div className="text-center">
                      <p className="text-xs text-slate-500">{t('common.tasks')}</p>
                      <p className="font-medium text-slate-700">{member.breakdown?.tasks || 0}</p>
                    </div>
                    <div className="text-center">
                      <p className="text-xs text-slate-500">{t('common.voting')}</p>
                      <p className="font-medium text-slate-700">{member.breakdown?.voting || 0}</p>
                    </div>
                    <div className="text-center">
                      <p className="text-xs text-slate-500">{t('common.discussion')}</p>
                      <p className="font-medium text-slate-700">{member.breakdown?.discussions || 0}</p>
                    </div>
                    <div className="text-center">
                      <p className="text-xs text-slate-500">{t('common.meetings')}</p>
                      <p className="font-medium text-slate-700">{member.breakdown?.meetings || 0}</p>
                    </div>
                    <div className="text-center">
                      <p className="text-xs text-slate-500">{t('common.resources')}</p>
                      <p className="font-medium text-slate-700">{member.breakdown?.resources || 0}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
      
      {/* Progress Tab */}
      {activeTab === 'progress' && progress && (
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h3 className="font-semibold text-slate-900 mb-4">{t('councilRooms.analytics.taskSummary')}</h3>
            <div className="grid grid-cols-4 gap-4 text-center">
              <div>
                <p className="text-3xl font-bold text-slate-900">{progress.tasks_summary.total}</p>
                <p className="text-sm text-slate-500">{t('common.total')}</p>
              </div>
              <div>
                <p className="text-3xl font-bold text-green-600">{progress.tasks_summary.completed}</p>
                <p className="text-sm text-slate-500">{t('common.completed')}</p>
              </div>
              <div>
                <p className="text-3xl font-bold text-blue-600">{progress.tasks_summary.in_progress}</p>
                <p className="text-sm text-slate-500">{t('common.inProgress')}</p>
              </div>
              <div>
                <p className="text-3xl font-bold text-red-600">{progress.tasks_summary.blocked}</p>
                <p className="text-sm text-slate-500">{t('common.blocked')}</p>
              </div>
            </div>
            <div className="mt-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-medium text-slate-700">{t('councilRooms.analytics.overallProgress')}</span>
                <span className="text-sm text-slate-500">{progress.overall_progress}%</span>
              </div>
              <Progress value={progress.overall_progress} className="h-2" />
            </div>
          </div>
          
          {progress.milestones_achieved?.length > 0 && (
            <div className="bg-white rounded-xl border border-slate-200 p-6">
              <h3 className="font-semibold text-slate-900 mb-4">{t('councilRooms.analytics.milestonesAchieved')}</h3>
              <div className="flex gap-2">
                {progress.milestones_achieved.map((milestone, i) => (
                  <span
                    key={i}
                    className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm"
                  >
                    Milestone {i + 1}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default AnalyticsDashboard;