import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import api from '../../../lib/api';
import { UserAvatar } from '../UserAvatar';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { Textarea } from '../../ui/textarea';
import { Label } from '../../ui/label';
import { Badge } from '../../ui/badge';
import { Progress } from '../../ui/progress';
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
  Target,
  Plus,
  Trash,
  Calendar,
  User,
  Flag,
  ArrowsDownUp,
  CheckCircle,
  Clock,
  Warning,
  Circle,
  Lightbulb,
  DotsSixVertical
} from '@phosphor-icons/react';

const EnhancedActionPlan = ({ roomId, actionPlan, members, canManage, onTaskToggle }) => {
  const { t } = useTranslation();
  const [phases, setPhases] = useState(actionPlan?.phases || []);
  const [selectedTask, setSelectedTask] = useState(null);
  const [taskDialogOpen, setTaskDialogOpen] = useState(false);
  const [phaseDialogOpen, setPhaseDialogOpen] = useState(false);
  const [draggedTask, setDraggedTask] = useState(null);
  
  // Task form
  const [newTask, setNewTask] = useState({
    title: '',
    description: '',
    priority: 'medium',
    due_date: '',
    assigned_to: '',
    phase_id: '',
    categories: ''
  });
  
  // Phase form
  const [newPhase, setNewPhase] = useState({
    name: '',
    description: '',
    duration_days: 30
  });
  
  useEffect(() => {
    if (actionPlan?.phases) {
      setPhases(actionPlan.phases);
    }
  }, [actionPlan]);
  
  const handleCreateTask = async () => {
    if (!newTask.title.trim()) {
      toast.error(t('toast.please_enter_a_task_title'));
      return;
    }
    
    try {
      const taskData = {
        title: newTask.title,
        description: newTask.description,
        priority: newTask.priority,
        due_date: newTask.due_date || null,
        assigned_to: newTask.assigned_to || null,
        phase_id: newTask.phase_id,
        categories: newTask.categories ? newTask.categories.split(',').map(c => c.trim()) : []
      };
      
      const response = await api.post(`/council-rooms/${roomId}/action-plan/tasks`, taskData);
      
      // Refresh the action plan
      const roomResponse = await api.get(`/council-rooms/${roomId}`);
      if (roomResponse.data.action_plan?.phases) {
        setPhases(roomResponse.data.action_plan.phases);
      }
      
      setTaskDialogOpen(false);
      setNewTask({
        title: '',
        description: '',
        priority: 'medium',
        due_date: '',
        assigned_to: '',
        phase_id: '',
        categories: ''
      });
      toast.success(t('toast.task_created_1'));
    } catch (error) {
      toast.error(t('toast.failed_to_create_task'));
    }
  };
  
  const handleTaskStatusChange = async (taskId, newStatus) => {
    try {
      await api.patch(`/council-rooms/${roomId}/action-plan/tasks/${taskId}`, {
        status: newStatus,
        completed: newStatus === 'completed'
      });
      
      // Refresh
      const roomResponse = await api.get(`/council-rooms/${roomId}`);
      if (roomResponse.data.action_plan?.phases) {
        setPhases(roomResponse.data.action_plan.phases);
      }
      
      if (onTaskToggle) {
        onTaskToggle(null, taskId, newStatus === 'completed');
      }
    } catch (error) {
      toast.error(t('toast.failed_to_update_task'));
    }
  };
  
  const handleDeleteTask = async (taskId) => {
    if (!confirm('Delete this task?')) return;
    
    try {
      await api.delete(`/council-rooms/${roomId}/action-plan/tasks/${taskId}`);
      
      // Refresh
      const roomResponse = await api.get(`/council-rooms/${roomId}`);
      if (roomResponse.data.action_plan?.phases) {
        setPhases(roomResponse.data.action_plan.phases);
      }
      
      toast.success(t('toast.task_deleted'));
    } catch (error) {
      toast.error(t('toast.failed_to_delete_task'));
    }
  };
  
  const handleCreatePhase = async () => {
    if (!newPhase.name.trim()) {
      toast.error(t('toast.please_enter_a_phase_name'));
      return;
    }
    
    try {
      await api.post(`/council-rooms/${roomId}/action-plan/phases`, newPhase);
      
      // Refresh
      const roomResponse = await api.get(`/council-rooms/${roomId}`);
      if (roomResponse.data.action_plan?.phases) {
        setPhases(roomResponse.data.action_plan.phases);
      }
      
      setPhaseDialogOpen(false);
      setNewPhase({ name: '', description: '', duration_days: 30 });
      toast.success(t('toast.phase_created'));
    } catch (error) {
      toast.error(t('toast.failed_to_create_phase'));
    }
  };
  
  // Drag and drop handlers
  const handleDragStart = (e, task, phaseId) => {
    setDraggedTask({ task, sourcePhaseId: phaseId });
    e.dataTransfer.effectAllowed = 'move';
  };
  
  const handleDragOver = (e) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  };
  
  const handleDrop = async (e, targetPhaseId) => {
    e.preventDefault();
    if (!draggedTask || draggedTask.sourcePhaseId === targetPhaseId) return;
    
    try {
      await api.post(`/council-rooms/${roomId}/action-plan/tasks/reorder`, {
        task_id: draggedTask.task.id,
        new_phase_id: targetPhaseId,
        new_order: 0
      });
      
      // Refresh
      const roomResponse = await api.get(`/council-rooms/${roomId}`);
      if (roomResponse.data.action_plan?.phases) {
        setPhases(roomResponse.data.action_plan.phases);
      }
      
      setDraggedTask(null);
      toast.success(t('toast.task_moved'));
    } catch (error) {
      toast.error(t('toast.failed_to_move_task'));
    }
  };
  
  const getPriorityColor = (priority) => {
    switch (priority) {
      case 'critical': return 'bg-red-100 text-red-700 border-red-200';
      case 'high': return 'bg-orange-100 text-orange-700 border-orange-200';
      case 'medium': return 'bg-blue-100 text-blue-700 border-blue-200';
      default: return 'bg-slate-100 text-slate-700 border-slate-200';
    }
  };
  
  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed': return <CheckCircle size={16} className="text-green-500" />;
      case 'in_progress': return <Clock size={16} className="text-blue-500" />;
      case 'blocked': return <Warning size={16} className="text-red-500" />;
      default: return <Circle size={16} className="text-slate-400" />;
    }
  };
  
  // Calculate progress
  const totalTasks = phases.reduce((sum, phase) => sum + (phase.tasks?.length || 0), 0);
  const completedTasks = phases.reduce(
    (sum, phase) => sum + (phase.tasks?.filter(t => t.completed)?.length || 0), 
    0
  );
  const progress = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0;
  
  return (
    <div className="space-y-6">
      {/* Header with Progress */}
      <div className="bg-white rounded-xl border border-slate-200 p-4">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Target size={20} className="text-[var(--gcn-brand-primary)]" />
            <span className="font-semibold text-slate-900">Action Plan</span>
            {actionPlan?.template_name && (
              <Badge variant="outline">{actionPlan.template_name}</Badge>
            )}
          </div>
          {canManage && (
            <div className="flex gap-2">
              <Button size="sm" variant="outline" onClick={() => setPhaseDialogOpen(true)}>
                <Plus size={16} className="mr-1" />
                Add Phase
              </Button>
            </div>
          )}
        </div>
        
        {/* Progress Bar */}
        <div className="flex items-center gap-4">
          <Progress value={progress} className="flex-1 h-2" />
          <span className="text-sm font-medium text-slate-700">
            {completedTasks}/{totalTasks} ({progress}%)
          </span>
        </div>
      </div>
      
      {/* Kanban Board */}
      <div className="flex gap-4 overflow-x-auto pb-4">
        {phases.map((phase) => {
          const phaseCompleted = phase.tasks?.filter(t => t.completed)?.length || 0;
          const phaseTotal = phase.tasks?.length || 0;
          
          return (
            <div
              key={phase.id}
              className="flex-shrink-0 w-80 bg-slate-50 rounded-xl border border-slate-200"
              onDragOver={handleDragOver}
              onDrop={(e) => handleDrop(e, phase.id)}
            >
              {/* Phase Header */}
              <div className="p-3 border-b border-slate-200 bg-white rounded-t-xl">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-medium text-slate-900">{phase.name}</h3>
                    <p className="text-xs text-slate-500">
                      {phaseCompleted}/{phaseTotal} tasks
                    </p>
                  </div>
                  <Badge variant={phase.status === 'in_progress' ? 'default' : 'secondary'}>
                    {phase.status}
                  </Badge>
                </div>
              </div>
              
              {/* Tasks List */}
              <div className="p-3 space-y-2 min-h-[200px]">
                {phase.tasks?.map((task) => (
                  <div
                    key={task.id}
                    draggable
                    onDragStart={(e) => handleDragStart(e, task, phase.id)}
                    className={`bg-white rounded-lg border border-slate-200 p-3 cursor-move hover:shadow-md transition-shadow ${
                      task.completed ? 'opacity-75' : ''
                    }`}
                  >
                    <div className="flex items-start gap-2">
                      <DotsSixVertical size={16} className="text-slate-400 mt-1 flex-shrink-0" />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          {getStatusIcon(task.status)}
                          <span className={`font-medium text-slate-900 ${
                            task.completed ? 'line-through text-slate-500' : ''
                          }`}>
                            {task.title}
                          </span>
                        </div>
                        
                        {task.description && (
                          <p className="text-sm text-slate-500 mt-1 line-clamp-2">
                            {task.description}
                          </p>
                        )}
                        
                        <div className="flex items-center gap-2 mt-2">
                          <Badge className={getPriorityColor(task.priority)}>
                            {task.priority}
                          </Badge>
                          {task.due_date && (
                            <span className="text-xs text-slate-500 flex items-center gap-1">
                              <Calendar size={12} />
                              {new Date(task.due_date).toLocaleDateString()}
                            </span>
                          )}
                        </div>
                        
                        {task.assigned_to && (
                          <div className="flex items-center gap-1 mt-2">
                            <User size={12} className="text-slate-400" />
                            <span className="text-xs text-slate-500">
                              {members?.find(m => m.id === task.assigned_to)?.full_name || 'Assigned'}
                            </span>
                          </div>
                        )}
                      </div>
                    </div>
                    
                    {/* Quick Actions */}
                    {canManage && (
                      <div className="flex gap-1 mt-2 pt-2 border-t border-slate-100">
                        <select
                          value={task.status}
                          onChange={(e) => handleTaskStatusChange(task.id, e.target.value)}
                          className="text-xs border rounded px-1 py-0.5"
                        >
                          <option value="pending">{t('common.pending')}</option>
                          <option value="in_progress">{t('common.inProgress')}</option>
                          <option value="completed">{t('common.completed')}</option>
                          <option value="blocked">{t('common.blocked')}</option>
                        </select>
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-red-500 ml-auto"
                          onClick={() => handleDeleteTask(task.id)}
                        >
                          <Trash size={14} />
                        </Button>
                      </div>
                    )}
                  </div>
                ))}
                
                {/* Add Task Button */}
                {canManage && (
                  <button
                    onClick={() => {
                      setNewTask({ ...newTask, phase_id: phase.id });
                      setTaskDialogOpen(true);
                    }}
                    className="w-full p-2 border-2 border-dashed border-slate-300 rounded-lg text-slate-500 hover:border-[var(--gcn-brand-primary)] hover:text-[var(--gcn-brand-primary)] transition-colors flex items-center justify-center gap-1"
                  >
                    <Plus size={16} />
                    Add Task
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>
      
      {/* Create Task Dialog */}
      <Dialog open={taskDialogOpen} onOpenChange={setTaskDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create New Task</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label>{t('common.titleRequired')}</Label>
              <Input
                value={newTask.title}
                onChange={(e) => setNewTask({ ...newTask, title: e.target.value })}
                placeholder="Task title"
              />
            </div>
            <div>
              <Label>{t('common.description')}</Label>
              <Textarea
                value={newTask.description}
                onChange={(e) => setNewTask({ ...newTask, description: e.target.value })}
                placeholder="Task details..."
                rows={3}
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
                  <SelectValue placeholder="Select member" />
                </SelectTrigger>
                <SelectContent>
                  {members?.map((member) => (
                    <SelectItem key={member.id} value={member.id}>
                      {member.full_name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>{t('common.phase')}</Label>
              <Select
                value={newTask.phase_id}
                onValueChange={(value) => setNewTask({ ...newTask, phase_id: value })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select phase" />
                </SelectTrigger>
                <SelectContent>
                  {phases.map((phase) => (
                    <SelectItem key={phase.id} value={phase.id}>
                      {phase.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>Categories (comma-separated)</Label>
              <Input
                value={newTask.categories}
                onChange={(e) => setNewTask({ ...newTask, categories: e.target.value })}
                placeholder="research, urgent, review"
              />
            </div>
            <Button onClick={handleCreateTask} className="btn-primary w-full">
              Create Task
            </Button>
          </div>
        </DialogContent>
      </Dialog>
      
      {/* Create Phase Dialog */}
      <Dialog open={phaseDialogOpen} onOpenChange={setPhaseDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create New Phase</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label>Name *</Label>
              <Input
                value={newPhase.name}
                onChange={(e) => setNewPhase({ ...newPhase, name: e.target.value })}
                placeholder="Phase name"
              />
            </div>
            <div>
              <Label>{t('common.description')}</Label>
              <Textarea
                value={newPhase.description}
                onChange={(e) => setNewPhase({ ...newPhase, description: e.target.value })}
                placeholder="Phase description..."
                rows={2}
              />
            </div>
            <div>
              <Label>Duration (days)</Label>
              <Input
                type="number"
                value={newPhase.duration_days}
                onChange={(e) => setNewPhase({ ...newPhase, duration_days: parseInt(e.target.value) })}
                min={1}
              />
            </div>
            <Button onClick={handleCreatePhase} className="btn-primary w-full">
              Create Phase
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default EnhancedActionPlan;