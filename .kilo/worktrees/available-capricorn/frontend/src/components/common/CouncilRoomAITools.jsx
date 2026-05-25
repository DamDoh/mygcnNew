import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../ui/button';
import { Textarea } from '../ui/textarea';
import DOMPurify from 'dompurify';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import { Badge } from '../ui/badge';
import { toast } from 'sonner';
import api from '../../lib/api';
import {
  Brain,
  Sparkle,
  ListChecks,
  ChartLineUp,
  UsersFour,
  FileText,
  Lightning,
  SpinnerGap,
  Copy,
  CheckCircle,
  ArrowsClockwise,
  Check
} from '@phosphor-icons/react';

// AI Summary Dialog
export const AISummaryDialog = ({ open, onOpenChange, roomId, onSuccess }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [summary, setSummary] = useState(null);
  const [messageLimit, setMessageLimit] = useState(50);

  const generateSummary = async () => {
    setLoading(true);
    try {
      const response = await api.post(`/council-rooms/${roomId}/ai/summary`, {
        message_limit: messageLimit
      });
      setSummary(response.data);
      toast.success(t('councilRooms.ai.summaryGenerated'));
      if (onSuccess) onSuccess();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_generate_summary'));
    } finally {
      setLoading(false);
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(summary?.summary || '');
    toast.success(t('councilRooms.ai.copiedToClipboard'));
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Brain size={24} className="text-purple-600" />
            {t('councilRooms.ai.meetingSummary')}
          </DialogTitle>
        </DialogHeader>

        {!summary ? (
          <div className="space-y-4">
            <p className="text-sm text-slate-600">
              {t('councilRooms.ai.meetingSummaryDesc')}
            </p>

            <div>
              <label className="text-sm font-medium text-slate-700 dark:text-slate-300">{t('councilRooms.ai.messagesToAnalyze')}</label>
              <select
                value={messageLimit}
                onChange={(e) => setMessageLimit(Number(e.target.value))}
                className="w-full mt-1 px-3 py-2 border border-slate-200 rounded-lg"
              >
                <option value={20}>{t('councilRooms.ai.last20Messages')}</option>
                <option value={50}>{t('councilRooms.ai.last50Messages')}</option>
                <option value={100}>{t('councilRooms.ai.last100Messages')}</option>
              </select>
            </div>

            <Button
              onClick={generateSummary}
              disabled={loading}
              className="w-full btn-primary"
            >
              {loading ? (
                <>
                  <SpinnerGap size={18} className="animate-spin mr-2" />
                  {t('councilRooms.ai.analyzingDiscussions')}
                </>
              ) : (
                <>
                  <Sparkle size={18} className="mr-2" />
                  {t('councilRooms.ai.generateSummary')}
                </>
              )}
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <Badge className="bg-green-100 text-green-700">
                {summary.message_count} messages analyzed
              </Badge>
              <Button variant="ghost" size="sm" onClick={copyToClipboard}>
                <Copy size={16} className="mr-1" /> Copy
              </Button>
            </div>
            
            <div className="prose prose-sm max-w-none">
              <div 
                className="bg-slate-50 rounded-lg p-4 text-sm text-slate-700"
                dangerouslySetInnerHTML={{ 
                  __html: DOMPurify.sanitize(summary.summary, {
                    ALLOWED_TAGS: ['p', 'br', 'strong', 'em', 'ul', 'ol', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'code', 'pre'],
                    ALLOWED_ATTR: []
                  })
                }}
              />
            </div>
            
            <div className="flex gap-2">
              <Button variant="outline" onClick={() => setSummary(null)} className="flex-1">
                <ArrowsClockwise size={18} className="mr-2" />
                Generate New
              </Button>
              <Button onClick={() => onOpenChange(false)} className="flex-1 btn-primary">
                <Check size={18} className="mr-2" />
                Done
              </Button>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

// AI Action Items Dialog
export const AIActionItemsDialog = ({ open, onOpenChange, roomId }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const extractActions = async () => {
    setLoading(true);
    try {
      const response = await api.post(`/council-rooms/${roomId}/ai/extract-actions`, {
        message_limit: 30
      });
      setResult(response.data);
      toast.success(t('toast.action_items_extracted'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_extract_actions'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <ListChecks size={24} className="text-blue-600" />
            {t('councilRooms.ai.extractActions')}
          </DialogTitle>
        </DialogHeader>

        {!result ? (
          <div className="space-y-4">
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {t('councilRooms.ai.extractActionsDesc')}
            </p>

            <Button
              onClick={extractActions}
              disabled={loading}
              className="w-full btn-primary"
            >
              {loading ? (
                <>
                  <SpinnerGap size={18} className="animate-spin mr-2" />
                  {t('councilRooms.ai.extractingActionItems')}
                </>
              ) : (
                <>
                  <Lightning size={18} className="mr-2" />
                  {t('councilRooms.ai.extractActionItems')}
                </>
              )}
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            <Badge className="bg-blue-100 text-blue-700">
              {result.action_items?.length || 0} action items found
            </Badge>
            
            <div className="space-y-2">
              {result.action_items?.map((item, i) => (
                <div key={i} className="bg-slate-50 rounded-lg p-3 border border-slate-200">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1">
                      <p className="text-sm font-medium text-slate-800 dark:text-slate-200">{item.task}</p>
                      {item.owner && (
                        <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Owner: {item.owner}</p>
                      )}
                    </div>
                    <Badge className={
                      item.priority === 'high' ? 'bg-red-100 text-red-700' :
                      item.priority === 'medium' ? 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400' :
                      'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-300'
                    }>
                      {item.priority || 'medium'}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
            
            <div className="flex gap-2">
              <Button variant="outline" onClick={() => setResult(null)} className="flex-1">
                <ArrowsClockwise size={18} className="mr-2" />
                Extract Again
              </Button>
              <Button onClick={() => onOpenChange(false)} className="flex-1 btn-primary">
                <Check size={18} className="mr-2" />
                Done
              </Button>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

// AI Impact Analysis Dialog
export const AIImpactAnalysisDialog = ({ open, onOpenChange, roomId }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [analysis, setAnalysis] = useState(null);

  const analyzeImpact = async () => {
    setLoading(true);
    try {
      const response = await api.post(`/council-rooms/${roomId}/ai/impact-analysis`);
      setAnalysis(response.data);
      toast.success(t('toast.impact_analysis_complete'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_analyze_impact'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <ChartLineUp size={24} className="text-green-600" />
            {t('councilRooms.ai.impactAnalysis')}
          </DialogTitle>
        </DialogHeader>

        {!analysis ? (
          <div className="space-y-4">
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {t('councilRooms.ai.impactAnalysisDesc')}
            </p>

            <Button
              onClick={analyzeImpact}
              disabled={loading}
              className="w-full btn-primary"
            >
              {loading ? (
                <>
                  <SpinnerGap size={18} className="animate-spin mr-2" />
                  {t('councilRooms.ai.analyzingImpactPotential')}
                </>
              ) : (
                <>
                  <ChartLineUp size={18} className="mr-2" />
                  {t('councilRooms.ai.analyzeImpact')}
                </>
              )}
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Current Progress Stats */}
            <div className="grid grid-cols-2 gap-3">
              <div className="bg-blue-50 rounded-lg p-3 text-center">
                <p className="text-2xl font-bold text-blue-700">
                  {analysis.current_progress?.tasks_completed}/{analysis.current_progress?.total_tasks}
                </p>
                <p className="text-xs text-blue-600">Tasks Completed</p>
              </div>
              <div className="bg-green-50 rounded-lg p-3 text-center">
                <p className="text-2xl font-bold text-green-700">
                  {analysis.current_progress?.decisions_made}
                </p>
                <p className="text-xs text-green-600">Decisions Made</p>
              </div>
            </div>
            
            <div className="bg-slate-50 dark:bg-slate-700 rounded-lg p-4 whitespace-pre-wrap text-sm text-slate-700 dark:text-slate-300">
              {analysis.impact_analysis}
            </div>
            
            <Button onClick={() => onOpenChange(false)} className="w-full btn-primary">
              Done
            </Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

// AI Expert Recommendations Dialog
export const AIExpertRecommendationsDialog = ({ open, onOpenChange, roomId }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const getRecommendations = async () => {
    setLoading(true);
    try {
      const response = await api.post(`/council-rooms/${roomId}/ai/recommend-experts`);
      setResult(response.data);
      toast.success(t('toast.expert_recommendations_ready'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_get_recommendations'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <UsersFour size={24} className="text-amber-600" />
            {t('councilRooms.ai.expertFinder')}
          </DialogTitle>
        </DialogHeader>

        {!result ? (
          <div className="space-y-4">
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {t('councilRooms.ai.expertRecommendationsDesc')}
            </p>

            <Button
              onClick={getRecommendations}
              disabled={loading}
              className="w-full btn-primary"
            >
              {loading ? (
                <>
                  <SpinnerGap size={18} className="animate-spin mr-2" />
                  {t('councilRooms.ai.findingExperts')}
                </>
              ) : (
                <>
                  <UsersFour size={18} className="mr-2" />
                  {t('councilRooms.ai.getRecommendations')}
                </>
              )}
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Sector Coverage */}
            <div className="flex flex-wrap gap-2">
              <span className="text-sm text-slate-500 dark:text-slate-400">Current sectors:</span>
              {result.current_sectors?.map(s => (
                <Badge key={s} className="bg-green-100 text-green-700">{s}</Badge>
              ))}
              {result.missing_sectors?.length > 0 && (
                <>
                  <span className="text-sm text-slate-500 ml-2 dark:text-slate-400">Missing:</span>
                  {result.missing_sectors.map(s => (
                    <Badge key={s} className="bg-red-100 text-red-700">{s}</Badge>
                  ))}
                </>
              )}
            </div>
            
            <div className="bg-slate-50 dark:bg-slate-700 rounded-lg p-4 whitespace-pre-wrap text-sm text-slate-700 dark:text-slate-300">
              {result.recommendations}
            </div>
            
            {result.suggested_users?.length > 0 && (
              <div>
                <h4 className="text-sm font-medium text-slate-700 mb-2 dark:text-slate-300">Suggested Members</h4>
                <div className="space-y-2">
                  {result.suggested_users.map(user => (
                    <div key={user.id} className="flex items-center justify-between bg-white dark:bg-slate-700 rounded-lg p-3 border border-slate-200 dark:border-slate-600">
                      <div>
                        <p className="text-sm font-medium text-slate-800 dark:text-slate-200">{user.full_name}</p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">{user.headline}</p>
                      </div>
                      <Badge className="bg-blue-100 text-blue-700">Sector {user.sector}</Badge>
                    </div>
                  ))}
                </div>
              </div>
            )}
            
            <Button onClick={() => onOpenChange(false)} className="w-full btn-primary">
              Done
            </Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

// AI Briefing Generator Dialog
export const AIBriefingDialog = ({ open, onOpenChange, roomId }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [briefing, setBriefing] = useState(null);

  const generateBriefing = async () => {
    setLoading(true);
    try {
      const response = await api.post(`/council-rooms/${roomId}/ai/generate-briefing`);
      setBriefing(response.data);
      toast.success(t('toast.briefing_document_generated'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_generate_briefing'));
    } finally {
      setLoading(false);
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(briefing?.briefing || '');
    toast.success(t('toast.copied_to_clipboard_1'));
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <FileText size={24} className="text-indigo-600" />
            {t('councilRooms.ai.onboardingBrief')}
          </DialogTitle>
        </DialogHeader>

        {!briefing ? (
          <div className="space-y-4">
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {t('councilRooms.ai.briefingDesc')}
            </p>

            <Button
              onClick={generateBriefing}
              disabled={loading}
              className="w-full btn-primary"
            >
              {loading ? (
                <>
                  <SpinnerGap size={18} className="animate-spin mr-2" />
                  {t('councilRooms.ai.creatingBriefing')}
                </>
              ) : (
                <>
                  <FileText size={18} className="mr-2" />
                  {t('councilRooms.ai.generateBriefing')}
                </>
              )}
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h4 className="font-medium text-slate-800 dark:text-slate-200">{briefing.room_title}</h4>
                <p className="text-xs text-slate-500">{briefing.team_size} team members</p>
              </div>
              <Button variant="ghost" size="sm" onClick={copyToClipboard}>
                <Copy size={16} className="mr-1" /> Copy
              </Button>
            </div>
            
            <div className="bg-slate-50 dark:bg-slate-700 rounded-lg p-4 whitespace-pre-wrap text-sm text-slate-700 dark:text-slate-300 max-h-[400px] overflow-y-auto">
              {briefing.briefing}
            </div>
            
            <div className="flex gap-2">
              <Button variant="outline" onClick={() => setBriefing(null)} className="flex-1">
                <ArrowsClockwise size={18} className="mr-2" />
                Regenerate
              </Button>
              <Button onClick={() => onOpenChange(false)} className="flex-1 btn-primary">
                <Check size={18} className="mr-2" />
                Done
              </Button>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

// AI Tools Panel Component
export const AIToolsPanel = ({ roomId }) => {
  const { t } = useTranslation();
  const [summaryOpen, setSummaryOpen] = useState(false);
  const [actionsOpen, setActionsOpen] = useState(false);
  const [impactOpen, setImpactOpen] = useState(false);
  const [expertsOpen, setExpertsOpen] = useState(false);
  const [briefingOpen, setBriefingOpen] = useState(false);

  const tools = [
    { icon: Brain, label: t('councilRooms.ai.meetingSummary'), color: 'text-purple-600 bg-purple-100', onClick: () => setSummaryOpen(true) },
    { icon: ListChecks, label: t('councilRooms.ai.extractActions'), color: 'text-blue-600 bg-blue-100', onClick: () => setActionsOpen(true) },
    { icon: ChartLineUp, label: t('councilRooms.ai.impactAnalysis'), color: 'text-green-600 bg-green-100', onClick: () => setImpactOpen(true) },
    { icon: UsersFour, label: t('councilRooms.ai.expertFinder'), color: 'text-amber-600 bg-amber-100', onClick: () => setExpertsOpen(true) },
    { icon: FileText, label: t('councilRooms.ai.onboardingBrief'), color: 'text-indigo-600 bg-indigo-100', onClick: () => setBriefingOpen(true) },
  ];

  return (
    <>
      <div className="bg-gradient-to-r from-purple-50 to-blue-50 rounded-xl p-4 border border-purple-100">
        <div className="flex items-center gap-2 mb-3">
          <Sparkle size={20} className="text-purple-600" />
          <h3 className="font-semibold text-slate-800 dark:text-white">{t('councilRooms.aiIntelligence') || 'AI Intelligence'}</h3>
        </div>
        
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
          {tools.map((tool, i) => (
            <button
              key={i}
              onClick={tool.onClick}
              className="flex flex-col items-center gap-1 p-3 rounded-lg bg-white dark:bg-slate-700 hover:shadow-md transition-all border border-slate-100 dark:border-slate-600"
            >
              <div className={`w-8 h-8 rounded-full ${tool.color} flex items-center justify-center`}>
                <tool.icon size={16} />
              </div>
              <span className="text-xs text-slate-600 dark:text-slate-400 text-center">{tool.label}</span>
            </button>
          ))}
        </div>
      </div>

      <AISummaryDialog open={summaryOpen} onOpenChange={setSummaryOpen} roomId={roomId} />
      <AIActionItemsDialog open={actionsOpen} onOpenChange={setActionsOpen} roomId={roomId} />
      <AIImpactAnalysisDialog open={impactOpen} onOpenChange={setImpactOpen} roomId={roomId} />
      <AIExpertRecommendationsDialog open={expertsOpen} onOpenChange={setExpertsOpen} roomId={roomId} />
      <AIBriefingDialog open={briefingOpen} onOpenChange={setBriefingOpen} roomId={roomId} />
    </>
  );
};

export default AIToolsPanel;
