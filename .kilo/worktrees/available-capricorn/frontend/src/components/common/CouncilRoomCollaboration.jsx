import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Textarea } from '../ui/textarea';
import { Badge } from '../ui/badge';
import { Progress } from '../ui/progress';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { toast } from 'sonner';
import api from '../../lib/api';
import { formatRelativeTime } from '../../lib/utils';
import {
  FolderOpen,
  Plus,
  Link as LinkIcon,
  File,
  Image,
  Video,
  BookOpen,
  PushPin,
  Trash,
  Download,
  Eye,
  Target,
  CheckCircle,
  Clock,
  Warning,
  User,
  CaretRight,
  Handshake
} from '@phosphor-icons/react';

// ============== RESOURCE LIBRARY ==============

const RESOURCE_TYPES = {
  link: { icon: LinkIcon, color: 'text-blue-600 bg-blue-100' },
  document: { icon: File, color: 'text-green-600 bg-green-100' },
  image: { icon: Image, color: 'text-purple-600 bg-purple-100' },
  video: { icon: Video, color: 'text-red-600 bg-red-100' },
  research: { icon: BookOpen, color: 'text-amber-600 bg-amber-100' },
};

const getCategories = (t) => [
  { value: 'general', label: t('councilRooms.resources.categories.general') },
  { value: 'research', label: t('councilRooms.resources.categories.research') },
  { value: 'policy', label: t('councilRooms.resources.categories.policy') },
  { value: 'media', label: t('councilRooms.resources.categories.media') },
  { value: 'template', label: t('councilRooms.resources.categories.template') },
  { value: 'reference', label: t('councilRooms.resources.categories.reference') },
];

export const ResourceLibrary = ({ roomId, canManage }) => {
  const { t } = useTranslation();
  const CATEGORIES = getCategories(t);
  const [resources, setResources] = useState([]);
  const [loading, setLoading] = useState(true);
  const [addDialogOpen, setAddDialogOpen] = useState(false);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    fetchResources();
  }, [roomId, filter]);

  const fetchResources = async () => {
    try {
      const params = filter !== 'all' ? `?category=${filter}` : '';
      const response = await api.get(`/council-rooms/${roomId}/resources${params}`);
      setResources(response.data.resources || []);
    } catch (error) {
      console.error('Failed to fetch resources:', error);
    } finally {
      setLoading(false);
    }
  };

  const togglePin = async (resourceId) => {
    try {
      await api.patch(`/council-rooms/${roomId}/resources/${resourceId}/pin`);
      fetchResources();
      toast.success(t('councilRooms.resources.resourceUpdated'));
    } catch (error) {
      toast.error(t('councilRooms.resources.failedToUpdateResource'));
    }
  };

  const deleteResource = async (resourceId) => {
    if (!window.confirm(t('councilRooms.resources.deleteResource'))) return;
    try {
      await api.delete(`/council-rooms/${roomId}/resources/${resourceId}`);
      fetchResources();
      toast.success(t('toast.resource_deleted'));
    } catch (error) {
      toast.error(t('toast.failed_to_delete_resource'));
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-slate-900 flex items-center gap-2">
          <FolderOpen size={20} className="text-amber-600" />
          Resource Library
        </h3>
        <div className="flex items-center gap-2">
          <Select value={filter} onValueChange={setFilter}>
            <SelectTrigger className="w-[140px] h-8">
              <SelectValue placeholder={t('councilRooms.filterPlaceholder')} />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">{t('councilRooms.allResources')}</SelectItem>
              {CATEGORIES.map(cat => (
                <SelectItem key={cat.value} value={cat.value}>{cat.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Button size="sm" onClick={() => setAddDialogOpen(true)} className="btn-primary">
            <Plus size={16} className="mr-1" /> Add
          </Button>
        </div>
      </div>

      {loading ? (
        <div className="text-center py-8">
          <div className="animate-spin w-6 h-6 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full mx-auto"></div>
        </div>
      ) : resources.length === 0 ? (
        <div className="text-center py-8 bg-slate-50 rounded-lg">
          <FolderOpen size={32} className="mx-auto text-slate-300 mb-2" />
          <p className="text-sm text-slate-500">No resources yet</p>
          <Button variant="ghost" size="sm" onClick={() => setAddDialogOpen(true)} className="mt-2">
            <Plus size={16} className="mr-2" />
            Add the first resource
          </Button>
        </div>
      ) : (
        <div className="space-y-2">
          {resources.map(resource => {
            const typeInfo = RESOURCE_TYPES[resource.resource_type] || RESOURCE_TYPES.link;
            const Icon = typeInfo.icon;
            
            return (
              <div 
                key={resource.id}
                className={`flex items-center gap-3 p-3 rounded-lg border transition-colors ${
                  resource.pinned ? 'bg-amber-50 border-amber-200' : 'bg-white border-slate-200 hover:border-slate-300'
                }`}
              >
                <div className={`w-10 h-10 rounded-lg ${typeInfo.color} flex items-center justify-center`}>
                  <Icon size={20} />
                </div>
                
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    {resource.pinned && <PushPin size={14} className="text-amber-600" />}
                    <a 
                      href={resource.url || '#'} 
                      target="_blank" 
                      rel="noopener noreferrer"
                      className="font-medium text-slate-800 hover:text-[var(--gcn-brand-primary)] truncate"
                    >
                      {resource.title}
                    </a>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-500 mt-0.5">
                    <span>{resource.added_by_name}</span>
                    <span>•</span>
                    <span>{formatRelativeTime(resource.added_at)}</span>
                    <Badge className="bg-slate-100 text-slate-600 text-[10px]">{resource.category}</Badge>
                  </div>
                </div>
                
                <div className="flex items-center gap-1">
                  {resource.url && (
                    <a href={resource.url} target="_blank" rel="noopener noreferrer">
                      <Button variant="ghost" size="sm">
                        <Eye size={16} />
                      </Button>
                    </a>
                  )}
                  {canManage && (
                    <>
                      <Button variant="ghost" size="sm" onClick={() => togglePin(resource.id)}>
                        <PushPin size={16} className={resource.pinned ? 'text-amber-600' : ''} />
                      </Button>
                      <Button variant="ghost" size="sm" onClick={() => deleteResource(resource.id)}>
                        <Trash size={16} className="text-red-500" />
                      </Button>
                    </>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      <AddResourceDialog 
        open={addDialogOpen} 
        onOpenChange={setAddDialogOpen}
        roomId={roomId}
        onSuccess={fetchResources}
      />
    </div>
  );
};

const AddResourceDialog = ({ open, onOpenChange, roomId, onSuccess }) => {
  const { t } = useTranslation();
  const CATEGORIES = getCategories(t);
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    url: '',
    description: '',
    resource_type: 'link',
    category: 'general'
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title || !formData.url) return;
    
    setLoading(true);
    try {
      await api.post(`/council-rooms/${roomId}/resources`, formData);
      toast.success(t('toast.resource_added'));
      onOpenChange(false);
      onSuccess();
      setFormData({ title: '', url: '', description: '', resource_type: 'link', category: 'general' });
    } catch (error) {
      toast.error(t('toast.failed_to_add_resource'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t('councilRooms.addResource')}</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <Label>{t('councilRooms.resourceTitle')} *</Label>
            <Input
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              placeholder={t('councilRooms.resourceTitle')}
              required
            />
          </div>
          <div>
            <Label>{t('councilRooms.resourceUrl')} *</Label>
            <Input
              value={formData.url}
              onChange={(e) => setFormData({ ...formData, url: e.target.value })}
              placeholder={t('councilRooms.linkPlaceholder')}
              required
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label>{t('councilRooms.resourceType')}</Label>
              <Select value={formData.resource_type} onValueChange={(v) => setFormData({ ...formData, resource_type: v })}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="link">{t('councilRooms.resourceLink')}</SelectItem>
                  <SelectItem value="document">{t('councilRooms.resourceDocument')}</SelectItem>
                  <SelectItem value="image">{t('councilRooms.resourceImage')}</SelectItem>
                  <SelectItem value="video">{t('councilRooms.resourceVideo')}</SelectItem>
                  <SelectItem value="research">{t('councilRooms.resourceResearch')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>{t('councilRooms.resourceCategory')}</Label>
              <Select value={formData.category} onValueChange={(v) => setFormData({ ...formData, category: v })}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {CATEGORIES.map(cat => (
                    <SelectItem key={cat.value} value={cat.value}>{cat.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <div>
            <Label>{t('councilRooms.resourceDesc')}</Label>
            <Textarea
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder={t('councilRooms.optionalDesc')}
              rows={2}
            />
          </div>
          <Button type="submit" className="w-full btn-primary" disabled={loading}>
            {loading ? 'Adding...' : 'Add Resource'}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
};

// ============== COMMITMENT TRACKER ==============

const COMMITMENT_TYPES = {
  action: { label: 'Action', color: 'bg-blue-100 text-blue-700' },
  resource: { label: 'Resource', color: 'bg-green-100 text-green-700' },
  connection: { label: 'Connection', color: 'bg-purple-100 text-purple-700' },
  funding: { label: 'Funding', color: 'bg-amber-100 text-amber-700' },
};

const STATUS_CONFIG = {
  active: { icon: Clock, color: 'text-blue-600', bg: 'bg-blue-50' },
  completed: { icon: CheckCircle, color: 'text-green-600', bg: 'bg-green-50' },
  overdue: { icon: Warning, color: 'text-red-600', bg: 'bg-red-50' },
};

export const CommitmentTracker = ({ roomId, members, currentUserId, canManage }) => {
  const { t } = useTranslation();
  const [commitments, setCommitments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [addDialogOpen, setAddDialogOpen] = useState(false);
  const [updateDialogOpen, setUpdateDialogOpen] = useState(false);
  const [selectedCommitment, setSelectedCommitment] = useState(null);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    fetchCommitments();
  }, [roomId, filter]);

  const fetchCommitments = async () => {
    try {
      const params = filter !== 'all' ? `?status=${filter}` : '';
      const response = await api.get(`/council-rooms/${roomId}/commitments${params}`);
      setCommitments(response.data.commitments || []);
    } catch (error) {
      console.error('Failed to fetch commitments:', error);
    } finally {
      setLoading(false);
    }
  };

  const openUpdateDialog = (commitment) => {
    setSelectedCommitment(commitment);
    setUpdateDialogOpen(true);
  };

  // Stats
  const stats = {
    active: commitments.filter(c => c.status === 'active').length,
    completed: commitments.filter(c => c.status === 'completed').length,
    overdue: commitments.filter(c => c.status === 'overdue').length,
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-slate-900 flex items-center gap-2">
          <Handshake size={20} className="text-purple-600" />
          Commitment Tracker
        </h3>
        <Button size="sm" onClick={() => setAddDialogOpen(true)} className="btn-primary">
          <Plus size={16} className="mr-1" /> Add Commitment
        </Button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-3">
        <div className="bg-blue-50 rounded-lg p-3 text-center">
          <p className="text-2xl font-bold text-blue-700">{stats.active}</p>
          <p className="text-xs text-blue-600">Active</p>
        </div>
        <div className="bg-green-50 rounded-lg p-3 text-center">
          <p className="text-2xl font-bold text-green-700">{stats.completed}</p>
          <p className="text-xs text-green-600">Completed</p>
        </div>
        <div className="bg-red-50 rounded-lg p-3 text-center">
          <p className="text-2xl font-bold text-red-700">{stats.overdue}</p>
          <p className="text-xs text-red-600">Overdue</p>
        </div>
      </div>

      {/* Filter */}
      <div className="flex gap-2">
        {['all', 'active', 'completed', 'overdue'].map(status => (
          <Button
            key={status}
            variant={filter === status ? 'default' : 'outline'}
            size="sm"
            onClick={() => setFilter(status)}
            className={filter === status ? 'bg-[var(--gcn-brand-primary)]' : ''}
          >
            {status.charAt(0).toUpperCase() + status.slice(1)}
          </Button>
        ))}
      </div>

      {loading ? (
        <div className="text-center py-8">
          <div className="animate-spin w-6 h-6 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full mx-auto"></div>
        </div>
      ) : commitments.length === 0 ? (
        <div className="text-center py-8 bg-slate-50 rounded-lg">
          <Handshake size={32} className="mx-auto text-slate-300 mb-2" />
          <p className="text-sm text-slate-500">No commitments tracked yet</p>
        </div>
      ) : (
        <div className="space-y-3">
          {commitments.map(commitment => {
            const statusConfig = STATUS_CONFIG[commitment.status] || STATUS_CONFIG.active;
            const StatusIcon = statusConfig.icon;
            const typeConfig = COMMITMENT_TYPES[commitment.commitment_type] || COMMITMENT_TYPES.action;
            
            return (
              <div 
                key={commitment.id}
                className={`rounded-lg border p-4 ${statusConfig.bg} border-slate-200`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <StatusIcon size={16} className={statusConfig.color} />
                      <span className="font-medium text-slate-800">{commitment.title}</span>
                      <Badge className={typeConfig.color}>{typeConfig.label}</Badge>
                      <Badge className={
                        commitment.priority === 'high' ? 'bg-red-100 text-red-700' :
                        commitment.priority === 'low' ? 'bg-slate-100 text-slate-600' :
                        'bg-amber-100 text-amber-700'
                      }>
                        {commitment.priority}
                      </Badge>
                    </div>
                    
                    {commitment.description && (
                      <p className="text-sm text-slate-600 mb-2">{commitment.description}</p>
                    )}
                    
                    <div className="flex items-center gap-4 text-xs text-slate-500">
                      <span className="flex items-center gap-1">
                        <User size={12} />
                        {commitment.owner_name}
                      </span>
                      {commitment.deadline && (
                        <span>Due: {new Date(commitment.deadline).toLocaleDateString()}</span>
                      )}
                    </div>
                    
                    {/* Progress Bar */}
                    <div className="mt-3">
                      <div className="flex items-center justify-between text-xs mb-1">
                        <span className="text-slate-500">Progress</span>
                        <span className="font-medium text-slate-700">{commitment.progress}%</span>
                      </div>
                      <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
                        <div 
                          className={`h-full rounded-full transition-all ${
                            commitment.status === 'completed' ? 'bg-green-500' :
                            commitment.status === 'overdue' ? 'bg-red-500' : 'bg-blue-500'
                          }`}
                          style={{ width: `${commitment.progress}%` }}
                        />
                      </div>
                    </div>
                  </div>
                  
                  {(commitment.owner_id === currentUserId || canManage) && commitment.status !== 'completed' && (
                    <Button 
                      variant="outline" 
                      size="sm"
                      onClick={() => openUpdateDialog(commitment)}
                    >
                      Update
                    </Button>
                  )}
                </div>
                
                {/* Recent Updates */}
                {commitment.updates?.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-slate-200">
                    <p className="text-xs font-medium text-slate-500 mb-1">Latest Update</p>
                    <p className="text-sm text-slate-600">
                      {commitment.updates[commitment.updates.length - 1].note}
                    </p>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      <AddCommitmentDialog 
        open={addDialogOpen} 
        onOpenChange={setAddDialogOpen}
        roomId={roomId}
        members={members}
        onSuccess={fetchCommitments}
      />
      
      <UpdateCommitmentDialog
        open={updateDialogOpen}
        onOpenChange={setUpdateDialogOpen}
        roomId={roomId}
        commitment={selectedCommitment}
        onSuccess={fetchCommitments}
      />
    </div>
  );
};

const AddCommitmentDialog = ({ open, onOpenChange, roomId, members, onSuccess }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    commitment_type: 'action',
    priority: 'medium',
    deadline: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title) return;
    
    setLoading(true);
    try {
      await api.post(`/council-rooms/${roomId}/commitments`, formData);
      toast.success(t('toast.commitment_added'));
      onOpenChange(false);
      onSuccess();
      setFormData({ title: '', description: '', commitment_type: 'action', priority: 'medium', deadline: '' });
    } catch (error) {
      toast.error(t('toast.failed_to_add_commitment'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t('councilRooms.addCommitment')}</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <Label>{t('councilRooms.commitTo')} *</Label>
            <Input
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              placeholder={t('councilRooms.commitPlaceholder')}
              required
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label>{t('councilRooms.resourceType')}</Label>
              <Select value={formData.commitment_type} onValueChange={(v) => setFormData({ ...formData, commitment_type: v })}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="action">{t('councilRooms.actionType')}</SelectItem>
                  <SelectItem value="resource">{t('councilRooms.allResources')}</SelectItem>
                  <SelectItem value="connection">{t('councilRooms.connectionType')}</SelectItem>
                  <SelectItem value="funding">{t('councilRooms.fundingType')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>{t('councilRooms.commitPriority')}</Label>
              <Select value={formData.priority} onValueChange={(v) => setFormData({ ...formData, priority: v })}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="high">{t('councilRooms.highPriority')}</SelectItem>
                  <SelectItem value="medium">{t('councilRooms.mediumPriority')}</SelectItem>
                  <SelectItem value="low">{t('councilRooms.lowPriority')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <div>
            <Label>{t('councilRooms.commitDeadline')}</Label>
            <Input
              type="date"
              value={formData.deadline}
              onChange={(e) => setFormData({ ...formData, deadline: e.target.value })}
            />
          </div>
          <div>
            <Label>{t('councilRooms.resourceDesc')}</Label>
            <Textarea
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder={t('councilRooms.commitDetails')}
              rows={2}
            />
          </div>
          <Button type="submit" className="w-full btn-primary" disabled={loading}>
            {loading ? 'Adding...' : 'Make Commitment'}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
};

const UpdateCommitmentDialog = ({ open, onOpenChange, roomId, commitment, onSuccess }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(commitment?.progress || 0);
  const [note, setNote] = useState('');
  const [status, setStatus] = useState(commitment?.status || 'active');

  useEffect(() => {
    if (commitment) {
      setProgress(commitment.progress || 0);
      setStatus(commitment.status);
    }
  }, [commitment]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!commitment) return;
    
    setLoading(true);
    try {
      await api.patch(`/council-rooms/${roomId}/commitments/${commitment.id}`, {
        progress,
        status,
        update_note: note
      });
      toast.success(t('toast.commitment_updated'));
      onOpenChange(false);
      onSuccess();
      setNote('');
    } catch (error) {
      toast.error(t('toast.failed_to_update_commitment'));
    } finally {
      setLoading(false);
    }
  };

  if (!commitment) return null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t('councilRooms.updateCommitment')}</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="bg-slate-50 rounded-lg p-3">
            <p className="font-medium text-slate-800">{commitment.title}</p>
          </div>
          
          <div>
            <Label>Progress: {progress}%</Label>
            <input
              type="range"
              min="0"
              max="100"
              value={progress}
              onChange={(e) => setProgress(Number(e.target.value))}
              className="w-full"
            />
          </div>
          
          <div>
            <Label>{t('councilRooms.updateStatus')}</Label>
            <Select value={status} onValueChange={setStatus}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="active">{t('councilRooms.active')}</SelectItem>
                <SelectItem value="completed">{t('councilRooms.completed')}</SelectItem>
                <SelectItem value="cancelled">{t('councilRooms.cancelled')}</SelectItem>
              </SelectContent>
            </Select>
          </div>
          
          <div>
            <Label>{t('councilRooms.updateNote')}</Label>
            <Textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder={t('councilRooms.updateProgress')}
              rows={2}
            />
          </div>
          
          <Button type="submit" className="w-full btn-primary" disabled={loading}>
            {loading ? 'Updating...' : 'Update Commitment'}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
};

export default { ResourceLibrary, CommitmentTracker };
