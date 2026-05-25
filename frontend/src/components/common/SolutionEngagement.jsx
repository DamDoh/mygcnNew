import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import PropTypes from 'prop-types';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { toast } from 'sonner';
import { 
  ShareNetwork, 
  Heart, 
  ChatCircle as Comment, 
  BookmarkSimple, 
  Medal,
  Trophy,
  Star,
  Fire,
  TrendUp,
  TrendDown,
  ArrowClockwise,
  X,
  PaperPlaneTilt,
  LinkBreak,
  At,
  Smiley,
  Users,
  Eye
} from '@phosphor-icons/react';

// ============== SOCIAL SHARE COMPONENT ==============

export const ShareButton = ({ solution, user }) => {
    const { t } = useTranslation();
  const [sharing, setSharing] = useState(false);
  const [shareOptions, setShareOptions] = useState(false);

  const shareUrl = `${window.location.origin}/solutions/${solution.id}`;
  const shareText = `Check out this solution: ${solution.title}`;

  const shareToTwitter = () => {
    const url = `https://twitter.com/intent/tweet?text=${encodeURIComponent(shareText)}&url=${encodeURIComponent(shareUrl)}`;
    window.open(url, '_blank', 'width=550,height=420');
  };

  const shareToLinkedIn = () => {
    const url = `https://www.linkedin.com/shareArticle?mini=true&url=${encodeURIComponent(shareUrl)}&title=${encodeURIComponent(solution.title)}&summary=${encodeURIComponent(solution.body?.substring(0, 100) || '')}`;
    window.open(url, '_blank');
  };

  const shareToFacebook = () => {
    const url = `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(shareUrl)}`;
    window.open(url, '_blank');
  };

  const copyLink = async () => {
    try {
      await navigator.clipboard.writeText(shareUrl);
      toast.success(t('toast.link_copied_to_clipboard_1'));
    } catch {
      toast.error(t('toast.failed_to_copy_link'));
    }
  };

  // Generate referral link
  const referralLink = user ? `${shareUrl}?ref=${user.id}` : shareUrl;

  const handleShare = async () => {
    if (!user) {
      toast.error(t('toast.please_log_in_to_share'));
      return;
    }
    setSharing(true);
    try {
      // Call backend to record share and award points
      await fetch(`/api/solutions/${solution.id}/share`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ platform: 'internal' })
      });
      toast.success(t('toast.shared_successfully_10_points'));
      setShareOptions(false);
    } catch (error) {
      toast.error(t('toast.failed_to_share'));
    } finally {
      setSharing(false);
    }
  };

  return (
    <div className="relative">
      <Button
        variant="outline"
        size="sm"
        onClick={() => setShareOptions(!shareOptions)}
        className="flex items-center gap-2"
      >
        <ShareNetwork size={16} />
        Share
        {solution.share_count > 0 && (
          <span className="ml-1 text-xs bg-slate-100 px-1.5 rounded">
            {solution.share_count}
          </span>
        )}
      </Button>

      {shareOptions && (
        <div className="absolute right-0 top-full mt-2 w-64 max-w-[85vw] bg-white dark:bg-slate-800 rounded-lg shadow-xl border border-slate-200 dark:border-slate-700 z-50 p-3">
          <div className="text-sm font-medium mb-3">Share this solution</div>
          
          <div className="grid grid-cols-3 gap-2 mb-3">
            <button
              onClick={shareToTwitter}
              className="flex flex-col items-center gap-1 p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700"
            >
              <span className="text-2xl">🐦</span>
              <span className="text-xs">Twitter</span>
            </button>
            <button
              onClick={shareToLinkedIn}
              className="flex flex-col items-center gap-1 p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700"
            >
              <span className="text-2xl">💼</span>
              <span className="text-xs">LinkedIn</span>
            </button>
            <button
              onClick={shareToFacebook}
              className="flex flex-col items-center gap-1 p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700"
            >
              <span className="text-2xl">📘</span>
              <span className="text-xs">Facebook</span>
            </button>
          </div>

          <div className="border-t border-slate-200 dark:border-slate-700 pt-3">
            <div className="flex gap-2">
              <Input
                value={referralLink}
                readOnly
                className="text-xs"
                onClick={(e) => e.target.select()}
              />
              <Button size="sm" variant="outline" onClick={copyLink}>
                Copy
              </Button>
            </div>
          </div>

          <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-700">
            <Button
              onClick={handleShare}
              disabled={sharing}
              className="w-full"
              size="sm"
            >
              {sharing ? (
                <span className="flex items-center gap-1">
                  <ArrowClockwise size={14} className="animate-spin" />
                  Sharing...
                </span>
              ) : (
                <span className="flex items-center gap-1">
                  <PaperPlaneTilt size={14} />
                  Share on GCN (+10 pts)
                </span>
              )}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
};

// ============== REACTION SYSTEM ==============

const REACTIONS = [
  { id: 'like', emoji: '👍', name: 'Like', points: 1 },
  { id: 'love', emoji: '❤️', name: 'Love', points: 2 },
  { id: 'inspiring', emoji: '✨', name: 'Inspiring', points: 3 },
  { id: 'insightful', emoji: '💡', name: 'Insightful', points: 2 },
  { id: 'helpful', emoji: '🙌', name: 'Helpful', points: 1 },
  { id: 'fire', emoji: '🔥', name: 'Fire', points: 5 },
];

export const ReactionBar = ({ reactions = {}, onReact, currentUserReaction }) => {
    const { t } = useTranslation();
  const [showAll, setShowAll] = useState(false);

  // Memoize reaction calculation to prevent recalculation on every render
  const reactionCounts = useMemo(() => {
    const entries = Object.entries(reactions || {});
    return entries.reduce((acc, [key, count]) => {
      const reaction = REACTIONS.find(r => r.id === key);
      if (reaction && count > 0) {
        acc.push({ ...reaction, count });
      }
      return acc;
    }, []);
  }, [reactions]);

  return (
    <div className="flex items-center gap-2 flex-wrap">
      <div className="flex gap-1">
        {(showAll ? REACTIONS : REACTIONS.slice(0, 4)).map((reaction) => (
          <button
            key={reaction.id}
            onClick={() => onReact(reaction.id)}
            className={`flex items-center gap-1 px-2 py-1 rounded-full text-sm transition-all ${
              currentUserReaction === reaction.id
                ? 'bg-blue-100 dark:bg-blue-900 text-blue-600'
                : 'bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600'
            }`}
          >
            <span>{reaction.emoji}</span>
            {reactionCounts.find(r => r.id === reaction.id)?.count > 0 && (
              <span className="text-xs">{reactionCounts.find(r => r.id === reaction.id).count}</span>
            )}
          </button>
        ))}
      </div>
      
      {REACTIONS.length > 4 && (
        <button
          onClick={() => setShowAll(!showAll)}
          className="text-xs text-slate-500 hover:text-slate-700"
        >
          {showAll ? 'Show less' : '+ more'}
        </button>
      )}
    </div>
  );
};

// ============== COMMENTS SECTION ==============

export const CommentsSection = ({ solutionId, comments = [], currentUser, onAddComment }) => {
    const { t } = useTranslation();
  const [newComment, setNewComment] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!newComment.trim()) return;
    if (!currentUser) {
      toast.error(t('toast.please_log_in_to_comment'));
      return;
    }

    setSubmitting(true);
    try {
      await onAddComment?.(newComment);
      setNewComment('');
      toast.success(t('toast.comment_added_5_points'));
    } catch (error) {
      toast.error(t('toast.failed_to_add_comment'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Comment Form */}
      <form onSubmit={handleSubmit} className="flex gap-2">
        <div className="flex-shrink-0">
          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-amber-400 to-orange-500 flex items-center justify-center text-white text-sm font-bold">
            {currentUser?.full_name?.[0] || '?'}
          </div>
        </div>
        <div className="flex-1">
          <Textarea
            value={newComment}
            onChange={(e) => setNewComment(e.target.value)}
            placeholder="Add your thoughts..."
            className="min-h-[80px]"
            disabled={!currentUser}
          />
          <div className="flex justify-between items-center mt-2">
           <div className="flex gap-2">
               <button type="button" className="p-3 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-700 flex items-center justify-center min-w-[44px] min-h-[44px]">
                 <Smiley size={24} />
               </button>
               <button type="button" className="p-3 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-700 flex items-center justify-center min-w-[44px] min-h-[44px]">
                 <At size={24} />
               </button>
             </div>
            <Button 
              type="submit" 
              size="sm" 
              disabled={!currentUser || !newComment.trim() || submitting}
            >
              {submitting ? 'Posting...' : 'Post Comment'}
            </Button>
          </div>
        </div>
      </form>

      {/* Comments List */}
      <div className="space-y-4">
        {comments.map((comment, index) => (
          <div key={comment.id || index} className="flex gap-3 p-3 bg-slate-50 dark:bg-slate-800 rounded-lg">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 rounded-full bg-slate-300 dark:bg-slate-600 flex items-center justify-center text-slate-600 dark:text-slate-300 text-sm font-medium">
                {comment.user_name?.[0] || '?'}
              </div>
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <span className="font-medium text-sm">{comment.user_name}</span>
                <span className="text-xs text-slate-500">
                  {comment.created_at ? new Date(comment.created_at).toLocaleDateString() : ''}
                </span>
              </div>
              <p className="text-sm mt-1">{comment.body}</p>
            </div>
          </div>
        ))}
        
        {comments.length === 0 && (
          <p className="text-center text-slate-500 py-4">No comments yet. Be the first!</p>
        )}
      </div>
    </div>
  );
};

// ============== TRENDING BADGE ==============

export const TrendingBadge = ({ trendScore, style = 'badge' }) => {
    const { t } = useTranslation();
  const getTrendInfo = () => {
    if (trendScore >= 80) return { icon: Fire, color: 'text-orange-500', label: 'Hot', bg: 'bg-orange-100' };
    if (trendScore >= 60) return { icon: TrendUp, color: 'text-green-500', label: 'Trending', bg: 'bg-green-100' };
    if (trendScore >= 40) return { icon: TrendUp, color: 'text-blue-500', label: 'Rising', bg: 'bg-blue-100' };
    return { icon: TrendUp, color: 'text-slate-400', label: 'Stable', bg: 'bg-slate-100' };
  };

  const trend = getTrendInfo();
  const Icon = trend.icon;

  if (style === 'card') {
    return (
      <div className={`flex items-center gap-1 px-2 py-1 rounded ${trend.bg}`}>
        <Icon size={14} className={trend.color} />
        <span className={`text-xs font-medium ${trend.color}`}>{trend.label}</span>
      </div>
    );
  }

  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs ${trend.bg} ${trend.color}`}>
      <Icon size={12} weight="fill" />
      {trend.label}
    </span>
  );
};

// ============== ACHIEVEMENT TOAST ==============

export const AchievementPopup = ({ achievement, onClose }) => {
    const { t } = useTranslation();
  // Use ref to track if component is mounted to prevent stale closure
  const isMounted = React.useRef(true);
  
  useEffect(() => {
    return () => {
      isMounted.current = false;
    };
  }, []);
  
  useEffect(() => {
    const timer = setTimeout(() => {
      if (isMounted.current) {
        onClose?.();
      }
    }, 5000);
    return () => clearTimeout(timer);
  }, [onClose]);

  return (
    <div className="fixed bottom-[calc(1rem+env(safe-area-inset-bottom,0px))] right-4 bg-gradient-to-r from-amber-500 to-orange-500 text-white p-4 rounded-xl shadow-lg z-50 animate-bounce">
      <div className="flex items-center gap-3">
        <div className="text-3xl">🏆</div>
        <div>
          <div className="font-bold text-sm">Achievement Unlocked!</div>
          <div className="font-medium">{achievement.name}</div>
          <div className="text-xs opacity-90">{achievement.description}</div>
        </div>
         <button onClick={onClose} className="ml-2 opacity-70 hover:opacity-100 p-2 rounded-full min-w-[44px] min-h-[44px] flex items-center justify-center">
           <X size={24} />
         </button>
      </div>
    </div>
  );
};

// ============== SOLUTION STATS CARD ==============

export const SolutionStatsCard = ({ solution }) => {
      const { t } = useTranslation();
  // Memoize stats calculation to prevent recalculation on every render
  const stats = useMemo(() => [
    { icon: Eye, label: 'Views', value: solution.view_count || 0 },
    { icon: Heart, label: 'Reactions', value: typeof solution.reactions === 'object' ? Object.values(solution.reactions || {}).reduce((a, b) => a + b, 0) : 0 },
    { icon: Comment, label: 'Comments', value: solution.comments_count || 0 },
    { icon: ShareNetwork, label: 'Shares', value: solution.share_count || 0 },
    { icon: BookmarkSimple, label: 'Saved', value: solution.bookmark_count || 0 },
  ], [solution.view_count, solution.reactions, solution.comments_count, solution.share_count, solution.bookmark_count]);

  return (
    <div className="grid grid-cols-5 gap-2 p-3 bg-slate-50 dark:bg-slate-800 rounded-lg">
      {stats.map((stat, index) => (
        <div key={index} className="text-center">
          <stat.icon size={16} className="mx-auto text-slate-500" />
          <div className="text-sm font-semibold mt-1">{stat.value}</div>
          <div className="text-xs text-slate-500">{stat.label}</div>
        </div>
      ))}
    </div>
  );
};

// ============== USER ACTIVITY FEED ==============

export const ActivityFeed = ({ activities = [] }) => {
    const { t } = useTranslation();
  const getActivityIcon = (type) => {
    switch (type) {
      case 'created': return '✨';
      case 'shared': return '🔗';
      case 'commented': return '💬';
      case 'reacted': return '👍';
      case 'bookmarked': return '🔖';
      default: return '📌';
    }
  };

  return (
    <div className="space-y-2">
      {activities.map((activity, index) => (
        <div key={index} className="flex items-center gap-3 text-sm p-2 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800">
          <span className="text-lg">{getActivityIcon(activity.type)}</span>
          <div className="flex-1">
            <span className="font-medium">{activity.user_name}</span>
            <span className="text-slate-600"> {activity.action} </span>
            <span className="font-medium">{activity.solution_title}</span>
          </div>
          <span className="text-xs text-slate-400">
            {activity.timestamp ? new Date(activity.timestamp).toLocaleTimeString() : ''}
          </span>
        </div>
      ))}
    </div>
  );
};

// ============== ENGAGEMENT SUMMARY ==============

export const EngagementSummary = ({ solution, showDetails = false }) => {
    const { t } = useTranslation();
  // Memoize engagement calculation to prevent recalculation on every render
  const totalEngagement = useMemo(() => {
    const views = solution.view_count || 0;
    const reactions = typeof solution.reactions === 'object' 
      ? Object.values(solution.reactions || {}).reduce((a, b) => a + b, 0) 
      : 0;
    const comments = solution.comments_count || 0;
    const shares = solution.share_count || 0;
    const bookmarks = solution.bookmark_count || 0;
    
    return views * 1 + reactions * 3 + comments * 5 + shares * 10 + bookmarks * 4;
  }, [solution.view_count, solution.reactions, solution.comments_count, solution.share_count, solution.bookmark_count]);

  const engagementLevel = useMemo(() => {
    if (totalEngagement > 100) return { label: '🔥 Hot', color: 'text-orange-500' };
    if (totalEngagement > 50) return { label: '📈 Rising', color: 'text-green-500' };
    return { label: '💤 Stable', color: 'text-slate-400' };
  }, [totalEngagement]);

  return (
    <div className="flex items-center justify-between p-3 bg-gradient-to-r from-amber-50 to-orange-50 dark:from-slate-800 dark:to-slate-700 rounded-lg">
      <div>
        <div className="text-sm font-medium">Engagement Score</div>
        <div className="text-2xl font-bold text-amber-600">{totalEngagement}</div>
      </div>
      
      <div className="text-right">
        <div className={`text-sm font-medium ${engagementLevel.color}`}>{engagementLevel.label}</div>
        <div className="text-xs text-slate-500">Real-time</div>
      </div>
    </div>
  );
};

export default {
  ShareButton,
  ReactionBar,
  CommentsSection,
  TrendingBadge,
  AchievementPopup,
  SolutionStatsCard,
  ActivityFeed,
  EngagementSummary
};

// PropTypes definitions
ShareButton.propTypes = {
  solution: PropTypes.shape({
    id: PropTypes.oneOfType([PropTypes.string, PropTypes.number]).isRequired,
    title: PropTypes.string,
    body: PropTypes.string,
    share_count: PropTypes.number
  }).isRequired,
  user: PropTypes.object
};

ReactionBar.propTypes = {
  reactions: PropTypes.object,
  onReact: PropTypes.func.isRequired,
  currentUserReaction: PropTypes.string
};

CommentsSection.propTypes = {
  solutionId: PropTypes.oneOfType([PropTypes.string, PropTypes.number]).isRequired,
  comments: PropTypes.arrayOf(PropTypes.object),
  currentUser: PropTypes.object,
  onAddComment: PropTypes.func.isRequired
};

TrendingBadge.propTypes = {
  trendScore: PropTypes.number,
  style: PropTypes.oneOf(['badge', 'card'])
};

AchievementPopup.propTypes = {
  achievement: PropTypes.shape({
    name: PropTypes.string,
    description: PropTypes.string
  }).isRequired,
  onClose: PropTypes.func.isRequired
};

SolutionStatsCard.propTypes = {
  solution: PropTypes.shape({
    view_count: PropTypes.number,
    reactions: PropTypes.object,
    comments_count: PropTypes.number,
    share_count: PropTypes.number,
    bookmark_count: PropTypes.number
  }).isRequired
};

ActivityFeed.propTypes = {
  activities: PropTypes.arrayOf(PropTypes.shape({
    type: PropTypes.string,
    user_name: PropTypes.string,
    action: PropTypes.string,
    solution_title: PropTypes.string,
    timestamp: PropTypes.string
  }))
};

EngagementSummary.propTypes = {
  solution: PropTypes.object,
  showDetails: PropTypes.bool
};