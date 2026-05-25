import React, { useState, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { useParams, useNavigate } from 'react-router-dom';
import { formatRelativeTime, formatDate } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { AIToolsPanel } from '../common/CouncilRoomAITools';
import { ResourceLibrary, CommitmentTracker } from '../common/CouncilRoomCollaboration';
import { MeetingScheduler } from '../common/MeetingScheduler';
import { MentionInput } from '../common/MentionInput';
import { RoomDigestConfig } from '../common/RoomDigestConfig';
import { DigestAnalytics } from '../common/DigestAnalytics';
import { ImpactReportPanel } from '../common/ImpactReportPanel';
import { MessageBubble, DecisionsView, ImpactMetricsView, MembersView, CreateDecisionDialog, EnhancedActionPlan, DiscussionThreads, BrainstormBoard, AnalyticsDashboard, SubgroupManager, TeamManager } from '../common/council-room';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { Label } from '../ui/label';
import { Progress } from '../ui/progress';
import { Badge } from '../ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { toast } from 'sonner';
import { useAuth } from '../../context/AuthContext';
import { useRealTime } from '../../context/WebSocketContext';
import { useEncryption } from '../../context/EncryptionContext';
import api from '../../lib/api';
import {
  ArrowLeft,
  UsersThree,
  PaperPlaneTilt,
  Target,
  Users,
  Clock,
  Plus,
  Check,
  Lock,
  LockOpen,
  ShieldCheck,
  ChatCircle,
  WifiHigh,
  WifiSlash,
  Crown,
  UserCircleGear,
  Lightbulb,
  HandPalm,
  Eye,
  CheckCircle,
  Circle,
  CaretRight,
  Lightning,
  ChartBar,
  Link,
  Scales,
  ThumbsUp,
  ThumbsDown,
  Minus,
  ArrowsClockwise,
  FolderOpen,
  Handshake,
  Brain,
  Calendar,
  VideoCamera,
  Sword,
  Flag
} from '@phosphor-icons/react';

const CouncilRoomDetailPage = () => {
  const { t } = useTranslation();
  const { roomId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { isConnected, connectionStatus, subscribeWarRoom, unsubscribeWarRoom } = useRealTime();
  const { encrypt, decryptMessages, setRoomKey } = useEncryption();
  
  const [room, setRoom] = useState(null);
  const [decryptedMessages, setDecryptedMessages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('');
  const [sending, setSending] = useState(false);
  const [encryptionEnabled, setEncryptionEnabled] = useState(true);
  const [activeTab, setActiveTab] = useState('chat');
  const [decisionDialogOpen, setDecisionDialogOpen] = useState(false);
  const [metricsDialogOpen, setMetricsDialogOpen] = useState(false);
  const [linkDialogOpen, setLinkDialogOpen] = useState(false);
  const [inviteDialogOpen, setInviteDialogOpen] = useState(false);
  const [invites, setInvites] = useState([]);
  const [creatingInvite, setCreatingInvite] = useState(false);
  const messagesEndRef = useRef(null);

  const currentMember = room?.members?.find(m => m.user_id === user?.id);
  const isLeader = currentMember?.role === 'leader';
  const isFacilitator = currentMember?.role === 'facilitator';
  const canManage = isLeader || isFacilitator;

  useEffect(() => {
    fetchRoomData();
  }, [roomId]);

  useEffect(() => {
    if (roomId && isConnected) {
      subscribeWarRoom(roomId);
      return () => unsubscribeWarRoom(roomId);
    }
  }, [roomId, isConnected]);

  useEffect(() => {
    const handleNewMessage = async (event) => {
      const { room_id, data } = event.detail;
      if (room_id === roomId && data) {
        setRoom(prev => prev ? {
          ...prev,
          messages: [...(prev.messages || []), data]
        } : prev);
        const decrypted = await decryptMessages(roomId, [data]);
        setDecryptedMessages(prev => [...prev, ...decrypted]);
      }
    };
    window.addEventListener('ws:war_room_message', handleNewMessage);
    window.addEventListener('ws:council_room_message', handleNewMessage);
    return () => {
      window.removeEventListener('ws:war_room_message', handleNewMessage);
      window.removeEventListener('ws:council_room_message', handleNewMessage);
    };
  }, [roomId, decryptMessages]);

  useEffect(() => {
    scrollToBottom();
  }, [decryptedMessages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const fetchRoomData = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}`);
      const roomData = response.data;
      setRoom(roomData);
      
      if (roomData.encryption_key) {
        setRoomKey(roomId, roomData.encryption_key);
        const decrypted = await decryptMessages(roomId, roomData.messages || []);
        setDecryptedMessages(decrypted);
      } else {
        setDecryptedMessages(roomData.messages || []);
      }
    } catch (error) {
      console.error('Failed to fetch room:', error);
      toast.error(t('toast.failed_to_load_council_room'));
    } finally {
      setLoading(false);
    }
  };

  const fetchInvites = async () => {
    if (!canManage) return;
    try {
      const response = await api.get(`/council-rooms/${roomId}/invites`);
      setInvites(response.data.invites || []);
    } catch (error) {
      console.error('Failed to fetch invites:', error);
    }
  };

  const handleCreateInvite = async () => {
    setCreatingInvite(true);
    try {
      const expiresInHours = 72; // Default 72 hours
      const response = await api.post(`/council-rooms/${roomId}/invite`, {
        expires_in_hours: expiresInHours,
        default_role: 'contributor'
      });
      toast.success(t('toast.invite_link_created'));
      setInvites([...invites, response.data]);
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_create_invite'));
    } finally {
      setCreatingInvite(false);
    }
  };

  const handleRevokeInvite = async (inviteCode) => {
    try {
      await api.delete(`/council-rooms/${roomId}/invites/${inviteCode}`);
      toast.success(t('toast.invite_revoked'));
      fetchInvites();
    } catch (error) {
      toast.error(t('toast.failed_to_revoke_invite'));
    }
  };

  const handleSendMessage = async () => {
    if (!message.trim()) return;
    
    setSending(true);
    try {
      // Token is in httpOnly cookie, WebSocket uses cookie-based auth
      let content = message;
      let encrypted = false;
      
      if (encryptionEnabled && room?.encryption_key) {
        content = await encrypt(message, room.encryption_key);
        encrypted = true;
      }
      
      const response = await api.post(`/council-rooms/${roomId}/messages`, { content, encrypted });
      const newMessage = {
        ...response.data.message,
        content: message,
        user_name: user?.full_name
      };
      
      setDecryptedMessages(prev => [...prev, newMessage]);
      setMessage('');
    } catch (error) {
      toast.error(t('toast.failed_to_send_message'));
    } finally {
      setSending(false);
    }
  };

  const handleTaskToggle = async (phaseIndex, taskId, completed) => {
    try {
      await api.patch(`/council-rooms/${roomId}/action-plan/tasks/${taskId}`, { completed });
      
      // Update local state
      setRoom(prev => {
        const newRoom = { ...prev };
        const task = newRoom.action_plan.phases[phaseIndex].tasks.find(t => t.id === taskId);
        if (task) task.completed = completed;
        return newRoom;
      });
      
      toast.success(completed ? t('toast.task_completed') : t('toast.task_uncompleted'));
    } catch (error) {
      toast.error(t('toast.failed_to_update_task'));
    }
  };

  const handleVote = async (decisionId, choice) => {
    try {
      await api.post(`/council-rooms/${roomId}/decisions/${decisionId}/vote`, { choice });
      
      toast.success(t('toast.vote_recorded'));
      fetchRoomData();
    } catch (error) {
      toast.error(t('toast.failed_to_vote'));
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--gcn-bg-base)]">
        <Navigation />
        <div className="flex items-center justify-center py-20">
          <div className="animate-spin w-8 h-8 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full"></div>
        </div>
      </div>
    );
  }

  if (!room) {
    return (
      <div className="min-h-screen bg-[var(--gcn-bg-base)]">
        <Navigation />
        <div className="text-center py-20">
          <p className="text-slate-500">{t('councilRooms.notFound')}</p>
          <Button onClick={() => navigate('/council-rooms')} className="mt-4">
            <ArrowLeft size={18} className="mr-2" />
            Back to Council Rooms
          </Button>
        </div>
      </div>
    );
  }

  // Calculate progress
  const totalTasks = room.action_plan?.phases?.reduce((sum, phase) => sum + (phase.tasks?.length || 0), 0) || 0;
  const completedTasks = room.action_plan?.phases?.reduce((sum, phase) => 
    sum + (phase.tasks?.filter(t => t.completed)?.length || 0), 0) || 0;
  const progress = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0;

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="council-room-detail">
      <Navigation />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6">
        {/* Header */}
        <div className="mb-6">
          <button 
            onClick={() => navigate('/council-rooms')}
            className="flex items-center gap-2 text-slate-600 hover:text-[var(--gcn-brand-primary)] mb-3"
          >
            <ArrowLeft size={18} />
            <span className="text-sm">{t('councilRooms.backToCouncilRooms')}</span>
          </button>
          
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="flex items-start gap-4">
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
                room.room_type === 'crisis' 
                  ? 'bg-red-600 animate-pulse' 
                  : 'bg-[var(--gcn-brand-primary)]'
              }`}>
                {room.room_type === 'crisis' 
                  ? <Sword size={24} className="text-white" />
                  : <UsersThree size={24} className="text-white" />
                }
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-2xl font-serif font-bold text-slate-900 dark:text-white">{room.title}</h1>
                  {room.room_type === 'crisis' && room.urgency && (
                    <Badge className={
                      room.urgency === 'critical' ? 'bg-red-600 text-white animate-pulse' :
                      room.urgency === 'high' ? 'bg-red-100 text-red-700' :
                      'bg-amber-100 text-amber-700'
                    }>
                      {room.urgency.toUpperCase()}
                    </Badge>
                  )}
                </div>
                <div className="flex items-center gap-3 mt-1">
                  <Badge className={room.status === 'active' ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400' : 'bg-slate-100 dark:bg-slate-700 dark:text-slate-300'}>
                    {room.status}
                  </Badge>
                  {room.room_type === 'crisis' && (
                    <Badge className="bg-red-50 text-red-600 border border-red-200 dark:bg-red-900/30 dark:text-red-400 dark:border-red-800">
                      <Sword size={12} className="mr-1" /> Crisis Response
                    </Badge>
                  )}
                  <span className="text-sm text-slate-500 dark:text-slate-400 flex items-center gap-1">
                    <Users size={14} /> {room.members?.length || 0} {t('councilRooms.tabs.members')}
                  </span>
                  {room.action_plan?.template_name && (
                    <span className="text-sm text-slate-500 dark:text-slate-400">
                      {room.action_plan.template_name}
                    </span>
                  )}
                </div>
              </div>
            </div>
            
            {/* Connection Status & Encryption */}
            <div className="flex items-center gap-3">
              <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm ${
                isConnected ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700'
              }`}>
                {isConnected ? <WifiHigh size={16} /> : <WifiSlash size={16} />}
                {connectionStatus?.label || 'Connecting...'}
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setEncryptionEnabled(!encryptionEnabled)}
                className={encryptionEnabled ? 'text-green-600' : 'text-slate-400'}
              >
                {encryptionEnabled ? <Lock size={18} /> : <LockOpen size={18} />}
              </Button>
              {canManage && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => { fetchInvites(); setInviteDialogOpen(true); }}
                  className="text-slate-600"
                  title={t('councilRooms.invite.title')}
                >
                  <UserCircleGear size={18} />
                </Button>
              )}
            </div>
          </div>
          
          {/* Progress Bar */}
          {totalTasks > 0 && (
            <div className="mt-4 bg-white dark:bg-slate-800 rounded-lg p-4 border border-slate-200 dark:border-slate-700">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-medium text-slate-700 dark:text-slate-300">{t('councilRooms.overallProgress')}</span>
                <span className="text-sm text-slate-500 dark:text-slate-400">{completedTasks}/{totalTasks} tasks • {progress}%</span>
              </div>
              <div className="h-2 bg-slate-100 dark:bg-slate-700 rounded-full overflow-hidden">
                <div 
                  className="h-full bg-gradient-to-r from-[var(--gcn-brand-primary)] to-[var(--gcn-gold-accent)] rounded-full transition-all"
                  style={{ width: `${progress}%` }}
                />
              </div>
            </div>
          )}
        </div>

        {/* Main Content - Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-3">
          {/* Tab Navigation - Merged Categories */}
          <TabsList className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 p-1.5 flex flex-wrap gap-1 h-auto w-full justify-start">
            {/* Communication */}
            <TabsTrigger value="chat" data-testid="tab-communication" className="flex items-center justify-center gap-1.5 text-xs md:text-sm py-2 px-3 rounded-md">
              <ChatCircle size={16} /> <span className="hidden sm:inline">{t('councilRooms.tabs.discussion')}</span></TabsTrigger>
            <TabsTrigger value="brainstorm" data-testid="tab-brainstorm" className="flex items-center justify-center gap-1.5 text-xs md:text-sm py-2 px-3 rounded-md">
              <Lightbulb size={16} /> <span className="hidden sm:inline">{t('councilRooms.brainstorm.title')}</span></TabsTrigger>
            <TabsTrigger value="decisions" data-testid="tab-decisions" className="flex items-center justify-center gap-1.5 text-xs md:text-sm py-2 px-3 rounded-md">
              <Scales size={16} /> <span className="hidden sm:inline">{t('councilRooms.tabs.decisions')}</span></TabsTrigger>
            {/* Planning - Merged */}
            <TabsTrigger value="action-plan" data-testid="tab-planning" className="flex items-center justify-center gap-1.5 text-xs md:text-sm py-2 px-3 rounded-md">
              <Target size={16} /> <span className="hidden md:inline">{t('councilRooms.tabs.actionPlan')}</span></TabsTrigger>
            {/* Collaboration */}
            <TabsTrigger value="meetings" data-testid="tab-meetings" className="flex items-center justify-center gap-1.5 text-xs md:text-sm py-2 px-3 rounded-md">
              <VideoCamera size={16} /> <span className="hidden md:inline">{t('councilRooms.tabs.meetings')}</span></TabsTrigger>
            <TabsTrigger value="resources" data-testid="tab-resources" className="flex items-center justify-center gap-1.5 text-xs md:text-sm py-2 px-3 rounded-md">
              <FolderOpen size={16} /> <span className="hidden lg:inline">{t('councilRooms.tabs.resources')}</span></TabsTrigger>
            <TabsTrigger value="commitments" data-testid="tab-commitments" className="flex items-center justify-center gap-1.5 text-xs md:text-sm py-2 px-3 rounded-md">
              <Handshake size={16} /> <span className="hidden lg:inline">{t('councilRooms.tabs.commitments')}</span></TabsTrigger>
            {/* Analytics - Merged */}
            <TabsTrigger value="analytics" data-testid="tab-analytics" className="flex items-center justify-center gap-1.5 text-xs md:text-sm py-2 px-3 rounded-md">
              <ChartBar size={16} /> <span className="hidden md:inline">{t('councilRooms.analytics.title')}</span></TabsTrigger>
            {/* Members & Groups - Merged */}
            <TabsTrigger value="members" data-testid="tab-members" className="flex items-center justify-center gap-1.5 text-xs md:text-sm py-2 px-3 rounded-md">
              <Users size={16} /> <span className="hidden sm:inline">{t('councilRooms.tabs.members')}</span></TabsTrigger>
          </TabsList>

          {/* AI Tools Panel */}
          <div className="mb-4">
            <AIToolsPanel roomId={roomId} />
          </div>

          {/* Communication Tab - Merged Chat + Discussions */}
          <TabsContent value="chat" data-testid="tab-communication" className="mt-0">
            <div className="grid lg:grid-cols-4 gap-4">
              {/* Messages */}
              <div className="lg:col-span-3 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 flex flex-col h-[600px]">
                <div className="border-b border-slate-100 dark:border-slate-700 px-4 py-3">
                  <h3 className="font-semibold text-slate-900 dark:text-white">{t('councilRooms.chat')}</h3>
                </div>
                <div className="flex-1 overflow-y-auto p-4 space-y-4">
                  {decryptedMessages.length === 0 ? (
                    <div className="text-center py-12 text-slate-400">
                      <ChatCircle size={48} className="mx-auto mb-2 opacity-50" />
                      <p>{t('councilRooms.noMessages')}</p>
                    </div>
                  ) : (
                    decryptedMessages.map((msg, i) => (
                      <MessageBubble 
                        key={msg.id || i} 
                        message={msg} 
                        isOwn={msg.user_id === user?.id}
                        room={room}
                        currentUserId={user?.id}
                      />
                    ))
                  )}
                  <div ref={messagesEndRef} />
                </div>
                
                {/* Message Input */}
                <div className="p-4 border-t border-slate-100">
                  <div className="flex gap-2">
                    <MentionInput
                      roomId={roomId}
                      value={message}
                      onChange={setMessage}
                      onSubmit={handleSendMessage}
                      placeholder={t('councilRooms.typePlaceholder')}
                      disabled={sending}
                      className="flex-1"
                    />
                    <Button onClick={handleSendMessage} disabled={sending || !message.trim()} className="btn-primary" aria-label="Send message" data-testid="chat-send-button">
                      <PaperPlaneTilt size={20} />
                    </Button>
                  </div>
                  {encryptionEnabled && (
                    <p className="text-xs text-green-600 mt-1 flex items-center gap-1">
                      <ShieldCheck size={12} /> {t('councilRooms.e2eEncrypted')}
                    </p>
                  )}
                </div>
              </div>
              
              {/* Linked Chambers Sidebar */}
              <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                    <Link size={18} /> {t('councilRooms.linkedChambers')}
                  </h3>
                  {isLeader && (
                    <Button size="sm" variant="ghost" onClick={() => setLinkDialogOpen(true)}>
                      <Plus size={16} />
                    </Button>
                  )}
                </div>
                
                {room.linked_chambers?.length > 0 ? (
                  <div className="space-y-2">
                    {room.linked_chambers.map((link) => (
                      <div 
                        key={link.room_id}
                        onClick={() => navigate(`/council-rooms/${link.room_id}`)}
                        className="p-3 bg-slate-50 rounded-lg hover:bg-slate-100 cursor-pointer transition-colors"
                      >
                        <p className="text-sm font-medium text-slate-700">{link.room_title}</p>
                        <p className="text-xs text-slate-500 capitalize">{link.link_type}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-slate-400 text-center py-4">
                    {t('councilRooms.noLinkedChambers')}
                  </p>
                )}
              </div>
            </div>
          </TabsContent>

          {/* Action Plan Tab - Merged Action Plan + Milestones */}
          <TabsContent value="action-plan" className="mt-0">
            <div className="space-y-6">
              {/* Action Plan Section */}
              <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
                <h3 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                  <Target size={18} /> Action Plan
                </h3>
                <EnhancedActionPlan 
                  roomId={roomId}
                  actionPlan={room.action_plan} 
                  onTaskToggle={handleTaskToggle}
                  canEdit={canManage}
                  members={room.members_details}
                />
              </div>

              {/* Milestones Section */}
              <MilestonesView roomId={roomId} canManage={canManage} members={room.members_details || []} />
            </div>
          </TabsContent>

          {/* Brainstorm Tab */}
          <TabsContent value="brainstorm" className="mt-0">
            <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
              <h3 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                <Lightbulb size={18} /> Brainstorming
              </h3>
              <BrainstormBoard 
                roomId={roomId}
                canManage={canManage}
              />
            </div>
          </TabsContent>

          {/* Analytics Tab - Merged Analytics + Impact */}
          <TabsContent value="analytics" className="mt-0">
            <div className="space-y-6">
              {/* Analytics Dashboard Section */}
              <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
                <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
                  <ChartBar size={18} /> {t('councilRooms.analytics.title')}
                </h3>
                <AnalyticsDashboard 
                  roomId={roomId}
                  canManage={canManage}
                />
              </div>
              
              {/* Impact Metrics Section */}
              <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
                <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
                  <ChartBar size={18} /> {t('councilRooms.impactMetrics')}
                </h3>
                <ImpactMetricsView 
                  metrics={room.impact_metrics}
                  canEdit={canManage}
                  onEdit={() => setMetricsDialogOpen(true)}
                />
              </div>
            </div>
          </TabsContent>

          {/* Decisions Tab */}
          <TabsContent value="decisions" className="mt-0">
            <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
              <h3 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                <Scales size={18} /> Decisions
              </h3>
              <DecisionsView 
                decisions={room.decisions || []}
                onVote={handleVote}
                canCreate={canManage}
                onCreateNew={() => setDecisionDialogOpen(true)}
                currentUserId={user?.id}
              />
            </div>
          </TabsContent>

          {/* Resources Tab */}
          <TabsContent value="resources" className="mt-0">
            <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
              <h3 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                <FolderOpen size={18} /> Resources
              </h3>
              <ResourceLibrary 
                roomId={roomId}
                canManage={canManage}
              />
            </div>
          </TabsContent>

          {/* Commitments Tab */}
          <TabsContent value="commitments" className="mt-0">
            <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
              <h3 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                <Handshake size={18} /> Commitments
              </h3>
              <CommitmentTracker 
                roomId={roomId}
                members={room.members_details}
                currentUserId={user?.id}
                canManage={canManage}
              />
            </div>
          </TabsContent>

          {/* Meetings Tab */}
          <TabsContent value="meetings" className="mt-0">
            <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
              <h3 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                <VideoCamera size={18} /> Meetings
              </h3>
              <MeetingScheduler 
                roomId={roomId}
                canSchedule={canManage}
                currentUserId={user?.id}
              />
            </div>
          </TabsContent>

          {/* Members Tab - Merged Members + Subgroups + Teams */}
          <TabsContent value="members" className="mt-0">
            <div className="space-y-6">
              {/* Members Section */}
              <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
                <h3 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                  <Users size={18} /> {t('councilRooms.tabs.members')}
                </h3>
                <MembersView 
                  members={room.members}
                  memberDetails={room.members_details}
                  isLeader={isLeader}
                  roomId={roomId}
                  onUpdate={fetchRoomData}
                />
              </div>
              
              {/* Subgroups Section */}
              <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
                <h3 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                  <Users size={18} /> {t('councilRooms.subgroups.title')}
                </h3>
                <SubgroupManager 
                  roomId={roomId}
                  roomMembers={room.members_details || []}
                  canManage={canManage}
                />
              </div>
              
              {/* Teams Section */}
              <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
                <h3 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                  <UsersThree size={18} /> {t('councilRooms.teams.title')}
                </h3>
                <TeamManager 
                  roomId={roomId}
                  roomMembers={room.members_details || []}
                  canManage={canManage}
                />
              </div>
              
              {/* Digest Configuration */}
              <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-4">
                <h3 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                  <ChartBar size={18} /> {t('digest.title')}
                </h3>
                <RoomDigestConfig 
                  roomId={roomId}
                  isLeader={isLeader || canManage}
                />

                {/* Digest Analytics - Leaders only */}
                {(isLeader || canManage) && (
                  <div className="mt-4">
                    <DigestAnalytics 
                      roomId={roomId}
                      isLeader={isLeader || canManage}
                    />
                  </div>
                )}

                {/* Impact Reports */}
                <div className="mt-4">
                  <ImpactReportPanel 
                    roomId={roomId}
                    isLeader={isLeader || canManage}
                  />
                </div>
              </div>
            </div>
          </TabsContent>

        </Tabs>

        {/* Decision Dialog */}
        <CreateDecisionDialog 
          open={decisionDialogOpen}
          onOpenChange={setDecisionDialogOpen}
          roomId={roomId}
          onSuccess={fetchRoomData}
        />

        {/* Invite Dialog */}
        <Dialog open={inviteDialogOpen} onOpenChange={setInviteDialogOpen}>
          <DialogContent className="max-w-md">
            <DialogHeader>
              <DialogTitle>{t('councilRooms.invite.title') || 'Invite Members'}</DialogTitle>
            </DialogHeader>
            <div className="space-y-4">
              <Button 
                onClick={handleCreateInvite} 
                disabled={creatingInvite}
                className="w-full btn-primary"
              >
                {creatingInvite ? t('common.saving') : t('councilRooms.invite.generateLink')}
              </Button>
              
              {invites.length > 0 && (
                <div className="space-y-2 mt-4">
                  <h4 className="text-sm font-medium text-slate-700">{t('councilRooms.activeInvites')}</h4>
                  {invites.map((invite, idx) => (
                    <div key={idx} className="p-3 bg-slate-50 rounded-lg">
                      <div className="flex items-center justify-between mb-2">
                        <span className={`text-xs px-2 py-0.5 rounded ${
                          invite.status === 'active' ? 'bg-green-100 text-green-700' : 
                          invite.status === 'expired' ? 'bg-red-100 text-red-700' : 'bg-slate-200 text-slate-600'
                        }`}>
                          {invite.status || 'active'}
                        </span>
                        {invite.status === 'active' && (
                          <Button 
                            size="sm" 
                            variant="ghost" 
                            onClick={() => handleRevokeInvite(invite.invite_code)}
                            className="text-red-500 h-6"
                          >
                            Revoke
                          </Button>
                        )}
                      </div>
                      <p className="text-xs text-slate-500 mb-1">
                        Expires: {new Date(invite.expires_at).toLocaleString()}
                      </p>
                      <p className="text-xs text-slate-500">
                        Role: {invite.default_role} • Uses: {invite.uses}{invite.max_uses ? `/${invite.max_uses}` : ''}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
};

export default CouncilRoomDetailPage;


const MilestonesView = ({ roomId, canManage, members }) => {
  const { t } = useTranslation();
  const [milestones, setMilestones] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ title: '', description: '', assigned_to: '', due_date: '' });
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    fetchMilestones();
  }, [roomId]);

  const fetchMilestones = async () => {
    try {
      const res = await api.get(`/council-rooms/${roomId}/milestones`);
      setMilestones(res.data.milestones || []);
    } catch (e) { /* silent */ }
    setLoading(false);
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!form.title.trim()) return;
    setCreating(true);
    try {
      await api.post(`/council-rooms/${roomId}/milestones`, form);
      toast.success(t('toast.milestone_created'));
      setShowCreate(false);
      setForm({ title: '', description: '', assigned_to: '', due_date: '' });
      fetchMilestones();
    } catch (err) {
      toast.error(t('toast.failed_to_create_milestone'));
    }
    setCreating(false);
  };

  const handleStatusChange = async (milestoneId, newStatus) => {
    try {
      await api.patch(`/council-rooms/${roomId}/milestones/${milestoneId}`, { status: newStatus });
      toast.success(newStatus === t('toast.completed') ? t('toast.milestone_completed_25_points') : t('toast.milestone_updated'));
      fetchMilestones();
    } catch (err) {
      toast.error(t('toast.failed_to_update_milestone'));
    }
  };

  const getStatusStyle = (status) => {
    switch (status) {
      case 'completed': return 'bg-green-100 text-green-700 border-green-200';
      case 'in_progress': return 'bg-blue-100 text-blue-700 border-blue-200';
      case 'overdue': return 'bg-red-100 text-red-700 border-red-200';
      default: return 'bg-slate-100 text-slate-600 border-slate-200';
    }
  };

  const isOverdue = (due) => due && new Date(due) < new Date();

  if (loading) return <div className="text-center py-12"><div className="animate-spin w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full mx-auto" /></div>;

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6" data-testid="milestones-view">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <Flag size={22} className="text-amber-600" />
          <h3 className="text-lg font-semibold text-slate-900 dark:text-white">{t('councilRooms.analytics.milestonesAchieved')}</h3>
          <Badge className="bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-300">{milestones.length}</Badge>
        </div>
        {canManage && (
          <Button size="sm" onClick={() => setShowCreate(!showCreate)} className="btn-primary" data-testid="create-milestone-btn">
            <Plus size={16} className="mr-1" /> Add Milestone
          </Button>
        )}
      </div>

      {showCreate && (
        <form onSubmit={handleCreate} className="mb-6 p-4 bg-slate-50 rounded-lg border border-slate-200 space-y-3">
          <Input placeholder="Milestone title *" value={form.title} onChange={e => setForm({...form, title: e.target.value})} data-testid="milestone-title-input" />
          <Textarea placeholder="Description" rows={2} value={form.description} onChange={e => setForm({...form, description: e.target.value})} />
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs text-slate-500 mb-1">{t('councilRooms.team.assignTo')}</Label>
              <Select value={form.assigned_to} onValueChange={v => setForm({...form, assigned_to: v})}>
                <SelectTrigger><SelectValue placeholder="Select member" /></SelectTrigger>
                <SelectContent>
                  {members.map(m => <SelectItem key={m.id} value={m.id}>{m.full_name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label className="text-xs text-slate-500 mb-1">{t('common.dueDate')}</Label>
              <Input type="date" value={form.due_date} onChange={e => setForm({...form, due_date: e.target.value})} />
            </div>
          </div>
          <div className="flex gap-2">
            <Button type="submit" size="sm" className="btn-primary" disabled={creating || !form.title.trim()} data-testid="submit-milestone-btn">
              {creating ? t('common.saving') : t('councilRooms.team.addTask')}
            </Button>
            <Button type="button" size="sm" variant="ghost" onClick={() => setShowCreate(false)}>{t('common.cancel')}</Button>
          </div>
        </form>
      )}

      {milestones.length === 0 ? (
        <div className="text-center py-10 text-slate-400">
          <Flag size={40} className="mx-auto mb-3 opacity-40" />
          <p className="font-medium">{t('common.noTasksYet')}</p>
          <p className="text-sm mt-1">{t('councilRooms.noPhaseDefined')}</p>
        </div>
      ) : (
        <div className="space-y-3">
          {milestones.map(m => {
            const assignee = members.find(u => u.id === m.assigned_to);
            const overdue = m.status !== 'completed' && isOverdue(m.due_date);
            return (
              <div key={m.id} className={`p-4 rounded-lg border transition-all ${
                m.status === 'completed' ? 'bg-green-50/50 border-green-200' : overdue ? 'bg-red-50/50 border-red-200' : 'bg-white border-slate-200'
              }`} data-testid={`milestone-${m.id}`}>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3 flex-1">
                    <button
                      onClick={() => handleStatusChange(m.id, m.status === 'completed' ? 'pending' : 'completed')}
                      className={`mt-0.5 flex-shrink-0 w-5 h-5 rounded-full border-2 flex items-center justify-center transition-all ${
                        m.status === 'completed' ? 'bg-green-500 border-green-500' : 'border-slate-300 hover:border-green-400'
                      }`}
                      data-testid={`toggle-milestone-${m.id}`}
                    >
                      {m.status === 'completed' && <Check size={12} className="text-white" weight="bold" />}
                    </button>
                    <div className="flex-1 min-w-0">
                      <p className={`font-medium ${m.status === 'completed' ? 'line-through text-slate-400' : 'text-slate-900'}`}>
                        {m.title}
                      </p>
                      {m.description && <p className="text-sm text-slate-500 mt-0.5">{m.description}</p>}
                      <div className="flex flex-wrap items-center gap-3 mt-2 text-xs text-slate-500">
                        {assignee && (
                          <span className="flex items-center gap-1">
                            <UserCircleGear size={14} /> {assignee.full_name}
                          </span>
                        )}
                        {m.due_date && (
                          <span className={`flex items-center gap-1 ${overdue ? 'text-red-600 font-medium' : ''}`}>
                            <Clock size={14} /> {new Date(m.due_date).toLocaleDateString()} {overdue && '(overdue)'}
                          </span>
                        )}
                        {m.completed_at && (
                          <span className="flex items-center gap-1 text-green-600">
                            <CheckCircle size={14} /> Completed {formatRelativeTime(m.completed_at)}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                  <Badge className={`text-[10px] ${getStatusStyle(overdue ? 'overdue' : m.status)}`}>
                    {overdue ? 'OVERDUE' : m.status?.toUpperCase()}
                  </Badge>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
