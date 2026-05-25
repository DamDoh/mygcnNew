import React, { useState, useEffect, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { profileAPI, connectionsAPI } from '../../lib/api';
import { useAuth } from '../../context/AuthContext';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { Label } from '../ui/label';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import { toast } from 'sonner';
import { UserAvatar } from './UserAvatar';
import { formatRelativeTime } from '../../lib/utils';
import {
  Quotes,
  Plus,
  PaperPlaneTilt,
  Pencil,
  Trash,
  Eye,
  EyeSlash,
  Check,
  X,
  UserCircle,
  Buildings,
  Clock,
  CaretDown,
  CaretUp
} from '@phosphor-icons/react';

// Request Recommendation Dialog
const RequestRecommendationDialog = ({ open, onClose, userId, connections, onRequested }) => {
  const [loading, setLoading] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [formData, setFormData] = useState({
    relationship: '',
    message: ''
  });

  useEffect(() => {
    if (open) {
      setSelectedUser(null);
      setSearchQuery('');
      setFormData({ relationship: '', message: '' });
    }
  }, [open]);

  const filteredConnections = useMemo(() => {
    if (!searchQuery) return connections;
    const query = searchQuery.toLowerCase();
    return connections.filter(c => 
      c.full_name?.toLowerCase().includes(query) ||
      c.headline?.toLowerCase().includes(query)
    );
  }, [connections, searchQuery]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedUser) {
      toast.error(t('toast.please_select_a_connection'));
      return;
    }
    if (!formData.relationship.trim()) {
      toast.error(t('toast.please_describe_your_relationship'));
      return;
    }

    setLoading(true);
    try {
      await profileAPI.requestRecommendation(userId, {
        recommender_id: selectedUser.id,
        relationship: formData.relationship,
        message: formData.message || null
      });
      toast.success(`Recommendation requested from ${selectedUser.full_name}`);
      onRequested();
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_send_request'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Quotes size={24} className="text-amber-600" />
            Request a Recommendation
          </DialogTitle>
          <DialogDescription>
            Ask a connection to write a recommendation for your profile
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4 py-4">
          {/* Connection Selection */}
          <div>
            <Label>Select Connection *</Label>
            <Input
              placeholder={t('common.searchConnections')}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="mt-1.5 mb-2"
            />
            <div className="max-h-48 overflow-y-auto border rounded-lg divide-y">
              {filteredConnections.length === 0 ? (
                <div className="p-4 text-center text-slate-500 text-sm">
                  No connections found
                </div>
              ) : (
                filteredConnections.map(conn => (
                  <button
                    key={conn.id}
                    type="button"
                    onClick={() => setSelectedUser(conn)}
                    className={`w-full flex items-center gap-3 p-3 hover:bg-slate-50 transition-colors text-left ${
                      selectedUser?.id === conn.id ? 'bg-amber-50 border-l-2 border-amber-500' : ''
                    }`}
                  >
                    <UserAvatar user={conn} size="sm" />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-slate-900 truncate">{conn.full_name}</p>
                      <p className="text-xs text-slate-500 truncate">{conn.headline || conn.organization}</p>
                    </div>
                    {selectedUser?.id === conn.id && (
                      <Check size={18} className="text-amber-600" />
                    )}
                  </button>
                ))
              )}
            </div>
          </div>

          {/* Relationship */}
          <div>
            <Label htmlFor="relationship">How do you know each other? *</Label>
            <Input
              id="relationship"
              placeholder={t('recommendations.contextPlaceholder')}
              value={formData.relationship}
              onChange={(e) => setFormData({ ...formData, relationship: e.target.value })}
              required
              className="mt-1.5"
            />
          </div>

          {/* Optional Message */}
          <div>
            <Label htmlFor="message">Personal Message (Optional)</Label>
            <Textarea
              id="message"
              placeholder={t('common.personalNote')}
              value={formData.message}
              onChange={(e) => setFormData({ ...formData, message: e.target.value })}
              className="mt-1.5 min-h-[80px]"
            />
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              <X size={18} className="mr-2" />
              Cancel
            </Button>
            <Button type="submit" className="btn-gold" disabled={loading || !selectedUser}>
              {loading ? (
                <span className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Sending...
                </span>
              ) : (
                <>
                  <PaperPlaneTilt size={18} className="mr-2" />
                  Send Request
                </>
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};

// Write Recommendation Dialog
const WriteRecommendationDialog = ({ open, onClose, request, onWritten }) => {
  const [loading, setLoading] = useState(false);
  const [content, setContent] = useState('');
  const [relationship, setRelationship] = useState('');

  useEffect(() => {
    if (open && request) {
      setContent('');
      setRelationship(request.relationship || '');
    }
  }, [open, request]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (content.length < 50) {
      toast.error(t('toast.recommendation_must_be_at_least_50_characters'));
      return;
    }

    setLoading(true);
    try {
      await profileAPI.writeRecommendation(request.id, {
        content,
        relationship: relationship || null
      });
      toast.success(t('toast.recommendation_submitted'));
      onWritten();
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_submit_recommendation'));
    } finally {
      setLoading(false);
    }
  };

  if (!request) return null;

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Pencil size={24} className="text-blue-600" />
            Write a Recommendation
          </DialogTitle>
          <DialogDescription>
            Write a recommendation for {request.requester?.full_name}
          </DialogDescription>
        </DialogHeader>

        {/* Requester Info */}
        <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
          <UserAvatar user={request.requester} size="md" />
          <div>
            <p className="font-medium text-slate-900">{request.requester?.full_name}</p>
            <p className="text-sm text-slate-500">{request.requester?.headline}</p>
          </div>
        </div>

        {request.request_message && (
          <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg">
            <p className="text-sm text-amber-800">
              <strong>Their message:</strong> "{request.request_message}"
            </p>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Relationship */}
          <div>
            <Label htmlFor="rel">{t('recommendations.yourRelationship')}</Label>
            <Input
              id="rel"
              placeholder={t('recommendations.relationshipPlaceholder')}
              value={relationship}
              onChange={(e) => setRelationship(e.target.value)}
              className="mt-1.5"
            />
          </div>

          {/* Recommendation Content */}
          <div>
            <Label htmlFor="content">Your Recommendation *</Label>
            <Textarea
              id="content"
              placeholder={t('profile.recommendationPlaceholder')}
              value={content}
              onChange={(e) => setContent(e.target.value)}
              className="mt-1.5 min-h-[150px]"
              required
            />
            <p className="text-xs text-slate-500 mt-1">
              {content.length}/3000 characters (minimum 50)
            </p>
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              <X size={18} className="mr-2" />
              Cancel
            </Button>
            <Button 
              type="submit" 
              className="btn-gold" 
              disabled={loading || content.length < 50}
            >
              {loading ? (
                <span className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Submitting...
                </span>
              ) : (
                <>
                  <Check size={18} className="mr-2" />
                  Submit Recommendation
                </>
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};

// Single Recommendation Card
const RecommendationCard = ({ recommendation, isOwner, onToggleVisibility, onDelete }) => {
  const [expanded, setExpanded] = useState(false);
  const contentPreviewLength = 200;
  const needsExpand = recommendation.content?.length > contentPreviewLength;

  return (
    <div className="group relative border-b border-slate-100 last:border-0 py-6 first:pt-0">
      {/* Recommender Info */}
      <div className="flex items-start gap-4">
        <UserAvatar user={recommendation.recommender} size="md" />
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between">
            <div>
              <h4 className="font-semibold text-slate-900">
                {recommendation.recommender?.full_name}
              </h4>
              <p className="text-sm text-slate-600">
                {recommendation.recommender?.headline || recommendation.recommender?.position}
              </p>
              {recommendation.recommender?.organization && (
                <p className="text-sm text-slate-500 flex items-center gap-1">
                  <Buildings size={14} />
                  {recommendation.recommender.organization}
                </p>
              )}
            </div>
            
            {isOwner && (
              <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                <button
                  onClick={() => onToggleVisibility(recommendation.id, !recommendation.is_visible)}
                  className="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg"
                  title={recommendation.is_visible ? 'Hide' : 'Show'}
                >
                  {recommendation.is_visible ? <Eye size={18} /> : <EyeSlash size={18} />}
                </button>
                <button
                  onClick={() => onDelete(recommendation.id)}
                  className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg"
                  title={t('recommendations.deleteRecommendation')}
                >
                  <Trash size={18} />
                </button>
              </div>
            )}
          </div>

          {/* Relationship */}
          <p className="text-xs text-slate-500 mt-1 flex items-center gap-1">
            <Clock size={12} />
            {recommendation.relationship}
            {recommendation.written_at && (
              <span className="ml-2">• {formatRelativeTime(recommendation.written_at)}</span>
            )}
          </p>
        </div>
      </div>

      {/* Quote Content */}
      <div className="mt-4 relative pl-4 border-l-2 border-amber-300">
        <Quotes size={20} className="absolute -left-2.5 -top-1 text-amber-400 bg-white" />
        <p className="text-slate-700 whitespace-pre-wrap">
          {expanded || !needsExpand 
            ? recommendation.content 
            : `${recommendation.content.slice(0, contentPreviewLength)}...`
          }
        </p>
        {needsExpand && (
          <button
            onClick={() => setExpanded(!expanded)}
            className="text-sm text-amber-600 hover:text-amber-700 mt-2 flex items-center gap-1"
          >
            {expanded ? (
              <>{t('recommendations.showLess')} <CaretUp size={14} /></>
            ) : (
              <>{t('recommendations.showMore')} <CaretDown size={14} /></>
            )}
          </button>
        )}
      </div>

      {/* Hidden indicator */}
      {isOwner && !recommendation.is_visible && (
        <div className="mt-2 text-xs text-slate-400 flex items-center gap-1">
          <EyeSlash size={12} />
          Hidden from profile
        </div>
      )}
    </div>
  );
};

// Pending Requests Card
const PendingRequestCard = ({ request, type, onWrite, onDecline }) => {
  const user = type === 'to_write' ? request.requester : request.recommender;
  
  return (
    <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
      <UserAvatar user={user} size="sm" />
      <div className="flex-1 min-w-0">
        <p className="font-medium text-slate-900 truncate">{user?.full_name}</p>
        <p className="text-xs text-slate-500">{request.relationship}</p>
      </div>
      {type === 'to_write' ? (
        <div className="flex items-center gap-2">
          <Button size="sm" variant="outline" onClick={() => onDecline(request.id)}>
            <X size={14} />
          </Button>
          <Button size="sm" className="btn-gold" onClick={() => onWrite(request)}>
            <Pencil size={14} className="mr-1" />
            Write
          </Button>
        </div>
      ) : (
        <span className="text-xs text-slate-400 flex items-center gap-1">
          <Clock size={12} />
          Pending
        </span>
      )}
    </div>
  );
};

// Main Recommendations Section Component
export const RecommendationsSection = ({ userId, isOwner = false }) => {
  const { t } = useTranslation();
  const { user: currentUser } = useAuth();
  const [recommendations, setRecommendations] = useState([]);
  const [pendingRequests, setPendingRequests] = useState({ to_write: [], awaiting: [] });
  const [connections, setConnections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showRequestDialog, setShowRequestDialog] = useState(false);
  const [showWriteDialog, setShowWriteDialog] = useState(false);
  const [selectedRequest, setSelectedRequest] = useState(null);

  const fetchData = async () => {
    try {
      const [recsRes, connectionsRes] = await Promise.all([
        profileAPI.getRecommendations(userId),
        isOwner ? connectionsAPI.list() : Promise.resolve({ data: { connections: [] } })
      ]);
      setRecommendations(recsRes.data.recommendations || []);
      setConnections(connectionsRes.data?.connections || []);

      if (isOwner) {
        const pendingRes = await profileAPI.getPendingRecommendations(userId);
        setPendingRequests(pendingRes.data || { to_write: [], awaiting: [] });
      }
    } catch (error) {
      console.error('Failed to fetch recommendations:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (userId) {
      fetchData();
    }
  }, [userId, isOwner]);

  const handleToggleVisibility = async (recId, isVisible) => {
    try {
      await profileAPI.updateRecommendation(recId, { is_visible: isVisible });
      toast.success(isVisible ? t('toast.recommendation_shown') : t('toast.recommendation_hidden'));
      fetchData();
    } catch (error) {
      toast.error(t('toast.failed_to_update_visibility'));
    }
  };

  const handleDelete = async (recId) => {
    if (!confirm('Are you sure you want to delete this recommendation?')) return;
    
    try {
      await profileAPI.deleteRecommendation(recId);
      toast.success(t('toast.recommendation_deleted'));
      fetchData();
    } catch (error) {
      toast.error(t('toast.failed_to_delete_recommendation'));
    }
  };

  const handleDecline = async (recId) => {
    if (!confirm('Decline this recommendation request?')) return;
    
    try {
      await profileAPI.declineRecommendation(recId);
      toast.success(t('toast.request_declined'));
      fetchData();
    } catch (error) {
      toast.error(t('toast.failed_to_decline_request'));
    }
  };

  const handleOpenWrite = (request) => {
    setSelectedRequest(request);
    setShowWriteDialog(true);
  };

  if (loading) {
    return (
      <div className="gcn-card p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-slate-200 rounded w-1/4" />
          <div className="h-32 bg-slate-200 rounded" />
        </div>
      </div>
    );
  }

  const hasToWrite = pendingRequests.to_write?.length > 0;
  const hasAwaiting = pendingRequests.awaiting?.length > 0;

  return (
    <div className="space-y-6">
      {/* Pending Requests Section (Owner Only) */}
      {isOwner && (hasToWrite || hasAwaiting) && (
        <div className="gcn-card p-6">
          <h3 className="text-lg font-semibold text-slate-900 mb-4">Pending Recommendations</h3>
          
          {hasToWrite && (
            <div className="mb-4">
              <p className="text-sm text-slate-500 mb-2">Requests to write ({pendingRequests.to_write.length})</p>
              <div className="space-y-2">
                {pendingRequests.to_write.map(req => (
                  <PendingRequestCard 
                    key={req.id} 
                    request={req} 
                    type="to_write"
                    onWrite={handleOpenWrite}
                    onDecline={handleDecline}
                  />
                ))}
              </div>
            </div>
          )}
          
          {hasAwaiting && (
            <div>
              <p className="text-sm text-slate-500 mb-2">Awaiting response ({pendingRequests.awaiting.length})</p>
              <div className="space-y-2">
                {pendingRequests.awaiting.map(req => (
                  <PendingRequestCard 
                    key={req.id} 
                    request={req} 
                    type="awaiting"
                  />
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Main Recommendations List */}
      <div className="gcn-card p-6">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
            <Quotes size={22} className="text-amber-600" />
            Recommendations
            {recommendations.length > 0 && (
              <span className="text-sm font-normal text-slate-500">({recommendations.length})</span>
            )}
          </h3>
          {isOwner && (
            <Button variant="outline" size="sm" onClick={() => setShowRequestDialog(true)}>
              <Plus size={16} className="mr-1" />
              Ask for Recommendation
            </Button>
          )}
        </div>

        {recommendations.length === 0 ? (
          <div className="text-center py-12 text-slate-500">
            <Quotes size={40} className="mx-auto mb-3 opacity-30" />
            <p className="font-medium">No recommendations yet</p>
            {isOwner ? (
              <p className="text-sm mt-1">
                Ask your connections for recommendations to build credibility
              </p>
            ) : (
              <p className="text-sm mt-1">
                This user hasn't received any recommendations yet
              </p>
            )}
            {isOwner && (
              <Button 
                variant="link" 
                onClick={() => setShowRequestDialog(true)} 
                className="mt-3 text-amber-600"
              >
                Request your first recommendation
              </Button>
            )}
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {recommendations.map((rec) => (
              <RecommendationCard
                key={rec.id}
                recommendation={rec}
                isOwner={isOwner}
                onToggleVisibility={handleToggleVisibility}
                onDelete={handleDelete}
              />
            ))}
          </div>
        )}
      </div>

      {/* Request Dialog */}
      <RequestRecommendationDialog
        open={showRequestDialog}
        onClose={() => setShowRequestDialog(false)}
        userId={userId}
        connections={connections}
        onRequested={fetchData}
      />

      {/* Write Dialog */}
      <WriteRecommendationDialog
        open={showWriteDialog}
        onClose={() => {
          setShowWriteDialog(false);
          setSelectedRequest(null);
        }}
        request={selectedRequest}
        onWritten={fetchData}
      />
    </div>
  );
};

export default RecommendationsSection;
