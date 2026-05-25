import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { formatRelativeTime } from '../../../lib/utils';
import { toast } from 'sonner';
import api from '../../../lib/api';
import { UserAvatar } from '../UserAvatar';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { Textarea } from '../../ui/textarea';
import { Label } from '../../ui/label';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../../ui/dialog';
import {
  ChatCircle,
  Plus,
  MapPin,
  Lock,
  ThumbsUp,
  Trash,
  ArrowBendUpRight,
  MagnifyingGlass
} from '@phosphor-icons/react';

const DiscussionThreads = ({ roomId, canManage }) => {
  const { t } = useTranslation();
  const [discussions, setDiscussions] = useState([]);
  const [selectedThread, setSelectedThread] = useState(null);
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [replyDialogOpen, setReplyDialogOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  
  // Forms
  const [newDiscussion, setNewDiscussion] = useState({
    title: '',
    content: '',
    tags: ''
  });
  
  const [replyContent, setReplyContent] = useState('');
  
  useEffect(() => {
    fetchDiscussions();
  }, [roomId]);
  
  const fetchDiscussions = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/discussions`);
      setDiscussions(response.data.discussions || []);
    } catch (error) {
      console.error('Failed to fetch discussions:', error);
    } finally {
      setLoading(false);
    }
  };
  
  const fetchThreadDetails = async (threadId) => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/discussions/${threadId}`);
      setSelectedThread(response.data);
    } catch (error) {
      console.error('Failed to fetch thread:', error);
      toast.error(t('toast.failed_to_load_discussion'));
    }
  };
  
  const handleCreateDiscussion = async () => {
    if (!newDiscussion.title.trim() || !newDiscussion.content.trim()) {
      toast.error(t('toast.please_fill_in_all_required_fields'));
      return;
    }
    
    try {
      const discussionData = {
        title: newDiscussion.title,
        content: newDiscussion.content,
        tags: newDiscussion.tags ? newDiscussion.tags.split(',').map(t => t.trim()) : []
      };
      const response = await api.post(`/council-rooms/${roomId}/discussions`, discussionData);
      setDiscussions([response.data, ...discussions]);
      setCreateDialogOpen(false);
      setNewDiscussion({ title: '', content: '', tags: '' });
      toast.success(t('toast.discussion_created'));
    } catch (error) {
      toast.error(t('toast.failed_to_create_discussion'));
    }
  };
  
  const handleReply = async () => {
    if (!replyContent.trim()) return;
    
    try {
      const response = await api.post(
        `/council-rooms/${roomId}/discussions/${selectedThread.id}/reply`,
        { content: replyContent }
      );
      setSelectedThread({
        ...selectedThread,
        replies: [...selectedThread.replies, response.data]
      });
      setReplyDialogOpen(false);
      setReplyContent('');
      toast.success(t('toast.reply_added'));
    } catch (error) {
      toast.error(t('toast.failed_to_add_reply'));
    }
  };
  
  const handleLike = async (threadId) => {
    try {
      await api.post(`/council-rooms/${roomId}/discussions/${threadId}/like`);
      fetchDiscussions();
    } catch (error) {
      toast.error(t('toast.failed_to_like'));
    }
  };
  
  const handleUnlike = async (threadId) => {
    try {
      await api.delete(`/council-rooms/${roomId}/discussions/${threadId}/like`);
      fetchDiscussions();
    } catch (error) {
      toast.error(t('toast.failed_to_unlike'));
    }
  };
  
  const handleDeleteDiscussion = async (threadId) => {
    if (!confirm('Are you sure you want to delete this discussion?')) return;
    
    try {
      await api.delete(`/council-rooms/${roomId}/discussions/${threadId}`);
      setDiscussions(discussions.filter(d => d.id !== threadId));
      if (selectedThread?.id === threadId) {
        setSelectedThread(null);
      }
      toast.success(t('toast.discussion_deleted'));
    } catch (error) {
      toast.error(t('toast.failed_to_delete_discussion'));
    }
  };
  
  const handlePin = async (threadId, isPinned) => {
    try {
      await api.patch(`/council-rooms/${roomId}/discussions/${threadId}`, {
        is_pinned: !isPinned
      });
      fetchDiscussions();
      toast.success(isPinned ? t('toast.unpinned') : t('toast.pinned'));
    } catch (error) {
      toast.error(t('toast.failed_to_update'));
    }
  };
  
  // Filter discussions by search
  const filteredDiscussions = discussions.filter(d => 
    d.title?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    d.content?.toLowerCase().includes(searchQuery.toLowerCase())
  );
  
  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="animate-spin w-6 h-6 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full"></div>
      </div>
    );
  }
  
  return (
    <div className="space-y-6">
      {/* Discussion List */}
      {!selectedThread ? (
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
              <ChatCircle size={20} className="text-blue-500" />
              Discussions
            </h2>
            <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
              <DialogTrigger asChild>
                <Button size="sm" className="btn-primary">
                  <Plus size={16} className="mr-1" />
                  New Discussion
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>{t('councilRooms.discussion.startDiscussion')}</DialogTitle>
                </DialogHeader>
                <div className="space-y-4">
                  <div>
                    <Label>{t('common.titleRequired')}</Label>
                    <Input
                      value={newDiscussion.title}
                      onChange={(e) => setNewDiscussion({ ...newDiscussion, title: e.target.value })}
                      placeholder="Discussion topic"
                    />
                  </div>
                  <div>
                    <Label>{t('common.contentRequired')}</Label>
                    <Textarea
                      value={newDiscussion.content}
                      onChange={(e) => setNewDiscussion({ ...newDiscussion, content: e.target.value })}
                      placeholder="Share your thoughts..."
                      rows={5}
                    />
                  </div>
                  <div>
                    <Label>{t('common.tagsCommaSeparated')}</Label>
                    <Input
                      value={newDiscussion.tags}
                      onChange={(e) => setNewDiscussion({ ...newDiscussion, tags: e.target.value })}
                      placeholder="important, question, idea"
                    />
                  </div>
                  <Button onClick={handleCreateDiscussion} className="btn-primary w-full">
                    Post Discussion
                  </Button>
                </div>
              </DialogContent>
            </Dialog>
          </div>
          
          {/* Search */}
          <div className="relative mb-4">
            <MagnifyingGlass size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <Input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search discussions..."
              className="pl-10"
            />
          </div>
          
          {filteredDiscussions.length === 0 ? (
            <div className="text-center py-12 text-slate-400">
              <ChatCircle size={48} className="mx-auto mb-2 opacity-50" />
              <p>{t('councilRooms.discussion.noDiscussionsYet')}</p>
              <p className="text-sm">{t('councilRooms.discussion.startConversation')}</p>
            </div>
          ) : (
            <div className="space-y-3">
              {filteredDiscussions.map((discussion) => (
                <div
                  key={discussion.id}
                  className={`bg-white rounded-xl border border-slate-200 p-4 hover:shadow-md transition-shadow cursor-pointer ${
                    discussion.is_pinned ? 'border-blue-200 bg-blue-50' : ''
                  }`}
                  onClick={() => fetchThreadDetails(discussion.id)}
                >
                  <div className="flex items-start gap-3">
                    <div className="flex-1">
                      <div className="flex items-center gap-2">
                        {discussion.is_pinned && (
                          <MapPin size={14} className="text-blue-500" />
                        )}
                        {discussion.is_locked && (
                          <Lock size={14} className="text-slate-400" />
                        )}
                        <h3 className="font-medium text-slate-900">{discussion.title}</h3>
                      </div>
                      <p className="text-sm text-slate-600 mt-1 line-clamp-2">
                        {discussion.content}
                      </p>
                      <div className="flex items-center gap-4 mt-3">
                        <span className="text-xs text-slate-500">
                          by {discussion.created_by_name}
                        </span>
                        <span className="text-xs text-slate-500">
                          {formatRelativeTime(discussion.created_at)}
                        </span>
                        <span className="text-xs text-slate-500">
                          {discussion.reply_count || 0} replies
                        </span>
                        {discussion.tags?.length > 0 && (
                          <div className="flex gap-1">
                            {discussion.tags.slice(0, 2).map((tag, i) => (
                              <span
                                key={i}
                                className="px-2 py-0.5 bg-slate-100 text-slate-600 text-xs rounded"
                              >
                                {tag}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                    
                    {/* Actions */}
                    <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleLike(discussion.id)}
                      >
                        <ThumbsUp size={16} />
                        <span className="ml-1 text-xs">{discussion.likes?.length || 0}</span>
                      </Button>
                      {canManage && (
                        <>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handlePin(discussion.id, discussion.is_pinned)}
                          >
                            <MapPin size={16} />
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            className="text-red-500"
                            onClick={() => handleDeleteDiscussion(discussion.id)}
                          >
                            <Trash size={16} />
                          </Button>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        /* Thread Detail */
        <div>
          <div className="flex items-center justify-between mb-4">
            <button
              onClick={() => setSelectedThread(null)}
              className="text-sm text-slate-600 hover:text-[var(--gcn-brand-primary)]"
            >
              ← Back to discussions
            </button>
          </div>
          
          {/* Main Post */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 mb-4">
            <div className="flex items-center gap-3 mb-4">
              {selectedThread.creator_avatar ? (
                <img 
                  src={selectedThread.creator_avatar} 
                  alt="" 
                  className="w-10 h-10 rounded-full"
                />
              ) : (
                <div className="w-10 h-10 bg-slate-200 rounded-full flex items-center justify-center">
                  <span className="text-slate-500">
                    {selectedThread.created_by_name?.charAt(0)}
                  </span>
                </div>
              )}
              <div>
                <p className="font-medium text-slate-900">{selectedThread.created_by_name}</p>
                <p className="text-xs text-slate-500">{formatRelativeTime(selectedThread.created_at)}</p>
              </div>
            </div>
            <h2 className="text-xl font-semibold text-slate-900 mb-3">
              {selectedThread.title}
            </h2>
            <p className="text-slate-700 whitespace-pre-wrap">{selectedThread.content}</p>
            {selectedThread.tags?.length > 0 && (
              <div className="flex gap-2 mt-4">
                {selectedThread.tags.map((tag, i) => (
                  <span
                    key={i}
                    className="px-2 py-1 bg-slate-100 text-slate-600 text-sm rounded"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            )}
            <div className="flex items-center gap-4 mt-4 pt-4 border-t border-slate-100">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  const hasLiked = selectedThread.likes?.includes(window.__userId);
                  if (hasLiked) {
                    handleUnlike(selectedThread.id).then(fetchThreadDetails(selectedThread.id));
                  } else {
                    handleLike(selectedThread.id).then(fetchThreadDetails(selectedThread.id));
                  }
                }}
              >
                <ThumbsUp size={16} />
                <span className="ml-1">{selectedThread.likes?.length || 0}</span>
              </Button>
              {!selectedThread.is_locked && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setReplyDialogOpen(true)}
                >
                  <ArrowBendUpRight size={16} className="mr-1" />
                  Reply
                </Button>
              )}
            </div>
          </div>
          
          {/* Replies */}
          <div className="space-y-4">
            <h3 className="font-medium text-slate-700">
              Replies ({selectedThread.replies?.length || 0})
            </h3>
            {selectedThread.replies?.map((reply) => (
              <div
                key={reply.id}
                className="bg-white rounded-xl border border-slate-200 p-4 ml-6"
              >
                <div className="flex items-center gap-2 mb-2">
                  {reply.user_avatar ? (
                    <img 
                      src={reply.user_avatar} 
                      alt="" 
                      className="w-8 h-8 rounded-full"
                    />
                  ) : (
                    <div className="w-8 h-8 bg-slate-200 rounded-full flex items-center justify-center">
                      <span className="text-slate-500 text-sm">
                        {reply.created_by_name?.charAt(0)}
                      </span>
                    </div>
                  )}
                  <span className="font-medium text-slate-900">{reply.created_by_name}</span>
                  <span className="text-xs text-slate-500">{formatRelativeTime(reply.created_at)}</span>
                </div>
                <p className="text-slate-700">{reply.content}</p>
              </div>
            ))}
          </div>
          
          {/* Reply Dialog */}
          <Dialog open={replyDialogOpen} onOpenChange={setReplyDialogOpen}>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>{t('councilRooms.discussion.addReply')}</DialogTitle>
              </DialogHeader>
              <div className="space-y-4">
                <Textarea
                  value={replyContent}
                  onChange={(e) => setReplyContent(e.target.value)}
                  placeholder="Write your reply..."
                  rows={4}
                />
                <Button onClick={handleReply} className="btn-primary w-full">
                  Post Reply
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        </div>
      )}
    </div>
  );
};

export default DiscussionThreads;