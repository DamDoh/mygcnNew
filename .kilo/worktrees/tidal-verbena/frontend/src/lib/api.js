import axios from 'axios';
import { getCSRFToken, clearAuthData, setCurrentUser, isAuthenticated } from './utils';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API_BASE = `${BACKEND_URL}/api`;

// Create axios instance
const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
  // Cookies are sent automatically by browser (withCredentials not needed for same-site)
});

// Add CSRF token to unsafe methods
api.interceptors.request.use((config) => {
  const method = config.method?.toLowerCase();
  
  // Add CSRF token for state-changing requests
  if (['post', 'put', 'patch', 'delete'].includes(method)) {
    const csrfToken = getCSRFToken();
    if (csrfToken) {
      config.headers['X-CSRF-Token'] = csrfToken;
    }
  }
  
  return config;
});

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const url = error.config?.url || '';
      // Only redirect if user was previously authenticated (session expired)
      // Never redirect for auth-check endpoints or when not logged in
      const wasLoggedIn = isAuthenticated();
      clearAuthData();
      if (wasLoggedIn && !url.includes('/auth/')) {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  getMe: () => api.get('/auth/me'),
  logout: () => api.post('/auth/logout'),
  refresh: () => api.post('/auth/refresh'),
  forgotPassword: (data) => api.post('/auth/forgot-password', data),
  resetPassword: (token, password) => api.post('/auth/reset-password', { token, password }),
  getCSRFToken: () => api.get('/auth/csrf-token'),
  googleOAuth: (code) => api.post("/auth/google/callback", { code }),
  googleDirect: (credential) => api.post("/auth/google", { credential }),
  // Apple OAuth
  appleOAuth: (identity_token, user) => api.post("/auth/apple", { identity_token, user }),
  appleCallback: (data) => api.post("/auth/apple/callback", data),
  // Two-Factor Authentication
  setup2FA: () => api.post('/auth/2fa/setup'),
  verify2FA: (code) => api.post('/auth/2fa/verify', { code }),
  verify2FALogin: (code, tempToken) => api.post('/auth/2fa/verify-login', { code, temp_token: tempToken }),
  getBackupCodes: () => api.get('/auth/2fa/backup-codes'),
  regenerateBackupCodes: () => api.post('/auth/2fa/regenerate-backup-codes'),
  disable2FA: (password) => api.post('/auth/2fa/disable', { password }),
};

// Profile API
export const profileAPI = {
  get: (userId) => api.get(`/profiles/${userId}`),
  getPublicProfile: (userId) => api.get(`/profiles/${userId}/public`),
  update: (userId, data) => api.patch(`/profiles/${userId}`, data),
  search: (params) => api.get('/profiles', { params }),
  getImpactDashboard: (userId) => api.get(`/profiles/${userId}/impact-dashboard`),
  uploadAvatar: (userId, formData) => api.post(`/profiles/${userId}/avatar`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  uploadCover: (userId, formData) => api.post(`/profiles/${userId}/cover`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  // Experience
  getExperiences: (userId) => api.get(`/profiles/${userId}/experiences`),
  addExperience: (userId, data) => api.post(`/profiles/${userId}/experiences`, data),
  updateExperience: (userId, expId, data) => api.patch(`/profiles/${userId}/experiences/${expId}`, data),
  deleteExperience: (userId, expId) => api.delete(`/profiles/${userId}/experiences/${expId}`),
  // Education
  getEducation: (userId) => api.get(`/profiles/${userId}/education`),
  addEducation: (userId, data) => api.post(`/profiles/${userId}/education`, data),
  deleteEducation: (userId, eduId) => api.delete(`/profiles/${userId}/education/${eduId}`),
  // Skills
  getSkills: (userId) => api.get(`/profiles/${userId}/skills`),
  addSkill: (userId, data) => api.post(`/profiles/${userId}/skills`, data),
  deleteSkill: (userId, skillId) => api.delete(`/profiles/${userId}/skills/${skillId}`),
  endorseSkill: (userId, skillId) => api.post(`/profiles/${userId}/skills/${skillId}/endorse`),
  removeEndorsement: (userId, skillId) => api.delete(`/profiles/${userId}/skills/${skillId}/endorse`),
  verifySkill: (userId, skillId) => api.post(`/profiles/${userId}/skills/${skillId}/verify`),
  // Recommendations
  getRecommendations: (userId) => api.get(`/profiles/${userId}/recommendations`),
  getPendingRecommendations: (userId) => api.get(`/profiles/${userId}/recommendations/pending`),
  requestRecommendation: (userId, data) => api.post(`/profiles/${userId}/recommendations/request`, data),
  writeRecommendation: (recId, data) => api.post(`/recommendations/${recId}/write`, data),
  declineRecommendation: (recId) => api.post(`/recommendations/${recId}/decline`),
  updateRecommendation: (recId, data) => api.patch(`/recommendations/${recId}`, data),
  deleteRecommendation: (recId) => api.delete(`/recommendations/${recId}`),
  // Analytics
  recordView: (userId) => api.post(`/profiles/${userId}/view`),
  getAnalytics: (userId, days = 30) => api.get(`/profiles/${userId}/analytics`, { params: { days } }),
  getViewers: (userId, params) => api.get(`/profiles/${userId}/viewers`, { params }),
};

// Connections API
export const connectionsAPI = {
  request: (data) => api.post('/connections/request', data),
  sendRequest: (userId) => api.post('/connections/request', { recipient_id: userId }),
  getStatus: (userId) => api.get(`/connections/status/${userId}`),
  accept: (connectionId) => api.post(`/connections/${connectionId}/accept`),
  decline: (connectionId) => api.post(`/connections/${connectionId}/decline`),
  remove: (connectionId) => api.delete(`/connections/${connectionId}`),
  list: () => api.get('/connections'),
  pending: () => api.get('/connections/pending'),
  suggestions: () => api.get('/connections/suggestions'),
  recent: () => api.get('/connections/recent'),
  // Advanced features
  getSmartIntro: (userId) => api.get(`/connections/smart-intro/${userId}`),
  findExperts: (challenge) => api.post('/connections/expert-finder', { challenge }),
  getRecommendations: () => api.get('/connections/recommendations'),
};

// Solutions API
export const solutionsAPI = {
  create: (data) => api.post('/solutions', data),
  list: (params) => api.get('/solutions', { params: params || {} }),
  get: (solutionId) => api.get(`/solutions/${solutionId}`),
  update: (solutionId, data) => api.patch(`/solutions/${solutionId}`, data),
  fork: (solutionId) => api.post(`/solutions/${solutionId}/fork`),
  pledge: (solutionId, data) => api.post(`/solutions/${solutionId}/pledge`, data),
  inviteCollaborator: (solutionId, data) => api.post(`/solutions/${solutionId}/collaborators/invite`, data),
  getInvites: (solutionId) => api.get(`/solutions/${solutionId}/collaborators/invites`),
  removeCollaborator: (solutionId, userId) => api.delete(`/solutions/${solutionId}/collaborators/${userId}`),
  suggestTags: (data) => api.post('/solutions/suggest-tags', data),
  shareToFeed: (solutionId, data) => api.post(`/solutions/${solutionId}/share`, data),
  uploadImage: (solutionId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/solutions/${solutionId}/upload-image`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },
  uploadPdf: (solutionId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/solutions/${solutionId}/upload-pdf`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },
  deleteDocument: (solutionId, documentId) => {
    return api.delete(`/solutions/${solutionId}/documents/${documentId}`);
  },
  addVideo: (solutionId, videoData) => {
    return api.post(`/solutions/${solutionId}/add-video`, videoData);
  },
  deleteVideo: (solutionId, videoId) => {
    return api.delete(`/solutions/${solutionId}/videos/${videoId}`);
  },
  addBook: (solutionId, bookData) => {
    return api.post(`/solutions/${solutionId}/books`, bookData);
  },
  deleteBook: (solutionId, bookId) => {
    return api.delete(`/solutions/${solutionId}/books/${bookId}`);
  },
  // Engagement features
  addReaction: (solutionId, reactionType) => {
    return api.post(`/solutions/${solutionId}/reactions`, { reaction_type: reactionType });
  },
  removeReaction: (solutionId) => {
    return api.delete(`/solutions/${solutionId}/reactions`);
  },
  addComment: (solutionId, commentData) => {
    return api.post(`/solutions/${solutionId}/comments`, commentData);
  },
  deleteComment: (solutionId, commentId) => {
    return api.delete(`/solutions/${solutionId}/comments/${commentId}`);
  },
  bookmarkSolution: (solutionId) => {
    return api.post(`/solutions/${solutionId}/bookmark`);
  },
  removeBookmark: (solutionId) => {
    return api.delete(`/solutions/${solutionId}/bookmark`);
  },
  getTrending: (limit = 10, timeframe = 'week') => {
    return api.get(`/solutions/trending`, { params: { limit, timeframe } });
  },
  // NEW v1 API endpoints
  search: (params) => api.get('/v1/solutions/search', { params }),
  trending: (params) => api.get('/v1/solutions/trending', { params }),
  my: (params) => api.get('/v1/solutions/my', { params }),
  vote: (solutionId, voteType) => api.post(`/v1/solutions/${solutionId}/vote`, { vote_type: voteType }),
  getVoteSummary: (solutionId) => api.get(`/v1/solutions/${solutionId}/votes`),
  getMyVote: (solutionId) => api.get(`/v1/solutions/${solutionId}/my-vote`),
  getComments: (solutionId, params) => api.get(`/v1/solutions/${solutionId}/comments`, { params }),
  getHistory: (solutionId) => api.get(`/v1/solutions/${solutionId}/history`),
  getAudit: (solutionId) => api.get(`/v1/solutions/${solutionId}/audit`),
  bookmark: (solutionId) => api.post(`/v1/solutions/${solutionId}/bookmark`),
  removeBookmark: (solutionId) => api.delete(`/v1/solutions/${solutionId}/bookmark`),
};

// Collaborator Invites API
export const collaboratorInvitesAPI = {
  getPending: () => api.get('/collaborator-invites/pending'),
  accept: (inviteId) => api.post(`/collaborator-invites/${inviteId}/accept`),
  decline: (inviteId) => api.post(`/collaborator-invites/${inviteId}/decline`),
};

// Consensus API
export const consensusAPI = {
  vote: (data) => api.post('/consensus/vote', data),
  getState: (solutionId) => api.get(`/consensus/${solutionId}`),
};

// Events API
export const eventsAPI = {
  create: (data) => api.post('/events', data),
  list: (params) => api.get('/events', { params: params || {} }),
  get: (eventId) => api.get(`/events/${eventId}`),
  search: (params) => api.get('/events/search', { params }),
  update: (eventId, data) => api.patch(`/events/${eventId}`, data),
  delete: (eventId) => api.delete(`/events/${eventId}`),
  rsvp: (eventId) => api.post(`/events/${eventId}/rsvp`),
  cancelRsvp: (eventId) => api.delete(`/events/${eventId}/rsvp`),
  getAttendees: (eventId) => api.get(`/events/${eventId}/attendees`),
  getAttendeeStats: (eventId) => api.get(`/events/${eventId}/attendees/stats`),
  checkInAttendee: (eventId, ticketId) => api.post(`/events/${eventId}/attendees/${ticketId}/check-in`),
  undoCheckIn: (eventId, ticketId) => api.post(`/events/${eventId}/attendees/${ticketId}/undo-check-in`),
  notifyAttendees: (eventId, data) => api.post(`/events/${eventId}/attendees/notify`, data),
  exportAttendees: (eventId) => api.get(`/events/${eventId}/attendees/export`),
  purchaseTicket: (eventId, data) => api.post(`/events/${eventId}/tickets`, data),
  getTickets: (eventId) => api.get(`/events/${eventId}/tickets`),
  getMyTicket: (eventId) => api.get(`/events/${eventId}/my-ticket`),
  cancelTicket: (ticketId) => api.delete(`/tickets/${ticketId}`),
  getUserRegisteredEvents: () => api.get('/events/user/registered'),
  getUpcomingEvents: (limitOrParams) => {
    const params = typeof limitOrParams === 'number' ? { limit: limitOrParams } : (limitOrParams || {});
    return api.get('/events/upcoming', { params });
  },
  getTrending: () => api.get('/events/trending'),
  quickRSVP: (eventId, data) => api.post(`/events/${eventId}/quick-rsvp`, data),
  getRSVPStatus: (eventId) => api.get(`/events/${eventId}/rsvp-status`),
  joinWaitlist: (eventId) => api.post(`/events/${eventId}/waitlist`),
  leaveWaitlist: (eventId) => api.delete(`/events/${eventId}/waitlist`),
  getWaitlistStatus: (eventId) => api.get(`/events/${eventId}/waitlist-status`),
  shareToFeed: (eventId, data) => api.post(`/events/${eventId}/share`, data),
  uploadImage: (eventId, formData) => api.post(`/events/${eventId}/upload-image`, formData, { headers: { 'Content-Type': 'multipart/form-data' } }),
  verifyQRCode: (eventId, data) => api.post(`/events/${eventId}/qr-verify`, data),
  // Schedule Management
  getSchedule: (eventId) => api.get(`/events/${eventId}/schedule`),
  updateSchedule: (eventId, data) => api.put(`/events/${eventId}/schedule`, data),
  // Sessions
  addSession: (eventId, data) => api.post(`/events/${eventId}/schedule/sessions`, data),
  updateSession: (eventId, sessionId, data) => api.put(`/events/${eventId}/schedule/sessions/${sessionId}`, data),
  deleteSession: (eventId, sessionId) => api.delete(`/events/${eventId}/schedule/sessions/${sessionId}`),
  // Activities
  addActivity: (eventId, data) => api.post(`/events/${eventId}/schedule/activities`, data),
  updateActivity: (eventId, activityId, data) => api.put(`/events/${eventId}/schedule/activities/${activityId}`, data),
  deleteActivity: (eventId, activityId) => api.delete(`/events/${eventId}/schedule/activities/${activityId}`),
  // Timings
  addTiming: (eventId, data) => api.post(`/events/${eventId}/schedule/timings`, data),
  updateTiming: (eventId, timingId, data) => api.put(`/events/${eventId}/schedule/timings/${timingId}`, data),
  deleteTiming: (eventId, timingId) => api.delete(`/events/${eventId}/schedule/timings/${timingId}`),
  // Reordering
  reorderSchedule: (eventId, data) => api.post(`/events/${eventId}/schedule/reorder`, data),
  // Publishing
  publishSchedule: (eventId) => api.post(`/events/${eventId}/schedule/publish`),
  unpublishSchedule: (eventId) => api.post(`/events/${eventId}/schedule/unpublish`),
  // Export
  exportScheduleICS: (eventId) => api.get(`/events/${eventId}/schedule/export.ics`, { responseType: 'blob' }),
  // Bookmarks & My Schedule
  addScheduleBookmark: (eventId, data) => api.post(`/events/${eventId}/schedule/bookmarks`, data),
  removeScheduleBookmark: (eventId, bookmarkId) => api.delete(`/events/${eventId}/schedule/bookmarks/${bookmarkId}`),
  getMySchedule: (eventId) => api.get(`/events/${eventId}/schedule/my-schedule`),
  // Speaker Management
  getSessionSpeakers: (eventId, sessionId) => api.get(`/events/${eventId}/schedule/sessions/${sessionId}/speakers`),
  updateSessionSpeakers: (eventId, sessionId, data) => api.put(`/events/${eventId}/schedule/sessions/${sessionId}/speakers`, data),
  addSpeakerToSession: (eventId, sessionId, data) => api.post(`/events/${eventId}/schedule/sessions/${sessionId}/speakers`, data),
  removeSpeakerFromSession: (eventId, sessionId, speakerId) => api.delete(`/events/${eventId}/schedule/sessions/${sessionId}/speakers/${speakerId}`),
};

// Tickets API
export const ticketsAPI = {
  getQRData: (ticketId) => api.get(`/tickets/${ticketId}/qr-data`),
  getQRCodeImage: (ticketId) => api.get(`/tickets/${ticketId}/qr-code`, { responseType: 'blob' }),
  createTier: (data) => api.post('/tickets/tiers', data),
};

// Council Rooms API
export const councilRoomsAPI = {
  create: (data) => api.post('/council-rooms', data),
  list: (params) => api.get('/council-rooms', { params }),
  get: (roomId) => api.get(`/council-rooms/${roomId}`),
  update: (roomId, data) => api.patch(`/council-rooms/${roomId}`, data),
  delete: (roomId) => api.delete(`/council-rooms/${roomId}`),
  join: (roomId) => api.post(`/council-rooms/${roomId}/join`),
  leave: (roomId) => api.post(`/council-rooms/${roomId}/leave`),
  invite: (roomId, userId) => api.post(`/council-rooms/${roomId}/invite`, { user_id: userId }),
  getMembers: (roomId) => api.get(`/council-rooms/${roomId}/members`),
  removeMember: (roomId, userId) => api.delete(`/council-rooms/${roomId}/members/${userId}`),
  // AI features
  summarize: (roomId) => api.post(`/council-rooms/${roomId}/ai/summarize`),
  getActionItems: (roomId) => api.post(`/council-rooms/${roomId}/ai/action-items`),
  getDecisions: (roomId) => api.post(`/council-rooms/${roomId}/ai/decisions`),
  // Messages
  getMessages: (roomId, params) => api.get(`/council-rooms/${roomId}/messages`, { params }),
  sendMessage: (roomId, data) => api.post(`/council-rooms/${roomId}/messages`, data),
  editMessage: (roomId, messageId, data) => api.patch(`/council-rooms/${roomId}/messages/${messageId}`, data),
  deleteMessage: (roomId, messageId) => api.delete(`/council-rooms/${roomId}/messages/${messageId}`),
  // Reactions
  addReaction: (roomId, messageId, emoji) => api.post(`/council-rooms/${roomId}/messages/${messageId}/reactions`, { emoji }),
  removeReaction: (roomId, messageId, emoji) => api.delete(`/council-rooms/${roomId}/messages/${messageId}/reactions/${emoji}`),
  // Milestones (merged from War Rooms)
  getMilestones: (roomId) => api.get(`/council-rooms/${roomId}/milestones`),
  createMilestone: (roomId, data) => api.post(`/council-rooms/${roomId}/milestones`, data),
  updateMilestone: (roomId, milestoneId, data) => api.patch(`/council-rooms/${roomId}/milestones/${milestoneId}`, data),
  // Members
  addMember: (roomId, data) => api.post(`/council-rooms/${roomId}/members`, data),
  updateMemberRole: (roomId, userId, role) => api.patch(`/council-rooms/${roomId}/members/${userId}/role`, { role }),
  // Decisions
  createDecision: (roomId, data) => api.post(`/council-rooms/${roomId}/decisions`, data),
  vote: (roomId, decisionId, data) => api.post(`/council-rooms/${roomId}/decisions/${decisionId}/vote`, data),
  resolveDecision: (roomId, decisionId, data) => api.patch(`/council-rooms/${roomId}/decisions/${decisionId}/resolve`, data),
  // Action Plan
  updateTask: (roomId, taskId, data) => api.patch(`/council-rooms/${roomId}/action-plan/tasks/${taskId}`, data),
  updatePhaseStatus: (roomId, phaseId, data) => api.patch(`/council-rooms/${roomId}/action-plan/phases/${phaseId}/status`, data),
  // Impact
  updateImpactMetrics: (roomId, data) => api.patch(`/council-rooms/${roomId}/impact-metrics`, data),
  addCustomMetric: (roomId, data) => api.post(`/council-rooms/${roomId}/impact-metrics/custom`, data),
  // Activity
  getActivity: (roomId) => api.get(`/council-rooms/${roomId}/activity`),
  // Linking
  linkChamber: (roomId, data) => api.post(`/council-rooms/${roomId}/link`, data),
  unlinkChamber: (roomId, targetId) => api.delete(`/council-rooms/${roomId}/link/${targetId}`),
  // Invites
  createInvite: (roomId, data) => api.post(`/council-rooms/${roomId}/invite`, data),
  getInvites: (roomId) => api.get(`/council-rooms/${roomId}/invites`),
  deleteInvite: (roomId, code) => api.delete(`/council-rooms/${roomId}/invites/${code}`),
  joinByInvite: (code) => api.post('/council-rooms/join', { invite_code: code }),
  // Settings
  getSettings: (roomId) => api.get(`/council-rooms/${roomId}/settings`),
  updateSettings: (roomId, data) => api.patch(`/council-rooms/${roomId}/settings`, data),
  // Notifications
  getNotifications: (roomId) => api.get(`/council-rooms/${roomId}/notifications`),
  updateNotifications: (roomId, data) => api.patch(`/council-rooms/${roomId}/notifications`, data),
  // Templates
  getTemplates: () => api.get('/council-rooms/templates'),
  getRoles: () => api.get('/council-rooms/roles'),
};

// Feed API
export const feedAPI = {
  get: (params) => api.get('/feed', { params }),
  getFeed: (skip = 0, limit = 20) => api.get('/feed', { params: { skip, limit } }),
  getTrending: (limit = 5) => api.get('/feed/trending', { params: { limit } }),
  getTrendingHashtags: (limit = 10) => api.get('/feed/trending-hashtags', { params: { limit } }),
  create: (data) => api.post('/feed/posts', data),
  update: (postId, data) => api.put(`/feed/posts/${postId}`, data),
  delete: (postId) => api.delete(`/feed/posts/${postId}`),
  getPost: (postId) => api.get(`/posts/${postId}`),
  // Reactions
  addReaction: (postId, type) => api.post(`/feed/posts/${postId}/react`, { type }),
  removeReaction: (postId) => api.delete(`/feed/posts/${postId}/react`),
  // Comments
  addComment: (postId, data) => api.post(`/feed/posts/${postId}/comment`, data),
  deleteComment: (postId, commentId) => api.delete(`/feed/comments/${commentId}`),
  // Bookmark
  bookmark: (postId) => api.post(`/feed/bookmarks/${postId}`),
  getBookmarks: () => api.get('/feed/bookmarks'),
  // Share
  share: (postId) => api.post(`/feed/posts/${postId}/share`),
  // Report
  report: (postId, reason) => api.post(`/feed/posts/${postId}/report`, { reason }),
  // Image upload
  uploadImage: (formData) => api.post('/feed/upload-image', formData, { headers: { 'Content-Type': 'multipart/form-data' } }),
  // Sidebar widgets
  getUserSkills: () => api.get('/feed/sidebar/skills'),
  getUserMissions: () => api.get('/feed/sidebar/missions'),
  getRecentActivity: () => api.get('/feed/sidebar/activity'),
  getSkillMatchedPeers: () => api.get('/feed/sidebar/matched-peers'),
  getRecommendedMissions: () => api.get('/feed/sidebar/recommended-missions'),
  getActiveDiscussions: () => api.get('/feed/sidebar/discussions'),
  // Post management
  deletePost: (postId) => api.delete(`/feed/posts/${postId}`),
  updatePost: (postId, data) => api.put(`/feed/posts/${postId}`, data),
  // Like/Reactions
  like: (postId) => api.post(`/feed/posts/${postId}/like`),
  toggleReaction: (postId, type) => api.post(`/feed/posts/${postId}/react`, { type }),
  getReactions: (postId) => api.get(`/feed/posts/${postId}/reactions`),
  // Comments
  replyToComment: (commentId, data) => api.post(`/feed/comments/${commentId}/reply`, data),
  updateComment: (commentId, data) => api.put(`/feed/comments/${commentId}`, data),
  toggleCommentReaction: (commentId, reactionType) => api.post(`/feed/comments/${commentId}/react`, { reaction_type: reactionType }),
  // Bookmarks
  toggleBookmark: (postId) => api.post(`/feed/bookmarks/${postId}`),
  // Poll
  votePoll: (postId, data) => api.post(`/feed/posts/${postId}/vote`, data),
  getPollResults: (postId) => api.get(`/feed/posts/${postId}/poll`),
  // Hide/Report
  hidePost: (postId) => api.post(`/feed/posts/${postId}/hide`),
  reportPost: (postId, reason) => api.post(`/feed/posts/${postId}/report`, { reason }),
};

// Notifications API
export const notificationsAPI = {
  get: (params) => api.get('/notifications', { params }),
  list: (params) => api.get('/notifications', { params }),
  markAsRead: (notificationId) => api.put(`/notifications/${notificationId}/read`),
  markAllAsRead: () => api.put('/notifications/read-all'),
  getUnreadCount: () => api.get('/notifications/unread-count'),
  getPreferences: () => api.get('/notifications/preferences'),
  updatePreferences: (prefs) => api.put('/notifications/preferences', prefs),
};

// Push Notifications API
export const pushAPI = {
  subscribe: (subscription) => api.post('/push/subscribe', subscription),
  unsubscribe: (endpoint) => api.delete('/push/unsubscribe', { params: { endpoint } }),
  getVapidPublicKey: () => api.get('/push/vapid-public-key'),
  send: (notification) => api.post('/push/send', notification),
};

// Search API
export const searchAPI = {
  universal: (q, params) => api.get('/search', { params: { q, ...params } }),
  search: (q, params) => api.get('/search', { params: { q, ...params } }),
  autocomplete: (q) => api.get('/search/suggestions', { params: { q } }),
  advanced: (params) => api.post('/search/advanced', params),
  getSuggestions: (q) => api.get('/search/suggestions', { params: { q } }),
  saveSearch: (q) => api.post('/search/recent', { query: q }),
  // Enhanced search features
  getFacets: (entityType, query) => api.get('/search/facets', { 
    params: { entity_type: entityType, q: query } 
  }),
  getAnalytics: (params) => api.get('/search/analytics', { params }),
  getZeroResults: (params) => api.get('/search/zero-results', { params }),
  getTrendingDetailed: (params) => api.get('/search/trending/detailed', { params }),
  recordInteraction: (data) => api.post('/search/interaction', data),
  recordAnalyticsEvent: (data) => {
    // Map frontend { type, ... } → backend { event_type, metadata: { ... } }
    // Also drop keys the backend rejects (extras go into metadata).
    const known = new Set([
      'event_type', 'feature', 'action', 'category', 'label', 'value',
      'metadata', 'session_id', 'page_url', 'referrer', 'user_agent',
      'device_type', 'browser', 'os', 'country', 'city', 'timestamp',
    ]);
    const payload = {};
    const metadata = { ...(data?.metadata || {}) };
    Object.entries(data || {}).forEach(([k, v]) => {
      if (k === 'type') {
        payload.event_type = v;
      } else if (known.has(k)) {
        payload[k] = v;
      } else {
        metadata[k] = v;
      }
    });
    if (!payload.event_type) payload.event_type = 'unknown';
    if (Object.keys(metadata).length) payload.metadata = metadata;
    return api.post('/analytics/event', payload);
  },
  recordAnalyticsEventsBatch: (data) => api.post('/analytics/events/batch', data),
  getAnalyticsEvents: (params) => api.get('/analytics/events', { params }),
  getAnalyticsSummary: (params) => api.get('/analytics/summary', { params }),
  getAdvancedSuggestions: (q, params) => api.get('/search/suggestions/advanced', { 
    params: { q, ...params } 
  }),
};

// Gamification API
export const gamificationAPI = {
  getMyProgress: () => api.get('/gamification/my-progress'),
  getLeaderboard: (params) => api.get('/gamification/leaderboard', { params }),
  getSectorLeaderboard: (sector) => api.get(`/gamification/leaderboard?sector=${sector}`),
  getBadges: () => api.get('/gamification/badges'),
  getPointsHistory: (params) => api.get('/gamification/points-history', { params }),
};

// Admin API
export const adminAPI = {
  getStats: () => api.get('/admin/stats'),
  getAnalytics: (params) => api.get('/analytics/summary', { params }),
  getUsers: (params) => api.get('/admin/users', { params }),
  getUser: (userId) => api.get(`/admin/users/${userId}`),
  updateUser: (userId, data) => api.patch(`/admin/users/${userId}`, data),
  banUser: (userId, data) => api.post(`/admin/users/${userId}/ban`, data),
  unbanUser: (userId, reason) => api.post(`/admin/users/${userId}/unban`, { reason }),
  getSystemConfig: () => api.get('/admin/config'),
  updateSystemConfig: (data) => api.put('/admin/config', data),
  searchReindex: () => api.post('/admin/search/reindex'),
  getAuditLog: (params) => api.get('/admin/audit-log', { params }),
  getSecurityAlerts: (params) => api.get('/admin/security-alerts', { params }),
  // Geo-blocking
  getGeoBlockingRules: () => api.get('/admin/geo-blocking'),
  addGeoBlockingRule: (data) => api.post('/admin/geo-blocking', data),
  removeGeoBlockingRule: (ruleId) => api.delete(`/admin/geo-blocking/${ruleId}`),
  // Moderation Reports
  getReports: (params) => api.get('/admin/moderation/reports', { params }),
  getReportDetail: (reportId) => api.get(`/admin/moderation/reports/${reportId}`),
  reviewReport: (reportId, data) => api.put(`/admin/moderation/reports/${reportId}`, data),
  // Crisis Flags
  getCrisisFlags: (params) => api.get('/admin/crisis/flags', { params }),
  getCrisisFlagDetail: (flagId) => api.get(`/admin/crisis/flags/${flagId}`),
  resolveCrisisFlag: (flagId, data) => api.put(`/admin/crisis/flags/${flagId}`, data),
};

// Moderation API
export const moderationAPI = {
  report: (data) => api.post('/moderation/report', data),
  getQueue: (params) => api.get('/moderation/queue', { params }),
  takeAction: (data) => api.post('/moderation/action', data),
  warnUser: (userId, reason) => api.post('/moderation/warn', { user_id: userId, reason }),
  banUser: (userId, data) => api.post('/moderation/ban', { user_id: userId, ...data }),
  getHistory: (userId) => api.get(`/moderation/history/${userId}`),
};

// Privacy & Compliance API
export const privacyAPI = {
  // Data export / deletion
  requestExport: (data) => api.post('/privacy/data/export', data || {}),
  requestDataExport: (data) => api.post('/privacy/data/export', data),
  getExportStatus: (jobId) => api.get(`/privacy/data/export/${jobId}`),
  downloadExport: (jobId) => api.get(`/privacy/data/export/${jobId}/download`, { responseType: 'blob' }),
  deleteAccount: (data) => api.post('/privacy/data/delete', data),
  requestDataDeletion: (data) => api.post('/privacy/data/delete', data),
  // Settings
  getSettings: () => api.get('/privacy/settings'),
  updateSettings: (data) => api.put('/privacy/settings', data),
  // Dashboard / presets
  getDashboard: () => api.get('/privacy/dashboard'),
  getPresetOptions: () => api.get('/privacy/preset/options'),
  applyPreset: (preset) => api.post('/privacy/preset/apply', { preset }),
  // Blocked / muted users
  getBlockedUsers: () => api.get('/privacy/blocked'),
  blockUser: (userId) => api.post('/privacy/block', { user_id: userId }),
  unblockUser: (userId) => api.post('/privacy/unblock', { user_id: userId }),
  getMutedUsers: () => api.get('/privacy/muted'),
  muteUser: (userId) => api.post('/privacy/mute', { user_id: userId }),
  unmuteUser: (userId) => api.post('/privacy/unmute', { user_id: userId }),
  // Connected apps
  getConnectedApps: () => api.get('/privacy/apps'),
  connectApp: (data) => api.post('/privacy/apps/connect', data),
  revokeApp: (appId) => api.post('/privacy/apps/revoke', { app_id: appId }),
  // Compliance & 2FA
  getCompliance: () => api.get('/privacy/compliance'),
  updateConsent: (data) => api.post('/compliance/consent', data),
  get2FA: () => api.get('/privacy/2fa'),
  enable2FA: (data) => api.post('/privacy/2fa/enable', data),
  disable2FA: () => api.post('/privacy/2fa/disable'),
  generateBackupCodes: () => api.post('/privacy/2fa/backup-codes'),
  // Consent
  recordConsent: (data) => api.post('/compliance/consent', data),
  getConsentHistory: () => api.get('/compliance/consent-history'),
};

// Payments API (Stripe)
export const paymentsAPI = {
  createIntent: (data) => api.post('/payments/intent', data),
  confirmPayment: (paymentIntentId) => api.post(`/payments/confirm/${paymentIntentId}`),
  refund: (data) => api.post('/payments/refund', data),
  getHistory: (params) => api.get('/payments/history', { params }),
  getInvoices: (params) => api.get('/payments/invoices', { params }),
};

// VR Rooms API
export const vrRoomsAPI = {
  create: (data) => api.post('/vr-rooms', data),
  list: (params) => api.get('/vr-rooms', { params }),
  get: (roomId) => api.get(`/vr-rooms/${roomId}`),
  update: (roomId, data) => api.patch(`/vr-rooms/${roomId}`, data),
  delete: (roomId) => api.delete(`/vr-rooms/${roomId}`),
  join: (roomId) => api.post(`/vr-rooms/${roomId}/join`),
  leave: (roomId) => api.post(`/vr-rooms/${roomId}/leave`),
  getState: (roomId) => api.get(`/vr-rooms/${roomId}/state`),
  updateAvatar: (roomId, data) => api.patch(`/vr-rooms/${roomId}/avatar`, data),
};

// War Rooms API
export const warRoomsAPI = {
  create: (data) => api.post('/war-rooms', data),
  list: (params) => api.get('/war-rooms', { params }),
  get: (roomId) => api.get(`/war-rooms/${roomId}`),
  update: (roomId, data) => api.patch(`/war-rooms/${roomId}`, data),
  delete: (roomId) => api.delete(`/war-rooms/${roomId}`),
  join: (roomId) => api.post(`/war-rooms/${roomId}/join`),
  leave: (roomId) => api.post(`/war-rooms/${roomId}/leave`),
  addItem: (roomId, data) => api.post(`/war-rooms/${roomId}/items`, data),
  updateItem: (roomId, itemId, data) => api.patch(`/war-rooms/${roomId}/items/${itemId}`, data),
  deleteItem: (roomId, itemId) => api.delete(`/war-rooms/${roomId}/items/${itemId}`),
};

// Storage API
export const storageAPI = {
  upload: (file, folder) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('folder', folder);
    return api.post('/storage/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },
  delete: (filePath) => api.delete('/storage/delete', { data: { path: filePath } }),
  getSignedUrl: (filePath) => api.get('/storage/signed-url', { params: { path: filePath } }),
};

// Crypto API (if implemented)
export const cryptoAPI = {
  getWallets: () => api.get('/crypto/wallets'),
  createWallet: (data) => api.post('/crypto/wallets', data),
  connectWallet: (data) => api.post('/crypto/connect', data),
  getTransactions: (walletId, params) => api.get(`/crypto/wallets/${walletId}/transactions`, { params }),
};

export default api;

// Trending API (hashtags, topics)
export const trendingAPI = {
  getTrendingHashtags: (limit = 10) => api.get('/feed/trending-hashtags', { params: { limit } }),
  getTrendingSolutions: (params) => api.get('/solutions/trending', { params }),
  getTrendingEvents: (params) => api.get('/events/trending', { params }),
};

// Milestones API (for War Rooms)
export const milestonesAPI = {
  update: (milestoneId, data) => api.patch(`/milestones/${milestoneId}`, data),
  get: (milestoneId) => api.get(`/milestones/${milestoneId}`),
  list: (warRoomId) => api.get(`/war-rooms/${warRoomId}/milestones`),
  create: (warRoomId, data) => api.post(`/war-rooms/${warRoomId}/milestones`, data),
  delete: (milestoneId) => api.delete(`/milestones/${milestoneId}`),
};

// Onboarding API
export const onboardingAPI = {
  getStatus: () => api.get('/onboarding/status'),
  updateStep: (step, data) => api.post(`/onboarding/step/${step}`, data),
  complete: () => api.post('/onboarding/complete'),
};

// Pulse API (real-time alerts/notifications)
export const pulseAPI = {
  getAlerts: () => api.get('/gamification/pulse/alerts'),
  getQuests: () => api.get('/gamification/pulse/quests'),
  getNotifications: (params) => api.get('/gamification/pulse/alerts', { params }),
  markRead: (alertId) => api.post(`/gamification/pulse/alerts/${alertId}/read`),
  dismiss: (alertId) => api.delete(`/gamification/pulse/alerts/${alertId}`),
};

// Messages API (Direct Messaging)
export const messagesAPI = {
  // Send a message
  send: (recipientId, content, mediaUrls = []) => 
    api.post('/messages/send', { recipient_id: recipientId, content, media_urls: mediaUrls }),
  
  // Get all conversations (list view)
  getConversations: (params) => api.get('/messages/conversations', { params }),
  
  // Get specific conversation with user
  getConversation: (userId, params) => 
    api.get(`/messages/conversation/${userId}`, { params }),
  
  // Mark messages as read
  markRead: (messageIds = [], conversationUserId = null) => 
    api.put('/messages/read', { message_ids: messageIds, conversation_user_id: conversationUserId }),
  
  // Delete a message (soft delete for current user)
  delete: (messageId) => api.delete(`/messages/${messageId}`),
  
  // Get unread message count
  getUnreadCount: () => api.get('/messages/unread/count'),
  
  // Search own messages
  search: (query, params) => 
    api.get('/messages/search', { params: { q: query, ...params } }),
  
  // Upload media for message
  uploadMedia: (file, onUploadProgress) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/messages/upload-media', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress,
    });
  },
  
  // Subscribe to push notifications
  subscribePush: (subscription) => 
    api.post('/messages/push/subscribe', { subscription }),
  
  // Unsubscribe from push notifications
  unsubscribePush: () => api.delete('/messages/push/unsubscribe'),

  // ============== ENHANCED MESSAGE FEATURES ==============

  // Edit a message
  edit: (messageId, content, mediaUrls) =>
    api.put(`/messages/${messageId}/edit`, { content, media_urls: mediaUrls }),

  // Forward a message
  forward: (messageId, conversationId, forwardNote) =>
    api.post(`/messages/${messageId}/forward`, { conversation_id: conversationId, forward_note: forwardNote }),

  // Reply to a message (threading)
  reply: (parentMessageId, content, mediaUrls = []) =>
    api.post('/messages/reply', { parent_message_id: parentMessageId, content, media_urls: mediaUrls }),

  // Pin/unpin a message
  pin: (messageId, pinned = true) =>
    api.post(`/messages/${messageId}/pin`, { message_id: messageId, pinned }),

  // Get pinned messages for a group
  getPinnedMessages: (groupId, limit = 10) =>
    api.get(`/messages/groups/${groupId}/pinned`, { params: { limit } }),

  // Mute/unmute a conversation
  muteConversation: (conversationId, muted = true, muteDuration = null) =>
    api.put(`/messages/conversations/${conversationId}/mute`, { 
      conversation_id: conversationId, 
      muted, 
      mute_duration: muteDuration 
    }),

  // Archive/unarchive a conversation
  archiveConversation: (conversationId, archived = true) =>
    api.put(`/messages/conversations/${conversationId}/archive`, { 
      conversation_id: conversationId, 
      archived 
    }),

  // Get user's conversation settings
  getConversationSettings: () =>
    api.get('/messages/conversations/settings'),

  // Update delivery status (for multi-device sync)
  updateDeliveryStatus: (messageIds, status = 'delivered') =>
    api.post('/messages/delivery/update', { message_ids: messageIds, status }),

  // Generate group invite link
  generateInviteLink: (groupId, maxUses = null, expiresAt = null) =>
    api.post('/messages/groups/invite-link', { group_id: groupId, max_uses: maxUses, expires_at: expiresAt }),

  // Join group via invite link
  joinGroupByInvite: (inviteCode) =>
    api.post(`/messages/groups/join/${inviteCode}`),

  // Upload group avatar
  uploadGroupAvatar: (groupId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/messages/groups/${groupId}/avatar`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // Save message draft
  saveDraft: (conversationId, content, mediaUrls = []) =>
    api.post('/messages/drafts', { conversation_id: conversationId, content, media_urls: mediaUrls }),

  // Get message draft
  getDraft: (conversationId) =>
    api.get(`/messages/drafts/${conversationId}`),

  // Delete message draft
  deleteDraft: (conversationId) =>
    api.delete(`/messages/drafts/${conversationId}`),

  // Update online presence
  updatePresence: (status) =>
    api.post('/messages/presence', { status }),

  // Get user presence
  getPresence: (userId) =>
    api.get(`/messages/presence/${userId}`),

  // Get bulk presence
  getBulkPresence: (userIds) =>
    api.get('/messages/presence/bulk', { params: { user_ids: userIds } }),

  // Mark multiple messages as read (bulk)
  markMultipleRead: (messageIds, conversationId = null) =>
    api.put('/messages/read/bulk', { message_ids: messageIds, conversation_id: conversationId }),
};

// Crisis Management API
export const crisisAPI = {
  // Flag content for crisis review
  flagContent: (contentType, contentId, reason, severity, note) =>
    api.post('/crisis/flag', {
      content_type: contentType,
      content_id: contentId,
      reason,
      severity,
      note
    }),

  // Get crisis flags (moderator only)
  getFlags: (params) => api.get('/crisis/flags', { params }),

  // Get specific flag
  getFlag: (flagId) => api.get(`/crisis/flags/${flagId}`),

  // Update flag status
  updateFlag: (flagId, updateData) =>
    api.put(`/crisis/flags/${flagId}`, updateData),

  // Get user's own flags
  getMyFlags: () => api.get('/crisis/my-flags'),

  // Dismiss flag (user)
  dismissFlag: (flagId) => api.delete(`/crisis/flags/${flagId}`),

  // Escalate flag
  escalateFlag: (flagId, reason) =>
    api.post(`/crisis/escalate/${flagId}`, { reason }),

  // Assign flag to moderator
  assignFlag: (flagId, moderatorId) =>
    api.post(`/crisis/assign/${flagId}`, { moderator_id: moderatorId }),

  // Get crisis resources (public)
  getResources: (countryCode) =>
    api.get('/crisis/help', { params: { country_code: countryCode } }),

  // Get all resources (admin)
  getAllResources: () => api.get('/crisis/resources'),

  // Get supported countries
  getSupportedCountries: () => api.get('/crisis/resources/countries'),

  // Get crisis dashboard stats (moderator)
  getDashboardStats: () => api.get('/crisis/dashboard'),

  // Get playbooks (moderator)
  getPlaybooks: (reason) =>
    api.get('/crisis/playbooks', { params: { reason } }),

  // Get audit log (admin)
  getAuditLog: (params) => api.get('/crisis/audit', { params }),

  // Get flag audit trail
  getFlagAudit: (flagId) => api.get(`/crisis/audit/${flagId}`),
};
