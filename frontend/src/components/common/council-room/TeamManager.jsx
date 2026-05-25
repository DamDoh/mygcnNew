import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import api from '../../../lib/api';
import { UserAvatar } from '../UserAvatar';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { Textarea } from '../../ui/textarea';
import { Label } from '../../ui/label';
import { Progress } from '../../ui/progress';
import { Badge } from '../../ui/badge';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../../ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../../ui/select';
import {
  UsersThree,
  Plus,
  Trash,
  Crown,
  UserPlus,
  UserMinus,
  Gear,
  LinkBreak,
  Target,
  CheckCircle,
  Circle,
  Clock,
  Flag,
  ChartLine,
  X
} from '@phosphor-icons/react';

const TEAM_TYPES = [
  { value: 'working_group', label: 'Working Group', color: '#3B82F6' },
  { value: 'task_force', label: 'Task Force', color: '#EF4444' },
  { value: 'committee', label: 'Committee', color: '#8B5CF6' },
  { value: 'project_team', label: 'Project Team', color: '#10B981' },
  { value: 'advisory', label: 'Advisory Team', color: '#F59E0B' }
];

const TeamManager = ({ roomId, roomMembers, canManage }) => {
  const { t } = useTranslation();
  const [teams, setTeams] = useState([]);
  const [selectedTeam, setSelectedTeam] = useState(null);
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [teamDetailOpen, setTeamDetailOpen] = useState(false);
  const [addMemberOpen, setAddMemberOpen] = useState(false);
  const [taskDialogOpen, setTaskDialogOpen] = useState(false);
  const [teamTypes, setTeamTypes] = useState({});
  
  // Forms
  const [newTeam, setNewTeam] = useState({
    name: '',
    description: '',
    team_type: 'working_group',
    lead: '',
    goals: []
  });
  
  const [newTask, setNewTask] = useState({
    title: '',
    description: '',
    priority: 'medium',
    due_date: '',
    assigned_to: ''
  });
  
  const [selectedMemberToAdd, setSelectedMemberToAdd] = useState('');

  useEffect(() => {
    fetchTeams();
    fetchTeamTypes();
  }, [roomId]);
  
  const fetchTeamTypes = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/teams/types`);
      setTeamTypes(response.data.team_types || {});
    } catch (error) {
      console.error('Failed to fetch team types:', error);
    }
  };

  const fetchTeams = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/teams`);
      setTeams(response.data.teams || []);
    } catch (error) {
      console.error('Failed to fetch teams:', error);
    } finally {
      setLoading(false);
    }
  };
  
  const fetchTeamDetails = async (teamId) => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/teams/${teamId}`);
      setSelectedTeam(response.data);
      setTeamDetailOpen(true);
    } catch (error) {
      console.error('Failed to fetch team:', error);
      toast.error(t('toast.failed_to_load_team_details'));
    }
  };

  const handleCreateTeam = async () => {
    if (!newTeam.name.trim()) {
      toast.error(t('toast.please_enter_a_team_name'));
      return;
    }
    
    try {
      const response = await api.post(`/council-rooms/${roomId}/teams`, newTeam);
      setTeams([...teams, response.data]);
      setCreateDialogOpen(false);
      setNewTeam({ name: '', description: '', team_type: 'working_group', lead: '', goals: [] });
      toast.success(t('toast.team_created'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_create_team'));
    }
  };

  const handleDeleteTeam = async (teamId) => {
    if (!confirm('Are you sure you want to delete this team? This action cannot be undone.')) return;
    
    try {
      await api.delete(`/council-rooms/${roomId}/teams/${teamId}`);
      setTeams(teams.filter(t => t.id !== teamId));
      toast.success(t('toast.team_deleted'));
    } catch (error) {
      toast.error(t('toast.failed_to_delete_team'));
    }
  };

  const handleAddMember = async () => {
    if (!selectedMemberToAdd) {
      toast.error(t('toast.please_select_a_member_to_add'));
      return;
    }
    
    try {
      await api.post(`/council-rooms/${roomId}/teams/${selectedTeam.id}/members`, {
        user_id: selectedMemberToAdd
      });
      toast.success(t('toast.member_added_to_team'));
      setAddMemberOpen(false);
      setSelectedMemberToAdd('');
      fetchTeamDetails(selectedTeam.id);
      fetchTeams();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_add_member'));
    }
  };

  const handleRemoveMember = async (userId) => {
    if (!confirm('Remove this member from the team?')) return;
    
    try {
      await api.delete(`/council-rooms/${roomId}/teams/${selectedTeam.id}/members/${userId}`);
      toast.success(t('toast.member_removed'));
      fetchTeamDetails(selectedTeam.id);
      fetchTeams();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_remove_member'));
    }
  };

  const handleCreateTask = async () => {
    if (!newTask.title.trim()) {
      toast.error(t('toast.please_enter_a_task_title'));
      return;
    }
    
    try {
      const response = await api.post(`/council-rooms/${roomId}/teams/${selectedTeam.id}/tasks`, newTask);
      toast.success(t('toast.task_created'));
      setTaskDialogOpen(false);
      setNewTask({ title: '', description: '', priority: 'medium', due_date: '', assigned_to: '' });
      fetchTeamDetails(selectedTeam.id);
      fetchTeams();
    } catch (error) {
      toast.error(t('toast.failed_to_create_task'));
    }
  };

  const handleTaskStatusChange = async (taskId, newStatus) => {
    try {
      await api.patch(`/council-rooms/${roomId}/teams/${selectedTeam.id}/tasks/${taskId}`, {
        status: newStatus
      });
      fetchTeamDetails(selectedTeam.id);
      fetchTeams();
    } catch (error) {
      toast.error(t('toast.failed_to_update_task'));
    }
  };

  const handleDeleteTask = async (taskId) => {
    if (!confirm('Delete this task?')) return;
    
    try {
      await api.delete(`/council-rooms/${roomId}/teams/${selectedTeam.id}/tasks/${taskId}`);
      toast.success(t('toast.task_deleted'));
      fetchTeamDetails(selectedTeam.id);
      fetchTeams();
    } catch (error) {
      toast.error(t('toast.failed_to_delete_task'));
    }
  };

  const getTeamTypeColor = (teamType) => {
    const type = TEAM_TYPES.find(t => t.value === teamType);
    return type ? type.color : '#6B7280';
  };

  const getPriorityColor = (priority) => {
    switch (priority) {
      case 'critical': return 'bg-red-100 text-red-700';
      case 'high': return 'bg-orange-100 text-orange-700';
      case 'medium': return 'bg-blue-100 text-blue-700';
      case 'low': return 'bg-gray-100 text-gray-700';
      default: return 'bg-gray-100 text-gray-700';
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'bg-green-100 text-green-700';
      case 'in_progress': return 'bg-blue-100 text-blue-700';
      case 'blocked': return 'bg-red-100 text-red-700';
      default: return 'bg-gray-100 text-gray-700';
    }
  };

  // Filter out members already in the selected team
  const availableMembers = roomMembers?.filter(
    m => !selectedTeam?.members?.includes(m.user_id)
  ) || [];

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="animate-spin w-6 h-6 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full"></div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">{t('councilRooms.teams.title') || 'Teams'}</h3>
          <p className="text-sm text-slate-500">
            {teams.length} {teams.length === 1 ? 'team' : 'teams'}
          </p>
        </div>
        {canManage && (
          <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
            <DialogTrigger asChild>
              <Button size="sm" className="btn-primary">
                <Plus size={16} className="mr-1" />
                {t('councilRooms.teams.create') || 'Create Team'}
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>{t('councilRooms.teams.createTitle') || 'Create New Team'}</DialogTitle>
              </DialogHeader>
              <div className="space-y-4">
                <div>
                  <Label>{t('councilRooms.teams.name') || 'Team Name'}</Label>
                  <Input
                    value={newTeam.name}
                    onChange={(e) => setNewTeam({ ...newTeam, name: e.target.value })}
                    placeholder="Enter team name"
                  />
                </div>
                <div>
                  <Label>{t('councilRooms.teams.type') || 'Team Type'}</Label>
                  <Select
                    value={newTeam.team_type}
                    onValueChange={(value) => setNewTeam({ ...newTeam, team_type: value })}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {TEAM_TYPES.map(type => (
                        <SelectItem key={type.value} value={type.value}>
                          <span className="flex items-center gap-2">
                            <span className="w-3 h-3 rounded-full" style={{ backgroundColor: type.color }}></span>
                            {type.label}
                          </span>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label>{t('councilRooms.teams.description') || 'Description'}</Label>
                  <Textarea
                    value={newTeam.description}
                    onChange={(e) => setNewTeam({ ...newTeam, description: e.target.value })}
                    placeholder="Describe this team's purpose"
                    rows={3}
                  />
                </div>
                <div>
                  <Label>{t('councilRooms.teams.lead') || 'Team Lead (Optional)'}</Label>
                  <Select
                    value={newTeam.lead}
                    onValueChange={(value) => setNewTeam({ ...newTeam, lead: value })}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Select team lead" />
                    </SelectTrigger>
                    <SelectContent>
                      {roomMembers?.map(member => (
                        <SelectItem key={member.user_id} value={member.user_id}>
                          {member.full_name || member.user_id}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <Button onClick={handleCreateTeam} className="w-full btn-primary">
                  Create Team
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        )}
      </div>

      {/* Teams List */}
      {teams.length === 0 ? (
        <div className="text-center py-8 bg-slate-50 rounded-lg">
          <UsersThree size={32} className="mx-auto text-slate-300 mb-2" />
          <p className="text-slate-500">{t('councilRooms.teams.none') || 'No teams yet'}</p>
          {canManage && (
            <Button
              variant="outline"
              size="sm"
              className="mt-2"
              onClick={() => setCreateDialogOpen(true)}
            >
              <Plus size={16} className="mr-1" />
              {t('councilRooms.teams.createFirst')}
            </Button>
          )}
        </div>
      ) : (
        <div className="grid gap-3">
          {teams.map(team => (
            <div
              key={team.id}
              className="bg-white border border-slate-200 rounded-lg p-4 hover:border-[var(--gcn-brand-primary)] transition-colors"
            >
              <div className="flex items-start justify-between">
                <div 
                  className="flex items-center gap-3 cursor-pointer"
                  onClick={() => fetchTeamDetails(team.id)}
                >
                  <div 
                    className="w-10 h-10 rounded-lg flex items-center justify-center"
                    style={{ backgroundColor: `${getTeamTypeColor(team.team_type)}20` }}
                  >
                    <UsersThree size={20} style={{ color: getTeamTypeColor(team.team_type) }} />
                  </div>
                  <div>
                    <h4 className="font-medium text-slate-900">{team.name}</h4>
                    <p className="text-sm text-slate-500 line-clamp-1">{team.description || 'No description'}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge className={getStatusColor(team.status)}>
                    {team.status}
                  </Badge>
                  {canManage && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleDeleteTeam(team.id)}
                      className="text-red-500 hover:text-red-700"
                    >
                      <Trash size={16} />
                    </Button>
                  )}
                </div>
              </div>
              
              {/* Progress Bar */}
              {team.task_stats && team.task_stats.total > 0 && (
                <div className="mt-3">
                  <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
                    <span>{t('common.progress')}</span>
                    <span>{team.task_stats.completion_rate}%</span>
                  </div>
                  <Progress value={team.task_stats.completion_rate} className="h-2" />
                  <div className="flex items-center gap-4 mt-2 text-xs text-slate-500">
                    <span className="flex items-center gap-1">
                      <Circle size={12} className="text-slate-400" />
                      {team.task_stats.pending} pending
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock size={12} className="text-blue-500" />
                      {team.task_stats.in_progress} in progress
                    </span>
                    <span className="flex items-center gap-1">
                      <CheckCircle size={12} className="text-green-500" />
                      {team.task_stats.completed} completed
                    </span>
                  </div>
                </div>
              )}
              
              {/* Members Preview */}
              <div className="mt-3 flex items-center gap-2">
                <div className="flex -space-x-2">
                  {team.member_details?.slice(0, 4).map((member, i) => (
                    <div key={i} className="w-6 h-6 rounded-full bg-slate-200 border-2 border-white flex items-center justify-center">
                      <UserAvatar user={member} size="xs" />
                    </div>
                  ))}
                  {(team.member_count || 0) > 4 && (
                    <div className="w-6 h-6 rounded-full bg-slate-100 border-2 border-white flex items-center justify-center">
                      <span className="text-[10px] text-slate-600">+{team.member_count - 4}</span>
                    </div>
                  )}
                </div>
                <span className="text-xs text-slate-500">
                  {team.member_count} {team.member_count === 1 ? 'member' : 'members'}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Team Detail Dialog */}
      <Dialog open={teamDetailOpen} onOpenChange={setTeamDetailOpen}>
        <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
          {selectedTeam && (
            <>
              <DialogHeader>
                <div className="flex items-center gap-3">
                  <div 
                    className="w-12 h-12 rounded-lg flex items-center justify-center"
                    style={{ backgroundColor: `${getTeamTypeColor(selectedTeam.team_type)}20` }}
                  >
                    <UsersThree size={24} style={{ color: getTeamTypeColor(selectedTeam.team_type) }} />
                  </div>
                  <div>
                    <DialogTitle>{selectedTeam.name}</DialogTitle>
                    <p className="text-sm text-slate-500">{selectedTeam.description}</p>
                  </div>
                </div>
              </DialogHeader>
              
              {/* Stats */}
              {selectedTeam.task_stats && (
                <div className="grid grid-cols-4 gap-2 mb-4">
                  <div className="bg-slate-50 rounded-lg p-3 text-center">
                    <div className="text-2xl font-bold text-slate-900">{selectedTeam.task_stats.total}</div>
                    <div className="text-xs text-slate-500">{t('common.total')}</div>
                  </div>
                  <div className="bg-green-50 rounded-lg p-3 text-center">
                    <div className="text-2xl font-bold text-green-600">{selectedTeam.task_stats.completed}</div>
                    <div className="text-xs text-green-600">{t('common.done')}</div>
                  </div>
                  <div className="bg-blue-50 rounded-lg p-3 text-center">
                    <div className="text-2xl font-bold text-blue-600">{selectedTeam.task_stats.in_progress}</div>
                    <div className="text-xs text-blue-600">{t('common.active')}</div>
                  </div>
                  <div className="bg-slate-50 rounded-lg p-3 text-center">
                    <div className="text-2xl font-bold text-slate-900">{selectedTeam.task_stats.completion_rate}%</div>
                    <div className="text-xs text-slate-500">{t('common.progress')}</div>
                  </div>
                </div>
              )}
              
              {/* Tasks Section */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="font-medium text-slate-900 flex items-center gap-2">
                    <Target size={16} />
                    Tasks
                  </h4>
                  <Button size="sm" variant="outline" onClick={() => setTaskDialogOpen(true)}>
                    <Plus size={14} className="mr-1" />
                    Add Task
                  </Button>
                </div>
                
                {selectedTeam.tasks?.length > 0 ? (
                  <div className="space-y-2">
                    {selectedTeam.tasks.map(task => (
                      <div key={task.id} className="flex items-start gap-3 p-3 bg-slate-50 rounded-lg">
                        <button
                          onClick={() => handleTaskStatusChange(task.id, task.status === 'completed' ? 'pending' : 'completed')}
                          className="mt-0.5"
                        >
                          {task.status === 'completed' ? (
                            <CheckCircle size={20} className="text-green-500" />
                          ) : (
                            <Circle size={20} className="text-slate-300" />
                          )}
                        </button>
                        <div className="flex-1">
                          <div className="flex items-center gap-2">
                            <span className={`font-medium ${task.status === 'completed' ? 'line-through text-slate-400' : 'text-slate-900'}`}>
                              {task.title}
                            </span>
                            <Badge className={`text-[10px] ${getPriorityColor(task.priority)}`}>
                              {task.priority}
                            </Badge>
                          </div>
                          {task.description && (
                            <p className="text-sm text-slate-500 mt-1">{task.description}</p>
                          )}
                          <div className="flex items-center gap-3 mt-2 text-xs text-slate-500">
                            {task.assignee_details && (
                              <span className="flex items-center gap-1">
                                <UserAvatar user={task.assignee_details} size="xs" />
                                {task.assignee_details.full_name}
                              </span>
                            )}
                            {task.due_date && (
                              <span className="flex items-center gap-1">
                                <Clock size={12} />
                                {new Date(task.due_date).toLocaleDateString()}
                              </span>
                            )}
                          </div>
                        </div>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDeleteTask(task.id)}
                          className="text-slate-400 hover:text-red-500"
                        >
                          <X size={14} />
                        </Button>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-6 bg-slate-50 rounded-lg">
                    <Target size={24} className="mx-auto text-slate-300 mb-2" />
                    <p className="text-sm text-slate-500">{t('common.noTasksYet')}</p>
                  </div>
                )}
              </div>
              
              {/* Members Section */}
              <div className="space-y-3 mt-4">
                <div className="flex items-center justify-between">
                  <h4 className="font-medium text-slate-900 flex items-center gap-2">
                    <UsersThree size={16} />
                    Team Members ({selectedTeam.member_count})
                  </h4>
                  {canManage && (
                    <Button size="sm" variant="outline" onClick={() => setAddMemberOpen(true)}>
                      <UserPlus size={14} className="mr-1" />
                      Add Member
                    </Button>
                  )}
                </div>
                <div className="space-y-2">
                  {selectedTeam.member_details?.map(member => (
                    <div key={member.user_id} className="flex items-center justify-between p-2 bg-slate-50 rounded-lg">
                      <div className="flex items-center gap-2">
                        <UserAvatar user={member} size="sm" />
                        <div>
                          <div className="font-medium text-sm text-slate-900">{member.full_name}</div>
                          {member.headline && (
                            <div className="text-xs text-slate-500">{member.headline}</div>
                          )}
                        </div>
                      </div>
                      {canManage && member.user_id !== selectedTeam.lead && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleRemoveMember(member.user_id)}
                          className="text-slate-400 hover:text-red-500"
                        >
                          <UserMinus size={14} />
                        </Button>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </DialogContent>
      </Dialog>

      {/* Add Task Dialog */}
      <Dialog open={taskDialogOpen} onOpenChange={setTaskDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{t('councilRooms.team.addNewTask')}</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label>{t('councilRooms.team.taskTitle')}</Label>
              <Input
                value={newTask.title}
                onChange={(e) => setNewTask({ ...newTask, title: e.target.value })}
                placeholder="Enter task title"
              />
            </div>
            <div>
              <Label>{t('common.description')}</Label>
              <Textarea
                value={newTask.description}
                onChange={(e) => setNewTask({ ...newTask, description: e.target.value })}
                placeholder="Task description"
                rows={2}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label>{t('common.priority')}</Label>
                <Select
                  value={newTask.priority}
                  onValueChange={(value) => setNewTask({ ...newTask, priority: value })}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="low">{t('common.low')}</SelectItem>
                    <SelectItem value="medium">{t('common.medium')}</SelectItem>
                    <SelectItem value="high">{t('common.high')}</SelectItem>
                    <SelectItem value="critical">{t('common.critical')}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>{t('common.dueDate')}</Label>
                <Input
                  type="date"
                  value={newTask.due_date}
                  onChange={(e) => setNewTask({ ...newTask, due_date: e.target.value })}
                />
              </div>
            </div>
            <div>
              <Label>{t('councilRooms.team.assignTo')}</Label>
              <Select
                value={newTask.assigned_to}
                onValueChange={(value) => setNewTask({ ...newTask, assigned_to: value })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select assignee" />
                </SelectTrigger>
                <SelectContent>
                  {selectedTeam?.member_details?.map(member => (
                    <SelectItem key={member.user_id} value={member.user_id}>
                      {member.full_name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <Button onClick={handleCreateTask} className="w-full btn-primary">
              Create Task
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      {/* Add Member Dialog */}
      <Dialog open={addMemberOpen} onOpenChange={setAddMemberOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{t('councilRooms.team.addMemberToTeam')}</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label>{t('councilRooms.team.selectMember')}</Label>
              <Select
                value={selectedMemberToAdd}
                onValueChange={setSelectedMemberToAdd}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Choose a member" />
                </SelectTrigger>
                <SelectContent>
                  {availableMembers.map(member => (
                    <SelectItem key={member.user_id} value={member.user_id}>
                      {member.full_name || member.user_id}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <Button onClick={handleAddMember} className="w-full btn-primary">
              Add to Team
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default TeamManager;