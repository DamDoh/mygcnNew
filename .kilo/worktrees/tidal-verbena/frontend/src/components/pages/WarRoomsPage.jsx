import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { warRoomsAPI } from '../../lib/api';
import { formatRelativeTime } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../ui/dialog';
import { toast } from 'sonner';
import { useAuth } from '../../context/AuthContext';
import {
  Sword,
  Plus,
  Users,
  ChatCircle,
  Target,
  Lock,
  ArrowRight
} from '@phosphor-icons/react';

const WarRoomsPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [warRooms, setWarRooms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);

  useEffect(() => {
    fetchWarRooms();
  }, []);

  const fetchWarRooms = async () => {
    try {
      const response = await warRoomsAPI.list();
      setWarRooms(response.data.war_rooms || []);
    } catch (error) {
      console.error('Failed to fetch war rooms:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="war-rooms-page">
      <Navigation />
      
      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-serif font-bold text-slate-900 tracking-tight flex items-center gap-3">
              <Sword size={32} weight="duotone" className="text-[var(--gcn-brand-primary)]" />
              War Rooms
            </h1>
            <p className="text-slate-600 mt-1">Encrypted strategy spaces for high-stakes collaboration</p>
          </div>
          
          <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
            <DialogTrigger asChild>
              <Button className="btn-gold" data-testid="create-war-room-btn">
                <Plus size={20} className="mr-1.5" />
                Create War Room
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle className="font-serif text-2xl">Create War Room</DialogTitle>
              </DialogHeader>
              <CreateWarRoomForm 
                onSuccess={() => {
                  setCreateDialogOpen(false);
                  fetchWarRooms();
                }}
              />
            </DialogContent>
          </Dialog>
        </div>

        {/* Info Banner */}
        <div className="gcn-card p-4 mb-6 bg-slate-900 text-white flex items-center gap-4">
          <Lock size={24} className="text-amber-400" />
          <div>
            <p className="font-medium">End-to-End Encrypted</p>
            <p className="text-sm text-slate-300">All War Room communications are secured with military-grade encryption</p>
          </div>
        </div>

        {/* War Rooms Grid */}
        {loading ? (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3].map(i => (
              <div key={i} className="gcn-card p-6 animate-pulse">
                <div className="h-6 bg-slate-200 rounded w-3/4 mb-3" />
                <div className="h-4 bg-slate-100 rounded w-1/2" />
              </div>
            ))}
          </div>
        ) : warRooms.length === 0 ? (
          <div className="gcn-card p-12 text-center">
            <Sword size={48} className="mx-auto text-slate-300" />
            <h3 className="mt-4 font-semibold text-slate-700">{t('warRooms.noWarRooms')}</h3>
            <p className="text-sm text-slate-500 mt-1">
              Create a War Room to start coordinating on high-impact initiatives
            </p>
            <Button 
              className="mt-4 btn-primary"
              onClick={() => setCreateDialogOpen(true)}
            >
              <Plus size={18} className="mr-2" />
              Create Your First War Room
            </Button>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {warRooms.map((room) => (
              <WarRoomCard 
                key={room.id}
                room={room}
                onClick={() => navigate(`/war-rooms/${room.id}`)}
              />
            ))}
          </div>
        )}
      </main>
    </div>
  );
};

const WarRoomCard = ({ room, onClick }) => {
  const memberCount = room.members?.length || 0;
  const messageCount = room.messages?.length || 0;
  const milestoneCount = room.milestones?.length || 0;

  return (
    <div 
      className="gcn-card cursor-pointer overflow-hidden war-room"
      onClick={onClick}
      data-testid={`war-room-card-${room.id}`}
    >
      <div className="p-6">
        <div className="flex items-center gap-2 mb-3">
          <div className="w-10 h-10 bg-amber-500/20 rounded flex items-center justify-center">
            <Sword size={20} className="text-amber-400" />
          </div>
          <span className={`px-2 py-0.5 text-xs rounded ${
            room.status === 'active' 
              ? 'bg-green-500/20 text-green-400' 
              : 'bg-slate-500/20 text-slate-400'
          }`}>
            {room.status}
          </span>
        </div>
        
        <h3 className="font-serif font-bold text-lg text-white leading-tight">
          {room.title}
        </h3>
        
        <div className="mt-4 grid grid-cols-3 gap-2 text-center">
          <div className="glass-panel p-2 rounded">
            <Users size={16} className="mx-auto text-slate-400" />
            <span className="block font-mono text-sm text-white mt-1">{memberCount}</span>
            <span className="text-[10px] text-slate-400">Members</span>
          </div>
          <div className="glass-panel p-2 rounded">
            <ChatCircle size={16} className="mx-auto text-slate-400" />
            <span className="block font-mono text-sm text-white mt-1">{messageCount}</span>
            <span className="text-[10px] text-slate-400">Messages</span>
          </div>
          <div className="glass-panel p-2 rounded">
            <Target size={16} className="mx-auto text-slate-400" />
            <span className="block font-mono text-sm text-white mt-1">{milestoneCount}</span>
            <span className="text-[10px] text-slate-400">Milestones</span>
          </div>
        </div>
        
        <Button className="w-full mt-4 bg-white/10 hover:bg-white/20 text-white border-white/20">
          <ArrowRight size={16} className="mr-2" />
          Enter Room
        </Button>
      </div>
    </div>
  );
};

const CreateWarRoomForm = ({ onSuccess }) => {
  const [loading, setLoading] = useState(false);
  const [title, setTitle] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!title.trim()) {
      toast.error(t('toast.please_enter_a_title'));
      return;
    }
    
    setLoading(true);
    try {
      await warRoomsAPI.create({ title });
      toast.success(t('toast.war_room_created'));
      onSuccess();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_create_war_room'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4 mt-4">
      <div>
        <Label htmlFor="title">{t('warRooms.roomTitle')} *</Label>
        <Input
          id="title"
          placeholder={t('warRooms.roomNamePlaceholder')}
          className="mt-1.5"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          required
          data-testid="war-room-title-input"
        />
      </div>
      
      <div className="pt-4">
        <Button type="submit" className="w-full btn-primary" disabled={loading} data-testid="create-war-room-submit">
          <Plus size={18} className="mr-2" />
          {loading ? 'Creating...' : 'Create War Room'}
        </Button>
      </div>
    </form>
  );
};

export default WarRoomsPage;
