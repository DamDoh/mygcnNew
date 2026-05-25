import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import api from '../../../lib/api';
import { UserAvatar } from '../UserAvatar';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { Textarea } from '../../ui/textarea';
import { Label } from '../../ui/label';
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
  Lightbulb,
  Plus,
  ThumbsUp,
  ThumbsDown,
  Trash,
  Archive,
  ChatCircle,
  Funnel,
  Crown,
  ChartBar,
  Users,
  Warning
} from '@phosphor-icons/react';

const BrainstormBoard = ({ roomId, canManage }) => {
  const { t } = useTranslation();
  const [boards, setBoards] = useState([]);
  const [selectedBoard, setSelectedBoard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [ideaDialogOpen, setIdeaDialogOpen] = useState(false);
  
  // Create board form
  const [newBoard, setNewBoard] = useState({
    title: '',
    description: '',
    allow_voting: true,
    allow_comments: true,
    max_votes_per_user: 5
  });
  
  // New idea form
  const [newIdea, setNewIdea] = useState({
    text: '',
    description: '',
    tags: ''
  });
  
  useEffect(() => {
    fetchBoards();
  }, [roomId]);
  
  const fetchBoards = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/brainstorming`);
      setBoards(response.data.brainstorming_boards || []);
    } catch (error) {
      console.error('Failed to fetch boards:', error);
    } finally {
      setLoading(false);
    }
  };
  
  const fetchBoardDetails = async (boardId) => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/brainstorming/${boardId}`);
      setSelectedBoard(response.data);
    } catch (error) {
      console.error('Failed to fetch board:', error);
      toast.error(t('toast.failed_to_load_board_details'));
    }
  };
  
  const handleCreateBoard = async () => {
    if (!newBoard.title.trim()) {
      toast.error(t('toast.please_enter_a_board_title'));
      return;
    }
    
    try {
      const response = await api.post(`/council-rooms/${roomId}/brainstorming`, newBoard);
      setBoards([...boards, response.data]);
      setCreateDialogOpen(false);
      setNewBoard({
        title: '',
        description: '',
        allow_voting: true,
        allow_comments: true,
        max_votes_per_user: 5
      });
      toast.success(t('toast.brainstorming_board_created'));
    } catch (error) {
      toast.error(t('toast.failed_to_create_board'));
    }
  };
  
  const handleAddIdea = async () => {
    if (!newIdea.text.trim()) {
      toast.error(t('toast.please_enter_an_idea'));
      return;
    }
    
    try {
      const ideaData = {
        text: newIdea.text,
        description: newIdea.description,
        tags: newIdea.tags ? newIdea.tags.split(',').map(t => t.trim()) : []
      };
      const response = await api.post(
        `/council-rooms/${roomId}/brainstorming/${selectedBoard.id}/ideas`,
        ideaData
      );
      setSelectedBoard({
        ...selectedBoard,
        ideas: [...selectedBoard.ideas, response.data]
      });
      setIdeaDialogOpen(false);
      setNewIdea({ text: '', description: '', tags: '' });
      toast.success(t('toast.idea_added'));
    } catch (error) {
      toast.error(t('toast.failed_to_add_idea'));
    }
  };
  
  const handleVote = async (ideaId) => {
    try {
      await api.post(`/council-rooms/${roomId}/brainstorming/${selectedBoard.id}/ideas/${ideaId}/vote`);
      fetchBoardDetails(selectedBoard.id);
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_vote'));
    }
  };
  
  const handleRemoveVote = async (ideaId) => {
    try {
      await api.delete(`/council-rooms/${roomId}/brainstorming/${selectedBoard.id}/ideas/${ideaId}/vote`);
      fetchBoardDetails(selectedBoard.id);
    } catch (error) {
      toast.error(t('toast.failed_to_remove_vote'));
    }
  };
  
  const handleDeleteBoard = async (boardId) => {
    if (!confirm('Are you sure you want to delete this board?')) return;
    
    try {
      await api.delete(`/council-rooms/${roomId}/brainstorming/${boardId}`);
      setBoards(boards.filter(b => b.id !== boardId));
      if (selectedBoard?.id === boardId) {
        setSelectedBoard(null);
      }
      toast.success(t('toast.board_deleted'));
    } catch (error) {
      toast.error(t('toast.failed_to_delete_board'));
    }
  };
  
  const handleArchiveBoard = async (boardId) => {
    try {
      await api.patch(`/council-rooms/${roomId}/brainstorming/${boardId}`, { is_archived: true });
      fetchBoards();
      toast.success(t('toast.board_archived'));
    } catch (error) {
      toast.error(t('toast.failed_to_archive_board'));
    }
  };
  
  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="animate-spin w-6 h-6 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full"></div>
      </div>
    );
  }
  
  return (
    <div className="space-y-6">
      {/* Board List View */}
      {!selectedBoard ? (
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
              <Lightbulb size={20} className="text-amber-500" />
              Brainstorming Boards
            </h2>
            {canManage && (
              <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
                <DialogTrigger asChild>
                  <Button size="sm" className="btn-primary">
                    <Plus size={16} className="mr-1" />
                    Create Board
                  </Button>
                </DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>{t('councilRooms.brainstorm.createBoard')}</DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4">
                    <div>
                      <Label>{t('common.title')}</Label>
                      <Input
                        value={newBoard.title}
                        onChange={(e) => setNewBoard({ ...newBoard, title: e.target.value })}
                        placeholder="Enter board title"
                      />
                    </div>
                    <div>
                      <Label>{t('councilRooms.brainstorm.boardDescription')}</Label>
                      <Textarea
                        value={newBoard.description}
                        onChange={(e) => setNewBoard({ ...newBoard, description: e.target.value })}
                        placeholder={t('councilRooms.brainstorm.boardDescription')}
                      />
                    </div>
                    <div className="flex gap-4">
                      <div className="flex items-center gap-2">
                        <input
                          type="checkbox"
                          checked={newBoard.allow_voting}
                          onChange={(e) => setNewBoard({ ...newBoard, allow_voting: e.target.checked })}
                          id="allow_voting"
                        />
                        <Label htmlFor="allow_voting">{t('councilRooms.brainstorm.allowVoting')}</Label>
                      </div>
                      <div className="flex items-center gap-2">
                        <input
                          type="checkbox"
                          checked={newBoard.allow_comments}
                          onChange={(e) => setNewBoard({ ...newBoard, allow_comments: e.target.checked })}
                          id="allow_comments"
                        />
                        <Label htmlFor="allow_comments">{t('councilRooms.brainstorm.allowComments')}</Label>
                      </div>
                    </div>
                    <Button onClick={handleCreateBoard} className="btn-primary w-full">
                      {t('councilRooms.brainstorm.createBoard')}
                    </Button>
                  </div>
                </DialogContent>
              </Dialog>
            )}
          </div>
          
          {boards.length === 0 ? (
            <div className="text-center py-12 text-slate-400">
              <Lightbulb size={48} className="mx-auto mb-2 opacity-50" />
              <p>{t('councilRooms.brainstorm.noBoards')}</p>
              {canManage && <p className="text-sm">{t('councilRooms.brainstorm.noBoardsDesc')}</p>}
            </div>
          ) : (
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
              {boards.map((board) => (
                <div
                  key={board.id}
                  className="bg-white rounded-xl border border-slate-200 p-4 hover:shadow-md transition-shadow cursor-pointer"
                  onClick={() => fetchBoardDetails(board.id)}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-medium text-slate-900">{board.title}</h3>
                      <p className="text-sm text-slate-500 mt-1 line-clamp-2">
                        {board.description || 'No description'}
                      </p>
                    </div>
                    {board.is_archived && (
                      <Archive size={16} className="text-slate-400" />
                    )}
                  </div>
                  <div className="flex items-center gap-4 mt-4 text-sm text-slate-500">
                    <span className="flex items-center gap-1">
                      <Lightbulb size={14} />
                      {board.idea_count || 0} ideas
                    </span>
                    <span className="flex items-center gap-1">
                      <ThumbsUp size={14} />
                      {board.total_votes || 0} votes
                    </span>
                  </div>
                  {canManage && !board.is_archived && (
                    <div className="flex gap-2 mt-3 pt-3 border-t border-slate-100">
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleArchiveBoard(board.id);
                        }}
                      >
                        <Archive size={14} className="mr-1" />
                        Archive
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        className="text-red-500"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteBoard(board.id);
                        }}
                      >
                        <Trash size={14} />
                      </Button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        /* Board Detail View */
        <div>
          <div className="flex items-center justify-between mb-4">
            <button
              onClick={() => setSelectedBoard(null)}
              className="text-sm text-slate-600 hover:text-[var(--gcn-brand-primary)]"
            >
              ← Back to boards
            </button>
            <div className="flex items-center gap-2">
              <span className="text-sm text-slate-500">
                {selectedBoard.ideas?.length || 0} ideas
              </span>
              <Dialog open={ideaDialogOpen} onOpenChange={setIdeaDialogOpen}>
                <DialogTrigger asChild>
                  <Button size="sm" className="btn-primary">
                    <Plus size={16} className="mr-1" />
                    Add Idea
                  </Button>
                </DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>{t('councilRooms.brainstorm.addNewIdea')}</DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4">
                    <div>
                      <Label>{t('councilRooms.brainstorm.idea')}</Label>
                      <Textarea
                        value={newIdea.text}
                        onChange={(e) => setNewIdea({ ...newIdea, text: e.target.value })}
                        placeholder="What's your idea?"
                        rows={3}
                      />
                    </div>
                    <div>
                      <Label>{t('common.descriptionOptional')}</Label>
                      <Textarea
                        value={newIdea.description}
                        onChange={(e) => setNewIdea({ ...newIdea, description: e.target.value })}
                        placeholder="Add more details..."
                        rows={2}
                      />
                    </div>
                    <div>
                      <Label>{t('common.tagsCommaSeparated')}</Label>
                      <Input
                        value={newIdea.tags}
                        onChange={(e) => setNewIdea({ ...newIdea, tags: e.target.value })}
                        placeholder="innovation, quick-win, research"
                      />
                    </div>
                    <Button onClick={handleAddIdea} className="btn-primary w-full">
                      Submit Idea
                    </Button>
                  </div>
                </DialogContent>
              </Dialog>
            </div>
          </div>
          
          <div className="bg-white rounded-xl border border-slate-200 p-4 mb-4">
            <h2 className="text-xl font-semibold text-slate-900">{selectedBoard.title}</h2>
            {selectedBoard.description && (
              <p className="text-slate-600 mt-1">{selectedBoard.description}</p>
            )}
          </div>
          
          {/* Ideas List */}
          <div className="space-y-3">
            {selectedBoard.ideas?.length === 0 ? (
              <div className="text-center py-12 text-slate-400">
                <Lightbulb size={48} className="mx-auto mb-2 opacity-50" />
                <p>{t('councilRooms.brainstorm.noIdeasYet')}</p>
                <p className="text-sm">{t('councilRooms.brainstorm.beFirstToAddIdea')}</p>
              </div>
            ) : (
              selectedBoard.ideas?.map((idea) => (
                <div
                  key={idea.id}
                  className={`bg-white rounded-xl border border-slate-200 p-4 ${
                    idea.is_implemented ? 'border-green-200 bg-green-50' : ''
                  }`}
                >
                  <div className="flex items-start gap-4">
                    {/* Vote Button */}
                    {selectedBoard.allow_voting && (
                      <div className="flex flex-col items-center gap-1">
                        {idea.has_voted ? (
                          <Button
                            variant="ghost"
                            size="sm"
                            className="text-green-600 hover:text-green-700"
                            onClick={() => handleRemoveVote(idea.id)}
                          >
                            <ThumbsUp size={20} weight="fill" />
                          </Button>
                        ) : (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleVote(idea.id)}
                          >
                            <ThumbsUp size={20} />
                          </Button>
                        )}
                        <span className="text-sm font-medium text-slate-700">
                          {idea.votes?.length || 0}
                        </span>
                      </div>
                    )}
                    
                    {/* Idea Content */}
                    <div className="flex-1">
                      <div className="flex items-center gap-2">
                        <h3 className="font-medium text-slate-900">{idea.text}</h3>
                        {idea.is_implemented && (
                          <span className="px-2 py-0.5 bg-green-100 text-green-700 text-xs rounded-full">
                            Implemented
                          </span>
                        )}
                      </div>
                      {idea.description && (
                        <p className="text-sm text-slate-600 mt-1">{idea.description}</p>
                      )}
                      <div className="flex items-center gap-4 mt-2">
                        <span className="text-xs text-slate-500">
                          by {idea.created_by_name}
                        </span>
                        {idea.tags?.length > 0 && (
                          <div className="flex gap-1">
                            {idea.tags.map((tag, i) => (
                              <span
                                key={i}
                                className="px-2 py-0.5 bg-slate-100 text-slate-600 text-xs rounded"
                              >
                                {tag}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default BrainstormBoard;