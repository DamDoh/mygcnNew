import React, { useState, useRef, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { feedAPI } from '../../../lib/api';
import { formatRelativeTime } from '../../../lib/utils';
import { UserAvatar } from '../../common/UserAvatar';
import CrisisFlagButton from '../../crisis/CrisisFlagButton';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { Textarea } from '../../ui/textarea';
import { toast } from 'sonner';
import { PaperPlaneTilt, X, Smiley, ThumbsUp, Heart, Sparkle, SmileySad, SmileyAngry } from '@phosphor-icons/react';
import { offlineQueue, ACTION_TYPES } from '../../../lib/offlineQueue';
import { useIsMobile } from '../../../hooks/useIsMobile';
import { useHapticFeedback } from '../../../hooks/useHapticFeedback';

// Keyboard height tracking for mobile
const useKeyboardHeight = () => {
  const [keyboardHeight, setKeyboardHeight] = useState(0);

  useEffect(() => {
    if (typeof window === 'undefined' || !window.visualViewport) return;

    const handleResize = () => {
      const viewport = window.visualViewport;
      const screenHeight = window.screen.height;
      const viewportHeight = viewport.height;
      // Keyboard is open if viewport is significantly smaller than screen
      const keyboardOpen = screenHeight - viewportHeight > 150;
      setKeyboardOpen(keyboardOpen);
      setKeyboardHeight(keyboardOpen ? screenHeight - viewportHeight : 0);
    };

    let keyboardOpen = false;
    window.visualViewport.addEventListener('resize', handleResize);
    window.visualViewport.addEventListener('scroll', handleResize);
    
    return () => {
      window.visualViewport.removeEventListener('resize', handleResize);
      window.visualViewport.removeEventListener('scroll', handleResize);
    };
  }, []);

  return keyboardHeight;
};

// Allowed reactions for comments
const COMMENT_REACTIONS = ['like', 'love', 'haha', 'wow', 'sad', 'angry'];

// Maximum comment length
const MAX_COMMENT_LENGTH = 5000;

// Reaction icon mapping (Lucide-style icons from Phosphor)
const REACTION_ICONS = {
  like: ThumbsUp,
  love: Heart,
  haha: Smiley,
  wow: Sparkle,
  sad: SmileySad,
  angry: SmileyAngry
};

export const CommentsSection = ({ post, currentUserId, onCommentAdded }) => {
  const { t } = useTranslation();
  const isMobile = useIsMobile();
  const haptics = useHapticFeedback();
  const [newComment, setNewComment] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [replyingTo, setReplyingTo] = useState(null);
  const [editingComment, setEditingComment] = useState(null);
  const [localComments, setLocalComments] = useState(post.comments || []);
  const [showAllComments, setShowAllComments] = useState(false);
  const [retryCount, setRetryCount] = useState(0);

  const textareaRef = useRef(null);
  const INITIAL_COMMENTS_COUNT = 5;

  // Keyboard handling for mobile
  const [keyboardHeight, setKeyboardHeight] = useState(0);

  useEffect(() => {
    if (typeof window === 'undefined' || !window.visualViewport) return;

    const handleViewportChange = () => {
      const viewport = window.visualViewport;
      const screenHeight = window.screen.height;
      const viewportHeight = viewport.height;
      const keyboardOpen = screenHeight - viewportHeight > 150;
      setKeyboardHeight(keyboardOpen ? screenHeight - viewportHeight : 0);
    };

    window.visualViewport.addEventListener('resize', handleViewportChange);
    window.visualViewport.addEventListener('scroll', handleViewportChange);
    
    return () => {
      window.visualViewport.removeEventListener('resize', handleViewportChange);
      window.visualViewport.removeEventListener('scroll', handleViewportChange);
    };
  }, []);

  // Sync localComments when post.comments updates from parent (e.g., via SSE)
  useEffect(() => {
    if (post.comments && Array.isArray(post.comments)) {
      setLocalComments(prev => {
        // Preserve any temporary reply/edit data and optimistic comments from prev state
        const tempData = new Map();
        prev.forEach(c => {
          if (c.tempReply || c.tempEdit || c.isOptimistic) {
            tempData.set(c.id, {
              tempReply: c.tempReply,
              tempEdit: c.tempEdit,
              isOptimistic: c.isOptimistic,
              pending: c.pending
            });
          }
        });
        
        // Start with server comments
        const merged = [...post.comments];
        
        // Merge temp data into matching comments
        merged.forEach(c => {
          if (tempData.has(c.id)) {
            const temp = tempData.get(c.id);
            merged[c.id] = { ...c, ...temp };
          }
        });
        
        // Add any optimistic comments not yet on server
        tempData.forEach((temp, id) => {
          if (temp.isOptimistic && !merged.some(c => c.id === id)) {
            const optimistic = prev.find(c => c.id === id);
            if (optimistic) merged.push(optimistic);
          }
        });
        
        return merged;
      });
    }
  }, [post.comments]);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = textareaRef.current.scrollHeight + 'px';
    }
  }, [newComment]);

  // Sanitize input to prevent XSS
  const sanitizeComment = (text) => {
    // Basic sanitization - remove HTML tags and dangerous characters
    return text
      .replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '')
      .replace(/<[^>]*>/g, '')
      .replace(/javascript:/gi, '')
      .trim();
  };

  const handleSubmitComment = async (e, parentCommentId = null) => {
    e.preventDefault();
    const rawContent = parentCommentId 
      ? localComments.find(c => c.id === parentCommentId)?.tempReply || newComment 
      : newComment;
    
    const commentContent = sanitizeComment(rawContent).slice(0, MAX_COMMENT_LENGTH);
    
    if (!commentContent.trim()) {
      toast.error(t('feed.commentEmpty'));
      return;
    }

    // Create optimistic comment object
    const optimisticId = `temp-${Date.now()}`;
    const optimisticComment = {
      id: optimisticId,
      author_id: currentUserId,
      author_name: 'You',
      content: commentContent,
      created_at: new Date().toISOString(),
      reactions: {},
      isOptimistic: true,
      pending: true
    };

    if (parentCommentId) {
      // Optimistic reply
      setLocalComments(prev => prev.map(c => {
        if (c.id === parentCommentId) {
          return { 
            ...c, 
            replies: [...(c.replies || []), optimisticComment],
            tempReply: ''
          };
        }
        return c;
      }));
      setReplyingTo(null);
    } else {
      // Optimistic top-level comment
      setLocalComments(prev => [optimisticComment, ...prev]);
      setNewComment('');
    }

    // If offline, queue the comment and keep optimistic
    if (!navigator.onLine) {
      try {
        const endpoint = parentCommentId
          ? `/api/feed/comments/${parentCommentId}/reply`
          : `/api/feed/posts/${post.id}/comment`;

        await offlineQueue.queueAction({
          type: ACTION_TYPES.COMMENT_CREATE,
          endpoint: endpoint,
          method: 'POST',
          data: {
            content: commentContent,
            parent_comment_id: parentCommentId || null,
            post_id: post.id
          },
          priority: 'high',
          metadata: {
            postId: post.id,
            parentCommentId: parentCommentId,
            contentPreview: commentContent.substring(0, 100)
          }
        });
        // Optimistic comment already added, just show success toast
        toast.success(t('feed.commentQueuedOffline'));
        setSubmitting(false);
        return;
      } catch (error) {
        // Remove optimistic comment on queue failure
        if (parentCommentId) {
          setLocalComments(prev => prev.map(c => {
            if (c.id === parentCommentId) {
              return { ...c, replies: c.replies.filter(r => r.id === optimisticId) };
            }
            return c;
          }));
        } else {
          setLocalComments(prev => prev.filter(c => c.id !== optimisticId));
        }
        toast.error(t('feed.offlineQueueFailed'));
        setSubmitting(false);
        return;
      }
    }

    // Online: attempt direct API call
    setSubmitting(true);
    setRetryCount(0);

    try {
      let response;
      if (parentCommentId) {
        response = await feedAPI.replyToComment(parentCommentId, { content: commentContent });
        // Replace optimistic with real comment
        setLocalComments(prev => prev.map(c => {
          if (c.id === parentCommentId) {
            return {
              ...c,
              replies: [...(c.replies || []).filter(r => r.id !== optimisticId), response.data.reply],
              tempReply: ''
            };
          }
          return c;
        }));
      } else {
        response = await feedAPI.addComment(post.id, { content: commentContent });
        // Replace optimistic with real comment and notify parent
        setLocalComments(prev => prev.map(c =>
          c.id === optimisticId ? { ...response.data.comment, isOptimistic: false, pending: false } : c
        ));
        if (onCommentAdded) {
          onCommentAdded(post.id, response.data.comment);
        }
      }
      toast.success(t('feed.commentAdded'));
      haptics.success();
    } catch (error) {
      console.error('Comment failed:', error);
      haptics.error();
      // Retry logic (up to 3 times)
      if (retryCount < 3) {
        setRetryCount(prev => prev + 1);
        toast.warning(t('feed.retryingComment'));
        setTimeout(() => handleRetryComment(commentContent, parentCommentId, optimisticId), 1000 * (retryCount + 1));
        return;
      }
      // Remove optimistic comment on final failure
      if (parentCommentId) {
        setLocalComments(prev => prev.map(c => {
          if (c.id === parentCommentId) {
            return {
              ...c,
              replies: c.replies.filter(r => r.id !== optimisticId)
            };
          }
          return c;
        }));
      } else {
        setLocalComments(prev => prev.filter(c => c.id !== optimisticId));
      }
      toast.error(error.response?.data?.detail || t('feed.commentFailed'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleRetryComment = async (content, parentCommentId, optimisticId) => {
    try {
      let response;
      if (parentCommentId) {
        response = await feedAPI.replyToComment(parentCommentId, { content });
        setLocalComments(prev => prev.map(c => {
          if (c.id === parentCommentId) {
            return { 
              ...c, 
              replies: [...(c.replies || []).filter(r => r.id !== optimisticId), response.data.reply],
              tempReply: ''
            };
          }
          return c;
        }));
      } else {
        response = await feedAPI.addComment(post.id, { content });
        setLocalComments(prev => prev.map(c => 
          c.id === optimisticId ? { ...response.data.comment, isOptimistic: false, pending: false } : c
        ));
      }
      toast.success(t('feed.commentAdded'));
    } catch (error) {
      console.error('Retry failed:', error);
      if (parentCommentId) {
        setLocalComments(prev => prev.map(c => {
          if (c.id === parentCommentId) {
            return { ...c, replies: c.replies.filter(r => r.id !== optimisticId) };
          }
          return c;
        }));
      } else {
        setLocalComments(prev => prev.filter(c => c.id !== optimisticId));
      }
      toast.error(t('feed.commentFailed'));
    }
  };

  const handleDeleteComment = async (commentId) => {
    if (!window.confirm(t('feed.confirmDeleteComment'))) return;
    
    try {
      // Optimistic delete
      setLocalComments(prev => prev.filter(c => c.id !== commentId));
      await feedAPI.deleteComment(commentId);
      toast.success(t('feed.commentDeleted'));
    } catch (error) {
      // Revert on error
      toast.error(t('feed.commentDeleteFailed'));
      // Could refetch comments here
    }
  };

  const handleEditComment = async (commentId) => {
    const comment = localComments.find(c => c.id === commentId);
    if (!comment || !comment.tempEdit) return;
    
    const sanitizedContent = sanitizeComment(comment.tempEdit).slice(0, MAX_COMMENT_LENGTH);
    if (!sanitizedContent.trim()) {
      toast.error(t('feed.commentEmpty'));
      return;
    }

    try {
      await feedAPI.updateComment(commentId, { content: sanitizedContent });
      setLocalComments(prev => prev.map(c => 
        c.id === commentId ? { ...c, content: sanitizedContent, tempEdit: undefined, edited_at: new Date().toISOString() } : c
      ));
      setEditingComment(null);
      toast.success(t('feed.commentUpdated'));
    } catch (error) {
      toast.error(t('feed.commentUpdateFailed'));
    }
  };

  const handleReaction = async (commentId, reactionType) => {
    const comment = localComments.find(c => c.id === commentId);
    if (!comment) return;

    // Optimistic update
    const currentReactions = comment.reactions || {};
    const userReactions = currentReactions[currentUserId] || [];
    const hasReaction = userReactions.includes(reactionType);
    
    const newUserReactions = hasReaction
      ? userReactions.filter(r => r !== reactionType)
      : [...userReactions, reactionType];
    
    const newReactions = {
      ...currentReactions,
      [currentUserId]: newUserReactions
    };

    setLocalComments(prev => prev.map(c => {
      if (c.id === commentId) {
        return { ...c, reactions: newReactions };
      }
      // Also check in replies
      if (c.replies) {
        return {
          ...c,
          replies: c.replies.map(r => r.id === commentId ? { ...r, reactions: newReactions } : r)
        };
      }
      return c;
    }));

    try {
      await feedAPI.toggleCommentReaction(commentId, { reaction_type: reactionType });
      haptics.light();
    } catch (error) {
      // Revert on error
      setLocalComments(prev => prev.map(c => {
        if (c.id === commentId) {
          return { ...c, reactions: comment.reactions };
        }
        if (c.replies) {
          return {
            ...c,
            replies: c.replies.map(r => r.id === commentId ? { ...r, reactions: comment.reactions } : r)
          };
        }
        return c;
      }));
      toast.error(t('feed.reactionFailed'));
      haptics.error();
    }
  };

  const getReactionCounts = (reactions) => {
    if (!reactions) return {};
    const counts = {};
    Object.values(reactions).forEach(userReactions => {
      if (Array.isArray(userReactions)) {
        userReactions.forEach(r => {
          counts[r] = (counts[r] || 0) + 1;
        });
      }
    });
    return counts;
  };

  const displayedComments = showAllComments ? localComments : localComments.slice(0, INITIAL_COMMENTS_COUNT);
  const hasMoreComments = localComments.length > INITIAL_COMMENTS_COUNT && !showAllComments;

  // Keyboard shortcuts
  const handleKeyDown = (e, parentCommentId = null) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmitComment(e, parentCommentId);
    }
  };

  return (
    <div
      className="px-4 py-3 border-t border-slate-100 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 relative"
      role="complementary"
      aria-label={t('feed.commentsSection')}
    >
      {/* Comments list container - with bottom padding on mobile to clear sticky input */}
      {isMobile && <div className="pb-20" />}
      {/* Top-level comments list */}
      {displayedComments.map((comment) => (
        <div
          key={comment.id}
          className={`flex gap-2 mb-3 ${comment.isReply ? 'ml-12 mt-3' : ''}`}
          data-testid={`comment-${comment.id}`}
          role="article"
          aria-label={t('feed.commentBy', { author: comment.author_name })}
        >
          <div className="flex-shrink-0">
            <UserAvatar user={{ full_name: comment.author_name, avatar_url: comment.author_avatar }} size="small" />
          </div>
          <div className="flex-1 bg-white dark:bg-slate-700 rounded-lg p-2">
            {/* Comment header */}
            <div className="flex justify-between items-start gap-2">
              <div>
                <span className="font-medium text-sm">{comment.author_name}</span>
                <div className="text-xs text-slate-400 dark:text-slate-500">
                  {formatRelativeTime(comment.created_at)}
                  {comment.edited_at && <span> • {t('feed.edited')}</span>}
                </div>
              </div>
              {comment.author_id === currentUserId && !comment.isReply && (
                <div className="flex gap-2" role="group" aria-label={t('feed.commentActions')}>
                  <button 
                    onClick={() => setEditingComment(comment.id)}
                    className="text-xs text-slate-400 hover:text-slate-600 p-1"
                    aria-label={t('feed.editComment')}
                    title={t('feed.edit')}
                  >
                    <span className="sr-only">{t('feed.edit')}</span>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                      <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                    </svg>
                  </button>
                  <button 
                    onClick={() => handleDeleteComment(comment.id)}
                    className="text-xs text-red-400 hover:text-red-600 p-1"
                    aria-label={t('feed.deleteComment')}
                    title={t('feed.delete')}
                  >
                    <span className="sr-only">{t('feed.delete')}</span>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <polyline points="3 6 5 6 21 6"></polyline>
                      <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                    </svg>
                  </button>
                </div>
              )}
            </div>

            {/* Comment content */}
            {editingComment === comment.id ? (
              <div className="mt-2 flex gap-2">
                <Input
                  value={comment.tempEdit || comment.content}
                  onChange={(e) => {
                    setLocalComments(localComments.map(c => 
                      c.id === comment.id ? { ...c, tempEdit: e.target.value } : c
                    ));
                  }}
                  className="flex-1 text-sm"
                  maxLength={MAX_COMMENT_LENGTH}
                  autoFocus
                />
                <Button size="sm" onClick={() => handleEditComment(comment.id)} disabled={submitting}>
                  {t('feed.save')}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setEditingComment(null)}>
                  <X size={16} />
                </Button>
              </div>
            ) : (
              <p className="text-sm text-slate-600 dark:text-slate-300 whitespace-pre-wrap break-words">
                {comment.content}
              </p>
            )}

            {/* Reaction buttons */}
            {!comment.isReply && (
              <div className="flex items-center gap-2 mt-2 flex-wrap">
                {/* Reaction buttons */}
                <div className="flex gap-1" role="group" aria-label={t('feed.reactToComment')}>
                  {COMMENT_REACTIONS.slice(0, 4).map(reaction => {
                    const reactionCounts = getReactionCounts(comment.reactions);
                    const count = reactionCounts[reaction] || 0;
                    const userReactions = comment.reactions?.[currentUserId] || [];
                    const isActive = userReactions.includes(reaction);
                    
                    return (
                      <button
                      key={reaction}
                      onClick={() => handleReaction(comment.id, reaction)}
                      className={`flex items-center gap-1 min-w-[44px] min-h-[44px] px-2 py-1.5 rounded-lg text-xs transition-all duration-200 ${
                        isActive
                          ? 'bg-primary/5 text-primary scale-105'
                          : 'text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-600'
                      }`}
                      aria-label={`${t(`feed.reactions.${reaction}`)} (${count})`}
                      title={t(`feed.reactions.${reaction}`)}
                    >
                      {React.createElement(REACTION_ICONS[reaction], {
                        size: 16,
                        weight: isActive ? 'fill' : 'regular',
                        className: 'leading-none'
                      })}
                      {count > 0 && <span className="text-xs font-medium">{count}</span>}
                    </button>
                    );
                  })}
                </div>

                {/* Action buttons */}
                {!comment.isReply && (
                  <>
                    <button 
                      onClick={() => setReplyingTo(comment.id)}
                      className="text-xs text-slate-400 hover:text-slate-600 px-2"
                      aria-label={t('feed.replyToComment')}
                    >
                      {t('feed.reply')}
                    </button>
                    {(comment.replies?.length || 0) > 0 && (
                      <button 
                        onClick={() => setShowAllComments(true)}
                        className="text-xs text-slate-400 hover:text-slate-600 px-2"
                        aria-label={`${comment.replies.length} ${t('feed.replies')}`}
                      >
                        {comment.replies.length} {t('feed.replies')}
                      </button>
                    )}
                    {comment.author_id !== currentUserId && (
                      <CrisisFlagButton 
                        contentType="comment" 
                        contentId={comment.id} 
                      />
                    )}
                  </>
                )}
              </div>
            )}

            {/* Reply form */}
            {replyingTo === comment.id && (
              <div className="mt-3 flex gap-2">
                <Textarea
                  ref={textareaRef}
                  placeholder={t('feed.writeReply')}
                  value={comment.tempReply || ''}
                  onChange={(e) => {
                    setLocalComments(localComments.map(c => 
                      c.id === comment.id ? { ...c, tempReply: e.target.value } : c
                    ));
                  }}
                  onKeyDown={(e) => handleKeyDown(e, comment.id)}
                  className="flex-1 text-sm min-h-[60px] resize-none"
                  maxLength={MAX_COMMENT_LENGTH}
                  rows={2}
                />
                <div className="flex flex-col gap-1">
                  <Button 
                    size="sm" 
                    onClick={(e) => handleSubmitComment(e, comment.id)}
                    disabled={submitting || !(comment.tempReply || '').trim()}
                    aria-label={t('feed.submitReply')}
                  >
                    {submitting ? '...' : <PaperPlaneTilt size={16} />}
                  </Button>
                  <Button 
                    size="sm" 
                    variant="ghost" 
                    onClick={() => {
                      setReplyingTo(null);
                      setLocalComments(prev => prev.map(c => 
                        c.id === comment.id ? { ...c, tempReply: '' } : c
                      ));
                    }}
                    aria-label={t('feed.cancel')}
                  >
                    <X size={16} />
                  </Button>
                </div>
              </div>
            )}

            {/* Nested replies */}
            {comment.replies && comment.replies.length > 0 && !comment.isReply && (
              <div className="mt-2 space-y-2">
                {comment.replies.map(reply => (
                  <div key={reply.id} className="flex gap-2 ml-0">
                    <UserAvatar user={{ full_name: reply.author_name, avatar_url: reply.author_avatar }} size="small" />
                    <div className="flex-1 bg-slate-50 dark:bg-slate-600 rounded-lg p-2">
                      <div className="flex justify-between items-start">
                        <span className="font-medium text-sm">{reply.author_name}</span>
                        {reply.author_id === currentUserId && (
                          <button 
                            onClick={() => handleDeleteComment(reply.id)}
                            className="text-xs text-red-400 hover:text-red-600"
                            aria-label={t('feed.deleteComment')}
                          >
                            <X size={12} />
                          </button>
                        )}
                      </div>
                      <p className="text-sm text-slate-600 dark:text-slate-300 whitespace-pre-wrap break-words">
                        {reply.content}
                      </p>
                      <div className="flex items-center gap-2 mt-1 text-xs text-slate-400">
                        <span>{formatRelativeTime(reply.created_at)}</span>
                        {/* Reaction buttons for replies */}
                        <div className="flex gap-1">
                          {COMMENT_REACTIONS.slice(0, 3).map(reaction => {
                            const reactionCounts = getReactionCounts(reply.reactions);
                            const count = reactionCounts[reaction] || 0;
                            const userReactions = reply.reactions?.[currentUserId] || [];
                            const isActive = userReactions.includes(reaction);
                            
                            return count > 0 || isActive ? (
                              <button
                                key={reaction}
                                onClick={() => handleReaction(reply.id, reaction)}
                                className={`flex items-center gap-0.5 min-w-[44px] min-h-[44px] px-2 py-1 rounded-lg text-xs ${
                                  isActive ? 'text-primary' : 'hover:text-slate-600'
                                }`}
                                aria-label={`${reaction} ${count}`}
                              >
                                {React.createElement(REACTION_ICONS[reaction], {
                                  size: 14,
                                  weight: isActive ? 'fill' : 'regular'
                                })}
                                {count > 0 && <span>{count}</span>}
                              </button>
                            ) : null;
                          })}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ))}

      {/* View more comments button */}
      {hasMoreComments && (
        <button
          onClick={() => setShowAllComments(true)}
          className="text-sm text-primary hover:text-primary/80 font-medium mb-3 px-2"
          aria-label={t('feed.viewMoreComments', { count: localComments.length - INITIAL_COMMENTS_COUNT })}
        >
          {t('feed.viewMoreComments', { count: localComments.length - INITIAL_COMMENTS_COUNT })}
        </button>
      )}

      {/* Mobile: placeholder to prevent content from being hidden behind fixed input */}
      {isMobile && <div className="h-20" />}

      {/* Desktop comment input form (hidden on mobile) */}
      <form onSubmit={handleSubmitComment} className="hidden md:flex gap-2 mt-3">
        <div className="flex-1">
          <Textarea
            ref={textareaRef}
            placeholder={t('feed.writeComment')}
            value={newComment}
            onChange={(e) => setNewComment(e.target.value)}
            onKeyDown={(e) => handleKeyDown(e)}
            className="flex-1 bg-white dark:bg-slate-700 text-sm min-h-[60px] resize-none"
            data-testid={`comment-input-${post.id}`}
            maxLength={MAX_COMMENT_LENGTH}
            rows={2}
            aria-label={t('feed.writeComment')}
            disabled={submitting}
          />
          <div className="flex justify-between items-center mt-1 px-1">
            <span className="text-xs text-slate-400">
                {newComment.length}/{MAX_COMMENT_LENGTH}
              </span>
            <button
              type="button"
              className="text-xs text-slate-400 hover:text-slate-600"
              title={t('feed.emojiHelp')}
              aria-label={t('feed.emojiHelp')}
            >
              <Smiley size={16} />
            </button>
          </div>
        </div>
        <Button
          type="submit"
          size="sm"
          className="btn-primary self-end"
          disabled={!newComment.trim() || submitting}
          data-testid={`submit-comment-${post.id}`}
          aria-label={t('feed.postComment')}
        >
          {submitting ? '...' : <PaperPlaneTilt size={16} />}
        </Button>
      </form>

      {/* Mobile sticky comment input bar */}
      {isMobile && (
        <div 
          className="fixed left-0 right-0 z-40 bg-[var(--gcn-bg-surface)] border-t border-[var(--border)] px-4 py-3 transition-all duration-300"
          style={{ 
            bottom: keyboardHeight > 0 
              ? `${keyboardHeight + 10}px` 
              : 'calc(64px + env(safe-area-inset-bottom, 0px))' 
          }}
        >
          <form onSubmit={handleSubmitComment} className="flex gap-2">
            <div className="flex-1">
              <Textarea
                ref={textareaRef}
                placeholder={t('feed.writeComment')}
                value={newComment}
                onChange={(e) => setNewComment(e.target.value)}
                onKeyDown={(e) => handleKeyDown(e)}
                className="flex-1 bg-white dark:bg-slate-700 text-sm min-h-[44px] resize-none"
                data-testid={`comment-input-mobile-${post.id}`}
                maxLength={MAX_COMMENT_LENGTH}
                rows={1}
                aria-label={t('feed.writeComment')}
                disabled={submitting}
              />
            </div>
            <Button
              type="submit"
              size="sm"
              className="btn-primary self-center h-11 px-4"
              disabled={!newComment.trim() || submitting}
              data-testid={`submit-comment-mobile-${post.id}`}
              aria-label={t('feed.postComment')}
            >
              {submitting ? '...' : <PaperPlaneTilt size={18} />}
            </Button>
          </form>
        </div>
      )}
    </div>
  );
};
