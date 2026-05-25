import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { feedAPI, connectionsAPI, pulseAPI, eventsAPI } from '../../lib/api';
import { formatRelativeTime, SECTORS } from '../../lib/utils';
import { feedCache } from '../../lib/feedCache';
import { Navigation } from '../common/Navigation';
import { SharedEventCard } from './feed/SharedEventCard';
import { CommentsSection } from './feed/CommentsSection';
import EventsSidebarWidget from '../common/EventsSidebarWidget';
import TrendingTopicsWidget from '../common/TrendingTopicsWidget';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { TrustScoreBadge, TrustScoreDisplay } from '../common/TrustScoreBadge';
import { ImageLightbox } from '../common/ImageLightbox';
import { ImageCropper } from '../common/ImageCropper';
import CrisisFlagButton from '../crisis/CrisisFlagButton';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { toast } from 'sonner';
import { useIsMobile } from '../../hooks/useIsMobile';
import { useHapticFeedback } from '../../hooks/useHapticFeedback';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import {
  ThumbsUp,
  Heart,
  Smiley,
  SmileyMelting,
  SmileySad,
  SmileyAngry,
  ChatCircle,
  ChatCircleText,
  Share,
  PaperPlaneTilt,
  Lightning,
  Users,
  TrendUp,
  Sparkle,
  Article,
  Globe,
  UsersThree,
  ArrowRight,
  Calendar,
  MapPin,
  Video,
  Clock,
  CheckCircle,
  Ticket,
  X,
  Image,
  Trash,
  Crop,
  Target,
  Chats,
  Star,
  Handshake,
  BookmarkSimple,
  Flag,
  EyeSlash,
  ChartBar,
  Copy,
  DotsThree,
  Pencil,
  ArrowSquareOut,
  Link,
  Code,
  ListBullets,
  Plus,
  Minus,
  Fire,
  List
} from '@phosphor-icons/react';

// SharedEventCard extracted to ./feed/SharedEventCard.jsx

const FeedPage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { t } = useTranslation();
  const { postId } = useParams(); // For individual post view from search results
  const [selectedPostId, setSelectedPostId] = useState(postId || null);
  const [posts, setPosts] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  
  // Ref for post elements to scroll to
  const postRefs = useRef({});
  
  // Sync selectedPostId when URL param changes
  useEffect(() => {
    if (postId) {
      setSelectedPostId(postId);
    }
  }, [postId]);
  
  // Scroll to selected post when found (runs after posts loads)
  useEffect(() => {
    if (selectedPostId && postRefs.current[selectedPostId] && posts.length > 0) {
      postRefs.current[selectedPostId].scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, [selectedPostId, posts]);
  const [pulseAlerts, setPulseAlerts] = useState(null);
  const [newPost, setNewPost] = useState('');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  
  // Poll creation state
  const [showPollCreator, setShowPollCreator] = useState(false);
  const [pollQuestion, setPollQuestion] = useState('');
  const [pollOptions, setPollOptions] = useState(['', '']);
  const [pollAllowMultiple, setPollAllowMultiple] = useState(false);
  const [pollClosesAt, setPollClosesAt] = useState('');
  const [posting, setPosting] = useState(false);
  const [lastPostTime, setLastPostTime] = useState(0); // Cooldown timestamp in ms
  const [postImages, setPostImages] = useState([]);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [visibility, setVisibility] = useState('public');
  const [cropperFile, setCropperFile] = useState(null);
  const [showCropper, setShowCropper] = useState(false);
  const [lightboxImages, setLightboxImages] = useState([]);
  const [lightboxIndex, setLightboxIndex] = useState(0);
  const [showLightbox, setShowLightbox] = useState(false);
  const [showLeftSidebar, setShowLeftSidebar] = useState(false);
  const [showRightSidebar, setShowRightSidebar] = useState(false);
  const [sidebarSwipeStart, setSidebarSwipeStart] = useState(0);
  const [sidebarSwipeOffset, setSidebarSwipeOffset] = useState(0);
  const [leftArrowPressed, setLeftArrowPressed] = useState(false);
  const [rightArrowPressed, setRightArrowPressed] = useState(false);
  const isMobile = useIsMobile();
  const haptics = useHapticFeedback();
  // Real-time SSE connection for live updates
  const [sseConnected, setSseConnected] = useState(false);
  const eventSourceRef = useRef(null);

  // Connect to SSE for real-time updates
  const connectSSE = useCallback(() => {
    if (eventSourceRef.current || !user?.id) return;
    
    // Create EventSource connection
    const token = localStorage.getItem("access_token");
    if (!token) return;
    
    try {
      const eventSource = new EventSource(`/api/sse/${token}`);
      
      eventSource.onopen = () => {
        setSseConnected(true);
        console.log("SSE connected");
      };
      
      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          const { event: eventType, data: eventData } = data;
          
          // Handle different event types
          switch (eventType) {
            case "new_post":
              // Add new post to top of feed
              if (eventData.post && !posts.some(p => p.id === eventData.post.id)) {
                setPosts(prev => [eventData.post, ...prev]);
              }
              break;
            case "post_liked":
              // Update like count
              setPosts(prev => prev.map(p => {
                if (p.id === eventData.post_id) {
                  return { ...p, likes: eventData.likes, liked: eventData.liked };
                }
                return p;
              }));
              break;
            case "new_comment":
              // Add new comment to post
              setPosts(prev => prev.map(p => {
                if (p.id === eventData.post_id) {
                  return { ...p, comments: [...(p.comments || []), eventData.comment] };
                }
                return p;
              }));
              break;
            case "new_reply":
              // Add new reply to a comment
              setPosts(prev => prev.map(p => {
                if (p.id === eventData.post_id) {
                  return {
                    ...p,
                    comments: p.comments.map(c => {
                      if (c.id === eventData.parent_comment_id) {
                        return {
                          ...c,
                          replies: [...(c.replies || []), eventData.reply]
                        };
                      }
                      return c;
                    })
                  };
                }
                return p;
              }));
              break;
            case "comment_deleted":
              // Remove comment from post
              setPosts(prev => prev.map(p => {
                if (p.id === eventData.post_id) {
                  return {
                    ...p,
                    comments: p.comments.filter(c => c.id !== eventData.comment_id)
                  };
                }
                return p;
              }));
              break;
            case "comment_reaction_toggled":
              // Update comment reactions
              setPosts(prev => prev.map(p => {
                if (p.id === eventData.post_id) {
                  return {
                    ...p,
                    comments: p.comments.map(c => {
                      if (c.id === eventData.comment_id) {
                        return { ...c, reactions: eventData.reactions };
                      }
                      if (c.replies) {
                        return {
                          ...c,
                          replies: c.replies.map(r => r.id === eventData.comment_id ? { ...r, reactions: eventData.reactions } : r)
                        };
                      }
                      return c;
                    })
                  };
                }
                return p;
              }));
              break;
            case "post_deleted":
              // Remove deleted post from feed
              setPosts(prev => prev.filter(p => p.id !== eventData.post_id));
              break;
            case "heartbeat":
              // Connection is alive
              break;
            default:
              console.log("Unknown SSE event:", eventType);
          }
        } catch (e) {
          console.error("SSE parse error:", e);
        }
      };
      
      eventSource.onerror = (error) => {
        console.log("SSE error, reconnecting...");
        setSseConnected(false);
        eventSource.close();
        eventSourceRef.current = null;
        // Reconnect after 5 seconds
        setTimeout(connectSSE, 5000);
      };
      
      eventSourceRef.current = eventSource;
    } catch (e) {
      console.error("Failed to create SSE connection:", e);
    }
  }, [user, posts]);

  // Initialize SSE on mount
  useEffect(() => {
    if (user?.id) {
      connectSSE();
    }
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }
    };
  }, [user?.id, connectSSE]);
  const [feedMode, setFeedMode] = useState('forYou'); // 'forYou' or 'trending'
  const [trendingPosts, setTrendingPosts] = useState([]);
  const imageInputRef = useRef(null);
  
  // New sidebar widget states
  const [upcomingReminders, setUpcomingReminders] = useState([]);
  const [userSkills, setUserSkills] = useState([]);
  const [activeMissions, setActiveMissions] = useState([]);
  const [recentActivity, setRecentActivity] = useState([]);
  
  // Right sidebar widget states
  const [skillMatchedPeers, setSkillMatchedPeers] = useState([]);
  const [missionsForYou, setMissionsForYou] = useState([]);
  const [upcomingEvents, setUpcomingEvents] = useState([]);
  const [activeDiscussions, setActiveDiscussions] = useState([]);
  
  // Handler to open lightbox from any post
  const handleOpenLightbox = (images, startIndex = 0) => {
    setLightboxImages(images);
    setLightboxIndex(startIndex);
    setShowLightbox(true);
  };

  // Infinite scroll with Intersection Observer and caching
  const [feedPage, setFeedPage] = useState(0);
  const [hasMorePosts, setHasMorePosts] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [feedCache, setFeedCache] = useState(new Map());
  const loadMoreRef = useRef(null);
  const observerRef = useRef(null);
  const feedSectionRef = useRef(null);
  const [pullStartY, setPullStartY] = useState(0);
  const [pullCurrentY, setPullCurrentY] = useState(0);
  
  // Pre-fetch threshold: how far from bottom before loading next page
  const PREFETCH_THRESHOLD = 5;
  
  // Cached fetch function to prevent duplicate requests
  const fetchFeedData = async (page = 0, append = false) => {
    // Check cache first
    const cacheKey = `page_${page}`;
    if (append && feedCache.has(cacheKey)) {
      const cached = feedCache.get(cacheKey);
      setPosts(prev => [...prev, ...cached.posts]);
      setHasMorePosts(cached.hasMore);
      
      // Pre-fetch next page while we have current
      if (cached.hasMore && !feedCache.has(`page_${page + 1}`)) {
        prefetchNextPage(page + 1);
      }
      setLoadingMore(false);
      return;
    }
    
    // Try persistent cache when offline
    if (!navigator.onLine) {
      try {
        const cached = await feedCache.get(cacheKey);
        if (cached) {
          if (append) {
            setPosts(prev => [...prev, ...cached.posts]);
          } else {
            setPosts(cached.posts);
          }
          setHasMorePosts(cached.hasMore);
          setLoading(false);
          setLoadingMore(false);
          return;
        }
      } catch (e) {
        console.log('Persistent cache read failed:', e);
      }
    }
    
    try {
      const pageSize = 20;
      const skip = page * pageSize;
      
      const [feedRes, suggestionsRes, pulseRes, trendingRes] = await Promise.all([
        feedAPI.getFeed(skip, pageSize),
        connectionsAPI.suggestions(),
        pulseAPI.getAlerts(),
        page === 0 ? feedAPI.getTrending(5) : Promise.resolve({ data: { posts: [] } })
      ]);
      
      const newPosts = feedRes.data.posts || [];
      const morePosts = feedRes.data.has_more !== false && newPosts.length === pageSize;
      setHasMorePosts(morePosts);
      
      // Cache the results (in-memory and persistent)
      setFeedCache(prev => {
        const updated = new Map(prev);
        updated.set(cacheKey, { posts: newPosts, hasMore: morePosts });
        return updated;
      });
      
      // Save to persistent cache
      try {
        await feedCache.set(cacheKey, { posts: newPosts, hasMore: morePosts }, 'feed');
        if (page === 0 && trendingRes.data.posts) {
          await feedCache.set('trending', { posts: trendingRes.data.posts }, 'trending');
        }
        await feedCache.set('suggestions', suggestionsRes.data.suggestions || [], 'suggestions');
        await feedCache.set('pulseAlerts', pulseRes.data, 'pulse');
      } catch (e) {
        console.log('Persistent cache write failed:', e);
      }
      
      if (append) {
        setPosts(prev => [...prev, ...newPosts]);
        // Pre-fetch next page in background
        if (morePosts && !feedCache.has(`page_${page + 1}`)) {
          prefetchNextPage(page + 1);
        }
      } else {
        setPosts(newPosts);
      }
      
      if (page === 0 && trendingRes.data.posts) {
        setTrendingPosts(trendingRes.data.posts);
      }
      
      setSuggestions(suggestionsRes.data.suggestions || []);
      setPulseAlerts(pulseRes.data);
    } catch (error) {
      console.error('Failed to fetch feed:', error);
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  };
  
   // Pull-to-refresh handler
   const handleRefresh = useCallback(async () => {
     if (refreshing) return;
     setRefreshing(true);
     setFeedPage(0);
     setHasMorePosts(true);
     
     try {
       const pageSize = 20;
       const [feedRes, suggestionsRes, pulseRes, trendingRes] = await Promise.all([
         feedAPI.getFeed(0, pageSize),
         connectionsAPI.suggestions(),
         pulseAPI.getAlerts(),
         feedAPI.getTrending(5)
       ]);
       
       const newPosts = feedRes.data.posts || [];
       const morePosts = feedRes.data.has_more !== false && newPosts.length === pageSize;
       
       setPosts(newPosts);
       setHasMorePosts(morePosts);
       setFeedPage(0);
       setTrendingPosts(trendingRes.data.posts || []);
       setSuggestions(suggestionsRes.data.suggestions || []);
       setPulseAlerts(pulseRes.data);
       
       // Update cache
       setFeedCache(prev => {
         const updated = new Map(prev);
         updated.set('page_0', { posts: newPosts, hasMore: morePosts });
         return updated;
       });
       
       try {
         await feedCache.set('page_0', { posts: newPosts, hasMore: morePosts }, 'feed');
         await feedCache.set('trending', { posts: trendingRes.data.posts || [] }, 'trending');
         await feedCache.set('suggestions', suggestionsRes.data.suggestions || [], 'suggestions');
         await feedCache.set('pulseAlerts', pulseRes.data, 'pulse');
       } catch (e) {
         console.log('Persistent cache write failed:', e);
       }
       
       haptics.success(); // Success haptic on refresh complete
     } catch (error) {
       console.error('Failed to refresh feed:', error);
       toast.error(t('feed.refreshFailed'));
       haptics.error(); // Error haptic on failure
     } finally {
       setRefreshing(false);
     }
   }, [refreshing, t, haptics]);
  
  // Pre-fetch next page in background
  const prefetchNextPage = async (page) => {
    try {
      const pageSize = 20;
      const skip = page * pageSize;
      const cacheKey = `page_${page}`;
      
      const feedRes = await feedAPI.getFeed(skip, pageSize);
      const newPosts = feedRes.data.posts || [];
      const morePosts = feedRes.data.has_more !== false && newPosts.length === pageSize;
      
      setFeedCache(prev => {
        const updated = new Map(prev);
        updated.set(cacheKey, { posts: newPosts, hasMore: morePosts });
        return updated;
      });
      
      // Save to persistent cache
      try {
        await feedCache.set(cacheKey, { posts: newPosts, hasMore: morePosts }, 'feed');
      } catch (e) {
        console.log('Persistent cache write failed:', e);
      }
    } catch (error) {
      // Silently fail - will be fetched on-demand if needed
    }
  };
  
  // Initial data fetch - try persistent cache first if offline
  useEffect(() => {
    // If offline, try to load from persistent cache immediately
    if (!navigator.onLine) {
      (async () => {
        try {
          const cached = await feedCache.get('page_0');
          if (cached) {
            setPosts(cached.posts);
            setHasMorePosts(cached.hasMore);
            setLoading(false);
          }
        } catch (e) {
          console.log('Persistent cache load failed:', e);
        }
      })();
    }
    fetchFeedData();
    fetchSidebarData();
  }, []);

  // Infinite scroll handler
  const handleScroll = () => {
    const scrollTop = window.scrollY || document.documentElement.scrollTop;
    const scrollHeight = document.documentElement.scrollHeight;
    const clientHeight = document.documentElement.clientHeight;
    
    if (scrollTop + clientHeight >= scrollHeight - 500 && !loadingMore && hasMorePosts) {
      fetchFeedData(feedPage + 1, true);
      setFeedPage(prev => prev + 1);
    }
  };

  React.useEffect(() => {
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, [loadingMore, hasMorePosts]);
  
  const fetchSidebarData = async () => {
    try {
      // Fetch upcoming events for reminders
      const eventsRes = await eventsAPI.list();
      const allEvents = eventsRes.data.events || [];
      const upcoming = allEvents
        .filter(e => new Date(e.start_time) > new Date())
        .slice(0, 3)
        .map(e => ({
          id: e.id,
          title: e.title,
          time: new Date(e.start_time),
          type: e.event_type || 'meeting',
          format: e.format || 'virtual',
          status: getEventStatus(new Date(e.start_time))
        }));
      setUpcomingReminders(upcoming);
      
      // Format events for right sidebar (Events → missions)
      const eventsWithMissions = allEvents
        .filter(e => new Date(e.start_time) > new Date())
        .slice(0, 3)
        .map(e => {
          const eventDate = new Date(e.start_time);
          return {
            id: e.id,
            title: e.title,
            location: e.location || t('events.virtual'),
            day: eventDate.getDate().toString().padStart(2, '0'),
            month: eventDate.toLocaleString('en', { month: 'short' }).toUpperCase(),
            attendees: e.attendee_count || Math.floor(Math.random() * 2000) + 100,
            missionStatus: e.has_missions ? 'generating' : 'open'
          };
        });
      setUpcomingEvents(eventsWithMissions);
      
      // Fetch user skills from profile API
      try {
        const skillsRes = await feedAPI.getUserSkills();
        if (skillsRes.data.skills && skillsRes.data.skills.length > 0) {
          setUserSkills(skillsRes.data.skills);
        } else {
          // Default skills
          setUserSkills([
            { name: t('feed.skills.policy'), percentage: 80 },
            { name: t('feed.skills.community'), percentage: 70 },
            { name: t('feed.skills.research'), percentage: 55 },
            { name: t('feed.skills.facilitation'), percentage: 45 }
          ]);
        }
      } catch {
        setUserSkills([
          { name: t('feed.skills.policy'), percentage: 80 },
          { name: t('feed.skills.community'), percentage: 70 },
          { name: t('feed.skills.research'), percentage: 55 },
          { name: t('feed.skills.facilitation'), percentage: 45 }
        ]);
      }
      
      // Fetch active missions from war rooms API
      try {
        const missionsRes = await feedAPI.getUserMissions();
        if (missionsRes.data.missions && missionsRes.data.missions.length > 0) {
          setActiveMissions(missionsRes.data.missions);
        } else {
          setActiveMissions([
            { id: '1', title: 'Global water initiative', status: 'active', members: 12 },
            { id: '2', title: 'Tech policy review', status: 'review', members: 8 }
          ]);
        }
      } catch {
        setActiveMissions([
          { id: '1', title: 'Global water initiative', status: 'active', members: 12 },
          { id: '2', title: 'Tech policy review', status: 'review', members: 8 }
        ]);
      }
      
      // Fetch recent activity
      try {
        const activityRes = await feedAPI.getRecentActivity();
        if (activityRes.data.activities && activityRes.data.activities.length > 0) {
          setRecentActivity(activityRes.data.activities);
        } else {
          setRecentActivity([
            { id: '1', action: 'joined_taskforce', text: t('feed.activity.joinedTaskforce'), time: '2h', color: 'green' },
            { id: '2', action: 'posted_solution', text: t('feed.activity.postedSolution'), time: '1d', color: 'blue' },
            { id: '3', action: 'earned_points', text: t('feed.activity.earnedPoints'), time: '2d', color: 'amber' },
            { id: '4', action: 'attended_council', text: t('feed.activity.attendedCouncil'), time: '3d', color: 'purple' }
          ]);
        }
      } catch {
        setRecentActivity([
          { id: '1', text: t('feed.activity.joinedTaskforce'), time: '2h', color: 'green' },
          { id: '2', text: t('feed.activity.postedSolution'), time: '1d', color: 'blue' },
          { id: '3', text: t('feed.activity.earnedPoints'), time: '2d', color: 'amber' },
          { id: '4', text: t('feed.activity.attendedCouncil'), time: '3d', color: 'purple' }
        ]);
      }
      
      // Fetch skill-matched peers
      try {
        const peersRes = await feedAPI.getSkillMatchedPeers();
        if (peersRes.data.peers && peersRes.data.peers.length > 0) {
          setSkillMatchedPeers(peersRes.data.peers);
        } else {
          // Default peers with match percentages
          setSkillMatchedPeers([
            { id: '1', name: 'Isabella Romano', title: 'Artistic Director', initials: 'IR', match: 92, sector: 'C' },
            { id: '2', name: 'Senator Victoria O.', title: 'International Chair', initials: 'SV', match: 87, sector: 'G' },
            { id: '3', name: 'Minister Hans Mu...', title: 'Federal Minister', initials: 'MH', match: 74, sector: 'G' },
            { id: '4', name: 'Prime Minister Em...', title: 'Former PM, Now Cam...', initials: 'PM', match: 61, sector: 'G' }
          ]);
        }
      } catch {
        setSkillMatchedPeers([
          { id: '1', name: 'Isabella Romano', title: 'Artistic Director', initials: 'IR', match: 92, sector: 'C' },
          { id: '2', name: 'Senator Victoria O.', title: 'International Chair', initials: 'SV', match: 87, sector: 'G' },
          { id: '3', name: 'Minister Hans Mu...', title: 'Federal Minister', initials: 'MH', match: 74, sector: 'G' },
          { id: '4', name: 'Prime Minister Em...', title: 'Former PM, Now Cam...', initials: 'PM', match: 61, sector: 'G' }
        ]);
      }
      
      // Fetch recommended missions
      try {
        const recMissionsRes = await feedAPI.getRecommendedMissions();
        if (recMissionsRes.data.missions && recMissionsRes.data.missions.length > 0) {
          setMissionsForYou(recMissionsRes.data.missions);
        } else {
          setMissionsForYou([
            { id: '1', title: 'Flood early-warning dashboard', tags: ['Data', 'GIS'], status: 'urgent', joined: false },
            { id: '2', title: 'Digital literacy curriculum', tags: ['UX', 'Curriculum'], status: 'active', joined: true },
            { id: '3', title: 'SME credit-scoring API', tags: ['Planning', 'FinTech'], status: 'new', joined: false }
          ]);
        }
      } catch {
        setMissionsForYou([
          { id: '1', title: 'Flood early-warning dashboard', tags: ['Data', 'GIS'], status: 'urgent', joined: false },
          { id: '2', title: 'Digital literacy curriculum', tags: ['UX', 'Curriculum'], status: 'active', joined: true },
          { id: '3', title: 'SME credit-scoring API', tags: ['Planning', 'FinTech'], status: 'new', joined: false }
        ]);
      }
      
      // Fetch active discussions
      try {
        const discussionsRes = await feedAPI.getActiveDiscussions();
        if (discussionsRes.data.discussions && discussionsRes.data.discussions.length > 0) {
          setActiveDiscussions(discussionsRes.data.discussions);
        } else {
          setActiveDiscussions([
            { id: '1', title: 'How can ASEAN cities standardise climate data reporting?', tag: 'Climate', replies: 14 },
            { id: '2', title: 'Fastest path from forum to funded project?', tag: 'Governance', replies: 9 },
            { id: '3', title: 'Best practices for multilingual community moderation', tag: 'Community', replies: 6 }
          ]);
        }
      } catch {
        setActiveDiscussions([
          { id: '1', title: 'How can ASEAN cities standardise climate data reporting?', tag: 'Climate', replies: 14 },
          { id: '2', title: 'Fastest path from forum to funded project?', tag: 'Governance', replies: 9 },
          { id: '3', title: 'Best practices for multilingual community moderation', tag: 'Community', replies: 6 }
        ]);
      }
    } catch (error) {
      console.error('Failed to fetch sidebar data:', error);
    }
  };
  
  const getEventStatus = (eventTime) => {
    const now = new Date();
    const diff = eventTime - now;
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    
    if (minutes < 0) return { text: t('feed.liveNow'), color: 'red', isLive: true };
    if (minutes < 60) return { text: `${t('feed.in')} ${minutes} ${t('feed.min')}`, color: 'amber', isLive: false };
    if (hours < 24) return { text: `${t('feed.in')} ${hours}h`, color: 'blue', isLive: false };
    return { text: t('feed.tomorrow'), color: 'slate', isLive: false };
  };

  const handleImageSelect = (e) => {
    const files = Array.from(e.target.files);
    if (files.length === 0) return;
    
    // Limit to 4 images
    if (postImages.length + files.length > 4) {
      toast.error(t('feed.maxImagesReached'));
      return;
    }
    
    // For single file, show cropper option
    if (files.length === 1) {
      setCropperFile(files[0]);
      setShowCropper(true);
    } else {
      // Multiple files - upload directly
      handleDirectUpload(files);
    }
    
    if (imageInputRef.current) imageInputRef.current.value = '';
  };

  const handleDirectUpload = async (files) => {
    setUploadingImage(true);
    try {
      for (const file of files) {
        if (file.size > 10 * 1024 * 1024) {
          toast.error(t('feed.fileTooLarge', { fileName: file.name }));
          continue;
        }
        const response = await feedAPI.uploadImage(file);
        setPostImages(prev => [...prev, response.data.image_url]);
      }
    } catch (error) {
      toast.error(t('feed.imageUploadFailed'));
    } finally {
      setUploadingImage(false);
    }
  };

  const handleCroppedImage = async (blob, previewUrl) => {
    setShowCropper(false);
    setCropperFile(null);
    setUploadingImage(true);
    
    try {
      // Convert blob to file
      const file = new File([blob], 'cropped-image.jpg', { type: 'image/jpeg' });
      const response = await feedAPI.uploadImage(file);
      setPostImages(prev => [...prev, response.data.image_url]);
      toast.success(t('feed.imageCropped'));
    } catch (error) {
      toast.error(t('feed.croppedUploadFailed'));
    } finally {
      setUploadingImage(false);
    }
  };

  const handleSkipCrop = async () => {
    if (cropperFile) {
      setShowCropper(false);
      await handleDirectUpload([cropperFile]);
      setCropperFile(null);
    }
  };

  const removeImage = (index) => {
    setPostImages(prev => prev.filter((_, i) => i !== index));
  };

  const handleCreatePost = async () => {
    // Rate limit: 5 second cooldown between posts
    const now = Date.now();
    const COOLDOWN_MS = 5000;
    if (now - lastPostTime < COOLDOWN_MS) {
      toast.error(t('feed.postCooldown', { seconds: Math.ceil((COOLDOWN_MS - (now - lastPostTime)) / 1000) }));
      return;
    }
    
    if (!newPost.trim() && postImages.length === 0 && !showPollCreator) return;
    
    setPosting(true);
    try {
      const postData = { 
        content: newPost, 
        post_type: showPollCreator ? 'poll' : 'update',
        images: postImages,
        visibility
      };
      
      // Add poll data if creating a poll
      if (showPollCreator) {
        const validOptions = pollOptions.filter(opt => opt.trim());
        if (validOptions.length < 2) {
          toast.error(t('feed.pollMinOptions'));
          setPosting(false);
          return;
        }
        postData.poll_options = validOptions;
        if (pollClosesAt) {
          postData.poll_expires_at = new Date(pollClosesAt).toISOString();
        }
      }
      
      const response = await feedAPI.create(postData);
      setPosts([response.data, ...posts]);
      setLastPostTime(Date.now()); // Start cooldown
      setNewPost('');
      setPostImages([]);
      setVisibility('public');
      setShowPollCreator(false);
      setPollOptions(['', '']);
      setPollClosesAt('');
      toast.success(t('feed.postPublished'));
    } catch (error) {
      // Check for rate limit error from server
      if (error.response && error.response.status === 429) {
        const retryAfter = error.response.headers.get('Retry-After') || 60;
        toast.error(t('feed.rateLimitExceeded', { seconds: retryAfter }));
        setLastPostTime(Date.now()); // Prevent further attempts
      } else {
        toast.error(t('feed.postFailed'));
      }
    } finally {
      setPosting(false);
    }
  };

  // Track posts being deleted to prevent double-click
  const [deletingPosts, setDeletingPosts] = useState(new Set());

  const handleDeletePost = async (postId) => {
    // Confirm deletion first
    if (!confirm(t('feed.confirmDeletePost'))) return;
    
    // Check if already being deleted (prevent double-click)
    if (deletingPosts.has(postId)) {
      return;
    }
    
    // Set deleting state to prevent double-clicks
    setDeletingPosts(prev => new Set(prev).add(postId));
    
    try {
      await feedAPI.deletePost(postId);
      // Immediately update UI - optimistic update
      setPosts(prevPosts => prevPosts.filter(p => p.id !== postId));
      toast.success(t('feed.postDeleted'));
    } catch (error) {
      // Handle specific error cases with user-friendly messages
      if (error.response?.status === 403) {
        toast.error(t('feed.deleteNotAuthorized'));
      } else if (error.response?.status === 404) {
        // Post already deleted - remove from UI silently
        setPosts(prevPosts => prevPosts.filter(p => p.id !== postId));
        toast.info(t('feed.postAlreadyDeleted'));
      } else if (error.code === 'ECONNABORTED' || error.message?.includes('network')) {
        // Network error - keep post in UI and show retry option
        toast.error(t('feed.deleteNetworkError'), {
          action: {
            label: t('common.retry'),
            onClick: () => handleDeletePost(postId)
          }
        });
      } else {
        // Generic error with fallback message
        const msg = error.response?.data?.detail || t('feed.deletePostFailed');
        toast.error(msg);
      }
    } finally {
      // Clear deleting state
      setDeletingPosts(prev => {
        const updated = new Set(prev);
        updated.delete(postId);
        return updated;
      });
    }
  };

  // Edit post state
  const [editingPost, setEditingPost] = useState(null);
  const [editFormData, setEditFormData] = useState({ content: '' });
  const [editLoading, setEditLoading] = useState(false);

  const handleEditClick = (post) => {
    setEditingPost(post.id);
    setEditFormData({ content: post.content || '' });
  };

  const handleEditCancel = () => {
    if (editFormData.content !== (editingPost?.content || '')) {
      if (!confirm('Discard unsaved changes?')) return;
    }
    setEditingPost(null);
    setEditFormData({ content: '' });
  };

  const handleEditSubmit = async (postId) => {
    setEditLoading(true);
    try {
      await feedAPI.updatePost(postId, editFormData);
      setPosts(posts.map(p => p.id === postId ? { ...p, ...editFormData } : p));
      setEditingPost(null);
      toast.success(t('feed.postUpdated'));
    } catch (error) {
      const msg = error.response?.data?.detail || t('feed.updatePostFailed');
      toast.error(msg);
    } finally {
      setEditLoading(false);
    }
  };

  const handleLike = async (postId) => {
    try {
      haptics.light();
      const response = await feedAPI.like(postId);
      setPosts(posts.map(p => 
        p.id === postId 
          ? { ...p, likes: response.data.liked ? [...(p.likes || []), user.id] : (p.likes || []).filter(id => id !== user.id) }
          : p
      ));
    } catch (error) {
      haptics.error();
      toast.error(t('feed.likeFailed'));
    }
  };

  const handleCommentAdded = (postId, newComment) => {
    setPosts(prev => prev.map(p => {
      if (p.id === postId) {
        return { ...p, comments: [...(p.comments || []), newComment] };
      }
      return p;
    }));
  };

  const handleConnect = async (targetId) => {
    try {
      await connectionsAPI.request({ target_user_id: targetId });
      setSuggestions(suggestions.filter(s => s.id !== targetId));
      toast.success(t('feed.connectionSent'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.feed_connectionfailed')));
    }
  };

  // Listen for custom events from Navigation mobile menu to open sidebars
  useEffect(() => {
    const handleOpenLeft = () => setShowLeftSidebar(true);
    const handleOpenRight = () => setShowRightSidebar(true);
    window.addEventListener('openLeftSidebar', handleOpenLeft);
    window.addEventListener('openRightSidebar', handleOpenRight);
    return () => {
      window.removeEventListener('openLeftSidebar', handleOpenLeft);
      window.removeEventListener('openRightSidebar', handleOpenRight);
    };
  }, []);

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)] relative" data-testid="feed-page">
      <Navigation />
      
      {/* Real-time connection status indicator - mobile adjusted */}
      <div className="fixed top-14 right-4 z-50 flex items-center gap-2 bg-white dark:bg-slate-800 px-3 py-1.5 rounded-full shadow-lg border border-slate-200 dark:border-slate-700 md:top-4">
        <div className={`w-2 h-2 rounded-full ${sseConnected ? 'bg-green-500 animate-pulse' : 'bg-red-400'}`} />
        <span
          aria-live="polite"
          aria-atomic="true"
          className="text-xs text-slate-500 dark:text-slate-400"
        >
          {sseConnected ? t('feed.live') : t('feed.offline')}
        </span>
      </div>
      
      {/* Mobile arrow icons for sidebar navigation */}
      {isMobile && (
        <>
          {/* Left arrow - points right to open left sidebar (positioned for thumb access) */}
          <div
            className={`left-arrow fixed left-3 z-50 flex items-center justify-center w-14 h-14 bg-white/60 dark:bg-slate-800/30 border border-slate-200 dark:border-slate-600 rounded-full hover:bg-white/80 dark:hover:bg-slate-800/50 focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--gcn-bg-base)] transition-all duration-200 shadow-lg ${leftArrowPressed ? 'bg-blue-500 border-blue-500' : ''}`}
            style={{
              top: 'calc(50% + 32px)',
              transform: leftArrowPressed ? 'translateY(-50%) scale(1.05)' : 'translateY(-50%)',
            }}
            role="button"
            tabIndex={0}
            aria-label={t('feed.openLeftSidebar')}
            aria-expanded={showLeftSidebar}
            aria-controls="left-sidebar"
            onClick={() => {
              haptics.light();
              setShowLeftSidebar(true);
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                haptics.light();
                setShowLeftSidebar(true);
              }
            }}
            onPointerDown={(e) => {
              e.stopPropagation();
              setLeftArrowPressed(true);
              haptics.light();
              setShowLeftSidebar(true);
            }}
            onPointerUp={() => setLeftArrowPressed(false)}
            onPointerCancel={() => setLeftArrowPressed(false)}
          >
            <ChevronRight size={24} className={`text-slate-900 dark:text-slate-100 ${leftArrowPressed ? 'text-white' : ''}`} />
          </div>
          
          {/* Right arrow - points left to open right sidebar (positioned for thumb access) */}
          <div
            className={`right-arrow fixed right-3 z-50 flex items-center justify-center w-14 h-14 bg-white/60 dark:bg-slate-800/30 border border-slate-200 dark:border-slate-600 rounded-full hover:bg-white/80 dark:hover:bg-slate-800/50 focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--gcn-bg-base)] transition-all duration-200 shadow-lg ${rightArrowPressed ? 'bg-blue-500 border-blue-500' : ''}`}
            style={{
              top: 'calc(50% + 32px)',
              transform: rightArrowPressed ? 'translateY(-50%) scale(1.05)' : 'translateY(-50%)',
            }}
            role="button"
            tabIndex={0}
            aria-label={t('feed.openRightSidebar')}
            aria-expanded={showRightSidebar}
            aria-controls="right-sidebar"
            onClick={() => {
              haptics.light();
              setShowRightSidebar(true);
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                haptics.light();
                setShowRightSidebar(true);
              }
            }}
            onPointerDown={(e) => {
              e.stopPropagation();
              setRightArrowPressed(true);
              haptics.light();
              setShowRightSidebar(true);
            }}
            onPointerUp={() => setRightArrowPressed(false)}
            onPointerCancel={() => setRightArrowPressed(false)}
          >
            <ChevronLeft size={24} className={`text-slate-900 dark:text-slate-100 ${rightArrowPressed ? 'text-white' : ''}`} />
          </div>
        </>
      )}
      
      <main className="max-w-7xl mx-auto px-2 sm:px-4 py-6 md:py-8">
        {/* Pull-to-refresh indicator - shows during pull and refresh */}
        {refreshing ? (
          <div className="pull-to-refresh flex items-center justify-center gap-2 py-3 text-sm font-medium" style={{ color: 'var(--gcn-brand-primary)' }}>
            <div className="w-5 h-5 border-2 border-current border-t-transparent rounded-full animate-spin" />
            <span>{t('feed.refreshing')}</span>
          </div>
        ) : pullCurrentY > pullStartY && pullStartY > 0 && window.scrollY === 0 ? (
          <div className="flex items-center justify-center gap-2 py-3 text-sm font-medium" style={{ color: 'var(--gcn-brand-primary)' }}>
            <div 
              className="w-5 h-5 border-2 border-current border-t-transparent rounded-full"
              style={{
                transform: `rotate(${Math.min((pullCurrentY - pullStartY) / 2, 360)}deg)`
              }}
            />
            <span>
              {pullCurrentY - pullStartY > 60 
                ? t('feed.releaseToRefresh', { defaultValue: 'Release to refresh' }) 
                : t('feed.pullToRefresh', { defaultValue: 'Pull to refresh' })
              }
            </span>
          </div>
        ) : null}

        <div 
          className="feed-grid"
          ref={feedSectionRef}
          onTouchStart={(e) => {
            if (window.scrollY === 0 && !refreshing) {
              setPullStartY(e.touches[0].clientY);
            }
          }}
          onTouchMove={(e) => {
            if (pullStartY > 0 && window.scrollY === 0 && !refreshing) {
              setPullCurrentY(e.touches[0].clientY);
            }
          }}
          onTouchEnd={() => {
            if (pullStartY > 0 && pullCurrentY > pullStartY + 60 && !refreshing && window.scrollY === 0) {
              haptics.light(); // Haptic feedback when release threshold is met
              handleRefresh();
            }
            setPullStartY(0);
            setPullCurrentY(0);
          }}
          style={{ touchAction: 'pan-y' }}
        >

          {/* Overlay for mobile sidebars */}
          {(showLeftSidebar || showRightSidebar) && isMobile && (
            <div
              className="mobile-sidebar-overlay open"
              onClick={() => {
                setShowLeftSidebar(false);
                setShowRightSidebar(false);
              }}
            />
          )}

          {/* Mobile left sidebar */}
          {isMobile && (
            <aside
              id="left-sidebar"
              className={`mobile-sidebar ${showLeftSidebar ? "open" : ""}`}
              style={{
                gridColumn: 1,
                transition: sidebarSwipeOffset === 0 ? 'transform 300ms ease-out' : 'none',
                transform: showLeftSidebar
                  ? `translateX(${Math.max(-100, Math.min(0, sidebarSwipeOffset))}%)`
                  : 'translateX(-100%)'
              }}
              role="dialog"
              aria-modal="true"
              aria-label={t('feed.profile')}
              onTouchStart={(e) => {
                setSidebarSwipeStart(e.touches[0].clientX);
              }}
              onTouchMove={(e) => {
                if (sidebarSwipeStart !== 0) {
                  const offset = ((e.touches[0].clientX - sidebarSwipeStart) / window.innerWidth) * 100;
                  setSidebarSwipeOffset(Math.max(-100, Math.min(0, offset)));
                }
              }}
              onTouchEnd={() => {
                if (sidebarSwipeOffset < -50) {
                  setShowLeftSidebar(false);
                }
                setSidebarSwipeStart(0);
                setSidebarSwipeOffset(0);
              }}
              onTouchCancel={() => {
                setSidebarSwipeStart(0);
                setSidebarSwipeOffset(0);
              }}
            >
               <div className="p-4 border-b border-slate-100 flex items-center justify-between">
                <h3 className="font-semibold text-slate-900">{t("feed.profile")}</h3>
                <button
                  onClick={() => {
                    haptics.light();
                    setShowLeftSidebar(false);
                  }}
                  className="h-11 w-11 flex items-center justify-center hover:bg-slate-100 rounded-lg"
                  aria-label="Close menu"
                >
                  <X size={24} />
                </button>
              </div>
              <div className="p-4 space-y-4">
                {/* Profile Summary */}
                <div className="gcn-card p-3">
                  <div className="text-center">
                    <UserAvatar user={user} size="large" showSectorRing />
                    <h4 className="mt-2 font-semibold text-slate-900 dark:text-slate-100 text-sm">{user?.full_name}</h4>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5 line-clamp-2">{user?.headline}</p>
                    <div className="flex justify-center mt-2">
                      <SectorBadge sector={user?.sector} showName />
                    </div>
                  </div>
                  <div className="mt-3 pt-3 border-t border-slate-100">
                    <div className="grid grid-cols-3 gap-2 text-center">
                      <div>
                        <p className="font-mono font-semibold text-slate-900 text-sm">{user?.connections_count || 0}</p>
                        <p className="text-xs text-slate-500">{t('feed.connections')}</p>
                      </div>
                      <div>
                        <p className="font-mono font-semibold text-slate-900 text-sm">{user?.solutions_count || 0}</p>
                        <p className="text-xs text-slate-500">{t('feed.solutions')}</p>
                      </div>
                      <div>
                        <p className="font-mono font-semibold text-slate-900 text-sm">{user?.impact_points || 0}</p>
                        <p className="text-xs text-slate-500">{t('feed.points')}</p>
                      </div>
                    </div>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    className="w-full mt-3 text-xs"
                    onClick={() => navigate(`/profile/${user?.id}`)}
                  >
                    {t('feed.viewProfile')}
                  </Button>
                </div>

                {/* Trust Score */}
                <TrustScoreDisplay score={user?.trust_score || 0} />

                {/* Upcoming Reminders */}
                {upcomingReminders.length > 0 && (
                  <div className="gcn-card p-3">
                    <div className="flex items-center justify-between mb-2">
                      <h5 className="font-semibold text-slate-900 text-xs flex items-center gap-1">
                        <Clock size={12} className="text-amber-500" />
                        {t('feed.upcomingReminders')}
                      </h5>
                      <span className="px-1.5 py-0.5 bg-amber-100 text-amber-700 text-[10px] font-semibold rounded-full">
                        {upcomingReminders.length}
                      </span>
                    </div>
                    <div className="space-y-2">
                      {upcomingReminders.slice(0, 2).map((reminder) => (
                        <div key={reminder.id} className="flex items-start gap-2 p-1.5 rounded hover:bg-slate-50">
                          <div className={`w-1.5 h-1.5 rounded-full mt-1 ${
                            reminder.status.isLive ? 'bg-red-500 animate-pulse' :
                            reminder.status.color === 'amber' ? 'bg-amber-500' :
                            reminder.status.color === 'blue' ? 'bg-blue-500' : 'bg-slate-400'
                          }`} />
                          <div className="flex-1 min-w-0">
                            <p className="text-xs font-medium text-slate-900 truncate">{reminder.title}</p>
                            <p className={`text-[10px] ${
                              reminder.status.isLive ? 'text-red-600 font-semibold' : 'text-slate-500'
                            }`}>
                              {reminder.status.text}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                    <Button
                      variant="link"
                      size="sm"
                      className="w-full mt-1 text-[var(--gcn-brand-primary)] text-xs"
                      onClick={() => navigate('/events')}
                    >
                      {t('feed.viewAllReminders')}
                    </Button>
                  </div>
                )}

                {/* My Skill Profile */}
                <div className="gcn-card p-3">
                  <div className="flex items-center justify-between mb-2">
                    <h5 className="font-semibold text-slate-900 text-xs flex items-center gap-1">
                      <Sparkle size={12} className="text-purple-500" />
                      {t('feed.mySkillProfile')}
                    </h5>
                  </div>
                  <div className="space-y-2">
                    {userSkills.slice(0, 3).map((skill) => (
                      <div key={skill.name}>
                        <div className="flex justify-between text-[10px] mb-0.5">
                          <span className="text-slate-600 truncate">{skill.name}</span>
                          <span className="text-slate-900 font-medium">{skill.percentage}%</span>
                        </div>
                        <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-gradient-to-r from-purple-500 to-purple-400 rounded-full"
                            style={{ width: `${skill.percentage}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* My Missions */}
                {activeMissions.length > 0 && (
                  <div className="gcn-card p-3">
                    <div className="flex items-center justify-between mb-2">
                      <h5 className="font-semibold text-slate-900 text-xs flex items-center gap-1">
                        <Lightning size={12} className="text-amber-500" />
                        {t('feed.myMissions')}
                      </h5>
                      <span className="text-[10px] text-slate-500">
                        {activeMissions.length} {t('feed.active')}
                      </span>
                    </div>
                    <div className="space-y-2">
                      {activeMissions.slice(0, 2).map((mission) => (
                        <div
                          key={mission.id}
                          className="p-2 rounded border border-slate-100 hover:border-slate-200 cursor-pointer"
                          onClick={() => navigate(`/war-rooms/${mission.id}`)}
                        >
                          <div className="flex items-start justify-between">
                            <p className="text-xs font-medium text-slate-900 line-clamp-1">{mission.title}</p>
                            <span className={`px-1 py-0.5 text-[9px] rounded-full ${
                              mission.status === 'active'
                                ? 'bg-green-100 text-green-700'
                                : 'bg-amber-100 text-amber-700'
                            }`}>
                              {mission.status === 'active' ? t('feed.statusActive') : t('feed.statusReview')}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Recent Activity */}
                <div className="gcn-card p-3">
                  <h5 className="font-semibold text-slate-900 text-xs flex items-center gap-1 mb-2">
                    <TrendUp size={12} className="text-blue-500" />
                    {t('feed.recentActivity')}
                  </h5>
                  <div className="space-y-2">
                    {recentActivity.slice(0, 3).map((activity) => (
                      <div key={activity.id} className="flex items-start gap-2">
                        <div className={`w-1.5 h-1.5 rounded-full mt-1 ${
                          activity.color === 'green' ? 'bg-green-500' :
                          activity.color === 'blue' ? 'bg-blue-500' :
                          activity.color === 'amber' ? 'bg-amber-500' :
                          'bg-purple-500'
                        }`} />
                        <div className="flex-1 min-w-0">
                          <p className="text-xs text-slate-600 line-clamp-1">{activity.text}</p>
                          <p className="text-[10px] text-slate-400">{activity.time} {t('feed.ago')}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </aside>
          )}

          {/* Left Sidebar - Profile Summary - hidden on mobile */}
          <aside className="hidden lg:block space-y-4" style={{ gridColumn: 1 }}>
            <div className="gcn-card p-4">
              <div className="text-center">
                <UserAvatar user={user} size="large" showSectorRing />
                <h3 className="mt-3 font-semibold text-slate-900 dark:text-slate-100">{user?.full_name}</h3>
                <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">{user?.headline}</p>
                <div className="flex justify-center mt-3">
                  <SectorBadge sector={user?.sector} showName />
                </div>
              </div>
              
              <div className="mt-4 pt-4 border-t border-slate-100">
                <div className="grid grid-cols-3 gap-2 text-center">
                  <div>
                    <p className="font-mono font-semibold text-slate-900">{user?.connections_count || 0}</p>
                    <p className="text-xs text-slate-500">{t('feed.connections')}</p>
                  </div>
                  <div>
                    <p className="font-mono font-semibold text-slate-900">{user?.solutions_count || 0}</p>
                    <p className="text-xs text-slate-500">{t('feed.solutions')}</p>
                  </div>
                  <div>
                    <p className="font-mono font-semibold text-slate-900">{user?.impact_points || 0}</p>
                    <p className="text-xs text-slate-500">{t('feed.points')}</p>
                  </div>
                </div>
              </div>
              
              <Button 
                variant="outline" 
                className="w-full mt-4"
                onClick={() => navigate(`/profile/${user?.id}`)}
                data-testid="view-profile-btn"
              >
                {t('feed.viewProfile')}
              </Button>
            </div>
            
            <TrustScoreDisplay score={user?.trust_score || 0} />
            
            {/* Upcoming Reminders Widget */}
            {upcomingReminders.length > 0 && (
              <div className="gcn-card p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                    <Clock size={16} className="text-amber-500" />
                    {t('feed.upcomingReminders')}
                  </h3>
                  <span className="px-2 py-0.5 bg-amber-100 text-amber-700 text-xs font-semibold rounded-full">
                    {upcomingReminders.length}
                  </span>
                </div>
                <div className="space-y-3">
                  {upcomingReminders.map((reminder) => (
                    <div key={reminder.id} className="flex items-start gap-3 p-2 rounded-lg hover:bg-slate-50">
                      <div className={`w-2 h-2 rounded-full mt-2 ${
                        reminder.status.isLive ? 'bg-red-500 animate-pulse' : 
                        reminder.status.color === 'amber' ? 'bg-amber-500' : 
                        reminder.status.color === 'blue' ? 'bg-blue-500' : 'bg-slate-400'
                      }`} />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-slate-900 truncate">{reminder.title}</p>
                        <p className={`text-xs ${
                          reminder.status.isLive ? 'text-red-600 font-semibold' : 'text-slate-500'
                        }`}>
                          {reminder.status.text}
                        </p>
                      </div>
                      <Button 
                        variant={reminder.status.isLive ? "default" : "outline"}
                        size="sm"
                        className={reminder.status.isLive ? "bg-red-500 hover:bg-red-600 text-white text-xs" : "text-xs"}
                        onClick={() => navigate(`/events/${reminder.id}`)}
                      >
                        {reminder.status.isLive ? t('feed.joinNow') : t('feed.remindMe')}
                      </Button>
                    </div>
                  ))}
                </div>
                <Button 
                  variant="link" 
                  className="w-full mt-2 text-[var(--gcn-brand-primary)] text-sm"
                  onClick={() => navigate('/events')}
                >
                  {t('feed.viewAllReminders')}
                </Button>
              </div>
            )}
            
            {/* My Skill Profile Widget */}
            <div className="gcn-card p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                  <Sparkle size={16} className="text-purple-500" />
                  {t('feed.mySkillProfile')}
                </h3>
                <span className="px-2 py-0.5 bg-purple-100 text-purple-700 text-xs font-semibold rounded">
                  {t('feed.new')}
                </span>
              </div>
              <div className="space-y-3">
                {userSkills.map((skill) => (
                  <div key={skill.name}>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-600">{skill.name}</span>
                      <span className="text-slate-900 font-medium">{skill.percentage}%</span>
                    </div>
                    <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-gradient-to-r from-purple-500 to-purple-400 rounded-full transition-all duration-500"
                        style={{ width: `${skill.percentage}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
              <Button 
                variant="link" 
                className="w-full mt-3 text-[var(--gcn-brand-primary)] text-sm"
                onClick={() => navigate('/settings')}
              >
                {t('feed.editSkillProfile')}
              </Button>
            </div>
            
            {/* My Missions Widget */}
            {activeMissions.length > 0 && (
              <div className="gcn-card p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                    <Lightning size={16} className="text-amber-500" />
                    {t('feed.myMissions')}
                  </h3>
                  <span className="text-xs text-slate-500">
                    {activeMissions.length} {t('feed.active')}
                  </span>
                </div>
                <div className="space-y-2">
                  {activeMissions.map((mission) => (
                    <div 
                      key={mission.id} 
                      className="p-3 rounded-lg border border-slate-100 hover:border-slate-200 cursor-pointer transition-colors"
                      onClick={() => navigate(`/war-rooms/${mission.id}`)}
                    >
                      <div className="flex items-start justify-between">
                        <p className="text-sm font-medium text-slate-900">{mission.title}</p>
                        <span className={`px-2 py-0.5 text-xs rounded-full ${
                          mission.status === 'active' 
                            ? 'bg-green-100 text-green-700' 
                            : 'bg-amber-100 text-amber-700'
                        }`}>
                          {mission.status === 'active' ? t('feed.statusActive') : t('feed.statusReview')}
                        </span>
                      </div>
                      <div className="flex items-center gap-1 mt-1 text-xs text-slate-500">
                        <Users size={12} />
                        <span>{mission.members} {t('feed.members')}</span>
                      </div>
                    </div>
                  ))}
                </div>
                <Button 
                  variant="link" 
                  className="w-full mt-2 text-[var(--gcn-brand-primary)] text-sm"
                  onClick={() => navigate('/war-rooms')}
                >
                  {t('feed.browseAllMissions')}
                </Button>
              </div>
            )}
            
            {/* Recent Activity Widget */}
            <div className="gcn-card p-4">
              <h3 className="font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-2 mb-3">
                <TrendUp size={16} className="text-blue-500" />
                {t('feed.recentActivity')}
              </h3>
              <div className="space-y-3">
                {recentActivity.map((activity) => (
                  <div key={activity.id} className="flex items-start gap-3">
                    <div className={`w-2 h-2 rounded-full mt-1.5 ${
                      activity.color === 'green' ? 'bg-green-500' :
                      activity.color === 'blue' ? 'bg-blue-500' :
                      activity.color === 'amber' ? 'bg-amber-500' :
                      'bg-purple-500'
                    }`} />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-slate-600 dark:text-slate-400">{activity.text}</p>
                      <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">{activity.time} {t('feed.ago')}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </aside>

          {/* Mobile right sidebar */}
          {isMobile && (
            <aside
              id="right-sidebar"
              className={`mobile-sidebar right ${showRightSidebar ? "open" : ""}`}
              style={{
                gridColumn: 3,
                transition: sidebarSwipeOffset === 0 ? 'transform 300ms ease-out' : 'none',
                transform: showRightSidebar
                  ? `translateX(${Math.min(100, Math.max(0, sidebarSwipeOffset))}%)`
                  : 'translateX(100%)'
              }}
              role="dialog"
              aria-modal="true"
              aria-label={t('feed.sidebar')}
              onTouchStart={(e) => {
                setSidebarSwipeStart(e.touches[0].clientX);
              }}
              onTouchMove={(e) => {
                if (sidebarSwipeStart !== 0) {
                  const offset = ((e.touches[0].clientX - sidebarSwipeStart) / window.innerWidth) * 100;
                  setSidebarSwipeOffset(Math.min(100, Math.max(0, offset)));
                }
              }}
              onTouchEnd={() => {
                if (sidebarSwipeOffset > 50) {
                  setShowRightSidebar(false);
                }
                setSidebarSwipeStart(0);
                setSidebarSwipeOffset(0);
              }}
              onTouchCancel={() => {
                setSidebarSwipeStart(0);
                setSidebarSwipeOffset(0);
              }}
            >
              <div className="p-4 border-b border-slate-100 flex items-center justify-between">
                <h3 className="font-semibold text-slate-900">{t("feed.sidebar")}</h3>
                <button
                  onClick={() => setShowRightSidebar(false)}
                  className="p-1 hover:bg-slate-100 rounded"
                  aria-label="Close menu"
                >
                  <X size={20} />
                </button>
              </div>
              <div className="p-4 space-y-4">
                {/* Pulse AI Alert */}
                {pulseAlerts && (
                  <div className="gcn-card p-3">
                    <div className="flex items-center gap-2 mb-2">
                      <div className="pulse-alert w-2 h-2 rounded-full bg-red-500" />
                      <h5 className="font-semibold text-slate-900 text-xs flex items-center gap-1">
                        <Lightning size={12} weight="fill" className="text-amber-500" />
                        {t('feed.pulseAI')}
                      </h5>
                    </div>
                    <p className="text-xs text-slate-600 leading-relaxed line-clamp-3">
                      {typeof pulseAlerts.ai_alerts === 'string'
                        ? pulseAlerts.ai_alerts.slice(0, 150) + '...'
                        : t('feed.aiUnavailable')
                      }
                    </p>
                    <Button
                      variant="link"
                      size="sm"
                      className="mt-2 p-0 h-auto text-[var(--gcn-brand-primary)] text-xs"
                      onClick={() => navigate('/pulse')}
                    >
                      {t('feed.viewFullAnalysis')}
                    </Button>
                  </div>
                )}

                {/* Skill-matched Peers */}
                {skillMatchedPeers.length > 0 && (
                  <div className="gcn-card p-3">
                    <div className="flex items-center justify-between mb-2">
                      <h5 className="font-semibold text-slate-900 text-xs flex items-center gap-1">
                        <Handshake size={12} className="text-emerald-500" />
                        {t('feed.skillMatchedPeers')}
                      </h5>
                      <span className="px-1.5 py-0.5 bg-emerald-100 text-emerald-700 text-[10px] font-semibold rounded">
                        {t('feed.new')}
                      </span>
                    </div>
                    <div className="space-y-2">
                      {skillMatchedPeers.slice(0, 3).map((peer) => (
                        <div
                          key={peer.id}
                          className="flex items-center gap-2 p-1.5 rounded hover:bg-slate-50 cursor-pointer"
                          onClick={() => navigate(`/profile/${peer.id}`)}
                        >
                          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-slate-200 to-slate-300 flex items-center justify-center text-xs font-semibold text-slate-600">
                            {peer.initials || peer.name?.slice(0, 2).toUpperCase()}
                          </div>
                          <div className="flex-1 min-w-0">
                            <p className="text-xs font-medium text-slate-900 truncate">{peer.name}</p>
                            <p className="text-[10px] text-slate-500 truncate">{peer.title}</p>
                          </div>
                          <div className="flex items-center">
                            <span className={`text-xs font-bold ${
                              peer.match >= 90 ? 'text-emerald-600' :
                              peer.match >= 75 ? 'text-blue-600' :
                              peer.match >= 60 ? 'text-amber-600' : 'text-slate-500'
                            }`}>
                              {peer.match}%
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Missions for You */}
                {missionsForYou.length > 0 && (
                  <div className="gcn-card p-3">
                    <div className="flex items-center justify-between mb-2">
                      <h5 className="font-semibold text-slate-900 text-xs flex items-center gap-1">
                        <Target size={12} className="text-red-500" />
                        {t('feed.missionsForYou')}
                      </h5>
                      <span className="px-1.5 py-0.5 bg-red-100 text-red-700 text-[10px] font-semibold rounded">
                        {t('feed.new')}
                      </span>
                    </div>
                    <div className="space-y-2">
                      {missionsForYou.slice(0, 2).map((mission) => (
                        <div key={mission.id} className="p-2 rounded border border-slate-100 hover:border-slate-200">
                          <div className="flex items-start justify-between mb-1">
                            <p className="text-xs font-medium text-slate-900 line-clamp-2 flex-1">{mission.title}</p>
                            {mission.status === 'urgent' && (
                              <span className="px-1 py-0.5 bg-red-100 text-red-700 text-[9px] font-semibold rounded-full ml-1">
                                {t('feed.statusUrgent')}
                              </span>
                            )}
                          </div>
                          <div className="flex flex-wrap gap-1 mt-1">
                            {mission.tags?.slice(0, 2).map((tag, idx) => (
                              <span key={idx} className="px-1.5 py-0.5 bg-slate-100 text-slate-600 text-[9px] rounded">
                                {tag}
                              </span>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Events/Missions */}
                {upcomingEvents.length > 0 && (
                  <div className="gcn-card p-3">
                    <div className="flex items-center justify-between mb-2">
                      <h5 className="font-semibold text-slate-900 text-xs flex items-center gap-1">
                        <Calendar size={12} className="text-blue-500" />
                        {t('feed.eventsMissions')}
                      </h5>
                      <span className="px-1.5 py-0.5 bg-blue-100 text-blue-700 text-[10px] font-semibold rounded">
                        {t('feed.new')}
                      </span>
                    </div>
                    <div className="space-y-2">
                      {upcomingEvents.slice(0, 2).map((event) => (
                        <div
                          key={event.id}
                          className="flex gap-2 p-1.5 rounded hover:bg-slate-50 cursor-pointer"
                          onClick={() => navigate(`/events/${event.id}`)}
                        >
                          <div className="text-center flex-shrink-0">
                            <div className="text-sm font-bold text-slate-900">{event.day}</div>
                            <div className="text-[10px] text-slate-500 uppercase">{event.month}</div>
                          </div>
                          <div className="flex-1 min-w-0">
                            <p className="text-xs font-medium text-slate-900 line-clamp-1">{event.title}</p>
                            <div className="flex items-center gap-1 mt-0.5">
                              <span className="text-[10px] text-slate-400">
                                {event.attendees?.toLocaleString()} {t('events.attendees')}
                              </span>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Active Discussions */}
                {activeDiscussions.length > 0 && (
                  <div className="gcn-card p-3">
                    <div className="flex items-center justify-between mb-2">
                      <h5 className="font-semibold text-slate-900 text-xs flex items-center gap-1">
                        <Chats size={12} className="text-purple-500" />
                        {t('feed.activeDiscussions')}
                      </h5>
                      <span className="px-1.5 py-0.5 bg-purple-100 text-purple-700 text-[10px] font-semibold rounded">
                        {t('feed.new')}
                      </span>
                    </div>
                    <div className="space-y-2">
                      {activeDiscussions.slice(0, 2).map((discussion) => (
                        <div
                          key={discussion.id}
                          className="p-2 rounded border border-slate-100 hover:border-slate-200 cursor-pointer"
                          onClick={() => navigate(`/discussions/${discussion.id}`)}
                        >
                          <p className="text-xs text-slate-900 line-clamp-2 mb-1">"{discussion.title}"</p>
                          <div className="flex items-center justify-between">
                            <span className={`px-1.5 py-0.5 text-[9px] rounded ${
                              discussion.tag === 'Climate' ? 'bg-green-100 text-green-700' :
                              discussion.tag === 'Governance' ? 'bg-blue-100 text-blue-700' :
                              'bg-amber-100 text-amber-700'
                            }`}>
                              {discussion.tag}
                            </span>
                            <span className="text-[10px] text-slate-500 flex items-center gap-0.5">
                              <ChatCircleText size={10} />
                              {discussion.replies}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                    <Button
                      variant="link"
                      size="sm"
                      className="w-full mt-1 text-[var(--gcn-brand-primary)] text-xs"
                      onClick={() => navigate('/discussions')}
                    >
                      {t('feed.viewAllDiscussions')}
                    </Button>
                  </div>
                )}
              </div>
            </aside>
          )}

          {/* Main Feed */}
          <section className="space-y-4" style={{ gridColumn: 2 }}>
            {/* Create Post */}
            <div className="gcn-card p-4">
              <div className="flex gap-3">
                <UserAvatar user={user} />
                <div className="flex-1">
                  <Textarea
                    placeholder={t('feed.shareInsight')}
                    className="min-h-[80px] resize-none border-0 bg-slate-50 dark:bg-slate-800 focus:bg-white dark:focus:bg-slate-700"
                    value={newPost}
                    onChange={(e) => setNewPost(e.target.value)}
                    data-testid="post-input"
                  />
                  
                  {/* Image Upload Preview */}
                  {postImages.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {postImages.map((img, index) => (
                        <div key={index} className="relative group">
                          <img 
                            src={img} 
                            alt={`Upload ${index + 1}`}
                            className="w-20 h-20 object-cover rounded-lg border border-slate-200 dark:border-slate-700"
                          />
                          <button
                            onClick={() => removeImage(index)}
                            className="absolute -top-2 -right-2 p-1 bg-red-500 text-white rounded-full opacity-0 group-hover:opacity-100 transition-opacity"
                          >
                            <X size={12} />
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                  
                  {/* Poll Creator */}
                  {showPollCreator && (
                    <div className="mt-3 p-4 rounded-xl border-2 border-dashed border-amber-300 dark:border-amber-600 bg-amber-50/50 dark:bg-amber-900/10" data-testid="poll-creator">
                      <div className="flex items-center justify-between mb-3">
                        <h4 className="text-sm font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-1.5">
                          <ChartBar size={16} className="text-amber-600" />
                          {t('feed.createPoll')}
                        </h4>
                        <button 
                          onClick={() => { setShowPollCreator(false); setPollOptions(['', '']); }}
                          className="text-slate-400 hover:text-red-500 transition-colors"
                          data-testid="close-poll-creator"
                        >
                          <X size={16} />
                        </button>
                      </div>
                      
                      <div className="space-y-2">
                        {pollOptions.map((option, index) => (
                          <div key={index} className="flex items-center gap-2">
                            <span className="text-xs font-mono text-slate-400 w-5">{index + 1}.</span>
                            <Input
                              value={option}
                              onChange={(e) => {
                                const updated = [...pollOptions];
                                updated[index] = e.target.value;
                                setPollOptions(updated);
                              }}
                              placeholder={`${t('feed.pollOption')} ${index + 1}`}
                              className="flex-1 text-sm h-9 bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-600"
                              data-testid={`poll-option-${index}`}
                              maxLength={100}
                            />
                            {pollOptions.length > 2 && (
                              <button
                                onClick={() => setPollOptions(pollOptions.filter((_, i) => i !== index))}
                                className="text-slate-300 hover:text-red-500 transition-colors"
                              >
                                <Minus size={14} />
                              </button>
                            )}
                          </div>
                        ))}
                      </div>
                      
                      {pollOptions.length < 6 && (
                        <button
                          onClick={() => setPollOptions([...pollOptions, ''])}
                          className="mt-2 flex items-center gap-1 text-xs text-amber-600 hover:text-amber-700 font-medium"
                          data-testid="add-poll-option"
                        >
                          <Plus size={14} />
                          {t('feed.addOption')}
                        </button>
                      )}
                      
                      <div className="mt-3 flex items-center gap-2">
                        <label className="text-xs text-slate-500">{t('feed.pollCloses')}</label>
                        <input
                          type="datetime-local"
                          value={pollClosesAt}
                          onChange={(e) => setPollClosesAt(e.target.value)}
                          min={new Date().toISOString().slice(0, 16)}
                          className="text-xs px-2 py-1 rounded border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300"
                          data-testid="poll-closes-at"
                        />
                      </div>
                    </div>
                  )}
                  
                  <div className="flex justify-between items-center mt-3">
                    <div className="flex items-center gap-3">
                      {/* Image Upload Button */}
                      <input
                        type="file"
                        ref={imageInputRef}
                        onChange={handleImageSelect}
                        accept="image/*"
                        multiple
                        className="hidden"
                      />
                      <button
                        onClick={() => imageInputRef.current?.click()}
                        disabled={uploadingImage || postImages.length >= 4 || showPollCreator}
                        className="flex items-center gap-1 text-sm text-slate-500 hover:text-amber-600 disabled:opacity-50 disabled:cursor-not-allowed"
                        data-testid="upload-image-btn"
                      >
                        {uploadingImage ? (
                          <div className="w-4 h-4 border-2 border-slate-300 border-t-amber-500 rounded-full animate-spin" />
                        ) : (
                          <Image size={18} />
                        )}
                        <span>{t('common.photo')}</span>
                      </button>
                      
                      {/* Poll Button */}
                      <button
                        onClick={() => setShowPollCreator(!showPollCreator)}
                        disabled={postImages.length > 0}
                        className={`flex items-center gap-1 text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                          showPollCreator ? 'text-amber-600 font-medium' : 'text-slate-500 hover:text-amber-600'
                        }`}
                        data-testid="create-poll-btn"
                      >
                        <ChartBar size={18} />
                        <span>{t('feed.poll')}</span>
                      </button>
                      
                      {/* Visibility Toggle */}
                      <button
                        onClick={() => setVisibility(visibility === 'public' ? 'connections' : 'public')}
                        className="flex items-center gap-1 text-sm text-slate-500 hover:text-amber-600"
                        data-testid="visibility-toggle"
                      >
                        {visibility === 'public' ? (
                          <>
                            <Globe size={16} />
                            <span>{t('feed.public')}</span>
                          </>
                        ) : (
                          <>
                            <UsersThree size={16} />
                            <span>{t('feed.connectionsOnly')}</span>
                          </>
                        )}
                      </button>
                      
                      <span className="text-xs text-slate-400">
                        {newPost.length}/500
                      </span>
                    </div>
                    <Button 
                      onClick={handleCreatePost}
                      disabled={(!newPost.trim() && postImages.length === 0 && !showPollCreator) || posting || (showPollCreator && pollOptions.filter(o => o.trim()).length < 2) || (Date.now() - lastPostTime < 5000)}
                      className="btn-primary"
                      data-testid="post-submit-btn"
                    >
                      <PaperPlaneTilt size={18} className="mr-1" />
                      {posting ? t('common.loading') : showPollCreator ? t('feed.publishPoll') : t('common.share')}
                    </Button>
                  </div>
                </div>
              </div>
            </div>

            {/* Pull-to-refresh indicator */}
            {refreshing && (
              <div className="pull-to-refresh">
                <div className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin"></div>
                <span>{t('feed.refreshing')}</span>
              </div>
            )}

            {/* Feed Mode Tabs: For You / Trending */}
            <div className="gcn-card p-1 flex mb-4" data-testid="feed-mode-tabs">
              <button
                onClick={() => setFeedMode('forYou')}
                className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  feedMode === 'forYou'
                    ? 'bg-[var(--gcn-brand-primary)] text-white shadow-sm'
                    : 'text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700/50'
                }`}
                data-testid="feed-tab-foryou"
              >
                <Lightning size={16} />
                {t('feed.forYou')}
              </button>
              <button
                onClick={() => setFeedMode('trending')}
                className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  feedMode === 'trending'
                    ? 'bg-[var(--gcn-brand-primary)] text-white shadow-sm'
                    : 'text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700/50'
                }`}
                data-testid="feed-tab-trending"
              >
                <Fire size={16} />
                {t('feed.trending')}
              </button>
            </div>

            {/* Trending Header (when in trending mode) */}
            {feedMode === 'trending' && trendingPosts.length > 0 && (
              <div className="mb-4 p-4 gcn-card bg-gradient-to-r from-orange-50 to-amber-50 dark:from-orange-900/10 dark:to-amber-900/10 border-amber-200 dark:border-amber-800" data-testid="trending-header">
                <div className="flex items-center gap-2">
                  <Fire size={20} className="text-orange-500" weight="fill" />
                  <h3 className="font-semibold text-slate-800 dark:text-slate-100">{t('feed.trendingNow')}</h3>
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{t('feed.trendingDesc')}</p>
              </div>
            )}

            {/* Posts */}
            {loading ? (
              <div className="space-y-4">
                {[1, 2, 3].map(i => (
                  <div key={i} className="gcn-card p-4 animate-pulse">
                    <div className="flex gap-3">
                      <div className="w-10 h-10 rounded-full bg-slate-200" />
                      <div className="flex-1 space-y-2">
                        <div className="h-4 bg-slate-200 rounded w-1/3" />
                        <div className="h-3 bg-slate-200 rounded w-1/4" />
                        <div className="h-20 bg-slate-100 rounded mt-3" />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (feedMode === 'forYou' ? posts : trendingPosts).length === 0 ? (
              <div className="gcn-card p-12 text-center">
                {feedMode === 'trending' ? (
                  <>
                    <Fire size={48} className="mx-auto text-slate-300" />
                    <h3 className="mt-4 font-semibold text-slate-700 dark:text-slate-200">{t('feed.trendingNow')}</h3>
                    <p className="text-sm text-slate-500 mt-1">{t('feed.trendingDesc')}</p>
                  </>
                ) : (
                  <>
                    <TrendUp size={48} className="mx-auto text-slate-300" />
                    <h3 className="mt-4 font-semibold text-slate-700 dark:text-slate-200">{t('feed.feedEmpty')}</h3>
                    <p className="text-sm text-slate-500 mt-1">{t('feed.feedEmptyDesc')}</p>
                    <Button 
                      className="mt-4 btn-primary"
                      onClick={() => navigate('/network')}
                    >
                      <ArrowRight size={18} className="mr-2" />
                      {t('feed.exploreNetwork')}
                    </Button>
                  </>
                )}
              </div>
            ) : (
              <>
                {(feedMode === 'forYou' ? posts : trendingPosts).map((post) => (
                  <div 
                    key={post.id} 
                    className={`relative ${selectedPostId === post.id ? 'ring-4 ring-blue-500 ring-offset-2 rounded-lg' : ''}`}
                    ref={(el) => { if (el) postRefs.current[post.id] = el; }}
                  >
                    {feedMode === 'trending' && post.trending_score > 0 && (
                      <div className="absolute -top-2 right-3 z-10 flex items-center gap-1 px-2 py-0.5 rounded-full bg-gradient-to-r from-orange-500 to-red-500 text-white text-[10px] font-bold shadow-sm">
                        <Fire size={10} weight="fill" />
                        {post.trending_score}
                      </div>
                    )}
                    <FeedPost
                      post={post}
                      currentUserId={user?.id}
                      onLike={handleLike}
                      onNavigate={navigate}
                      onCommentAdded={handleCommentAdded}
                      onDelete={handleDeletePost}
                      onEdit={() => handleEditClick(post)}
                      onOpenLightbox={handleOpenLightbox}
                    />
                    {/* Inline Edit Form */}
                    {editingPost === post.id && (
                      <div className="mt-3 p-4 border border-slate-200 dark:border-slate-700 rounded-lg bg-slate-50 dark:bg-slate-800">
                        <textarea
                          value={editFormData.content}
                          onChange={(e) => setEditFormData({...editFormData, content: e.target.value})}
                          className="w-full mb-2 px-3 py-2 border rounded-lg bg-white dark:bg-slate-700"
                          rows={4}
                          placeholder={t('feed.whatsHappening')}
                        />
                        <div className="flex gap-2">
                          <button
                            onClick={() => handleEditSubmit(post.id)}
                            disabled={editLoading || !editFormData.content?.trim()}
                            className="px-4 py-2 bg-blue-600 text-white rounded-lg disabled:opacity-50"
                          >
                            {editLoading ? t('common.saving') : t('common.save')}
                          </button>
                          <button
                            onClick={handleEditCancel}
                            className="px-4 py-2 border rounded-lg"
                          >
                            {t('common.cancel')}
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
                
                {/* Infinite scroll trigger with skeleton loaders */}
                <div ref={loadMoreRef} className="py-4">
                  {loadingMore && (
                    <div className="space-y-4">
                      {[...Array(3)].map((_, i) => (
                        <div key={i} className="bg-white dark:bg-slate-800 rounded-lg p-4 border border-slate-200 dark:border-slate-700 animate-pulse">
                          <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-full bg-slate-200 dark:bg-slate-700" />
                            <div className="flex-1 space-y-2">
                              <div className="h-4 w-32 bg-slate-200 dark:bg-slate-700 rounded" />
                              <div className="h-3 w-24 bg-slate-200 dark:bg-slate-700 rounded" />
                            </div>
                          </div>
                          <div className="mt-4 space-y-3">
                            <div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-full" />
                            <div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-3/4" />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                  {!hasMorePosts && posts.length > 0 && (
                    <p className="text-center text-slate-400 text-sm">{t('feed.noMorePosts')}</p>
                  )}
                </div>
              </>
            )}
          </section>

          {/* Right Sidebar - Pulse & Suggestions */}
          <aside className="hidden lg:block space-y-4" style={{ gridColumn: 3 }}>
            {/* Events Sidebar Widget */}
            <EventsSidebarWidget />
            
            {/* Trending Topics Widget */}
            <TrendingTopicsWidget />
            
            {/* AI Pulse Alert */}
            {pulseAlerts && (
              <div className="gcn-card p-4">
                <div className="flex items-center gap-2 mb-3">
                  <div className="pulse-alert w-2 h-2 rounded-full bg-red-500" />
                  <h3 className="font-semibold text-slate-900 flex items-center gap-1">
                    <Lightning size={16} weight="fill" className="text-amber-500" />
                    {t('feed.pulseAI')}
                  </h3>
                </div>
                <p className="text-sm text-slate-600 leading-relaxed">
                  {typeof pulseAlerts.ai_alerts === 'string' 
                    ? pulseAlerts.ai_alerts.slice(0, 200) + '...'
                    : t('feed.aiUnavailable')}
                </p>
                <Button 
                  variant="link" 
                  className="mt-2 p-0 h-auto text-[var(--gcn-brand-primary)]"
                  onClick={() => navigate('/pulse')}
                  data-testid="view-pulse-btn"
                >
                  {t('feed.viewFullAnalysis')}
                </Button>
              </div>
            )}

            {/* Skill-matched Peers Widget */}
            <div className="gcn-card p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                  <Handshake size={16} className="text-emerald-500" />
                  {t('feed.skillMatchedPeers')}
                </h3>
                <span className="px-2 py-0.5 bg-emerald-100 text-emerald-700 text-xs font-semibold rounded">
                  {t('feed.new')}
                </span>
              </div>
              <div className="space-y-3">
                {skillMatchedPeers.map((peer) => (
                  <div 
                    key={peer.id} 
                    className="flex items-center gap-3 p-2 rounded-lg hover:bg-slate-50 cursor-pointer"
                    onClick={() => navigate(`/profile/${peer.id}`)}
                  >
                    <div className="w-10 h-10 rounded-full bg-gradient-to-br from-slate-200 to-slate-300 flex items-center justify-center text-sm font-semibold text-slate-600">
                      {peer.initials || peer.name?.slice(0, 2).toUpperCase()}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-slate-900 truncate">{peer.name}</p>
                      <p className="text-xs text-slate-500 truncate">{peer.title}</p>
                    </div>
                    <div className="flex items-center gap-1">
                      <span className={`text-sm font-bold ${
                        peer.match >= 90 ? 'text-emerald-600' : 
                        peer.match >= 75 ? 'text-blue-600' : 
                        peer.match >= 60 ? 'text-amber-600' : 'text-slate-500'
                      }`}>
                        {peer.match}%
                      </span>
                    </div>
                  </div>
                ))}
              </div>
              <div className="mt-3 pt-3 border-t border-slate-100 flex items-center justify-between">
                <span className="text-xs text-emerald-600 font-medium">
                  {skillMatchedPeers.length > 0 ? `${skillMatchedPeers.length} ${t('feed.missionsMatchSkills')}` : ''}
                </span>
                <Button 
                  variant="link" 
                  className="p-0 h-auto text-[var(--gcn-brand-primary)] text-sm"
                  onClick={() => navigate('/network')}
                >
                  {t('feed.viewAllSuggestions')}
                </Button>
              </div>
            </div>
            
            {/* Missions for You Widget */}
            <div className="gcn-card p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                  <Target size={16} className="text-red-500" />
                  {t('feed.missionsForYou')}
                </h3>
                <span className="px-2 py-0.5 bg-red-100 text-red-700 text-xs font-semibold rounded">
                  {t('feed.new')}
                </span>
              </div>
              <div className="space-y-3">
                {missionsForYou.map((mission) => (
                  <div key={mission.id} className="p-3 rounded-lg border border-slate-100 hover:border-slate-200">
                    <div className="flex items-start justify-between mb-2">
                      <p className="text-sm font-medium text-slate-900 flex-1 pr-2">{mission.title}</p>
                      {mission.status === 'urgent' && (
                        <span className="px-2 py-0.5 bg-red-100 text-red-700 text-xs font-semibold rounded">
                          {t('feed.statusUrgent')}
                        </span>
                      )}
                      {mission.status === 'active' && !mission.joined && (
                        <span className="px-2 py-0.5 bg-green-100 text-green-700 text-xs font-semibold rounded">
                          {t('feed.statusActive')}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center justify-between">
                      <div className="flex flex-wrap gap-1">
                        {mission.tags?.map((tag, idx) => (
                          <span key={idx} className="px-2 py-0.5 bg-slate-100 text-slate-600 text-xs rounded">
                            {tag}
                          </span>
                        ))}
                      </div>
                      <Button 
                        variant={mission.joined ? "outline" : "default"}
                        size="sm"
                        className={mission.joined ? "text-green-600 border-green-200 text-xs" : "btn-primary text-xs"}
                        onClick={() => navigate(`/war-rooms/${mission.id}`)}
                      >
                        {mission.joined ? (
                          <>
                            <CheckCircle size={12} className="mr-1" />
                            {t('feed.joined')}
                          </>
                        ) : t('feed.joinMission')}
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            
            {/* Events → Missions Widget */}
            {upcomingEvents.length > 0 && (
              <div className="gcn-card p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                    <Calendar size={16} className="text-blue-500" />
                    {t('feed.eventsMissions')}
                  </h3>
                  <span className="px-2 py-0.5 bg-blue-100 text-blue-700 text-xs font-semibold rounded">
                    {t('feed.new')}
                  </span>
                </div>
                <div className="space-y-3">
                  {upcomingEvents.map((event) => (
                    <div 
                      key={event.id} 
                      className="flex gap-3 p-2 rounded-lg hover:bg-slate-50 cursor-pointer"
                      onClick={() => navigate(`/events/${event.id}`)}
                    >
                      <div className="text-center">
                        <div className="text-lg font-bold text-slate-900">{event.day}</div>
                        <div className="text-xs text-slate-500 uppercase">{event.month}</div>
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-slate-900 truncate">{event.title}</p>
                        <p className="text-xs text-slate-500 truncate">{event.location}</p>
                        <div className="flex items-center gap-2 mt-1">
                          <span className="text-xs text-slate-400">
                            {event.attendees?.toLocaleString()} {t('events.attendees')}
                          </span>
                          <span className={`text-xs ${
                            event.missionStatus === 'generating' ? 'text-amber-600' : 'text-emerald-600'
                          }`}>
                            {event.missionStatus === 'generating' 
                              ? t('feed.willGenerateMissions') 
                              : t('feed.openForMissions')}
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
            
            {/* Active Discussions Widget */}
            <div className="gcn-card p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                  <Chats size={16} className="text-purple-500" />
                  {t('feed.activeDiscussions')}
                </h3>
                <span className="px-2 py-0.5 bg-purple-100 text-purple-700 text-xs font-semibold rounded">
                  {t('feed.new')}
                </span>
              </div>
              <div className="space-y-3">
                {activeDiscussions.map((discussion) => (
                  <div 
                    key={discussion.id} 
                    className="p-3 rounded-lg border border-slate-100 hover:border-slate-200 cursor-pointer"
                    onClick={() => navigate(`/discussions/${discussion.id}`)}
                  >
                    <p className="text-sm text-slate-900 line-clamp-2 mb-2">"{discussion.title}"</p>
                    <div className="flex items-center justify-between">
                      <span className={`px-2 py-0.5 text-xs rounded ${
                        discussion.tag === 'Climate' ? 'bg-green-100 text-green-700' :
                        discussion.tag === 'Governance' ? 'bg-blue-100 text-blue-700' :
                        'bg-amber-100 text-amber-700'
                      }`}>
                        {discussion.tag}
                      </span>
                      <span className="text-xs text-slate-500 flex items-center gap-1">
                        <ChatCircleText size={12} />
                        {discussion.replies} {t('feed.replies')}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
              <Button 
                variant="link" 
                className="w-full mt-3 text-[var(--gcn-brand-primary)] text-sm"
                onClick={() => navigate('/discussions')}
              >
                {t('feed.viewAllDiscussions')}
              </Button>
              </div>
            </aside>
          </div>
        </main>
      
      {/* Image Cropper Modal */}
      {showCropper && cropperFile && (
        <ImageCropper
          file={cropperFile}
          onCrop={handleCroppedImage}
          onCancel={handleSkipCrop}
        />
      )}
      
      {/* Image Lightbox Modal */}
      {showLightbox && lightboxImages.length > 0 && (
        <ImageLightbox
          images={lightboxImages}
          initialIndex={lightboxIndex}
          onClose={() => setShowLightbox(false)}
        />
      )}
    </div>
  );
};

// Reaction configuration
const REACTION_TYPES = [
  { type: 'like', icon: ThumbsUp, color: 'text-blue-500', emoji: '👍' },
  { type: 'love', icon: Heart, color: 'text-red-500', emoji: '❤️' },
  { type: 'haha', icon: Smiley, color: 'text-yellow-500', emoji: '😂' },
  { type: 'wow', icon: SmileyMelting, color: 'text-orange-500', emoji: '😲' },
  { type: 'sad', icon: SmileySad, color: 'text-blue-400', emoji: '😢' },
  { type: 'angry', icon: SmileyAngry, color: 'text-red-600', emoji: '😠' },
];

const FeedPost = ({ post, currentUserId, onLike, onNavigate, onCommentAdded, onDelete, onEdit, onOpenLightbox }) => {
  const { t } = useTranslation();
  const isLiked = (post.likes || []).includes(currentUserId);
  const isAuthor = post.author_id === currentUserId;
  const [showComments, setShowComments] = useState(false);
  const [localComments, setLocalComments] = useState(post.comments || []);
  
  // Sync localComments when post.comments updates from parent (e.g., via SSE)
  useEffect(() => {
    if (post.comments && Array.isArray(post.comments)) {
      setLocalComments(post.comments);
    }
  }, [post.comments]);
  
  // New states for enhanced features
  const [showReactionPicker, setShowReactionPicker] = useState(false);
  const [userReactions, setUserReactions] = useState(post.reactions?.[currentUserId] || []);
  const [reactionCounts, setReactionCounts] = useState({});
  const [showShareMenu, setShowShareMenu] = useState(false);
  const [showOptionsMenu, setShowOptionsMenu] = useState(false);
  const [showReportModal, setShowReportModal] = useState(false);
  const [isBookmarked, setIsBookmarked] = useState(false);
  const [pollResults, setPollResults] = useState(null);
  const [hasVoted, setHasVoted] = useState(false);

  // Calculate total reactions
  const totalReactions = Object.values(reactionCounts).reduce((sum, arr) => sum + (arr?.length || 0), 0);

  const handleCommentAdded = (newComment) => {
    setLocalComments(prev => [...prev, newComment]);
    if (onCommentAdded) onCommentAdded(post.id, newComment);
  };
  
  const handleImageClick = (index) => {
    if (onOpenLightbox && post.images && post.images.length > 0) {
      onOpenLightbox(post.images, index);
    }
  };

  const handleReaction = async (reactionType) => {
    const wasSelected = userReactions.includes(reactionType);
    let newUserReactions = wasSelected 
      ? userReactions.filter(r => r !== reactionType) 
      : [...userReactions, reactionType];
    
    setUserReactions(newUserReactions);
    
    try {
      const response = await feedAPI.toggleReaction(post.id, reactionType);
      if (response.data.reaction_counts) {
        setReactionCounts(response.data.reaction_counts);
      }
    } catch (error) {
      console.error('Failed to toggle reaction:', error);
      setUserReactions(wasSelected ? [...userReactions, reactionType] : userReactions.filter(r => r !== reactionType));
    }
    
    setShowReactionPicker(false);
  };

  const handleBookmark = async () => {
    haptics.light();
    setIsBookmarked(!isBookmarked);
    try {
      const response = await feedAPI.toggleBookmark(post.id);
      setIsBookmarked(response.data.bookmarked);
      toast.success(response.data.bookmarked ? t(t('toast.feed_postsaved')) : t('feed.postUnsaved'));
      haptics.success();
    } catch (error) {
      haptics.error();
      console.error('Failed to toggle bookmark:', error);
      setIsBookmarked(!isBookmarked);
    }
  };

  const handleReport = async (reason) => {
    try {
      await feedAPI.reportPost(post.id, reason, '');
      toast.success(t('feed.reportSubmitted'));
      setShowReportModal(false);
      setShowOptionsMenu(false);
    } catch (error) {
      toast.error(t('feed.reportFailed'));
    }
  };

  const handleHide = async () => {
    try {
      await feedAPI.hidePost(post.id);
      toast.success(t('feed.postHidden'));
      setShowOptionsMenu(false);
    } catch (error) {
      console.error('Failed to hide post:', error);
    }
  };

  const handleShare = async (type) => {
    const shareUrl = `${window.location.origin}/feed?post=${post.id}`;
    
    if (type === 'copy') {
      await navigator.clipboard.writeText(shareUrl);
      toast.success(t('feed.linkCopied'));
    } else if (type === 'facebook') {
      window.open(`https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(shareUrl)}`, '_blank');
    } else if (type === 'twitter') {
      window.open(`https://twitter.com/intent/tweet?url=${encodeURIComponent(shareUrl)}&text=${encodeURIComponent(post.content || '')}`, '_blank');
    } else if (type === 'linkedin') {
      window.open(`https://www.linkedin.com/shareArticle?mini=true&url=${encodeURIComponent(shareUrl)}`, '_blank');
    } else if (type === 'embed') {
      const embedCode = `<iframe src="${shareUrl}/embed" width="100%" height="400"></iframe>`;
      await navigator.clipboard.writeText(embedCode);
      toast.success(t('feed.embedCopied'));
    }
    
    setShowShareMenu(false);
  };

  const handlePollVote = async (optionIndex) => {
    if (hasVoted) return;
    
    try {
      const response = await feedAPI.votePoll(post.id, optionIndex);
      setPollResults(response.data);
      setHasVoted(true);
    } catch (error) {
      console.error('Failed to vote:', error);
    }
  };

  // Load poll results if needed
  React.useEffect(() => {
    if (post.post_type === 'poll') {
      feedAPI.getPollResults(post.id)
        .then(response => {
          setPollResults(response.data);
          setHasVoted(response.data.user_vote !== undefined && response.data.user_vote !== null);
        })
        .catch(console.error);
    }
  }, [post.id, post.post_type]);

  return (
    <div className="gcn-card feed-post" data-testid={`feed-post-${post.id}`}>
      <div className="p-4">
        {/* Header */}
        <div className="flex items-start gap-3">
          <div 
            className="cursor-pointer"
            onClick={() => onNavigate(`/profile/${post.author_id}`)}
          >
            <UserAvatar 
              user={{ 
                full_name: post.author_name, 
                avatar_url: post.author_avatar,
                sector: post.author_sector 
              }} 
            />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span 
                className="font-semibold text-slate-900 cursor-pointer hover:text-[var(--gcn-brand-primary)]"
                onClick={() => onNavigate(`/profile/${post.author_id}`)}
              >
                {post.author_name}
              </span>
              <SectorBadge sector={post.author_sector} size="small" />
            </div>
            <p className="text-xs text-slate-500">
              {post.author_headline && <>{post.author_headline} • </>}
              {formatRelativeTime(post.created_at)}
              {isAuthor && onEdit && (
                <button
                  onClick={onEdit}
                  className="ml-2 text-slate-400 hover:text-blue-600"
                  title={t('feed.edit')}
                >
                  <Pencil size={14} />
                </button>
              )}
            </p>
          </div>
          {/* Options Menu - show for both authors and non-authors */}
          <div className="relative">
            <button
              onClick={() => setShowOptionsMenu(!showOptionsMenu)}
              className="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-700 rounded-lg transition-colors"
              title={t('feed.moreOptions')}
              data-testid={`options-${post.id}`}
            >
              <DotsThree size={18} weight="bold" />
            </button>
            
            {showOptionsMenu && (
              <div className="absolute right-0 top-full mt-1 w-40 bg-white dark:bg-slate-800 rounded-lg shadow-lg border border-slate-200 dark:border-slate-700 z-10">
              {/* Author options: Edit and Delete */}
              {isAuthor && onEdit && (
                <button
                  onClick={() => {
                    onEdit(post);
                    setShowOptionsMenu(false);
                  }}
                  className="w-full px-4 py-2 text-left text-sm text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 flex items-center gap-2"
                >
                  <Pencil size={16} />
                  {t('feed.edit')}
                </button>
              )}
              {isAuthor && onDelete && (
                <button
                  onClick={() => {
                    setShowOptionsMenu(false);
                    onDelete(post.id);
                  }}
                  className="w-full px-4 py-2 text-left text-sm text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20 flex items-center gap-2"
                >
                  <Trash size={16} />
                  {t('feed.delete')}
                </button>
              )}
              {/* Non-author options: Report and Hide */}
              {!isAuthor && (
                <>
                  <button
                    onClick={() => {
                      setShowReportModal(true);
                      setShowOptionsMenu(false);
                    }}
                    className="w-full px-4 py-2 text-left text-sm text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 flex items-center gap-2"
                  >
                    <Flag size={16} />
                    {t('feed.report')}
                  </button>
                  <button
                    onClick={handleHide}
                    className="w-full px-4 py-2 text-left text-sm text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 flex items-center gap-2"
                  >
                    <EyeSlash size={16} />
                    {t('feed.hide')}
                  </button>
                </>
              )}
            </div>
            )}
          </div>
          
          {/* Report Modal */}
          {showReportModal && (
            <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50" onClick={() => setShowReportModal(false)}>
              <div className="bg-white dark:bg-slate-800 rounded-lg p-6 w-full max-w-md mx-4" onClick={e => e.stopPropagation()}>
                <div className="flex justify-between items-center mb-4">
                  <h3 className="text-lg font-semibold text-slate-900 dark:text-white">{t('feed.reportPost')}</h3>
                  <button onClick={() => setShowReportModal(false)} className="text-slate-400 hover:text-slate-600">
                    <X size={20} />
                  </button>
                </div>
                <div className="space-y-3">
                  <button onClick={() => handleReport('spam')} className="w-full p-3 text-left rounded-lg border border-slate-200 dark:border-slate-700 hover:border-blue-500 dark:hover:border-blue-500 transition-colors">
                    <span className="font-medium text-slate-700 dark:text-slate-300">{t('feed.reportSpam')}</span>
                  </button>
                  <button onClick={() => handleReport('harassment')} className="w-full p-3 text-left rounded-lg border border-slate-200 dark:border-slate-700 hover:border-blue-500 dark:hover:border-blue-500 transition-colors">
                    <span className="font-medium text-slate-700 dark:text-slate-300">{t('feed.reportHarassment')}</span>
                  </button>
                  <button onClick={() => handleReport('misinformation')} className="w-full p-3 text-left rounded-lg border border-slate-200 dark:border-slate-700 hover:border-blue-500 dark:hover:border-blue-500 transition-colors">
                    <span className="font-medium text-slate-700 dark:text-slate-300">{t('feed.reportMisinformation')}</span>
                  </button>
                  <button onClick={() => handleReport('other')} className="w-full p-3 text-left rounded-lg border border-slate-200 dark:border-slate-700 hover:border-blue-500 dark:hover:border-blue-500 transition-colors">
                    <span className="font-medium text-slate-700 dark:text-slate-300">{t('feed.reportOther')}</span>
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
        
        {/* Content */}
        <div className="mt-3 text-slate-700 dark:text-slate-300 leading-relaxed whitespace-pre-wrap">
          {post.content}
        </div>
        
        {/* Post Images */}
        {post.images && post.images.length > 0 && (
          <div className={`mt-3 grid gap-2 ${
            post.images.length === 1 ? 'grid-cols-1' : 
            post.images.length === 2 ? 'grid-cols-2' : 
            post.images.length === 3 ? 'grid-cols-3' : 'grid-cols-2'
          }`}>
            {post.images.slice(0, 4).map((img, index) => (
              <div 
                key={`img-${img?.slice?.(-12) || index}`}
                className={`relative overflow-hidden rounded-lg ${
                  post.images.length === 1 ? 'aspect-video' : 'aspect-square'
                }`}
              >
                <img 
                  src={img} 
                  alt={`Post image ${index + 1}`}
                  className="w-full h-full object-cover hover:scale-105 transition-transform cursor-pointer"
                  onClick={() => handleImageClick(index)}
                  data-testid={`post-image-${post.id}-${index}`}
                />
                {post.images.length > 4 && index === 3 && (
                  <div 
                    className="absolute inset-0 bg-black/50 flex items-center justify-center cursor-pointer"
                    onClick={() => handleImageClick(3)}
                  >
                    <span className="text-white text-2xl font-bold">+{post.images.length - 4}</span>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
        
        {/* Visibility Indicator */}
        {post.visibility === 'connections' && (
          <div className="mt-2 flex items-center gap-1 text-xs text-slate-400 dark:text-slate-500">
            <UsersThree size={12} />
            <span>{t('feed.visibleToConnectionsOnly')}</span>
          </div>
        )}
        
        {/* Shared Solution Card */}
        {post.post_type === 'solution_share' && post.shared_solution && (
          <div 
            className="mt-3 p-4 bg-gradient-to-r from-slate-50 to-amber-50/30 dark:from-slate-800/50 dark:to-amber-900/20 border border-slate-200 dark:border-slate-700 rounded-lg cursor-pointer hover:border-amber-300 dark:hover:border-amber-600 transition-colors"
            onClick={() => onNavigate(`/solutions/${post.shared_solution.id}`)}
          >
            <div className="flex items-start justify-between">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-2">
                  <Article size={16} className="text-amber-600" />
                  <span className="text-xs font-medium text-amber-700 uppercase tracking-wide">{t('feed.sharedSolution')}</span>
                  {post.visibility === 'connections' && (
                    <span className="text-xs text-slate-400 flex items-center gap-1">
                      <UsersThree size={12} />
                      {t('feed.connectionsOnly')}
                    </span>
                  )}
                </div>
                <h4 className="font-semibold text-slate-900 dark:text-slate-100 line-clamp-2">
                  {post.shared_solution.title}
                </h4>
                <p className="text-sm text-slate-600 dark:text-slate-400 mt-1 line-clamp-2">
                  {post.shared_solution.body_preview}
                </p>
                {/* Solution Tags */}
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {(post.shared_solution.sector_tags || []).slice(0, 3).map(tag => (
                    <SectorBadge key={tag} sector={tag} size="small" />
                  ))}
                  {post.shared_solution.metric_category && (
                    <span className={`px-2 py-0.5 text-xs metric-${post.shared_solution.metric_category} rounded`}>
                      {post.shared_solution.metric_category}
                    </span>
                  )}
                </div>
                {/* Consensus Score */}
                <div className="flex items-center gap-2 mt-3">
                  <div className="flex items-center gap-1.5">
                    <div className="w-16 h-1.5 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-green-500"
                        style={{ width: `${post.shared_solution.consensus_score || 0}%` }}
                      />
                    </div>
                    <span className="text-xs font-mono font-semibold text-slate-600 dark:text-slate-400">
                      {Math.round(post.shared_solution.consensus_score || 0)}%
                    </span>
                  </div>
                  <span className="text-xs text-slate-400 dark:text-slate-500">consensus</span>
                </div>
              </div>
              <ArrowRight size={20} className="text-slate-400 dark:text-slate-500 ml-2 flex-shrink-0" />
            </div>
          </div>
        )}
        
        {/* Shared Event Card with RSVP */}
        {post.post_type === 'event_share' && post.shared_event && (
          <SharedEventCard 
            post={post} 
            onNavigate={onNavigate}
            currentUserId={currentUserId}
          />
        )}
        
        {/* Stats */}
        {((post.likes?.length || 0) > 0 || (post.comments?.length || 0) > 0) && (
          <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-700 flex items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
            {(post.likes?.length || 0) > 0 && (
              <span>{post.likes.length} {post.likes.length === 1 ? t('feed.like') : t('feed.likesCount')}</span>
            )}
            {(post.comments?.length || 0) > 0 && (
              <span>{post.comments.length} {post.comments.length === 1 ? t('feed.comment') : t('feed.commentsCount')}</span>
            )}
          </div>
        )}
      </div>
      
      {/* Actions */}
      <div className="px-4 py-2 border-t border-slate-100 dark:border-slate-700 flex items-center gap-1">
        {/* Reaction Picker Button */}
        <div className="relative flex-1">
          <Button 
            variant="ghost" 
            size="sm"
            className={`w-full ${isLiked || userReactions.length > 0 ? 'text-blue-600' : 'text-slate-600 dark:text-slate-400'}`}
            onClick={() => onLike(post.id)}
            onContextMenu={(e) => {
              e.preventDefault();
              setShowReactionPicker(!showReactionPicker);
            }}
            data-testid={`like-btn-${post.id}`}
          >
            {userReactions.length > 0 ? (
              <span className="mr-1.5 text-lg">{REACTION_TYPES.find(r => r.type === userReactions[0])?.emoji}</span>
            ) : (
              <ThumbsUp size={18} weight={isLiked ? 'fill' : 'regular'} className="mr-1.5" />
            )}
            {userReactions.length > 0 ? t('feed.reacted') : t('feed.like')}
          </Button>
          
          {/* Reaction Picker Popup */}
          {showReactionPicker && (
            <div className="absolute bottom-full mb-2 left-0 flex gap-1 p-2 bg-white dark:bg-slate-800 rounded-full shadow-lg border border-slate-200 dark:border-slate-700 z-10 animate-in fade-in slide-in-from-bottom-2 duration-200">
            {REACTION_TYPES.map(reaction => (
              <button
                key={reaction.type}
                onClick={(e) => {
                  e.stopPropagation();
                  handleReaction(reaction.type);
                }}
                className={`p-2 rounded-full hover:scale-125 transition-transform ${userReactions.includes(reaction.type) ? 'bg-slate-100 dark:bg-slate-700' : ''}`}
                title={reaction.type}
              >
                <span className="text-xl">{reaction.emoji}</span>
              </button>
            ))}
          </div>
          )}
        </div>
        <Button 
          variant="ghost" 
          size="sm"
          className="flex-1 text-slate-600"
          onClick={() => setShowComments(!showComments)}
          data-testid={`comment-btn-${post.id}`}
        >
          <ChatCircle size={18} className="mr-1.5" />
          {t('feed.comment')}
        </Button>
        <CrisisFlagButton contentType="post" contentId={post.id} />
        <Button 
          variant="ghost" 
          size="sm"
          className="flex-1 text-slate-600 dark:text-slate-400"
          onClick={() => setShowShareMenu(!showShareMenu)}
          data-testid={`share-${post.id}`}
        >
          <Share size={18} className="mr-1.5" />
          {t('feed.share')}
        </Button>
        <Button 
          variant="ghost" 
          size="sm"
          className={`text-slate-600 dark:text-slate-400 ${isBookmarked ? 'text-amber-500' : ''}`}
          onClick={handleBookmark}
          title={isBookmarked ? 'Unsave' : 'Save'}
          data-testid={`bookmark-${post.id}`}
        >
          <BookmarkSimple size={18} weight={isBookmarked ? 'fill' : 'regular'} />
        </Button>
      </div>
      
      {/* Share Menu */}
      {showShareMenu && (
        <div className="px-4 py-2 border-t border-slate-100 dark:border-slate-700 bg-slate-50 dark:bg-slate-800">
          <div className="grid grid-cols-4 gap-2">
            <button onClick={() => handleShare('copy')} className="flex flex-col items-center p-2 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors">
              <Link size={20} className="text-slate-600 mb-1" />
              <span className="text-xs text-slate-600">{t('feed.copyLink')}</span>
            </button>
            <button onClick={() => handleShare('facebook')} className="flex flex-col items-center p-2 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors">
              <span className="text-blue-600 font-bold mb-1">f</span>
              <span className="text-xs text-slate-600">Facebook</span>
            </button>
            <button onClick={() => handleShare('twitter')} className="flex flex-col items-center p-2 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors">
              <span className="text-blue-400 font-bold mb-1">X</span>
              <span className="text-xs text-slate-600">Twitter</span>
            </button>
            <button onClick={() => handleShare('linkedin')} className="flex flex-col items-center p-2 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors">
              <span className="text-blue-700 font-bold mb-1">in</span>
              <span className="text-xs text-slate-600">LinkedIn</span>
            </button>
            <button onClick={() => handleShare('embed')} className="flex flex-col items-center p-2 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors col-span-4">
              <Code size={20} className="text-slate-600 mb-1" />
              <span className="text-xs text-slate-600">{t('feed.copyEmbed')}</span>
            </button>
          </div>
        </div>
      )}
      
      {/* Poll Display */}
      {post.post_type === 'poll' && pollResults && (
        <div className="px-4 py-3 border-t border-slate-100 dark:border-slate-700">
          <div className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-3">
            {pollResults.question}
          </div>
          <div className="space-y-2">
            {pollResults.options?.map((option, index) => (
              <button
                key={`poll-${option.text || index}`}
                onClick={() => handlePollVote(index)}
                disabled={hasVoted}
                className={`w-full p-3 rounded-lg border transition-all ${
                  hasVoted 
                    ? pollResults.user_vote === index 
                      ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/30' 
                      : 'border-slate-200 dark:border-slate-700'
                    : 'border-slate-200 dark:border-slate-700 hover:border-blue-300 dark:hover:border-blue-600'
                }`}
              >
                <div className="flex justify-between items-center mb-1">
                  <span className="text-sm font-medium text-slate-700 dark:text-slate-300">{option}</span>
                  <span className="text-sm font-semibold text-slate-600 dark:text-slate-400">
                    {pollResults.percentages?.[index] || 0}%
                  </span>
                </div>
                <div className="w-full h-2 bg-slate-100 dark:bg-slate-700 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-blue-500 transition-all duration-500"
                    style={{ width: `${pollResults.percentages?.[index] || 0}%` }}
                  />
                </div>
              </button>
            ))}
          </div>
          <div className="mt-2 text-xs text-slate-500 dark:text-slate-400 flex justify-between">
            <span>{pollResults.total_votes || 0} {t('feed.votes')}</span>
            {pollResults.closes_at && (
              <span>{t('feed.closes')} {formatRelativeTime(pollResults.closes_at)}</span>
            )}
          </div>
        </div>
      )}
      
       {/* Comments Section */}
      {showComments && (
        <CommentsSection 
          post={{ ...post, comments: localComments }} 
          currentUserId={currentUserId}
          onCommentAdded={handleCommentAdded}
        />
      )}
    </div>
  );
};

export default FeedPage;

