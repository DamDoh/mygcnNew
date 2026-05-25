import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { pulseAPI, solutionsAPI } from '../../lib/api';
import { formatRelativeTime, SECTORS, METRICS } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { SectorBadge } from '../common/SectorBadge';
import { Button } from '../ui/button';
import { toast } from 'sonner';
import {
  Lightning,
  Globe,
  TrendUp,
  Target,
  ArrowRight,
  Sparkle,
  ChartLineUp,
  Warning,
  CheckCircle
} from '@phosphor-icons/react';

const PulsePage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [alerts, setAlerts] = useState(null);
  const [quests, setQuests] = useState(null);
  const [trendingSolutions, setTrendingSolutions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPulseData();
  }, []);

  const fetchPulseData = async () => {
    try {
      const [alertsRes, questsRes, solutionsRes] = await Promise.all([
        pulseAPI.getAlerts(),
        pulseAPI.getQuests(),
        solutionsAPI.list({ limit: 5 })
      ]);
      setAlerts(alertsRes.data);
      setQuests(questsRes.data);
      setTrendingSolutions(solutionsRes.data.solutions || []);
    } catch (error) {
      console.error('Failed to fetch pulse data:', error);
    } finally {
      setLoading(false);
    }
  };

  const userSector = SECTORS[user?.sector] || SECTORS['B'];

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="pulse-page">
      <Navigation />
      
      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        {/* Header */}
        <div className="text-center mb-10">
          <div className="inline-flex items-center gap-2 px-4 py-2 bg-amber-100 rounded-full text-amber-700 text-sm font-medium mb-4">
            <div className="pulse-alert w-2 h-2 rounded-full bg-amber-500" />
            AI-Powered Intelligence
          </div>
          <h1 className="text-4xl font-serif font-bold text-slate-900 tracking-tight">
            Pulse AI
          </h1>
          <p className="text-lg text-slate-600 mt-2 max-w-2xl mx-auto">
            Your personalized briefing on global trends, challenges, and opportunities
            for the <span className="font-semibold" style={{ color: userSector.color }}>{userSector.name}</span> sector
          </p>
        </div>

        {loading ? (
          <div className="space-y-6">
            {[1, 2, 3].map(i => (
              <div key={i} className="gcn-card p-6 animate-pulse">
                <div className="h-6 bg-slate-200 rounded w-1/3 mb-4" />
                <div className="h-4 bg-slate-100 rounded w-full mb-2" />
                <div className="h-4 bg-slate-100 rounded w-2/3" />
              </div>
            ))}
          </div>
        ) : (
          <div className="grid lg:grid-cols-3 gap-8">
            {/* Main Content */}
            <div className="lg:col-span-2 space-y-6">
              {/* Global Alerts */}
              <div className="gcn-card overflow-hidden">
                <div className="p-4 bg-gradient-to-r from-red-600 to-orange-600 text-white">
                  <h2 className="font-semibold flex items-center gap-2">
                    <Lightning size={20} weight="fill" />
                    Global Pulse Alerts
                  </h2>
                </div>
                <div className="p-6">
                  {alerts?.ai_alerts ? (
                    <div className="prose prose-slate max-w-none">
                      {typeof alerts.ai_alerts === 'string' ? (
                        <div className="text-slate-700 leading-relaxed whitespace-pre-wrap">
                          {formatAIResponse(alerts.ai_alerts)}
                        </div>
                      ) : (
                        <p className="text-slate-600">Analyzing global trends...</p>
                      )}
                    </div>
                  ) : (
                    <div className="text-center py-8">
                      <Globe size={48} className="mx-auto text-slate-300" />
                      <p className="mt-2 text-slate-500">No active alerts at this time</p>
                    </div>
                  )}
                </div>
              </div>

              {/* Impact Quests */}
              <div className="gcn-card overflow-hidden">
                <div className="p-4 bg-gradient-to-r from-purple-600 to-indigo-600 text-white">
                  <h2 className="font-semibold flex items-center gap-2">
                    <Target size={20} weight="fill" />
                    Your Impact Quests
                  </h2>
                  <p className="text-sm text-white/70 mt-1">Personalized actions based on your sector and activity</p>
                </div>
                <div className="p-6">
                  {quests?.quests ? (
                    <div className="prose prose-slate max-w-none">
                      {typeof quests.quests === 'string' ? (
                        <div className="text-slate-700 leading-relaxed whitespace-pre-wrap">
                          {formatAIResponse(quests.quests)}
                        </div>
                      ) : (
                        <p className="text-slate-600">Generating personalized quests...</p>
                      )}
                    </div>
                  ) : (
                    <div className="text-center py-8">
                      <Target size={48} className="mx-auto text-slate-300" />
                      <p className="mt-2 text-slate-500">No quests available</p>
                    </div>
                  )}
                </div>
              </div>

              {/* Trending Solutions from Your Sector */}
              {alerts?.trending_solutions?.length > 0 && (
                <div className="gcn-card p-6">
                  <h2 className="font-semibold text-slate-900 flex items-center gap-2 mb-4">
                    <TrendUp size={20} className="text-green-600" />
                    Trending in Your Sector
                  </h2>
                  <div className="space-y-3">
                    {alerts.trending_solutions.map((solution) => (
                      <div 
                        key={solution.id}
                        className="p-4 bg-slate-50 rounded-lg cursor-pointer hover:bg-slate-100 transition-colors"
                        onClick={() => navigate(`/solutions/${solution.id}`)}
                        data-testid={`trending-solution-${solution.id}`}
                      >
                        <div className="flex items-start gap-3">
                          <div className="flex-1">
                            <h3 className="font-medium text-slate-900">{solution.title}</h3>
                            <div className="flex items-center gap-3 mt-2 text-sm">
                              <span className="flex items-center gap-1 text-green-600">
                                <CheckCircle size={14} />
                                {Math.round(solution.consensus_score || 0)}% consensus
                              </span>
                              <div className="flex gap-1">
                                {(solution.sector_tags || []).slice(0, 3).map(tag => (
                                  <SectorBadge key={tag} sector={tag} size="small" />
                                ))}
                              </div>
                            </div>
                          </div>
                          <ArrowRight size={18} className="text-slate-400 mt-1" />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Sidebar */}
            <div className="space-y-6">
              {/* Sector Status */}
              <div className="gcn-card p-6">
                <h3 className="font-semibold text-slate-900 mb-4">Your Sector</h3>
                <div 
                  className="p-4 rounded-lg text-white"
                  style={{ backgroundColor: userSector.color }}
                >
                  <p className="text-2xl font-serif font-bold">{user?.sector}</p>
                  <p className="text-sm text-white/80">{userSector.name}</p>
                </div>
                <div className="mt-4 grid grid-cols-2 gap-3 text-center">
                  <div className="p-3 bg-slate-50 rounded-lg">
                    <p className="font-mono text-xl font-bold text-slate-900">{user?.trust_score || 0}</p>
                    <p className="text-xs text-slate-500">Trust Score</p>
                  </div>
                  <div className="p-3 bg-slate-50 rounded-lg">
                    <p className="font-mono text-xl font-bold text-slate-900">{user?.impact_points || 0}</p>
                    <p className="text-xs text-slate-500">Impact Points</p>
                  </div>
                </div>
              </div>

              {/* Quick Actions */}
              <div className="gcn-card p-6">
                <h3 className="font-semibold text-slate-900 mb-4">Quick Actions</h3>
                <div className="space-y-3">
                  <Button 
                    className="w-full justify-start" 
                    variant="outline"
                    onClick={() => navigate('/solutions')}
                  >
                    <Sparkle size={18} className="mr-2 text-amber-500" />
                    Browse Solutions
                  </Button>
                  <Button 
                    className="w-full justify-start" 
                    variant="outline"
                    onClick={() => navigate('/network')}
                  >
                    <Globe size={18} className="mr-2 text-blue-500" />
                    Find Connections
                  </Button>
                  <Button 
                    className="w-full justify-start" 
                    variant="outline"
                    onClick={() => navigate('/events')}
                  >
                    <ChartLineUp size={18} className="mr-2 text-green-500" />
                    Upcoming Events
                  </Button>
                </div>
              </div>

              {/* Metric Categories */}
              <div className="gcn-card p-6">
                <h3 className="font-semibold text-slate-900 mb-4">{t('councilRooms.impactMetrics')}</h3>
                <div className="space-y-2">
                  {METRICS.map((metric) => (
                    <div 
                      key={metric}
                      className={`p-3 rounded-lg capitalize metric-${metric} cursor-pointer hover:opacity-80 transition-opacity`}
                      onClick={() => navigate(`/solutions?metric=${metric}`)}
                    >
                      {metric}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
};

// Helper to format AI response (clean up JSON if returned as string)
const formatAIResponse = (response) => {
  if (!response) return 'No data available';
  
  // If it looks like JSON, try to format it nicely
  if (response.trim().startsWith('[') || response.trim().startsWith('{')) {
    try {
      const parsed = JSON.parse(response);
      if (Array.isArray(parsed)) {
        return parsed.map((item, idx) => (
          <div key={item.id || item.title || `pulse-item-${idx}`} className="mb-4 p-4 bg-slate-50 rounded-lg">
            {item.title && <h4 className="font-semibold text-slate-900">{item.title}</h4>}
            {item.description && <p className="text-sm text-slate-600 mt-1">{item.description}</p>}
            {item.severity && (
              <span className={`inline-block mt-2 px-2 py-0.5 rounded text-xs font-medium ${
                item.severity === 'high' ? 'bg-red-100 text-red-700' :
                item.severity === 'medium' ? 'bg-amber-100 text-amber-700' :
                'bg-green-100 text-green-700'
              }`}>
                {item.severity}
              </span>
            )}
          </div>
        ));
      }
      return JSON.stringify(parsed, null, 2);
    } catch {
      // Not valid JSON, return as-is - this is expected for plain text responses
      console.debug('Pulse response is plain text, not JSON');
    }
  }
  
  return response;
};

export default PulsePage;
