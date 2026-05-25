import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { connectionsAPI, profileAPI, collaboratorInvitesAPI, feedAPI } from '../../lib/api';
import { SECTORS } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { UserAvatar, UserCard } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { TrustScoreBadge } from '../common/TrustScoreBadge';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { toast } from 'sonner';
import {
  MagnifyingGlass,
  Users,
  UserPlus,
  Clock,
  Check,
  X,
  Sparkle,
  Article,
  ChatCircle,
  Trash,
  Funnel,
  ArrowClockwise,
  Briefcase,
  MapPin,
  Star,
  TrendUp,
  ArrowsDownUp
} from '@phosphor-icons/react';
import { useAuth } from '../../context/AuthContext';

const NetworkPage = () => {
  const navigate = useNavigate();
  const { groupId } = useParams(); // For viewing specific group from search results
  const { t } = useTranslation();
  const { user } = useAuth();
  const [connections, setConnections] = useState([]);
  const [pending, setPending] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [recentUsers, setRecentUsers] = useState([]);
  const [selectedGroupId, setSelectedGroupId] = useState(groupId || null);
  
  // Handle viewing specific group from search results
  useEffect(() => {
    if (groupId) {
      setSelectedGroupId(groupId);
      // Could fetch group details here if needed
      console.log('Viewing group from search:', groupId);
    }
  }, [groupId]);
  const [searchResults, setSearchResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchSector, setSearchSector] = useState('');
  const [searchRegion, setSearchRegion] = useState('');
  const [searching, setSearching] = useState(false);
  const [aiReasoning, setAiReasoning] = useState('');
  const [collaborationInvites, setCollaborationInvites] = useState([]);
  const [networkStats, setNetworkStats] = useState({
    totalConnections: 0,
    pendingIncoming: 0,
    pendingOutgoing: 0
  });
  const [sortBy, setSortBy] = useState('recent');
  const [filterSector, setFilterSector] = useState('');
  const [messageModalOpen, setMessageModalOpen] = useState(false);
  const [messageTarget, setMessageTarget] = useState(null);
  const [messageText, setMessageText] = useState('');
  const [sendingMessage, setSendingMessage] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [page, setPage] = useState(1);
  const [connectionsTotalPages, setConnectionsTotalPages] = useState(1);
  const [searchPage, setSearchPage] = useState(1);
  const [searchTotalPages, setSearchTotalPages] = useState(1);
  const [searchTotal, setSearchTotal] = useState(0);

  // Memoize filtered search results to avoid recalculating on every render
  const filteredSearchResults = useMemo(() => {
    return searchResults.filter(u => u.id !== user?.id);
  }, [searchResults, user?.id]);

  // Memoize sector options to avoid recreating array on every render
  const sectorOptions = useMemo(() => {
    return Object.entries(SECTORS).map(([key, info]) => ({
      key,
      shortName: t(`sectors.${key}.shortName`, { defaultValue: info.shortName })
    }));
  }, [t]);

  // Memoize region options for search filter
  const regionOptions = useMemo(() => [
    { key: 'south-america', name: t('network.southAmerica') },
    { key: 'north-america', name: t('network.northAmerica') },
    { key: 'europe', name: t('network.europe') },
    { key: 'south-asia', name: t('network.southAsia') },
    { key: 'southeast-asia', name: t('network.southeastAsia') },
    { key: 'east-asia', name: t('network.eastAsia') },
    { key: 'africa', name: t('network.africa') },
    { key: 'oceania', name: t('network.oceania') },
    { key: 'middle-east', name: t('network.middleEast') },
  ], [t]);

  // Memoize fetchNetworkData to prevent unnecessary re-renders
  const fetchNetworkData = useCallback(async () => {
    try {
      if (!refreshing) {
        setLoading(true);
      }
      const [connRes, pendingRes, suggestionsRes, collabRes, recentRes] = await Promise.all([
        connectionsAPI.list(),
        connectionsAPI.pending(),
        connectionsAPI.suggestions(),
        collaboratorInvitesAPI.getPending(),
        connectionsAPI.recent()
      ]);
      setConnections(connRes.data.connections || []);
      setPending(pendingRes.data.pending || []);
      setSuggestions(suggestionsRes.data.suggestions || []);
      setAiReasoning(suggestionsRes.data.ai_reasoning || '');
      setCollaborationInvites(collabRes.data.invites || []);
      setRecentUsers(recentRes.data.users || []);
      
      // Calculate network stats
      const allConnections = connRes.data.connections || [];
      const pendingReqs = pendingRes.data.pending || [];
      setNetworkStats({
        totalConnections: allConnections.length,
        pendingIncoming: pendingReqs.length,
        pendingOutgoing: 0
      });
    } catch (error) {
      console.error('Failed to fetch network data:', error);
      toast.error(t('network.loadError'));
    } finally {
      if (!refreshing) {
        setLoading(false);
      }
      setRefreshing(false);
    }
  }, [t, refreshing]);

  const handleRefresh = useCallback(() => {
    setRefreshing(true);
    fetchNetworkData();
  }, [fetchNetworkData]);

  useEffect(() => {
    fetchNetworkData();
  }, [fetchNetworkData]);

  const handleAcceptCollab = async (inviteId) => {
    try {
      await collaboratorInvitesAPI.accept(inviteId);
      setCollaborationInvites(prev => prev.filter(i => i.id !== inviteId));
      toast.success(t('network.connectionAccepted'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.network_accepterror')) || 'Failed to accept collaboration');
    }
  };

  const handleDeclineCollab = async (inviteId) => {
    try {
      await collaboratorInvitesAPI.decline(inviteId);
      setCollaborationInvites(prev => prev.filter(i => i.id !== inviteId));
      toast.success(t('network.declined'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.network_declineerror')) || 'Failed to decline collaboration');
    }
  };

  const handleSearch = async () => {
    if (!searchQuery && !searchSector && !searchRegion) return;
    
    setSearching(true);
    setSearchResults([]);
    try {
      // Convert page to skip for backend (page is 1-indexed, skip is 0-indexed)
      const skip = (searchPage - 1) * 12;
      const params = { skip, limit: 12 };
      if (searchQuery) params.q = searchQuery;
      if (searchSector) params.sector = searchSector;
      if (searchRegion) params.region = searchRegion;
      
      const response = await profileAPI.search(params);
      setSearchResults(response.data.users || []);
      setSearchTotal(response.data.total || 0);
      setSearchTotalPages(Math.ceil((response.data.total || 0) / 12) || 1);
    } catch (error) {
      console.error('Search error:', error);
      toast.error(error.response?.data?.detail || t(t('toast.network_searchfailed')));
    } finally {
      setSearching(false);
    }
  };

  const handleConnect = async (targetId) => {
    try {
      await connectionsAPI.request({ target_user_id: targetId });
      setSuggestions(suggestions.filter(s => s.id !== targetId));
      setSearchResults(searchResults.map(u => 
        u.id === targetId ? { ...u, connectionSent: true } : u
      ));
      toast.success(t('network.connectionSent'));
    } catch (error) {
      console.error('Connect error:', error);
      toast.error(error.response?.data?.detail || t(t('toast.network_connecterror')) || 'Failed to send connection request');
    }
  };

  const handleAccept = async (connectionId) => {
    try {
      await connectionsAPI.accept(connectionId);
      const accepted = pending.find(p => p.id === connectionId);
      setPending(pending.filter(p => p.id !== connectionId));
      if (accepted) {
        fetchNetworkData(); // Refresh to get updated connections
      }
      toast.success(t('network.connectionAccepted'));
    } catch (error) {
      console.error('Accept connection error:', error);
      toast.error(error.response?.data?.detail || t(t('toast.network_accepterror')) || 'Failed to accept connection');
    }
  };

  const handleDecline = async (connectionId) => {
    try {
      await connectionsAPI.decline(connectionId);
      setPending(pending.filter(p => p.id !== connectionId));
      toast.success(t('network.declined'));
    } catch (error) {
      console.error('Decline connection error:', error);
      toast.error(error.response?.data?.detail || t(t('toast.network_declineerror')) || 'Failed to decline connection');
    }
  };

  const handleRemoveConnection = async (connectionId) => {
    if (!window.confirm(t('network.removeConnectionConfirm'))) return;
    try {
      await connectionsAPI.remove(connectionId);
      setConnections(connections.filter(c => c.connection.id !== connectionId));
      setNetworkStats(prev => ({
        ...prev,
        totalConnections: Math.max(0, prev.totalConnections - 1)
      }));
      toast.success(t('network.connectionRemoved'));
    } catch (error) {
      console.error('Remove connection error:', error);
      toast.error(error.response?.data?.detail || t(t('toast.network_removeerror')) || 'Failed to remove connection');
    }
  };

  const handleMessage = (user) => {
    setMessageTarget(user);
    setMessageModalOpen(true);
  };

  const handleSendMessage = async () => {
    if (!messageText.trim()) return;
    setSendingMessage(true);
    try {
      // Create a feed post as a message to the user
      await feedAPI.create({
        content: `Message to ${messageTarget.full_name}: ${messageText}`,
        visibility: 'direct',
        target_user_id: messageTarget.id
      });
      toast.success(t('network.messageSent'));
      setMessageModalOpen(false);
      setMessageText('');
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.network_messageerror')) || 'Failed to send message');
    } finally {
      setSendingMessage(false);
    }
  };

  const handleConnectWithMessage = async (targetId, customMessage = '') => {
    try {
      await connectionsAPI.request({ 
        target_user_id: targetId,
        message: customMessage || `Hi! I'd like to connect with you on the Global Connections Network.`
      });
      setSuggestions(suggestions.filter(s => s.id !== targetId));
      setSearchResults(searchResults.map(u => 
        u.id === targetId ? { ...u, connectionSent: true } : u
      ));
      toast.success(t('network.connectionSentWithMessage'));
    } catch (error) {
      console.error('Connect with message error:', error);
      toast.error(error.response?.data?.detail || t(t('toast.network_connecterror')) || 'Failed to send connection request');
    }
  };

  // Memoize sorted and filtered connections
  const sortedConnections = useMemo(() => {
    let result = [...connections];
    
    if (filterSector) {
      result = result.filter(({ user }) => user.sector === filterSector);
    }
    
    if (sortBy === 'name') {
      result.sort((a, b) => a.user.full_name.localeCompare(b.user.full_name));
    } else if (sortBy === 'sector') {
      result.sort((a, b) => (a.user.sector || '').localeCompare(b.user.sector || ''));
    }
    // 'recent' keeps original order (most recently connected first)
    
    return result;
  }, [connections, filterSector, sortBy]);

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="network-page">
      <Navigation />
      
       <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        <div className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-3xl font-serif font-bold text-slate-900 tracking-tight">{t('network.title')}</h1>
              <p className="text-slate-600 mt-1">{t('network.subtitle')}</p>
            </div>
            {refreshing && (
              <div className="flex items-center gap-2 text-sm text-slate-500">
                <div className="w-4 h-4 border-2 border-slate-300 border-t-slate-600 rounded-full animate-spin"></div>
                <span>Refreshing...</span>
              </div>
            )}
          </div>
        </div>

        <Tabs defaultValue="connections" className="space-y-6">
          <TabsList className="bg-white border border-slate-200 flex-wrap">
            <TabsTrigger value="connections" data-testid="tab-connections">
              <Users size={16} className="mr-1.5" />
              {t('network.myConnections')} ({connections.length})
            </TabsTrigger>
            <TabsTrigger value="pending" data-testid="tab-pending">
              <Clock size={16} className="mr-1.5" />
              {t('network.pendingRequests')} ({pending.length})
            </TabsTrigger>
            <TabsTrigger value="collaborations" data-testid="tab-collaborations">
              <Article size={16} className="mr-1.5" />
              {t('network.collaborations')} {collaborationInvites.length > 0 && `(${collaborationInvites.length})`}
            </TabsTrigger>
            <TabsTrigger value="suggestions" data-testid="tab-suggestions">
              <Sparkle size={16} className="mr-1.5" />
              {t('network.suggestions')}
            </TabsTrigger>
            <TabsTrigger value="new-users" data-testid="tab-new-users">
              <UserPlus size={16} className="mr-1.5" />
              {t('network.newUsers') || 'New Users'} ({recentUsers.length})
            </TabsTrigger>
            <TabsTrigger value="search" data-testid="tab-search">
              <MagnifyingGlass size={16} className="mr-1.5" />
              {t('common.search')}
            </TabsTrigger>
          </TabsList>

          {/* Connections Tab */}
          <TabsContent value="connections">
            {/* Network Stats Banner */}
            <div className="gcn-card p-4 mb-6 bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-100">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-6">
                  <div className="text-center">
                    <p className="text-2xl font-bold text-blue-600">{networkStats.totalConnections}</p>
                    <p className="text-xs text-slate-500">{t('network.connections')}</p>
                  </div>
                  <div className="text-center">
                    <p className="text-2xl font-bold text-amber-600">{networkStats.pendingIncoming}</p>
                    <p className="text-xs text-slate-500">{t('network.pendingRequests')}</p>
                  </div>
                  <div className="text-center">
                    <p className="text-2xl font-bold text-green-600">{suggestions.length}</p>
                    <p className="text-xs text-slate-500">{t('network.suggestions')}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Select value={sortBy} onValueChange={setSortBy}>
                    <SelectTrigger className="w-32" data-testid="sort-connections">
                      <ArrowsDownUp size={16} className="mr-1" />
                      <SelectValue placeholder={t('network.sortBy')} />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="recent">{t('network.recent')}</SelectItem>
                      <SelectItem value="name">{t('network.name')}</SelectItem>
                      <SelectItem value="sector">{t('network.sector')}</SelectItem>
                    </SelectContent>
                  </Select>
                  <Select value={filterSector || 'all'} onValueChange={(v) => setFilterSector(v === 'all' ? '' : v)}>
                    <SelectTrigger className="w-36" data-testid="filter-sector">
                      <SelectValue placeholder={t('network.allSectors')} />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">{t('network.allSectors')}</SelectItem>
                      {sectorOptions.map(({ key, shortName }) => (
                        <SelectItem key={key} value={key}>{shortName}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </div>

            {loading ? (
              <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                {[1, 2, 3, 4, 5, 6].map(i => (
                  <div key={i} className="gcn-card p-4 animate-pulse">
                    <div className="flex items-center gap-3">
                      <div className="w-12 h-12 rounded-full bg-slate-200" />
                      <div className="flex-1">
                        <div className="h-4 bg-slate-200 rounded w-2/3 mb-2" />
                        <div className="h-3 bg-slate-100 rounded w-1/2" />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : connections.length === 0 ? (
              <div className="gcn-card p-12 text-center">
                <Users size={48} className="mx-auto text-slate-300" />
                <h3 className="mt-4 font-semibold text-slate-700">{t('network.noConnections')}</h3>
                <p className="text-sm text-slate-500 mt-1">
                  {t('network.noConnectionsDesc')}
                </p>
                <Button 
                  className="mt-4 btn-primary"
                  onClick={() => navigate('/feed')}
                >
                  {t('network.discoverLeaders')}
                </Button>
              </div>
            ) : (
              <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                {sortedConnections.map(({ connection, user: connUser }) => (
                  <div 
                    key={connection.id}
                    className="gcn-card p-4 hover:shadow-md transition-shadow"
                    data-testid={`connection-${connUser.id}`}
                  >
                    <div className="flex items-start gap-3">
                      <div 
                        className="cursor-pointer"
                        onClick={() => navigate(`/profile/${connUser.id}`)}
                      >
                        <UserAvatar user={connUser} showSectorRing size="large" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p 
                          className="font-medium text-slate-900 truncate cursor-pointer hover:text-[var(--gcn-brand-primary)]"
                          onClick={() => navigate(`/profile/${connUser.id}`)}
                        >
                          {connUser.full_name}
                        </p>
                        <p className="text-sm text-slate-500 truncate">{connUser.headline}</p>
                        <div className="flex items-center gap-2 mt-1">
                          <SectorBadge sector={connUser.sector} size="small" />
                          <TrustScoreBadge score={connUser.trust_score || 0} showScore={true} size="small" />
                        </div>
                        {connUser.location && (
                          <p className="text-xs text-slate-400 mt-1 flex items-center gap-1">
                            <MapPin size={12} />
                            {connUser.location}
                          </p>
                        )}
                      </div>
                    </div>
                    <div className="flex gap-2 mt-4">
                      <Button 
                        size="sm" 
                        variant="outline"
                        className="flex-1"
                        onClick={() => handleMessage(connUser)}
                      >
                        <ChatCircle size={16} className="mr-1" />
                        {t('network.message')}
                      </Button>
                      <Button 
                        size="sm" 
                        variant="ghost"
                        className="text-red-500 hover:text-red-600 hover:bg-red-50"
                        onClick={() => handleRemoveConnection(connection.id)}
                        data-testid={`remove-${connection.id}`}
                      >
                        <Trash size={16} />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>

          {/* Pending Tab */}
          <TabsContent value="pending">
            {pending.length === 0 ? (
              <div className="gcn-card p-12 text-center">
                <Clock size={48} className="mx-auto text-slate-300" />
                <h3 className="mt-4 font-semibold text-slate-700">{t('network.noPendingRequests')}</h3>
              </div>
            ) : (
              <div className="space-y-3">
                {pending.map((req) => (
                  <div 
                    key={req.id}
                    className="gcn-card p-4 flex items-center gap-4"
                    data-testid={`pending-${req.id}`}
                  >
                    <UserAvatar user={req.requester} showSectorRing />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-slate-900">{req.requester?.full_name}</p>
                      <p className="text-sm text-slate-500 truncate">{req.requester?.headline}</p>
                      {req.message && (
                        <p className="text-sm text-slate-600 mt-1 italic">"{req.message}"</p>
                      )}
                    </div>
                    <div className="flex gap-2">
                      <Button 
                        size="sm" 
                        className="btn-primary"
                        onClick={() => handleAccept(req.id)}
                        data-testid={`accept-${req.id}`}
                      >
                        <Check size={16} className="mr-1" />
                        {t('network.accept')}
                      </Button>
                      <Button 
                        variant="outline" 
                        size="sm"
                        onClick={() => handleDecline(req.id)}
                        data-testid={`decline-${req.id}`}
                      >
                        <X size={16} />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>

          {/* Collaboration Invites Tab */}
          <TabsContent value="collaborations">
            {collaborationInvites.length === 0 ? (
              <div className="gcn-card p-12 text-center">
                <Article size={48} className="mx-auto text-slate-300" />
                <h3 className="mt-4 font-semibold text-slate-700">{t('network.noCollaborationInvites')}</h3>
                <p className="text-sm text-slate-500 mt-1">
                  When someone invites you to co-author a solution, it will appear here
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {collaborationInvites.map((invite) => (
                  <div 
                    key={invite.id}
                    className="gcn-card p-4"
                    data-testid={`collab-invite-${invite.id}`}
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 bg-amber-100 rounded-lg flex items-center justify-center">
                        <Article size={24} className="text-amber-600" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm text-slate-500">
                          <span className="font-medium text-slate-900">{invite.inviter_name}</span> invited you to collaborate on
                        </p>
                        <p 
                          className="font-medium text-[var(--gcn-brand-primary)] cursor-pointer hover:underline truncate"
                          onClick={() => navigate(`/solutions/${invite.solution_id}`)}
                        >
                          {invite.solution_title}
                        </p>
                        {invite.message && (
                          <p className="text-sm text-slate-600 mt-1 italic">"{invite.message}"</p>
                        )}
                      </div>
                      <div className="flex gap-2">
                        <Button 
                          size="sm" 
                          className="btn-primary"
                          onClick={() => handleAcceptCollab(invite.id)}
                          data-testid={`accept-collab-${invite.id}`}
                        >
                          <Check size={16} className="mr-1" />
                          {t('network.accept')}
                        </Button>
                        <Button 
                          variant="outline" 
                          size="sm"
                          onClick={() => handleDeclineCollab(invite.id)}
                          data-testid={`decline-collab-${invite.id}`}
                        >
                          <X size={16} />
                        </Button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>

          {/* Suggestions Tab */}
          <TabsContent value="suggestions">
            {aiReasoning && (
              <div className="gcn-card p-4 mb-6 bg-amber-50 border-amber-200">
                <div className="flex items-start gap-3">
                  <Sparkle size={24} className="text-amber-600 mt-0.5" />
                  <div>
                    <h3 className="font-semibold text-amber-800 mb-1">AI Recommendation</h3>
                    <p className="text-sm text-amber-700">{aiReasoning}</p>
                  </div>
                </div>
              </div>
            )}
            
            {suggestions.length === 0 ? (
              <div className="gcn-card p-12 text-center">
                <Sparkle size={48} className="mx-auto text-slate-300" />
                <h3 className="mt-4 font-semibold text-slate-700">{t('network.noSuggestions')}</h3>
                <p className="text-sm text-slate-500 mt-1">
                  Check back later for AI-powered connection recommendations
                </p>
                <Button 
                  className="mt-4"
                  variant="outline"
                  onClick={() => setSearchQuery('')}
                >
                  Browse All Members
                </Button>
              </div>
            ) : (
              <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                {suggestions.map((suggestion) => (
                  <div 
                    key={suggestion.id}
                    className="gcn-card p-4 hover:shadow-md transition-shadow"
                    data-testid={`suggestion-${suggestion.id}`}
                  >
                    <div className="flex items-start gap-3">
                      <div 
                        className="cursor-pointer"
                        onClick={() => navigate(`/profile/${suggestion.id}`)}
                      >
                        <UserAvatar user={suggestion} showSectorRing size="large" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p 
                          className="font-medium text-slate-900 truncate cursor-pointer hover:text-[var(--gcn-brand-primary)]"
                          onClick={() => navigate(`/profile/${suggestion.id}`)}
                        >
                          {suggestion.full_name}
                        </p>
                        <p className="text-sm text-slate-500 truncate">{suggestion.headline}</p>
                        <div className="flex items-center gap-2 mt-2">
                          <SectorBadge sector={suggestion.sector} size="small" showName />
                        </div>
                        {suggestion.organization && (
                          <p className="text-xs text-slate-400 mt-1 flex items-center gap-1">
                            <Briefcase size={12} />
                            {suggestion.organization}
                          </p>
                        )}
                      </div>
                    </div>
                    <div className="flex gap-2 mt-4">
                      <Button 
                        className="flex-1 btn-primary"
                        onClick={() => handleConnect(suggestion.id)}
                        data-testid={`connect-suggestion-${suggestion.id}`}
                      >
                        <UserPlus size={16} className="mr-1.5" />
                        Connect
                      </Button>
                      <Button 
                        variant="outline"
                        size="sm"
                        onClick={() => {
                          const message = prompt('Enter a personal message (optional):');
                          handleConnectWithMessage(suggestion.id, message || '');
                        }}
                      >
                        <ChatCircle size={16} />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>

          {/* New Users Tab */}
          <TabsContent value="new-users">
            {loading ? (
              <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                {[1, 2, 3, 4, 5, 6].map(i => (
                  <div key={i} className="gcn-card p-4 animate-pulse">
                    <div className="flex items-center gap-3">
                      <div className="w-12 h-12 rounded-full bg-slate-200" />
                      <div className="flex-1">
                        <div className="h-4 bg-slate-200 rounded w-2/3 mb-2" />
                        <div className="h-3 bg-slate-100 rounded w-1/2" />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : recentUsers.length === 0 ? (
              <div className="gcn-card p-12 text-center">
                <Users size={48} className="mx-auto text-slate-300" />
                <h3 className="mt-4 font-semibold text-slate-700">{t('network.noNewUsers')}</h3>
                <p className="text-sm text-slate-500 mt-1">
                  Check back later for newly joined members
                </p>
              </div>
            ) : (
              <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                {recentUsers.map((newUser) => (
                  <div 
                    key={newUser.id}
                    className="gcn-card p-4"
                    data-testid={`new-user-${newUser.id}`}
                  >
                    <div className="flex items-start gap-3">
                      <div 
                        className="cursor-pointer"
                        onClick={() => navigate(`/profile/${newUser.id}`)}
                      >
                        <UserAvatar user={newUser} showSectorRing />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p 
                          className="font-medium text-slate-900 truncate cursor-pointer hover:text-[var(--gcn-brand-primary)]"
                          onClick={() => navigate(`/profile/${newUser.id}`)}
                        >
                          {newUser.full_name}
                        </p>
                        <p className="text-sm text-slate-500 truncate">{newUser.headline}</p>
                        <div className="flex items-center gap-2 mt-2">
                          <SectorBadge sector={newUser.sector} size="small" showName />
                        </div>
                        {newUser.created_at && (
                          <p className="text-xs text-slate-400 mt-1">
                            {t('network.joined')} {new Date(newUser.created_at).toLocaleDateString()}
                          </p>
                        )}
                      </div>
                    </div>
                    <Button 
                      className="w-full mt-4 btn-primary"
                      onClick={() => handleConnect(newUser.id)}
                      data-testid={`connect-new-user-${newUser.id}`}
                    >
                      <UserPlus size={16} className="mr-1.5" />
                      Connect
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>

          {/* Search Tab */}
          <TabsContent value="search">
            <div className="gcn-card p-4 mb-6">
              <div className="flex flex-col sm:flex-row gap-4">
                <div className="flex-1 relative">
                  <MagnifyingGlass size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                  <Input
                    placeholder={t('network.searchPlaceholder')}
                    className="pl-10"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                    data-testid="network-search-input"
                  />
                </div>
                
                <Select value={searchSector || "all"} onValueChange={(v) => setSearchSector(v === "all" ? "" : v)}>
                  <SelectTrigger className="w-40" data-testid="network-sector-filter">
                    <SelectValue placeholder={t('network.allSectors')} />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">{t('network.allSectors')}</SelectItem>
                    {sectorOptions.map(({ key, shortName }) => (
                      <SelectItem key={key} value={key}>{shortName}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                
                <Select value={searchRegion || "all"} onValueChange={(v) => setSearchRegion(v === "all" ? "" : v)}>
                  <SelectTrigger className="w-44" data-testid="network-region-filter">
                    <MapPin size={16} className="mr-1" />
                    <SelectValue placeholder={t('network.allRegions') || 'All Regions'} />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">{t('network.allRegions') || 'All Regions'}</SelectItem>
                    {regionOptions.map(({ key, name }) => (
                      <SelectItem key={key} value={key}>{name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                
                <Button 
                  onClick={handleSearch}
                  disabled={searching}
                  className="btn-primary"
                  data-testid="network-search-btn"
                >
                  {searching ? 'Searching...' : 'Search'}
                </Button>
              </div>
              <div className="flex flex-wrap gap-2 mt-3">
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={() => {
                    setSearchQuery('');
                    setSearchSector('');
                    setSearchRegion('');
                  }}
                >
                  <ArrowClockwise size={16} className="mr-1" />
                  Clear
                </Button>
                <Button 
                  variant="ghost" 
                  size="sm"
                  onClick={() => {
                    // Quick filters
                    setSearchSector('A');
                    setSearchRegion('');
                    setSearchQuery('');
                  }}
                >
                  <TrendUp size={16} className="mr-1" />
                  Trending
                </Button>
              </div>
            </div>

            {filteredSearchResults.length > 0 ? (
              <div className="space-y-4">
                <p className="text-sm text-slate-500">{t('network.foundResults', { count: searchTotal })}</p>
                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {filteredSearchResults.map((result) => (
                    <div 
                      key={result.id}
                      className="gcn-card p-4 hover:shadow-md transition-shadow"
                      data-testid={`search-result-${result.id}`}
                    >
                      <div className="flex items-start gap-3">
                        <div 
                          className="cursor-pointer"
                          onClick={() => navigate(`/profile/${result.id}`)}
                        >
                          <UserAvatar user={result} showSectorRing size="large" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p 
                            className="font-medium text-slate-900 truncate cursor-pointer hover:text-[var(--gcn-brand-primary)]"
                            onClick={() => navigate(`/profile/${result.id}`)}
                          >
                            {result.full_name}
                          </p>
                          <p className="text-sm text-slate-500 truncate">{result.headline}</p>
                          <div className="flex items-center gap-2 mt-2">
                            <SectorBadge sector={result.sector} size="small" />
                            {result.connections_count && (
                              <span className="text-xs text-slate-400 flex items-center gap-1">
                                <Users size={12} />
                                {result.connections_count} connections
                              </span>
                            )}
                          </div>
                          {result.location && (
                            <p className="text-xs text-slate-400 mt-1 flex items-center gap-1">
                              <MapPin size={12} />
                              {result.location}
                            </p>
                          )}
                        </div>
                      </div>
                      <div className="flex gap-2 mt-4">
                        <Button 
                          className="flex-1"
                          variant={result.connectionSent ? 'outline' : 'default'}
                          disabled={result.connectionSent}
                          onClick={() => {
                            if (!result.connectionSent) {
                              const message = prompt('Add a personal message (optional):');
                              handleConnectWithMessage(result.id, message || '');
                            }
                          }}
                        >
                          {result.connectionSent ? (
                            <>
                              <Check size={16} className="mr-1.5" />
                              Request Sent
                            </>
                          ) : (
                            <>
                              <UserPlus size={16} className="mr-1.5" />
                              Connect
                            </>
                          )}
                        </Button>
                        <Button 
                          variant="outline"
                          size="sm"
                          onClick={() => handleMessage(result)}
                        >
                          <ChatCircle size={16} />
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
                
                {/* Search Pagination */}
                {searchTotalPages > 1 && (
                  <div className="flex items-center justify-center gap-2 mt-6">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={searchPage === 1}
                      onClick={() => setSearchPage(p => Math.max(1, p - 1))}
                    >
                      Previous
                    </Button>
                    <span className="text-sm text-slate-600">
                      Page {searchPage} of {searchTotalPages}
                    </span>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={searchPage >= searchTotalPages}
                      onClick={() => setSearchPage(p => p + 1)}
                    >
                      Next
                    </Button>
                  </div>
                )}
              </div>
            ) : searchQuery || searchSector ? (
              <div className="gcn-card p-12 text-center">
                <MagnifyingGlass size={48} className="mx-auto text-slate-300" />
                <h3 className="mt-4 font-semibold text-slate-700">{t('network.noResults')}</h3>
                <p className="text-sm text-slate-500 mt-1">Try adjusting your search criteria</p>
                <div className="mt-4 flex justify-center gap-2">
                  <Button variant="outline" onClick={() => { setSearchQuery(''); setSearchSector(''); }}>
                    <X size={16} className="mr-2" />
                    Clear Filters
                  </Button>
                  <Button variant="outline" onClick={() => navigate('/feed')}>
                    <Article size={16} className="mr-2" />
                    Explore Feed
                  </Button>
                </div>
              </div>
            ) : (
              <div className="gcn-card p-12 text-center">
                <MagnifyingGlass size={48} className="mx-auto text-slate-300" />
                <h3 className="mt-4 font-semibold text-slate-700">{t('network.searchForLeaders')}</h3>
                <p className="text-sm text-slate-500 mt-1">Find connections by name or sector</p>
                <div className="mt-4">
                  <p className="text-sm text-slate-400 mb-2">Popular sectors:</p>
                  <div className="flex flex-wrap justify-center gap-2">
                    {sectorOptions.slice(0, 4).map(({ key, shortName }) => (
                      <Button 
                        key={key}
                        variant="outline" 
                        size="sm"
                        onClick={() => { setSearchSector(key); handleSearch(); }}
                      >
                        {shortName}
                      </Button>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </TabsContent>

          {/* Message Modal */}
          {messageModalOpen && (
            <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
              <div className="gcn-card p-6 w-full max-w-md mx-4">
                <h3 className="text-lg font-semibold mb-4">
                  Send Message to {messageTarget?.full_name}
                </h3>
                <textarea
                  className="w-full border rounded-lg p-3 min-h-[120px]"
                  placeholder="Write your message..."
                  value={messageText}
                  onChange={(e) => setMessageText(e.target.value)}
                />
                <div className="flex justify-end gap-2 mt-4">
                  <Button 
                    variant="outline"
                    onClick={() => { setMessageModalOpen(false); setMessageText(''); }}
                  >
                    Cancel
                  </Button>
                  <Button 
                    className="btn-primary"
                    onClick={handleSendMessage}
                    disabled={sendingMessage || !messageText.trim()}
                  >
                    {sendingMessage ? 'Sending...' : 'Send Message'}
                  </Button>
                </div>
              </div>
            </div>
          )}
        </Tabs>
      </main>
    </div>
  );
};

export default NetworkPage;
