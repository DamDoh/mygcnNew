import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Textarea } from '../ui/textarea';
import { Badge } from '../ui/badge';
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
import api from '../../lib/api';
import {
  UsersThree,
  Plus,
  X,
  Users,
  ChatCircle,
  Target,
  Lock,
  ArrowRight,
  Leaf,
  Heartbeat,
  GraduationCap,
  ChartLineUp,
  HandHeart,
  PuzzlePiece,
  Crown,
  Lightning,
  CheckCircle,
  Clock,
  Palette,
  Church,
  Bank,
  Sparkle,
  MagnifyingGlass,
  Funnel,
  CaretLeft,
  CaretRight,
  Sword
} from '@phosphor-icons/react';

// Template icons aligned with GCN's 7 Sectors (A-G)
const TEMPLATE_ICONS = {
  'arts_entertainment': Palette,
  'business_commerce': ChartLineUp,
  'church_spirituality': Church,
  'healthcare_medical': Heartbeat,
  'education_academia': GraduationCap,
  'family_community': UsersThree,
  'government_law': Bank,
  'custom': PuzzlePiece
};

// Template colors aligned with sector colors
const TEMPLATE_COLORS = {
  'arts_entertainment': 'bg-pink-100 text-pink-700 border-pink-200 dark:bg-pink-900/30 dark:text-pink-400 dark:border-pink-800',
  'business_commerce': 'bg-amber-100 text-amber-700 border-amber-200 dark:bg-amber-900/30 dark:text-amber-400 dark:border-amber-800',
  'church_spirituality': 'bg-purple-100 text-purple-700 border-purple-200 dark:bg-purple-900/30 dark:text-purple-400 dark:border-purple-800',
  'healthcare_medical': 'bg-red-100 text-red-700 border-red-200 dark:bg-red-900/30 dark:text-red-400 dark:border-red-800',
  'education_academia': 'bg-blue-100 text-blue-700 border-blue-200 dark:bg-blue-900/30 dark:text-blue-400 dark:border-blue-800',
  'family_community': 'bg-green-100 text-green-700 border-green-200 dark:bg-green-900/30 dark:text-green-400 dark:border-green-800',
  'government_law': 'bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-700 dark:text-slate-300 dark:border-slate-600',
  'custom': 'bg-gray-100 text-gray-700 border-gray-200 dark:bg-gray-700 dark:text-gray-300 dark:border-gray-600'
};

// Sector to template mapping
const SECTOR_TO_TEMPLATE = {
  'A': 'arts_entertainment',
  'B': 'business_commerce',
  'C': 'church_spirituality',
  'D': 'healthcare_medical',
  'E': 'education_academia',
  'F': 'family_community',
  'G': 'government_law'
};

const CouncilRoomsPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [councilRooms, setCouncilRooms] = useState([]);
  const [templates, setTemplates] = useState({});
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  // Search and filter state
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [pagination, setPagination] = useState({ total: 0, limit: 50, skip: 0 });

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    // Debounced search
    const timer = setTimeout(() => {
      fetchData();
    }, 300);
    return () => clearTimeout(timer);
  }, [searchQuery, statusFilter]);

  const fetchData = async () => {
    try {
      const params = new URLSearchParams();
      if (searchQuery) params.append('search', searchQuery);
      if (statusFilter && statusFilter !== 'all') params.append('status', statusFilter);
      params.append('limit', String(pagination.limit));
      params.append('skip', String(pagination.skip));
      
      const [roomsRes, templatesRes] = await Promise.all([
        api.get(`/council-rooms?${params.toString()}`),
        api.get('/council-rooms/templates')
      ]);
      
      setCouncilRooms(roomsRes.data.council_rooms || []);
      setTemplates(templatesRes.data.templates || {});
      // Update pagination info if available
      if (roomsRes.data.total !== undefined) {
        setPagination(prev => ({
          ...prev,
          total: roomsRes.data.total || 0
        }));
      }
    } catch (error) {
      console.error('Failed to fetch council rooms:', error);
      toast.error(t('errors.loadFailed') || 'Failed to load council rooms. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = (e) => {
    setSearchQuery(e.target.value);
    setPagination(prev => ({ ...prev, skip: 0 }));
  };

  const handleStatusFilter = (value) => {
    // Map 'all' to empty string for backend API
    const apiValue = value === 'all' ? '' : value;
    setStatusFilter(apiValue);
    setPagination(prev => ({ ...prev, skip: 0 }));
  };


  const handlePageChange = (newSkip) => {
    setPagination(prev => ({ ...prev, skip: newSkip }));
    fetchData();
  };

  const getRoomStatusColor = (status) => {
    switch (status) {
      case 'active': return 'bg-green-100 text-green-700';
      case 'completed': return 'bg-blue-100 text-blue-700';
      case 'paused': return 'bg-amber-100 text-amber-700';
      default: return 'bg-slate-100 text-slate-700';
    }
  };

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="council-rooms-page">
      <Navigation />
      
      <main className="max-w-6xl mx-auto px-2 sm:px-4 py-6 md:py-8">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
          <div>
            <h1 className="text-3xl font-serif font-bold text-slate-900 tracking-tight flex items-center gap-3">
              <UsersThree size={32} weight="duotone" className="text-[var(--gcn-brand-primary)]" />
              {t('councilRooms.title')}
            </h1>
            <p className="text-slate-600 mt-1">{t('councilRooms.subtitle')}</p>
          </div>
          
          <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
            <DialogTrigger asChild>
              <Button className="btn-gold" data-testid="create-council-room-btn">
                <Plus size={20} className="mr-1.5" />
                {t('councilRooms.createCouncilRoom')}
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle className="font-serif text-2xl">{t('councilRooms.createRoomTitle')}</DialogTitle>
              </DialogHeader>
              <CreateCouncilRoomForm 
                templates={templates}
                userSector={user?.sector}
                onSuccess={(roomId) => {
                  setCreateDialogOpen(false);
                  if (roomId) {
                    navigate(`/council-rooms/${roomId}`);
                  } else {
                    fetchData();
                  }
                }}
              />
            </DialogContent>
          </Dialog>
        </div>

        {/* Search and Filter Bar */}
        <div className="flex flex-col sm:flex-row gap-3 mb-6">
          <div className="relative flex-1">
            <MagnifyingGlass size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <Input
              type="text"
              placeholder={t('councilRooms.searchPlaceholder') || 'Search council rooms...'}
              value={searchQuery}
              onChange={handleSearch}
              className="pl-10"
            />
          </div>
          <Select value={statusFilter || 'all'} onValueChange={handleStatusFilter}>
            <SelectTrigger className="w-full sm:w-48">
              <Funnel size={16} className="mr-2" />
              <SelectValue placeholder={t('councilRooms.filterPlaceholder') || 'Filter by status'} />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">{t('councilRooms.allStatuses') || 'All Statuses'}</SelectItem>
              <SelectItem value="active">{t('councilRooms.active') || 'Active'}</SelectItem>
              <SelectItem value="completed">{t('councilRooms.completed') || 'Completed'}</SelectItem>
              <SelectItem value="paused">{t('councilRooms.paused') || 'Paused'}</SelectItem>
            </SelectContent>
          </Select>
        </div>

        {/* Results count and Pagination */}
        {pagination.total > 0 && (
          <div className="flex items-center justify-between mb-4 text-sm text-slate-600">
            <span>{pagination.total} {pagination.total === 1 ? 'council room' : 'council rooms'} found</span>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={pagination.skip === 0}
                onClick={() => handlePageChange(Math.max(0, pagination.skip - pagination.limit))}
              >
                <CaretLeft size={16} />
              </Button>
              <span className="text-xs">
                {Math.floor(pagination.skip / pagination.limit) + 1} of {Math.ceil(pagination.total / pagination.limit)}
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={pagination.skip + pagination.limit >= pagination.total}
                onClick={() => handlePageChange(pagination.skip + pagination.limit)}
              >
                <CaretRight size={16} />
              </Button>
            </div>
          </div>
        )}

        {/* Encryption Notice */}
        <div className="bg-gradient-to-r from-[var(--gcn-brand-primary)] to-[#1a4480] rounded-xl p-4 mb-8 flex items-center gap-3">
          <Lock size={24} className="text-[var(--gcn-gold-accent)]" />
          <div>
            <p className="text-white font-medium">{t('councilRooms.encryptedCollaboration')}</p>
            <p className="text-sm text-slate-300">{t('councilRooms.encryptedDescription')}</p>
          </div>
        </div>

        {/* Council Rooms Grid */}
        {loading ? (
          <div className="text-center py-12">
            <div className="animate-spin w-8 h-8 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full mx-auto"></div>
          </div>
        ) : councilRooms.length === 0 ? (
          <div className="text-center py-12 bg-white rounded-xl border border-slate-200">
            <UsersThree size={48} className="mx-auto text-slate-300 mb-4" />
            <h3 className="mt-4 font-semibold text-slate-700">{t('councilRooms.noCouncilRooms')}</h3>
            <p className="text-slate-500 mt-1 mb-4">
              {t('councilRooms.noCouncilRoomsDescription')}
            </p>
            <Button onClick={() => setCreateDialogOpen(true)} className="btn-primary">
              <Plus size={18} className="mr-1.5" />
              {t('councilRooms.createFirstRoom')}
            </Button>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {councilRooms.map((room) => (
              <CouncilRoomCard key={room.id} room={room} onClick={() => navigate(`/council-rooms/${room.id}`)} />
            ))}
          </div>
        )}
      </main>
    </div>
  );
};

const CouncilRoomCard = ({ room, onClick }) => {
  const { t } = useTranslation();
  const TemplateIcon = TEMPLATE_ICONS[room.action_plan?.template_id] || UsersThree;
  const templateColor = TEMPLATE_COLORS[room.action_plan?.template_id] || TEMPLATE_COLORS.custom;
  const isCrisis = room.room_type === 'crisis';
  
  const URGENCY_STYLES = {
    critical: 'bg-red-600 text-white animate-pulse',
    high: 'bg-red-100 text-red-700 border border-red-200 dark:bg-red-900/30 dark:text-red-400 dark:border-red-800',
    medium: 'bg-amber-100 text-amber-700 border border-amber-200 dark:bg-amber-900/30 dark:text-amber-400 dark:border-amber-800',
    low: 'bg-blue-100 text-blue-700 border border-blue-200 dark:bg-blue-900/30 dark:text-blue-400 dark:border-blue-800',
  };
  
  // Calculate progress
  const totalTasks = room.action_plan?.phases?.reduce((sum, phase) => sum + (phase.tasks?.length || 0), 0) || 0;
  const completedTasks = room.action_plan?.phases?.reduce((sum, phase) => 
    sum + (phase.tasks?.filter(t => t.completed)?.length || 0), 0) || 0;
  const progress = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0;

  return (
    <div 
      onClick={onClick}
      className={`bg-white dark:bg-slate-800 rounded-xl border hover:shadow-lg transition-all cursor-pointer overflow-hidden group ${
        isCrisis ? 'border-red-300 ring-1 ring-red-100 dark:ring-red-900/30' : 'border-slate-200 dark:border-slate-700 hover:border-[var(--gcn-brand-primary)]'
      }`}
      data-testid={`council-room-${room.id}`}
    >
      {/* Crisis banner */}
      {isCrisis && (
        <div className="bg-red-600 px-4 py-1.5 flex items-center gap-2">
          <Sword size={14} className="text-white" />
          <span className="text-xs font-semibold text-white uppercase tracking-wide">{t('councilRooms.crisisResponse')}</span>
          {room.urgency && (
            <Badge className={`ml-auto text-[10px] ${URGENCY_STYLES[room.urgency] || ''}`}>
              {room.urgency.toUpperCase()}
            </Badge>
          )}
        </div>
      )}

      {/* Header */}
      <div className="p-4 pb-3 border-b border-slate-100 dark:border-slate-700">
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold text-slate-900 dark:text-slate-100 truncate group-hover:text-[var(--gcn-brand-primary)] transition-colors">
              {room.title}
            </h3>
            {room.action_plan?.template_name && (
              <div className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-medium mt-1 ${templateColor}`}>
                <TemplateIcon size={12} />
                {room.action_plan.template_name}
              </div>
            )}
          </div>
          <Badge className={room.status === 'active' ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400' : 'bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-300'}>
            {room.status}
          </Badge>
        </div>
      </div>
      
      {/* Body */}
      <div className="p-4 space-y-3">
        {/* Progress Bar */}
        {totalTasks > 0 && (
          <div>
            <div className="flex justify-between text-xs mb-1">
              <span className="text-slate-500 dark:text-slate-400">{t('councilRooms.progress')}</span>
              <span className="text-slate-700 dark:text-slate-300 font-medium">{progress}%</span>
            </div>
            <div className="h-1.5 bg-slate-100 dark:bg-slate-700 rounded-full overflow-hidden">
              <div 
                className="h-full bg-gradient-to-r from-[var(--gcn-brand-primary)] to-[var(--gcn-gold-accent)] rounded-full transition-all"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>
        )}
        
        {/* Stats Row */}
        <div className="flex items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
          <span className="flex items-center gap-1">
            <Users size={14} />
            {room.members?.length || 0} {t('councilRooms.members')}
          </span>
          <span className="flex items-center gap-1">
            <ChatCircle size={14} />
            {room.messages?.length || 0} {t('councilRooms.messages')}
          </span>
          {room.decisions?.length > 0 && (
            <span className="flex items-center gap-1">
              <Target size={14} />
              {room.decisions.length} {t('councilRooms.decisionsLabel')}
            </span>
          )}
        </div>
        
        {/* Impact Preview */}
        {room.impact_metrics && (room.impact_metrics.people_reached > 0 || room.impact_metrics.tasks_completed > 0) && (
          <div className="flex items-center gap-2 pt-2 border-t border-slate-100 dark:border-slate-700">
            <Lightning size={14} className="text-amber-500" />
            <span className="text-xs text-slate-600 dark:text-slate-400">
              {room.impact_metrics.people_reached > 0 && `${room.impact_metrics.people_reached.toLocaleString()} ${t('councilRooms.reached')}`}
              {room.impact_metrics.people_reached > 0 && room.impact_metrics.tasks_completed > 0 && ' • '}
              {room.impact_metrics.tasks_completed > 0 && `${room.impact_metrics.tasks_completed} tasks done`}
            </span>
          </div>
        )}
      </div>
      
      {/* Footer */}
      <div className="px-4 py-3 bg-slate-50 dark:bg-slate-700/50 flex items-center justify-between">
        <div className="flex -space-x-2">
          {room.members?.slice(0, 4).map((member, i) => (
            <div key={i} className="w-6 h-6 rounded-full bg-[var(--gcn-brand-primary)] border-2 border-white flex items-center justify-center">
              <span className="text-[10px] text-white font-medium">
                {member.role === 'leader' ? '👑' : (i + 1)}
              </span>
            </div>
          ))}
          {(room.members?.length || 0) > 4 && (
            <div className="w-6 h-6 rounded-full bg-slate-200 dark:bg-slate-600 border-2 border-white dark:border-slate-800 flex items-center justify-center">
              <span className="text-[10px] text-slate-600 dark:text-slate-300">+{room.members.length - 4}</span>
            </div>
          )}
        </div>
        <span className="text-xs text-[var(--gcn-brand-primary)] font-medium flex items-center gap-1 group-hover:gap-2 transition-all">
          {t('councilRooms.enterRoom')}
          <ArrowRight size={14} />
        </span>
      </div>
    </div>
  );
};

const CreateCouncilRoomForm = ({ templates, userSector, onSuccess }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [showTeamsSection, setShowTeamsSection] = useState(false);
  const [initialTeams, setInitialTeams] = useState([]);
  const [newTeamName, setNewTeamName] = useState('');
  const [newTeamType, setNewTeamType] = useState('operations');
  
  // Auto-select template based on user's sector
  const getDefaultTemplate = () => {
    if (userSector && SECTOR_TO_TEMPLATE[userSector]) {
      return SECTOR_TO_TEMPLATE[userSector];
    }
    return 'custom';
  };
  
  const handleAddTeam = () => {
    if (!newTeamName.trim()) return;
    setInitialTeams([
      ...initialTeams,
      {
        id: `team_${Date.now()}`,
        name: newTeamName.trim(),
        team_type: newTeamType,
        status: 'active',
        members: [],
        tasks: [],
        milestones: []
      }
    ]);
    setNewTeamName('');
  };
  
  const handleRemoveTeam = (teamId) => {
    setInitialTeams(initialTeams.filter(t => t.id !== teamId));
  };
  
  const [selectedTemplate, setSelectedTemplate] = useState(getDefaultTemplate());
  const [roomType, setRoomType] = useState('standard');
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    objective: ''
  });
  
  // Get suggested template info for the banner
  const suggestedTemplate = userSector ? SECTOR_TO_TEMPLATE[userSector] : null;
  const suggestedTemplateName = suggestedTemplate && templates[suggestedTemplate] 
    ? templates[suggestedTemplate].name 
    : null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title.trim()) return;
    
    setLoading(true);
    try {
      const response = await api.post('/council-rooms', {
        ...formData,
        template_id: selectedTemplate,
        room_type: roomType,
        initial_teams: initialTeams.length > 0 ? initialTeams : undefined,
        ...(roomType === 'crisis' ? { urgency: 'high' } : {})
      });
      
      const roomName = formData.title;
      const roomId = response.data?.id;
      toast.success(
        roomType === t('toast.crisis') 
          ? `Crisis Room t('toast.roomname') activated! Assembling response team...`
          : `Council Room t('toast.roomname') created successfully!`
      );
      onSuccess(roomId);
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.errors_generic'), t('toast.failed_to_create_council_room')));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Room Type Toggle */}
      <div className="flex gap-2">
        <button type="button" onClick={() => setRoomType('standard')}
          className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg border-2 transition-all text-sm font-medium ${
            roomType === 'standard' ? 'border-[var(--gcn-brand-primary)] bg-blue-50 text-blue-700' : 'border-slate-200 text-slate-500 hover:border-slate-300'
          }`} data-testid="room-type-standard">
          <UsersThree size={18} />
          {t('councilRooms.standardRoom')}
        </button>
        <button type="button" onClick={() => setRoomType('crisis')}
          className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg border-2 transition-all text-sm font-medium ${
            roomType === 'crisis' ? 'border-red-500 bg-red-50 text-red-700' : 'border-slate-200 text-slate-500 hover:border-slate-300'
          }`} data-testid="room-type-crisis">
          <Sword size={18} />
          {t('councilRooms.crisisRoom')}
        </button>
      </div>

      {roomType === 'crisis' && (
        <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg">
          <Lightning size={18} className="text-red-600" />
          <p className="text-sm text-red-800">{t('councilRooms.crisisDescription')}</p>
        </div>
      )}

      {/* Auto-suggestion banner */}
      {suggestedTemplateName && selectedTemplate === suggestedTemplate && (
        <div className="flex items-center gap-2 p-3 bg-amber-50 border border-amber-200 rounded-lg">
          <Sparkle size={18} className="text-amber-600" />
          <p className="text-sm text-amber-800">
            <span className="font-medium">{t('councilRooms.suggestedForYou')}</span> {t('councilRooms.basedOnSector')} <strong>{suggestedTemplateName}</strong> {t('councilRooms.template')}.
          </p>
        </div>
      )}
      
      {/* Template Selection */}
      <div className="space-y-3">
        <Label className="text-sm font-medium">{t('councilRooms.chooseTemplate')}</Label>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          {Object.entries(templates).map(([key, template]) => {
            const Icon = TEMPLATE_ICONS[key] || PuzzlePiece;
            const isSelected = selectedTemplate === key;
            const isSuggested = key === suggestedTemplate;
            return (
              <button
                key={key}
                type="button"
                onClick={() => setSelectedTemplate(key)}
                className={`p-3 rounded-lg border-2 transition-all text-left relative ${
                  isSelected 
                    ? 'border-[var(--gcn-brand-primary)] bg-blue-50' 
                    : 'border-slate-200 hover:border-slate-300'
                }`}
              >
                {isSuggested && !isSelected && (
                  <span className="absolute -top-2 -right-2 px-1.5 py-0.5 bg-amber-500 text-white text-[10px] font-medium rounded-full">
                    {t('councilRooms.suggested')}
                  </span>
                )}
                <Icon size={24} className={isSelected ? 'text-[var(--gcn-brand-primary)]' : 'text-slate-400'} />
                <p className={`text-sm font-medium mt-1 ${isSelected ? 'text-[var(--gcn-brand-primary)]' : 'text-slate-700'}`}>
                  {template.name}
                </p>
                <p className="text-xs text-slate-500 line-clamp-2 mt-0.5">
                  {template.description}
                </p>
              </button>
            );
          })}
        </div>
      </div>

      {/* Template Preview */}
      {selectedTemplate !== 'custom' && templates[selectedTemplate]?.phases?.length > 0 && (
        <div className="bg-slate-50 rounded-lg p-4">
          <h4 className="text-sm font-medium text-slate-700 mb-2">{t('councilRooms.actionPlanPhases')}</h4>
          <div className="space-y-2">
            {templates[selectedTemplate].phases.map((phase, i) => (
              <div key={i} className="flex items-center gap-2 text-sm">
                <span className="w-6 h-6 rounded-full bg-[var(--gcn-brand-primary)] text-white text-xs flex items-center justify-center">
                  {i + 1}
                </span>
                <span className="text-slate-600">{phase.name}</span>
                <span className="text-xs text-slate-400">({phase.duration_days} days)</span>
              </div>
            ))}
          </div>
        </div>
      )}
      
      {/* Room Details */}
      <div className="space-y-4">
        <div>
          <Label htmlFor="title">{t('councilRooms.roomTitle')}</Label>
          <Input
            id="title"
            value={formData.title}
            onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            placeholder={t('councilRooms.roomNamePlaceholder')}
            required
          />
        </div>
        
        <div>
          <Label htmlFor="objective">{t('councilRooms.primaryObjective')}</Label>
          <Input
            id="objective"
            value={formData.objective}
            onChange={(e) => setFormData({ ...formData, objective: e.target.value })}
            placeholder={t('councilRooms.goalPlaceholder')}
          />
        </div>
        
        <div>
          <Label htmlFor="description">{t('councilRooms.roomDescription')}</Label>
          <Textarea
            id="description"
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            placeholder={t('councilRooms.contextPlaceholder')}
            rows={3}
          />
        </div>
      </div>
      
      {/* Teams Section */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <Label className="text-sm font-medium">{t('councilRooms.teams') || 'Teams'}</Label>
          <button
            type="button"
            onClick={() => setShowTeamsSection(!showTeamsSection)}
            className="text-sm text-[var(--gcn-brand-primary)] hover:underline"
          >
            {showTeamsSection ? t('councilRooms.hideTeams') : t('councilRooms.addTeams')}
          </button>
        </div>
        
        {showTeamsSection && (
          <div className="space-y-3 p-3 bg-slate-50 rounded-lg">
            {/* Add Team Form */}
            <div className="flex gap-2">
              <Input
                value={newTeamName}
                onChange={(e) => setNewTeamName(e.target.value)}
                placeholder={t('councilRooms.teamNamePlaceholder') || 'Team name...'}
                className="flex-1"
              />
              <select
                value={newTeamType}
                onChange={(e) => setNewTeamType(e.target.value)}
                className="px-3 py-2 border rounded-lg text-sm"
              >
                <option value="operations">{t('councilRooms.teamTypeOperations') || 'Operations'}</option>
                <option value="technical">{t('councilRooms.teamTypeTechnical') || 'Technical'}</option>
                <option value="outreach">{t('councilRooms.teamTypeOutreach') || 'Outreach'}</option>
                <option value="research">{t('councilRooms.teamTypeResearch') || 'Research'}</option>
                <option value="finance">{t('councilRooms.teamTypeFinance') || 'Finance'}</option>
              </select>
              <Button type="button" onClick={handleAddTeam} variant="outline" size="sm">
                <Plus size={16} />
              </Button>
            </div>
            
            {/* Team List */}
            {initialTeams.length > 0 && (
              <div className="space-y-2">
                {initialTeams.map((team) => (
                  <div key={team.id} className="flex items-center justify-between p-2 bg-white rounded border">
                    <div className="flex items-center gap-2">
                      <span className={`w-2 h-2 rounded-full ${
                        team.team_type === 'operations' ? 'bg-blue-500' :
                        team.team_type === 'technical' ? 'bg-purple-500' :
                        team.team_type === 'outreach' ? 'bg-green-500' :
                        team.team_type === 'research' ? 'bg-amber-500' : 'bg-slate-500'
                      }`} />
                      <span className="text-sm font-medium">{team.name}</span>
                      <span className="text-xs text-slate-500">({team.team_type})</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleRemoveTeam(team.id)}
                      className="text-red-500 hover:text-red-700"
                    >
                      <X size={16} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
      
      <Button type="submit" className="w-full btn-primary" disabled={loading} data-testid="create-room-submit">
        <Plus size={18} className="mr-2" />
        {loading ? t('councilRooms.creating') : t('councilRooms.createRoom')}
      </Button>
    </form>
  );
};

export default CouncilRoomsPage;
