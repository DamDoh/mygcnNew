import React, { useState, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { useParams, useNavigate } from 'react-router-dom';
import { warRoomsAPI, milestonesAPI } from '../../lib/api';
import { formatRelativeTime, formatDate } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { Label } from '../ui/label';
import { Progress } from '../ui/progress';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../ui/dialog';
import { toast } from 'sonner';
import { useAuth } from '../../context/AuthContext';
import { useRealTime } from '../../context/WebSocketContext';
import { useEncryption } from '../../context/EncryptionContext';
import {
  ArrowLeft,
  Sword,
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
  WifiSlash
} from '@phosphor-icons/react';

const WarRoomDetailPage = () => {
  const { t } = useTranslation();
  const { roomId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { isConnected, connectionStatus, subscribeWarRoom, unsubscribeWarRoom } = useRealTime();
  const { encrypt, decryptMessages, setRoomKey } = useEncryption();
  const [room, setRoom] = useState(null);
  const [decryptedMessages, setDecryptedMessages] = useState([]);
  const [milestones, setMilestones] = useState([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('');
  const [sending, setSending] = useState(false);
  const [encryptionEnabled, setEncryptionEnabled] = useState(true);
  const [milestoneDialogOpen, setMilestoneDialogOpen] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    fetchRoomData();
  }, [roomId]);

  // Subscribe to real-time updates
  useEffect(() => {
    if (roomId && isConnected) {
      subscribeWarRoom(roomId);
      return () => unsubscribeWarRoom(roomId);
    }
  }, [roomId, isConnected, subscribeWarRoom, unsubscribeWarRoom]);

  // Listen for real-time messages
  useEffect(() => {
    const handleNewMessage = async (event) => {
      const { room_id, data } = event.detail;
      if (room_id === roomId && data) {
        setRoom(prev => prev ? {
          ...prev,
          messages: [...(prev.messages || []), data]
        } : prev);
        
        // Decrypt the new message
        const decrypted = await decryptMessages(roomId, [data]);
        setDecryptedMessages(prev => [...prev, ...decrypted]);
      }
    };

    window.addEventListener('ws:war_room_message', handleNewMessage);
    return () => window.removeEventListener('ws:war_room_message', handleNewMessage);
  }, [roomId, decryptMessages]);

  useEffect(() => {
    scrollToBottom();
  }, [decryptedMessages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const fetchRoomData = async () => {
    try {
      const [roomRes, milestonesRes] = await Promise.all([
        warRoomsAPI.get(roomId),
        warRoomsAPI.getMilestones(roomId)
      ]);
      setRoom(roomRes.data);
      setMilestones(milestonesRes.data.milestones || []);
      
      // Set the room encryption key from server
      if (roomRes.data.encryption_key) {
        await setRoomKey(roomId, roomRes.data.encryption_key);
      }
      
      // Decrypt messages
      if (roomRes.data.messages?.length > 0) {
        const decrypted = await decryptMessages(roomId, roomRes.data.messages);
        setDecryptedMessages(decrypted);
      }
    } catch (error) {
      console.error('Failed to fetch war room:', error);
      toast.error(t('toast.war_room_not_found_or_access_denied'));
      navigate('/war-rooms');
    } finally {
      setLoading(false);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!message.trim()) return;
    
    setSending(true);
    try {
      let contentToSend = message;
      
      // Encrypt message if encryption is enabled
      if (encryptionEnabled) {
        const { success, data, error } = await encrypt(roomId, message);
        if (!success) {
          toast.error(t('toast.encryption_failed') + error);
          setSending(false);
          return;
        }
        contentToSend = data;
      }
      
      const response = await warRoomsAPI.postMessage(roomId, { 
        content: contentToSend,
        encrypted: encryptionEnabled 
      });
      
      // Add decrypted message to local state
      const newMessage = {
        ...response.data.message,
        content: message, // Show original text
        encrypted: encryptionEnabled
      };
      
      setRoom(prev => ({
        ...prev,
        messages: [...(prev.messages || []), response.data.message]
      }));
      setDecryptedMessages(prev => [...prev, newMessage]);
      setMessage('');
    } catch (error) {
      toast.error(t('toast.failed_to_send_message'));
    } finally {
      setSending(false);
    }
  };

  const handleUpdateMilestone = async (milestoneId, status) => {
    try {
      await milestonesAPI.update(milestoneId, { status });
      setMilestones(prev => prev.map(m => 
        m.id === milestoneId ? { ...m, status } : m
      ));
      toast.success(`Milestone marked as ${status}`);
    } catch (error) {
      toast.error(t('toast.failed_to_update_milestone'));
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--gcn-bg-base)]">
        <Navigation />
        <div className="max-w-6xl mx-auto px-4 py-8">
          <div className="animate-pulse space-y-6">
            <div className="h-8 bg-slate-200 rounded w-1/3" />
            <div className="h-64 bg-slate-100 rounded" />
          </div>
        </div>
      </div>
    );
  }

  if (!room) return null;

  const completedMilestones = milestones.filter(m => m.status === 'completed').length;
  const progressPercent = milestones.length > 0 ? (completedMilestones / milestones.length) * 100 : 0;

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="war-room-detail-page">
      <Navigation />
      
      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        {/* Back Button */}
        <button 
          onClick={() => navigate('/war-rooms')}
          className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-6"
        >
          <ArrowLeft size={18} />
          <span className="text-sm">Back to War Rooms</span>
        </button>

        {/* Header */}
        <div className="gcn-card war-room-header mb-6">
          <div className="p-6">
            <div className="flex items-center gap-4 mb-4">
              <div className="w-14 h-14 bg-amber-500/20 rounded-lg flex items-center justify-center">
                <Sword size={28} className="text-amber-400" />
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-3">
                  <h1 className="text-2xl font-serif font-bold text-white">{room.title}</h1>
                  <span className={`px-2 py-0.5 text-xs rounded ${
                    room.status === 'active' 
                      ? 'bg-green-500/20 text-green-400' 
                      : 'bg-slate-500/20 text-slate-400'
                  }`}>
                    {room.status}
                  </span>
                </div>
                <p className="text-slate-400 text-sm mt-1">
                  Created {formatDate(room.created_at)}
                </p>
              </div>
              <div className="flex items-center gap-2 text-amber-400">
                <Lock size={18} />
                <span className="text-sm font-medium">Encrypted</span>
                <span className="mx-2 text-white/30">|</span>
                <span className={`flex items-center gap-1 ${connectionStatus.color}`} title={`Connection: ${connectionStatus.label}`}>
                  {connectionStatus.isLive ? <WifiHigh size={16} /> : <WifiSlash size={16} />}
                  <span className="text-xs">{connectionStatus.label}</span>
                </span>
              </div>
            </div>

            {/* Progress */}
            <div className="mt-4 pt-4 border-t border-white/10">
              <div className="flex items-center justify-between text-sm mb-2">
                <span className="text-slate-400">Mission Progress</span>
                <span className="font-mono text-white">{completedMilestones}/{milestones.length} milestones</span>
              </div>
              <Progress value={progressPercent} className="h-2 bg-white/10" />
            </div>
          </div>
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* Messages Section */}
          <div className="lg:col-span-2">
            <div className="gcn-card overflow-hidden">
              <div className="p-4 border-b border-slate-100 flex items-center justify-between">
                <h2 className="font-semibold text-slate-900 flex items-center gap-2">
                  <ChatCircle size={20} />
                  Secure Channel
                </h2>
                <div className="flex items-center gap-3">
                  <button
                    onClick={() => setEncryptionEnabled(!encryptionEnabled)}
                    className={`flex items-center gap-1.5 px-2 py-1 rounded text-xs font-medium transition-colors ${
                      encryptionEnabled 
                        ? 'bg-green-500/10 text-green-600 hover:bg-green-500/20' 
                        : 'bg-slate-100 text-slate-500 hover:bg-slate-200'
                    }`}
                    title={encryptionEnabled ? 'E2E Encryption Active' : 'Encryption Disabled'}
                  >
                    {encryptionEnabled ? <ShieldCheck size={14} /> : <LockOpen size={14} />}
                    {encryptionEnabled ? 'E2E' : 'Plain'}
                  </button>
                  <span className="text-xs text-slate-500">{decryptedMessages.length || 0} messages</span>
                </div>
              </div>

              {/* Messages List */}
              <div className="h-[400px] overflow-y-auto p-4 space-y-4 bg-slate-50">
                {(decryptedMessages.length === 0) ? (
                  <div className="text-center py-12">
                    <ChatCircle size={48} className="mx-auto text-slate-300" />
                    <p className="mt-2 text-slate-500">No messages yet</p>
                    <p className="text-sm text-slate-400">Start the conversation</p>
                  </div>
                ) : (
                  decryptedMessages.map((msg) => {
                    const isOwn = msg.user_id === user?.id;
                    return (
                      <div 
                        key={msg.id}
                        className={`flex ${isOwn ? 'justify-end' : 'justify-start'}`}
                        data-testid={`message-${msg.id}`}
                      >
                        <div className={`max-w-[70%] ${isOwn ? 'order-2' : ''}`}>
                          {!isOwn && (
                            <span className="text-xs font-medium text-slate-600 mb-1 block">
                              {msg.user_name}
                            </span>
                          )}
                          <div className={`p-3 rounded-lg ${
                            isOwn 
                              ? 'bg-[var(--gcn-brand-primary)] text-white' 
                              : 'bg-white border border-slate-200'
                          }`}>
                            <p className="text-sm">{msg.content}</p>
                            {msg.encrypted && (
                              <div className={`flex items-center gap-1 mt-1 text-xs ${isOwn ? 'text-white/60' : 'text-green-600'}`}>
                                <Lock size={10} />
                                <span>{t('warRooms.encrypted')}</span>
                              </div>
                            )}
                            {msg.decryptionFailed && (
                              <div className="flex items-center gap-1 mt-1 text-xs text-red-500">
                                <LockOpen size={10} />
                                <span>{t('warRooms.decryptionFailed')}</span>
                              </div>
                            )}
                          </div>
                          <span className={`text-xs text-slate-400 mt-1 block ${isOwn ? 'text-right' : ''}`}>
                            {formatRelativeTime(msg.created_at)}
                          </span>
                        </div>
                      </div>
                    );
                  })
                )}
                <div ref={messagesEndRef} />
              </div>

              {/* Message Input */}
              <form onSubmit={handleSendMessage} className="p-4 border-t border-slate-100">
                <div className="flex gap-3">
                  <div className="relative flex-1">
                    <Input
                      placeholder={encryptionEnabled ? "Type your encrypted message..." : "Type your message..."}
                      value={message}
                      onChange={(e) => setMessage(e.target.value)}
                      className={`w-full ${encryptionEnabled ? 'pr-10' : ''}`}
                      data-testid="war-room-message-input"
                    />
                    {encryptionEnabled && (
                      <Lock size={14} className="absolute right-3 top-1/2 -translate-y-1/2 text-green-500" />
                    )}
                  </div>
                  <Button 
                    type="submit" 
                    className="btn-primary"
                    disabled={!message.trim() || sending}
                    data-testid="war-room-send-btn"
                  >
                    <PaperPlaneTilt size={18} />
                  </Button>
                </div>
              </form>
            </div>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Members */}
            <div className="gcn-card p-4">
              <h3 className="font-semibold text-slate-900 flex items-center gap-2 mb-4">
                <Users size={18} />
                Members ({room.members?.length || 0})
              </h3>
              <div className="space-y-3">
                {room.members_details?.map((member) => (
                  <div 
                    key={member.id}
                    className="flex items-center gap-3 cursor-pointer hover:bg-slate-50 p-2 rounded-lg -mx-2"
                    onClick={() => navigate(`/profile/${member.id}`)}
                  >
                    <UserAvatar user={member} size="small" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-slate-900 truncate">{member.full_name}</p>
                      <SectorBadge sector={member.sector} size="small" />
                    </div>
                    {room.members?.find(m => m.user_id === member.id)?.role === 'lead' && (
                      <span className="text-xs bg-amber-100 text-amber-700 px-2 py-0.5 rounded">Lead</span>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Milestones */}
            <div className="gcn-card p-4">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                  <Target size={18} />
                  Milestones
                </h3>
                <Dialog open={milestoneDialogOpen} onOpenChange={setMilestoneDialogOpen}>
                  <DialogTrigger asChild>
                    <Button size="sm" variant="outline" data-testid="add-milestone-btn">
                      <Plus size={14} className="mr-1" />
                      Add
                    </Button>
                  </DialogTrigger>
                  <DialogContent>
                    <DialogHeader>
                      <DialogTitle>{t('warRooms.addMilestone')}</DialogTitle>
                    </DialogHeader>
                    <MilestoneForm 
                      roomId={roomId}
                      members={room.members_details || []}
                      onSuccess={() => {
                        setMilestoneDialogOpen(false);
                        fetchRoomData();
                      }}
                    />
                  </DialogContent>
                </Dialog>
              </div>

              {milestones.length === 0 ? (
                <p className="text-sm text-slate-500 text-center py-4">No milestones yet</p>
              ) : (
                <div className="space-y-3">
                  {milestones.map((milestone) => (
                    <div 
                      key={milestone.id}
                      className={`p-3 rounded-lg border ${
                        milestone.status === 'completed'
                          ? 'bg-green-50 border-green-200'
                          : 'bg-white border-slate-200'
                      }`}
                      data-testid={`milestone-${milestone.id}`}
                    >
                      <div className="flex items-start gap-2">
                        <button
                          onClick={() => handleUpdateMilestone(
                            milestone.id, 
                            milestone.status === 'completed' ? 'pending' : 'completed'
                          )}
                          className={`mt-0.5 w-5 h-5 rounded border-2 flex items-center justify-center transition-colors ${
                            milestone.status === 'completed'
                              ? 'bg-green-500 border-green-500 text-white'
                              : 'border-slate-300 hover:border-green-500'
                          }`}
                        >
                          {milestone.status === 'completed' && <Check size={12} weight="bold" />}
                        </button>
                        <div className="flex-1 min-w-0">
                          <p className={`text-sm font-medium ${
                            milestone.status === 'completed' ? 'text-green-700 line-through' : 'text-slate-900'
                          }`}>
                            {milestone.title}
                          </p>
                          {milestone.description && (
                            <p className="text-xs text-slate-500 mt-0.5">{milestone.description}</p>
                          )}
                          <div className="flex items-center gap-2 mt-2 text-xs text-slate-400">
                            <Clock size={12} />
                            <span>Due {formatDate(milestone.due_date)}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

const MilestoneForm = ({ roomId, members, onSuccess }) => {
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    assigned_to: '',
    due_date: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title || !formData.due_date) {
      toast.error(t('toast.please_fill_in_required_fields'));
      return;
    }

    setLoading(true);
    try {
      await milestonesAPI.create({
        war_room_id: roomId,
        ...formData,
        assigned_to: formData.assigned_to || null
      });
      toast.success(t('toast.milestone_created'));
      onSuccess();
    } catch (error) {
      toast.error(t('toast.failed_to_create_milestone'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4 mt-4">
      <div>
        <Label htmlFor="title">{t('warRooms.milestoneTitle')} *</Label>
        <Input
          id="title"
          placeholder={t('warRooms.milestoneTitle')}
          className="mt-1.5"
          value={formData.title}
          onChange={(e) => setFormData({ ...formData, title: e.target.value })}
          required
          data-testid="milestone-title-input"
        />
      </div>

      <div>
        <Label htmlFor="description">{t('warRooms.milestoneDesc')}</Label>
        <Textarea
          id="description"
          placeholder={t('warRooms.milestoneDesc')}
          className="mt-1.5"
          value={formData.description}
          onChange={(e) => setFormData({ ...formData, description: e.target.value })}
        />
      </div>

      <div>
        <Label htmlFor="due_date">{t('warRooms.milestoneDueDate')} *</Label>
        <Input
          id="due_date"
          type="date"
          className="mt-1.5"
          value={formData.due_date}
          onChange={(e) => setFormData({ ...formData, due_date: e.target.value })}
          required
          data-testid="milestone-due-date"
        />
      </div>

      <div>
        <Label htmlFor="assigned_to">{t('warRooms.milestoneAssignTo')}</Label>
        <select
          id="assigned_to"
          className="mt-1.5 w-full px-3 py-2 border border-slate-200 rounded-md text-sm"
          value={formData.assigned_to}
          onChange={(e) => setFormData({ ...formData, assigned_to: e.target.value })}
        >
          <option value="">{t('warRooms.unassigned')}</option>
          {members.map((member) => (
            <option key={member.id} value={member.id}>{member.full_name}</option>
          ))}
        </select>
      </div>

      <Button type="submit" className="w-full btn-primary" disabled={loading} data-testid="create-milestone-submit">
        <Plus size={18} className="mr-2" />
        {loading ? 'Creating...' : 'Create Milestone'}
      </Button>
    </form>
  );
};

export default WarRoomDetailPage;
