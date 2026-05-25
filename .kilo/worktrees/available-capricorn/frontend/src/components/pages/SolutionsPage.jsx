import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, useParams, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { solutionsAPI, consensusAPI, connectionsAPI } from '../../lib/api';
import { formatRelativeTime, formatDate, SECTORS, METRICS, truncateText } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { ConsensusRing, SectorVoteBreakdown } from '../common/ConsensusRing';
import { ImageCropper } from '../common/ImageCropper';
import { ImageLightbox } from '../common/ImageLightbox';
import { PdfSection, PdfViewer, PdfUpload } from '../common/PdfViewer';
import { VideoSection, VideoModal } from '../common/VideoEmbed';
import { BookSection } from '../common/BookCard';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { Label } from '../ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import { toast } from 'sonner';
import { useAuth } from '../../context/AuthContext';
import {
  Plus,
  MagnifyingGlass,
  Eye,
  GitFork,
  HandCoins,
  ThumbsUp,
  ThumbsDown,
  Minus,
  ArrowRight,
  ArrowLeft,
  Funnel,
  Sparkle,
  X,
  ArrowsDownUp,
  Image as ImageIcon,
  Upload,
  FilePdf,
  YoutubeLogo,
  BookOpen,
  PencilSimple,
  UserPlus,
  ShareNetwork,
  Globe,
  UsersThree,
  Trash,
  CheckCircle,
  Clock,
  Users,
  Check,
  List,
  SquaresFour,
  CaretLeft,
  CaretRight
} from '@phosphor-icons/react';

//==============================================================================
// UNIFIED SOLUTIONS PAGE COMPONENT
//==============================================================================
// This component consolidates Create, Edit, and Detail pages into a single unified
// interface with consistent styling, proper state management, and intuitive UX.
// All features are accessible from a single interface rather than divided across
// separate views.
//==============================================================================

const SolutionsPage = () => {
  const navigate = useNavigate();
  const { solutionId } = useParams();
  const location = useLocation();
  const { t } = useTranslation();
  const { user } = useAuth();
  
  // Derive view from URL
  const isEditRoute = location.pathname.endsWith('/edit');
  const initialView = solutionId ? (isEditRoute ? 'edit' : 'detail') : 'list';
  
  // Main page state
  const [view, setView] = useState(initialView); // 'list' | 'detail' | 'create'
  const [solutions, setSolutions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ sector: '', metric: '' });
  const [searchQuery, setSearchQuery] = useState('');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [sortBy, setSortBy] = useState('recent');
  const limit = 12;

  // Current solution data when viewing/editing
  const [currentSolution, setCurrentSolution] = useState(null);
  const [consensusState, setConsensusState] = useState(null);
  
  // Loading states
  const [loadingSolution, setLoadingSolution] = useState(false);

  // Fetch solutions list
  useEffect(() => {
    if (view === 'list') {
      fetchSolutions();
    }
  }, [filters, page, sortBy, view]);

  // Sync view with URL changes
  useEffect(() => {
    if (solutionId) {
      setView(location.pathname.endsWith('/edit') ? 'edit' : 'detail');
    } else if (!location.pathname.includes('/solutions/')) {
      // Only reset to list if we're on /solutions base path
      if (view !== 'create') setView('list');
    }
  }, [solutionId, location.pathname]);

  // Fetch single solution when viewing
  useEffect(() => {
    if (solutionId && (view === 'detail' || view === 'edit')) {
      fetchSolutionData(solutionId);
    }
  }, [solutionId, view]);

  const fetchSolutions = async () => {
    setLoading(true);
    try {
      const params = { skip: (page - 1) * limit, limit, sort: sortBy };
      if (filters.sector) params.sector = filters.sector;
      if (filters.metric) params.metric = filters.metric;
      
      const response = await solutionsAPI.list(params);
      setSolutions(response.data.solutions || []);
      setTotal(response.data.total || 0);
      setTotalPages(Math.ceil((response.data.total || 0) / limit));
    } catch (error) {
      console.error('Failed to fetch solutions:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchSolutionData = async (id) => {
    setLoadingSolution(true);
    try {
      const [solutionRes, consensusRes] = await Promise.all([
        solutionsAPI.get(id),
        consensusAPI.getState(id)
      ]);
      setCurrentSolution(solutionRes.data);
      setConsensusState(consensusRes.data);
    } catch (error) {
      console.error('Failed to fetch solution:', error);
      toast.error(t('solutions.solutionNotFound'));
      navigate('/solutions');
    } finally {
      setLoadingSolution(false);
    }
  };

  const handleCreateSuccess = () => {
    navigate('/solutions');
    fetchSolutions();
  };

  const filteredSolutions = solutions.filter(s => 
    searchQuery === '' || 
    s.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
    s.body.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Render based on view
  if (view === 'detail' || view === 'edit') {
    if (loadingSolution) {
      return (
        <div className="min-h-screen bg-[var(--gcn-bg-base)]">
          <Navigation />
          <div className="max-w-5xl mx-auto px-4 py-8">
            <div className="animate-pulse space-y-6">
              <div className="h-8 bg-slate-200 rounded w-3/4" />
              <div className="h-4 bg-slate-100 rounded w-1/2" />
              <div className="h-64 bg-slate-100 rounded" />
            </div>
          </div>
        </div>
      );
    }
    if (!currentSolution) {
      return (
        <div className="min-h-screen bg-[var(--gcn-bg-base)]">
          <Navigation />
          <div className="max-w-5xl mx-auto px-4 py-8 text-center">
            <p className="text-slate-600">{t('solutions.solutionNotFound')}</p>
            <Button onClick={() => navigate('/solutions')} className="mt-4">
              <ArrowLeft size={18} className="mr-2" />
              {t('solutions.backToSolutions')}
            </Button>
          </div>
        </div>
      );
    }
    return (
      <SolutionDetailView
        solution={currentSolution}
        consensusState={consensusState}
        view={view}
        onBack={() => navigate('/solutions')}
        onEdit={() => navigate(`/solutions/${solutionId}/edit`)}
        onRefresh={() => fetchSolutionData(solutionId)}
        user={user}
      />
    );
  }

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="solutions-page">
      <Navigation />
      
      <main className="max-w-7xl mx-auto px-2 sm:px-4 py-6 md:py-8">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-serif font-bold text-slate-900 tracking-tight">{t('solutions.title')}</h1>
            <p className="text-slate-600 mt-1">{t('solutions.pageSubtitle')}</p>
          </div>
          
          <div className="flex items-center gap-4">
            <div className="text-right">
              <p className="text-sm text-slate-500">{t('solutions.solutionsCount', { count: total })}</p>
              <p className="text-xs text-slate-400">{filters.sector || filters.metric ? t('solutions.filtered') : t('solutions.showingAll')}</p>
            </div>
            <Button 
              className="btn-gold" 
              onClick={() => setView('create')}
              data-testid="create-solution-btn"
            >
              <Plus size={20} className="mr-1.5" />
              {t('solutions.newSolution')}
            </Button>
          </div>
        </div>

        {/* Create Form Inline (instead of Dialog for consistency) */}
        {view === 'create' && (
          <SolutionFormInline
            user={user}
            onSuccess={handleCreateSuccess}
            onCancel={() => navigate('/solutions')}
          />
        )}

        {/* Filters - Hide when creating */}
        {view === 'list' && (
          <div className="gcn-card p-4 mb-6">
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex-1 relative">
                <MagnifyingGlass size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                <Input
                  placeholder={t('solutions.searchSolutions')}
                  className="pl-10"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  data-testid="search-solutions"
                />
              </div>
              
              <div className="flex gap-3">
                <Select value={filters.sector || "all"} onValueChange={(v) => { setFilters({ ...filters, sector: v === "all" ? "" : v }); setPage(1); }}>
                  <SelectTrigger className="w-40" data-testid="filter-sector">
                    <Funnel size={16} className="mr-1" />
                    <SelectValue placeholder={t('network.allSectors')} />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">{t('network.allSectors')}</SelectItem>
                    {Object.entries(SECTORS).map(([key, info]) => (
                      <SelectItem key={key} value={key}>{t(`sectors.${key}.shortName`, { defaultValue: info.shortName })}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                
                <Select value={filters.metric || "all"} onValueChange={(v) => { setFilters({ ...filters, metric: v === "all" ? "" : v }); setPage(1); }}>
                  <SelectTrigger className="w-40" data-testid="filter-metric">
                    <SelectValue placeholder={t('solutions.allMetrics')} />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">{t('solutions.allMetrics')}</SelectItem>
                    {METRICS.map((m) => (
                      <SelectItem key={m} value={m} className="capitalize">{m}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>

                <Select value={sortBy} onValueChange={(v) => { setSortBy(v); setPage(1); }}>
                  <SelectTrigger className="w-36" data-testid="sort-solutions">
                    <ArrowsDownUp size={16} className="mr-1" />
                    <SelectValue placeholder="Sort" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="recent">{t('solutions.mostRecent')}</SelectItem>
                    <SelectItem value="popular">{t('solutions.mostPopular')}</SelectItem>
                    <SelectItem value="consensus">{t('solutions.highestConsensus')}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </div>
        )}

        {/* Solutions Grid */}
        {loading ? (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3, 4, 5, 6].map(i => (
              <div key={i} className="gcn-card p-6 animate-pulse">
                <div className="h-6 bg-slate-200 rounded w-3/4 mb-3" />
                <div className="h-4 bg-slate-100 rounded w-full mb-2" />
                <div className="h-4 bg-slate-100 rounded w-2/3" />
              </div>
            ))}
          </div>
        ) : view === 'list' && filteredSolutions.length === 0 ? (
          <div className="gcn-card p-12 text-center">
            <h3 className="font-semibold text-slate-700">{t('solutions.noSolutions')}</h3>
            <p className="text-sm text-slate-500 mt-1">
              {searchQuery ? t('solutions.adjustSearch') : t('solutions.beFirst')}
            </p>
            <Button 
              className="mt-4 btn-primary"
              onClick={() => setView('create')}
            >
              {t('solutions.create')}
            </Button>
          </div>
        ) : view === 'list' && (
          <>
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredSolutions.map((solution) => (
                <SolutionCard 
                  key={solution.id} 
                  solution={solution}
                  onClick={() => navigate(`/solutions/${solution.id}`)}
                />
              ))}
            </div>
            
            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-center gap-2 mt-8">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page === 1}
                  onClick={() => setPage(p => Math.max(1, p - 1))}
                >
                  <CaretLeft size={16} className="mr-1" />
                  Previous
                </Button>
                <span className="text-sm text-slate-600">
                  Page {page} of {totalPages} ({total} results)
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page >= totalPages}
                  onClick={() => setPage(p => p + 1)}
                >
                  Next
                  <CaretRight size={16} className="ml-1" />
                </Button>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
};

//==============================================================================
// SOLUTION CARD COMPONENT
//==============================================================================
const SolutionCard = ({ solution, onClick }) => {
  return (
    <div 
      className="gcn-card solution-card cursor-pointer"
      onClick={onClick}
      data-testid={`solution-card-${solution.id}`}
    >
      <div className="p-6">
        {/* Sector Tags */}
        <div className="flex flex-wrap gap-1.5 mb-3">
          {(solution.sector_tags || []).slice(0, 3).map(tag => (
            <SectorBadge key={tag} sector={tag} size="small" />
          ))}
          <span className={`px-2 py-0.5 text-xs metric-${solution.metric_category} rounded`}>
            {solution.metric_category}
          </span>
        </div>
        
        {/* Title & Body */}
        <h3 className="font-serif font-bold text-lg text-slate-900 dark:text-slate-100 leading-tight">
          {solution.title}
        </h3>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
          {truncateText(solution.body, 120)}
        </p>
        
        {/* Author */}
        <div className="flex items-center gap-2 mt-4 pt-4 border-t border-slate-100 dark:border-slate-700">
          <UserAvatar 
            user={{ full_name: solution.created_by_name, sector: solution.created_by_sector }}
            size="small"
          />
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-slate-700 dark:text-slate-300 truncate">{solution.created_by_name}</p>
            <p className="text-xs text-slate-400 dark:text-slate-500">{formatRelativeTime(solution.created_at)}</p>
          </div>
        </div>
        
        {/* Stats */}
        <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-100 dark:border-slate-700">
          <div className="flex items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
            <span className="flex items-center gap-1">
              <Eye size={14} />
              {solution.view_count || 0}
            </span>
            <span className="flex items-center gap-1">
              <ThumbsUp size={14} />
              {solution.votes?.agree || 0}
            </span>
          </div>
          
          {/* Mini Consensus */}
          <div className="flex items-center gap-2">
            <span className="font-mono text-sm font-semibold text-slate-700 dark:text-slate-300">
              {Math.round(solution.consensus_score || 0)}%
            </span>
            <div className="w-12 h-1.5 bg-slate-100 dark:bg-slate-700 rounded-full overflow-hidden">
              <div 
                className="h-full bg-green-500 transition-all"
                style={{ width: `${solution.consensus_score || 0}%` }}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

//==============================================================================
// INLINE CREATE/EDIT FORM COMPONENT
//==============================================================================
// Unified form that handles both creation and editing with consistent styling
const SolutionFormInline = ({ user, onSuccess, onCancel, existingSolution = null }) => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const isEditMode = !!existingSolution;
  
  const [loading, setLoading] = useState(false);
  const [suggestingTags, setSuggestingTags] = useState(false);
  const [aiTags, setAiTags] = useState([]);
  
  const [formData, setFormData] = useState({
    title: existingSolution?.title || '',
    body: existingSolution?.body || '',
    sector_tags: existingSolution?.sector_tags || [user?.sector || 'B'],
    metric_category: existingSolution?.metric_category || 'economic',
    custom_tags: existingSolution?.tags || [],
    imageFile: null,
    existingImage: existingSolution?.images?.[0] || null,
    pdfFile: null,
    existingPdfs: existingSolution?.documents || [],
    pdfAccessLevel: 'read_only',
    videoUrl: existingSolution?.videos?.[0]?.url || '',
    books: existingSolution?.books || []
  });
  
  const [uploadingImage, setUploadingImage] = useState(false);
  const [showImageCropper, setShowImageCropper] = useState(false);
  const [saving, setSaving] = useState(false);

  const handleSuggestTags = async () => {
    if (!formData.title && !formData.body) {
      toast.error(t('solutions.addTitleOrDesc'));
      return;
    }
    
    setSuggestingTags(true);
    try {
      const response = await solutionsAPI.suggestTags({
        title: formData.title,
        body: formData.body
      });
      setAiTags(response.data.tags || []);
      if (response.data.ai_generated) {
        toast.success(t('solutions.aiTagsGenerated'));
      }
    } catch (error) {
      toast.error(t('solutions.failedToGenerateTags'));
    } finally {
      setSuggestingTags(false);
    }
  };

  const addAiTag = (tag) => {
    if (!formData.custom_tags.includes(tag)) {
      setFormData({ ...formData, custom_tags: [...formData.custom_tags, tag] });
    }
    setAiTags(prev => prev.filter(t => t !== tag));
  };

  const removeCustomTag = (tag) => {
    setFormData({ ...formData, custom_tags: formData.custom_tags.filter(t => t !== tag) });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title || !formData.body) {
      toast.error(t('solutions.fillRequiredFields', t('toast.please_fill_in_all_required_fields')));
      return;
    }
    
    setSaving(true);
    try {
      const submitData = {
        title: formData.title,
        body: formData.body,
        sector_tags: formData.sector_tags,
        metric_category: formData.metric_category,
        tags: formData.custom_tags,
        video_url: formData.videoUrl,
        book_urls: formData.books,
      };
      
      let solutionId;
      
      if (isEditMode) {
        await solutionsAPI.update(existingSolution.id, submitData);
        solutionId = existingSolution.id;
        toast.success(t('solutions.updatedSuccessfully'));
      } else {
        const response = await solutionsAPI.create(submitData);
        solutionId = response.data?.id || response.id;
        toast.success(t('solutions.createdSuccessfully'));
      }
      
      // Upload image if selected
      if (formData.imageFile && solutionId) {
        setUploadingImage(true);
        try {
          await solutionsAPI.uploadImage(solutionId, formData.imageFile);
        } catch (imageError) {
          console.warn('Image upload failed:', imageError);
        } finally {
          setUploadingImage(false);
        }
      }
      
      // Upload PDF if selected
      if (formData.pdfFile && solutionId) {
        try {
          await solutionsAPI.uploadPdf(solutionId, formData.pdfFile);
        } catch (pdfError) {
          console.warn('PDF upload failed:', pdfError);
        }
      }
      
      onSuccess();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_save_solution'));
    } finally {
      setSaving(false);
    }
  };

  const toggleSector = (sector) => {
    const tags = formData.sector_tags.includes(sector)
      ? formData.sector_tags.filter(s => s !== sector)
      : [...formData.sector_tags, sector];
    setFormData({ ...formData, sector_tags: tags });
  };

  return (
    <div className="gcn-card mb-8">
      {/* Form Header */}
      <div className="p-6 border-b border-slate-100">
        <div className="flex items-center justify-between">
          <h2 className="text-2xl font-serif font-bold text-slate-900 flex items-center gap-3">
            <PencilSimple size={28} weight="duotone" className="text-[var(--gcn-brand-primary)]" />
            {isEditMode ? t('solutions.editSolution') : t('solutions.createSolution')}
          </h2>
          <Button type="button" variant="outline" size="sm" onClick={(e) => { e.preventDefault(); onCancel(); }}>
            <X size={18} className="mr-1" />
            {t('solutions.cancel')}
          </Button>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="p-6 space-y-6">
        {/* Title */}
        <div>
          <Label htmlFor="title">{t('forms.title')} *</Label>
          <Input
            id="title"
            placeholder={t('solutions.titlePlaceholder')}
            className="mt-1.5"
            value={formData.title}
            onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            required
            data-testid="solution-title-input"
          />
        </div>
        
        {/* Body/Description */}
        <div>
          <Label htmlFor="body">{t('forms.description')} *</Label>
          <Textarea
            id="body"
            placeholder={t('solutions.descPlaceholder')}
            className="mt-1.5 min-h-[200px]"
            value={formData.body}
            onChange={(e) => setFormData({ ...formData, body: e.target.value })}
            required
            data-testid="solution-body-input"
          />
          <p className="text-xs text-slate-500 mt-1">{formData.body.length} characters</p>
        </div>
        
        {/* Sector Tags */}
        <div>
          <Label>{t('forms.sectorTags')}</Label>
          <div className="flex flex-wrap gap-2 mt-1.5">
            {Object.entries(SECTORS).map(([key, info]) => (
              <button
                key={key}
                type="button"
                onClick={() => toggleSector(key)}
                className={`sector-badge sector-${key} cursor-pointer transition-opacity ${
                  formData.sector_tags.includes(key) ? 'opacity-100 ring-2 ring-offset-1' : 'opacity-40'
                }`}
                style={{ 
                  '--tw-ring-color': formData.sector_tags.includes(key) ? info.color : 'transparent'
                }}
                data-testid={`sector-tag-${key}`}
              >
                {t(`sectors.${key}.shortName`, { defaultValue: info.shortName })}
              </button>
            ))}
          </div>
        </div>
        
        {/* Metric Category */}
        <div>
          <Label>{t('forms.metricCategory')}</Label>
          <Select 
            value={formData.metric_category} 
            onValueChange={(v) => setFormData({ ...formData, metric_category: v })}
          >
            <SelectTrigger className="mt-1.5" data-testid="metric-select">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {METRICS.map((m) => (
                <SelectItem key={m} value={m} className="capitalize">{m}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        
        {/* AI Tag Suggestions - Unified from Create */}
        <div className="p-4 bg-gradient-to-r from-amber-50 to-orange-50 rounded-lg border border-amber-200">
          <div className="flex items-center justify-between mb-3">
            <Label className="flex items-center gap-2 text-amber-800">
              <Sparkle size={18} className="text-amber-600" weight="fill" />
              AI Tag Suggestions
            </Label>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleSuggestTags}
              disabled={suggestingTags || (!formData.title && !formData.body)}
              className="text-amber-700 border-amber-300 hover:bg-amber-100"
              data-testid="suggest-tags-btn"
            >
              {suggestingTags ? (
                <span className="flex items-center gap-1.5">
                  <div className="w-3 h-3 border-2 border-amber-300 border-t-amber-600 rounded-full animate-spin" />
                  Analyzing...
                </span>
              ) : (
                <>
                  <Sparkle size={14} className="mr-1" />
                  Suggest Tags
                </>
              )}
            </Button>
          </div>
          
          {/* AI Suggested Tags */}
          {aiTags.length > 0 && (
            <div className="mb-3">
              <p className="text-xs text-amber-700 mb-2">{t('solutions.clickToAdd')}</p>
              <div className="flex flex-wrap gap-2">
                {aiTags.map(tag => (
                  <button
                    key={tag}
                    type="button"
                    onClick={() => addAiTag(tag)}
                    className="px-2.5 py-1 text-xs bg-white border border-amber-300 text-amber-700 rounded-full hover:bg-amber-100 transition-colors flex items-center gap-1"
                    data-testid={`ai-tag-${tag}`}
                  >
                    <Plus size={12} />
                    {tag}
                  </button>
                ))}
              </div>
            </div>
          )}
          
          {/* Selected Custom Tags */}
          {formData.custom_tags.length > 0 && (
            <div>
              <p className="text-xs text-slate-600 mb-2">{t('solutions.selectedTags')}</p>
              <div className="flex flex-wrap gap-2">
                {formData.custom_tags.map(tag => (
                  <span
                    key={tag}
                    className="px-2.5 py-1 text-xs bg-amber-500 text-white rounded-full flex items-center gap-1"
                  >
                    {tag}
                    <button
                      type="button"
                      onClick={() => removeCustomTag(tag)}
                      className="hover:bg-amber-600 rounded-full p-0.5"
                    >
                      <X size={10} />
                    </button>
                  </span>
                ))}
              </div>
            </div>
          )}
          
          {aiTags.length === 0 && formData.custom_tags.length === 0 && (
            <p className="text-xs text-amber-600">
              Add content above, then click "Suggest Tags" to get AI-powered tag recommendations
            </p>
          )}
        </div>
        
        {/* Media Sections - Unified styling from Create */}
        <div className="border-t border-slate-100 pt-6 space-y-6">
          <h3 className="font-semibold text-slate-900">{t('solutions.resources')}</h3>
          
          {/* Image Upload Section */}
          <div className="gcn-card p-6">
            <div className="flex items-center justify-between mb-4">
              <h4 className="font-semibold text-slate-900 flex items-center gap-2">
                <ImageIcon size={18} className="text-blue-500" />
                {t('solutions.bannerImage')}
              </h4>
            </div>
            
            {formData.existingImage || formData.imageFile ? (
              <div className="relative aspect-video w-full rounded-lg overflow-hidden border border-slate-200 mb-4">
                <img 
                  src={formData.imageFile ? URL.createObjectURL(formData.imageFile) : formData.existingImage} 
                  alt="Solution banner preview" 
                  className="w-full h-full object-cover"
                />
                <button
                  type="button"
                  onClick={() => setFormData(prev => ({ ...prev, imageFile: null, existingImage: null }))}
                  className="absolute top-2 right-2 p-1 bg-black/50 rounded-full text-white hover:bg-black/70"
                >
                  <X size={16} />
                </button>
              </div>
            ) : (
              <div className="text-center py-8 bg-slate-50 rounded-lg border-2 border-dashed border-slate-200 mb-4">
                <ImageIcon size={32} className="mx-auto text-slate-300 mb-2" />
                <p className="text-sm text-slate-500">
                  {t('solutions.bannerImageHint')}
                </p>
              </div>
            )}
            
            <div className="flex gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={uploadingImage}
                onClick={() => document.getElementById('create-image-upload-input')?.click()}
              >
                <Upload size={16} className="mr-2" />
                {uploadingImage ? t('solutions.uploading') : t('solutions.uploadImage')}
              </Button>
              {(formData.imageFile || formData.existingImage) && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setShowImageCropper(true)}
                >
                  <Sparkle size={16} className="mr-2" />
                  {t('solutions.cropImage')}
                </Button>
              )}
            </div>
            <input
              id="create-image-upload-input"
              type="file"
              accept="image/jpeg,image/png,image/gif,image/webp"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
                if (!validTypes.includes(file.type)) {
                  toast.error(t('solutions.invalidImageType'));
                  return;
                }
                if (file.size > 10 * 1024 * 1024) {
                  toast.error(t('solutions.imageTooLarge'));
                  return;
                }
                setFormData(prev => ({ ...prev, imageFile: file }));
                setShowImageCropper(true);
              }}
              className="hidden"
            />
          </div>
          
          {/* Image Cropper Modal */}
          {showImageCropper && formData.imageFile && (
            <ImageCropper
              image={URL.createObjectURL(formData.imageFile)}
              onCrop={(blob) => {
                const croppedFile = new File([blob], 'solution-image.jpg', { type: 'image/jpeg' });
                setFormData(prev => ({ ...prev, imageFile: croppedFile }));
                setShowImageCropper(false);
              }}
              onClose={() => setShowImageCropper(false)}
              aspectRatio={16/9}
            />
          )}
          
          {/* PDF Documents Section */}
          <div className="gcn-card p-6">
            <div className="flex items-center justify-between mb-4">
              <h4 className="font-semibold text-slate-900 flex items-center gap-2">
                <FilePdf size={18} className="text-red-500" />
                {t('solutions.documents')}
              </h4>
            </div>
            
            {formData.pdfFile ? (
              <div className="relative p-4 bg-slate-50 rounded-lg border border-slate-200 mb-4">
                <div className="flex items-center gap-3">
                  <FilePdf size={24} className="text-red-500" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-slate-700 truncate">{formData.pdfFile.name}</p>
                    <p className="text-xs text-slate-500">{(formData.pdfFile.size / 1024 / 1024).toFixed(2)} MB</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setFormData(prev => ({ ...prev, pdfFile: null }))}
                    className="p-1 hover:bg-slate-200 rounded-full"
                  >
                    <X size={16} className="text-slate-500" />
                  </button>
                </div>
              </div>
            ) : (
              <div className="relative border-2 border-dashed rounded-lg p-6 text-center transition-colors border-slate-300 hover:border-slate-400 mb-4">
                <input
                  type="file"
                  accept=".pdf,application/pdf"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    if (file.type !== 'application/pdf') {
                      toast.error(t('solutions.invalidFileType'));
                      return;
                    }
                    if (file.size > 25 * 1024 * 1024) {
                      toast.error(t('solutions.fileTooLarge') || `File too large. Maximum size is 25MB`);
                      return;
                    }
                    setFormData(prev => ({ ...prev, pdfFile: file }));
                  }}
                  className="hidden"
                  id="create-pdf-upload-input"
                />
                <label htmlFor="create-pdf-upload-input" className="cursor-pointer flex flex-col items-center">
                  <FilePdf size={32} className="mx-auto text-slate-400 mb-2" />
                  <p className="text-sm font-medium text-slate-700">
                    {t('solutions.dropPdfHere')}
                  </p>
                  <p className="text-xs text-slate-500 mt-1">
                    {t('solutions.maxPdfSize')}
                  </p>
                </label>
              </div>
            )}
            
            {/* PDF Access Level Selector */}
            <div className="flex items-center justify-center gap-4">
              <label className="flex items-center gap-2 text-sm text-slate-600">
                <input
                  type="radio"
                  name="pdf_access_level"
                  value="read_only"
                  checked={formData.pdfAccessLevel === 'read_only'}
                  onChange={(e) => setFormData(prev => ({ ...prev, pdfAccessLevel: e.target.value }))}
                  className="text-blue-600 focus:ring-blue-500"
                />
                {t('solutions.readOnly')}
              </label>
              <label className="flex items-center gap-2 text-sm text-slate-600">
                <input
                  type="radio"
                  name="pdf_access_level"
                  value="read_and_download"
                  checked={formData.pdfAccessLevel === 'read_and_download'}
                  onChange={(e) => setFormData(prev => ({ ...prev, pdfAccessLevel: e.target.value }))}
                  className="text-blue-600 focus:ring-blue-500"
                />
                {t('solutions.readAndDownload')}
              </label>
            </div>
          </div>

          {/* Videos Section */}
          <div className="gcn-card p-6">
            <div className="flex items-center justify-between mb-4">
              <h4 className="font-semibold text-slate-900 flex items-center gap-2">
                <YoutubeLogo size={18} className="text-red-500" weight="fill" />
                {t('solutions.videos')}
              </h4>
            </div>
            
            {formData.videoUrl ? (
              <div className="relative p-4 bg-slate-50 rounded-lg border border-slate-200 mb-4">
                <div className="flex items-center gap-3">
                  <YoutubeLogo size={24} className="text-red-500" weight="fill" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-slate-700 truncate">{formData.videoUrl}</p>
                    <p className="text-xs text-slate-500">Video URL</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setFormData(prev => ({ ...prev, videoUrl: '' }))}
                    className="p-1 hover:bg-slate-200 rounded-full"
                  >
                    <X size={16} className="text-slate-500" />
                  </button>
                </div>
              </div>
            ) : (
              <div className="mb-4">
                <Input
                  placeholder={t('solutions.videoUrlPlaceholder')}
                  value={formData.videoUrl}
                  onChange={(e) => setFormData(prev => ({ ...prev, videoUrl: e.target.value }))}
                  className="mb-2"
                />
                <p className="text-xs text-slate-500">
                  {t('solutions.videoHint')}
                </p>
              </div>
            )}
          </div>

          {/* Books & Resources Section */}
          <div className="gcn-card p-6">
            <div className="flex items-center justify-between mb-4">
              <h4 className="font-semibold text-slate-900 flex items-center gap-2">
                <BookOpen size={18} className="text-amber-600" weight="fill" />
                {t('solutions.books')}
              </h4>
            </div>
            
            {formData.books && formData.books.length > 0 && (
              <div className="space-y-2 mb-4">
                {formData.books.map((bookUrl, index) => (
                  <div key={index} className="relative p-3 bg-slate-50 rounded-lg border border-slate-200 flex items-center gap-3">
                    <BookOpen size={20} className="text-amber-600" weight="fill" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-slate-700 truncate">{bookUrl}</p>
                      <p className="text-xs text-slate-500">Resource {index + 1}</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        const newBooks = formData.books.filter((_, i) => i !== index);
                        setFormData({ ...formData, books: newBooks });
                      }}
                      className="p-1 hover:bg-slate-200 rounded-full"
                    >
                      <X size={16} className="text-slate-500" />
                    </button>
                  </div>
                ))}
              </div>
            )}
            
            <div className="flex gap-2">
              <Input
                id="book-url-input"
                placeholder={t('solutions.bookUrlPlaceholder')}
                className="flex-1"
                onKeyPress={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    const input = e.target;
                    if (input.value) {
                      setFormData(prev => ({ 
                        ...prev, 
                        books: [...(prev.books || []), input.value] 
                      }));
                      input.value = '';
                    }
                  }
                }}
              />
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => {
                  const input = document.getElementById('book-url-input');
                  if (input?.value) {
                    setFormData(prev => ({ 
                      ...prev, 
                      books: [...(prev.books || []), input.value] 
                    }));
                    input.value = '';
                  }
                }}
              >
                {t('solutions.addBook')}
              </Button>
            </div>
          </div>
        </div>
        
        {/* Submit Buttons */}
        <div className="flex justify-end gap-3 pt-4 border-t border-slate-200">
          <Button 
            type="button" 
            variant="outline"
            onClick={(e) => { e.preventDefault(); onCancel(); }}
          >
            {t('solutions.cancel')}
          </Button>
          <Button 
            type="submit" 
            className="btn-gold" 
            disabled={saving || uploadingImage} 
            data-testid="submit-solution-btn"
          >
            {saving || uploadingImage ? (
              isEditMode ? t('solutions.saving') : t('solutions.creating')
            ) : (
              <>
                <ArrowRight size={18} className="mr-2" />
                {isEditMode ? t('solutions.saveChanges') : t('solutions.publishSolution')}
              </>
            )}
          </Button>
        </div>
      </form>
    </div>
  );
};

//==============================================================================
// INVITE COLLABORATOR DIALOG
//==============================================================================
const InviteCollaboratorDialog = ({ solutionId, open, onOpenChange, onSuccess, existingCollaborators = [], solution }) => {
  const { t } = useTranslation();
  const [searchTerm, setSearchTerm] = useState('');
  const [connections, setConnections] = useState([]);
  const [loading, setLoading] = useState(false);
  const [inviting, setInviting] = useState(null);
  const [searchMode, setSearchMode] = useState('smart'); // 'smart', 'all', 'skills'
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [suggestedUsers, setSuggestedUsers] = useState([]);

  useEffect(() => {
    if (!open) return;
    const fetchConnections = async () => {
      setLoading(true);
      try {
        const res = await connectionsAPI.list();
        const conns = res.data?.connections || res.data || [];
        // Filter out existing collaborators
        const filtered = conns.filter(c => !existingCollaborators.includes(c.id));
        setConnections(filtered);
      } catch {
        setConnections([]);
      } finally {
        setLoading(false);
      }
    };
    fetchConnections();
  }, [open, existingCollaborators]);

  // Fetch AI suggestions when dialog opens
  useEffect(() => {
    if (!open || !solution) return;
    const fetchSuggestions = async () => {
      try {
        // Use the findExperts API for AI-powered matching
        const res = await connectionsAPI.findExperts({
          challenge: solution.title,
          sector: solution.sector_tags?.[0],
          metric: solution.metric_category
        });
        const experts = res.data?.experts || res.data || [];
        setSuggestedUsers(experts.filter(e => !existingCollaborators.includes(e.id)));
        setShowSuggestions(true);
      } catch {
        // Silently fail - suggestions are optional
        setSuggestedUsers([]);
      }
    };
    fetchSuggestions();
  }, [open, solution, existingCollaborators]);

  // Filter connections based on matching skills/interests with solution
  const solutionKeywords = [
    ...(solution?.sector_tags || []),
    ...(solution?.metric_category ? [solution.metric_category] : [])
  ].filter(Boolean).map(k => k.toLowerCase());

  // Get title/description keywords (filtered to avoid matching on too many common words)
  const titleWords = (solution?.title?.split(' ') || [])
    .filter(w => w.length > 3)
    .map(w => w.toLowerCase());
  const descWords = (solution?.description?.split(' ') || [])
    .filter(w => w.length > 3)
    .map(w => w.toLowerCase());
  const allKeywords = [...solutionKeywords, ...titleWords, ...descWords];

  // Filter based on search mode
  const getFilteredConnections = () => {
    let filtered = connections;
    
    if (searchMode === 'skills') {
      // Filter to only show users with matching skills
      filtered = connections.filter(c => {
        const userSkills = [...(c.skills || []), ...(c.experience || [])].map(s => s.toLowerCase());
        const userSector = c.sector?.toLowerCase() || '';
        return allKeywords.some(keyword => 
          userSkills.some(skill => skill.includes(keyword) || keyword.includes(skill)) ||
          userSector.includes(keyword) ||
          keyword.includes(userSector)
        );
      });
    } else if (searchMode === 'smart') {
      // Smart mode - filter out non-matches when there's no search term
      if (!searchTerm) {
        filtered = connections.filter(c => {
          const userSkills = [...(c.skills || []), ...(c.experience || [])].map(s => s.toLowerCase());
          const userSector = c.sector?.toLowerCase() || '';
          return allKeywords.some(keyword => 
            userSkills.some(skill => skill.includes(keyword) || keyword.includes(skill)) ||
            userSector.includes(keyword) ||
            keyword.includes(userSector)
          );
        });
      }
    }
    
    // Apply search term filter
    if (searchTerm) {
      filtered = filtered.filter(c =>
        c.full_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        c.headline?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        (c.skills || []).some(s => s.toLowerCase().includes(searchTerm.toLowerCase())) ||
        (c.experience || []).some(e => e.toLowerCase().includes(searchTerm.toLowerCase()))
      );
    }
    
    return filtered;
  };

  const filtered = getFilteredConnections();

  // Sort to show matched users first
  const sortedFiltered = [...filtered].sort((a, b) => {
    const aSkills = [...(a.skills || []), ...(a.experience || [])].map(s => s.toLowerCase());
    const bSkills = [...(b.skills || []), ...(b.experience || [])].map(s => s.toLowerCase());
    const aSector = a.sector?.toLowerCase() || '';
    const bSector = b.sector?.toLowerCase() || '';
    
    // Sort by match quality
    const aMatchCount = allKeywords.filter(keyword => 
      aSkills.some(skill => skill.includes(keyword) || keyword.includes(skill)) ||
      aSector.includes(keyword)
    ).length;
    const bMatchCount = allKeywords.filter(keyword => 
      bSkills.some(skill => skill.includes(keyword) || keyword.includes(skill)) ||
      bSector.includes(keyword)
    ).length;
    
    if (aMatchCount !== bMatchCount) return bMatchCount - aMatchCount;
    const aMatch = aMatchCount > 0;
    const bMatch = bMatchCount > 0;
    if (aMatch && !bMatch) return -1;
    if (!aMatch && bMatch) return 1;
    return 0;
  });

  const handleInvite = async (userId) => {
    setInviting(userId);
    try {
      await solutionsAPI.inviteCollaborator(solutionId, { user_id: userId });
      toast.success(t('solutions.collaboratorAdded'));
      onSuccess();
      onOpenChange(false);
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.errors_generic')));
    } finally {
      setInviting(null);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{t('solutions.inviteCollaborator')}</DialogTitle>
        </DialogHeader>
        <div className="space-y-4">
          {solution && (
            <div className="text-xs text-slate-500 bg-blue-50 p-2 rounded flex items-center gap-2">
              <Sparkle size={12} className="text-blue-500" />
              <span>Showing connections matching: <strong>{solution.sector_tags?.[0] || solution.metric_category || solution.title?.slice(0, 30)}</strong></span>
            </div>
          )}
          <Input
            placeholder={t('solutions.searchConnections')}
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            data-testid="invite-search-input"
          />
          {/* Search Mode Toggles */}
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-500">Filter:</span>
            <button
              onClick={() => setSearchMode('smart')}
              className={`px-2 py-1 rounded ${searchMode === 'smart' ? 'bg-blue-100 text-blue-700 font-medium' : 'text-slate-500 hover:text-slate-700'}`}
            >
              <Sparkle size={10} className="inline mr-1" />
              Smart
            </button>
            <button
              onClick={() => setSearchMode('skills')}
              className={`px-2 py-1 rounded ${searchMode === 'skills' ? 'bg-blue-100 text-blue-700 font-medium' : 'text-slate-500 hover:text-slate-700'}`}
            >
              Skills Only
            </button>
            <button
              onClick={() => setSearchMode('all')}
              className={`px-2 py-1 rounded ${searchMode === 'all' ? 'bg-blue-100 text-blue-700 font-medium' : 'text-slate-500 hover:text-slate-700'}`}
            >
              All Connections
            </button>
          </div>
          <div className="max-h-64 overflow-y-auto space-y-2">
            {/* AI Suggestions Section */}
            {showSuggestions && suggestedUsers.length > 0 && (
              <div className="mb-4">
                <div className="flex items-center gap-2 text-xs text-purple-600 font-medium mb-2">
                  <Sparkle size={12} />
                  <span>AI Recommended Experts</span>
                </div>
                <div className="space-y-2">
                  {suggestedUsers.slice(0, 3).map((user) => (
                    <div key={user.id} className="flex items-center justify-between p-3 bg-purple-50 border border-purple-200 rounded-lg">
                      <div className="flex items-center gap-3 min-w-0">
                        <UserAvatar user={user} size="small" />
                        <div className="min-w-0">
                          <p className="text-sm font-medium text-slate-900 truncate">{user.full_name}</p>
                          <p className="text-xs text-purple-600 truncate">{user.match_reason || user.headline}</p>
                        </div>
                      </div>
                      <Button
                        size="sm"
                        variant="outline"
                        className="border-purple-300 text-purple-700 hover:bg-purple-100"
                        onClick={() => handleInvite(user.id)}
                        disabled={inviting === user.id}
                      >
                        {inviting === user.id ? (
                          <div className="w-3 h-3 border-2 border-purple-300 border-t-purple-600 rounded-full animate-spin" />
                        ) : (
                          <>{t('solutions.invite')}</>
                        )}
                      </Button>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {loading ? (
              <p className="text-sm text-slate-500 text-center py-4">{t('common.loading')}</p>
            ) : sortedFiltered.length > 0 ? (
              sortedFiltered.map((conn) => {
                const userSkills = [...(conn.skills || []), ...(conn.experience || [])];
                const userSector = conn.sector?.toLowerCase() || '';
                const userHeadline = conn.headline?.toLowerCase() || '';
                
                const matchedSkills = allKeywords.filter(keyword => 
                  userSkills.some(skill => 
                    skill.includes(keyword) || 
                    keyword.includes(skill.toLowerCase())
                  ) ||
                  userSector.includes(keyword) ||
                  keyword.includes(userSector) ||
                  userHeadline.includes(keyword)
                );
                const hasMatch = matchedSkills.length > 0;
                
                return (
                  <div key={conn.id} className={`flex items-center justify-between p-3 rounded-lg ${hasMatch ? 'bg-blue-50 border border-blue-200' : 'bg-slate-50'}`}>
                    <div className="flex items-center gap-3 min-w-0">
                      <UserAvatar user={conn} size="small" />
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <p className="text-sm font-medium text-slate-900 truncate">{conn.full_name}</p>
                          {hasMatch && (
                            <span className="text-xs text-blue-600 bg-blue-100 px-1.5 py-0.5 rounded flex items-center gap-1">
                              <Sparkle size={10} />
                              {matchedSkills.length} match{matchedSkills.length > 1 ? 'es' : ''}
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-slate-500 truncate">{conn.headline}</p>
                        {hasMatch && matchedSkills.length > 0 && (
                          <div className="flex flex-wrap gap-1 mt-1">
                            {matchedSkills.slice(0, 3).map((skill, idx) => (
                              <span key={idx} className="text-xs text-blue-700 bg-blue-50 px-1.5 py-0.5 rounded">
                                {skill}
                              </span>
                            ))}
                            {matchedSkills.length > 3 && (
                              <span className="text-xs text-blue-700">+{matchedSkills.length - 3}</span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => handleInvite(conn.id)}
                      disabled={inviting === conn.id}
                      data-testid={`invite-btn-${conn.id}`}
                    >
                      {inviting === conn.id ? (
                        <div className="w-3 h-3 border-2 border-slate-300 border-t-slate-600 rounded-full animate-spin" />
                      ) : (
                        <>{t('solutions.invite')}</>
                      )}
                    </Button>
                  </div>
                );
              })
            ) : (
              <p className="text-sm text-slate-500 text-center py-4">{t('solutions.noConnectionsFound')}</p>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

//==============================================================================
// SOLUTION DETAIL VIEW COMPONENT
//==============================================================================
// Unified detail view that shows solution with tabbed interface for viewing/editing
const SolutionDetailView = ({ solution, consensusState, view, onBack, onEdit, onRefresh, user }) => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { solutionId } = useParams();
  
  // Tab state
  const [activeTab, setActiveTab] = useState(view === 'edit' ? 'edit' : 'view');
  
  // State for view mode
  const [voting, setVoting] = useState(false);
  const [pledgeOpen, setPledgeOpen] = useState(false);
  const [shareDialogOpen, setShareDialogOpen] = useState(false);
  const [lightboxOpen, setLightboxOpen] = useState(false);
  const [lightboxIndex, setLightboxIndex] = useState(0);
  const [viewingPdf, setViewingPdf] = useState(null);
  const [playingVideo, setPlayingVideo] = useState(null);
  const [inviteDialogOpen, setInviteDialogOpen] = useState(false);
  const [relatedSolutions, setRelatedSolutions] = useState([]);
  const [pledges, setPledges] = useState(solution.pledges || []);
  
  // Check permissions
  const isAuthor = solution?.created_by === user?.id;
  const isAuthorOrCollaborator = isAuthor || solution?.collaborators?.includes(user?.id);

  // Fetch related solutions
  useEffect(() => {
    const fetchRelated = async () => {
      try {
        const res = await solutionsAPI.list({ limit: 3, sector: solution?.sector_tags?.[0] });
        const related = (res.data?.solutions || res.data || [])
          .filter(s => s.id !== solution?.id)
          .slice(0, 3);
        setRelatedSolutions(related);
      } catch {}
    };
    if (solution?.id) fetchRelated();
  }, [solution?.id]);

  // Handle removing a collaborator
  const handleRemoveCollaborator = async (collabId) => {
    try {
      await solutionsAPI.removeCollaborator(solutionId, collabId);
      toast.success(t('solutions.collaboratorRemoved'));
      onRefresh();
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.errors_generic')));
    }
  };

  // Handler for voting
  const handleVote = async (voteType) => {
    setVoting(true);
    try {
      const response = await consensusAPI.vote({
        solution_id: solutionId,
        vote_type: voteType.toUpperCase()
      });
      onRefresh();
      toast.success(t('solutions.voteRecorded'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.errors_generic'), t('toast.failed_to_vote')));
    } finally {
      setVoting(false);
    }
  };

  // Handler for forking
  const handleFork = async () => {
    try {
      const response = await solutionsAPI.fork(solutionId);
      toast.success(t('solutions.solutionForked'));
      navigate(`/solutions/${response.data.id}`);
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.errors_generic'), t('toast.failed_to_fork_solution')));
    }
  };

  // Sync tab with route
  useEffect(() => {
    if (view === 'edit') setActiveTab('edit');
  }, [view]);

  const handleTabChange = (value) => {
    setActiveTab(value);
    if (value === 'edit') {
      navigate(`/solutions/${solutionId}/edit`, { replace: true });
    } else {
      navigate(`/solutions/${solutionId}`, { replace: true });
    }
  };

  // If in edit mode, show form directly
  if (activeTab === 'edit' || view === 'edit') {
    // Determine the correct cancel behavior based on current view mode
    const handleCancelEdit = () => {
      if (view === 'edit') {
        // If in standalone edit mode (from URL /edit), navigate back to detail
        navigate(`/solutions/${solutionId}`);
      } else {
        // If in tabbed view, switch to view tab
        handleTabChange('view');
      }
    };
    return (
      <div className="min-h-screen bg-[var(--gcn-bg-base)]">
        <Navigation />
        <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
          <button 
            onClick={handleCancelEdit}
            className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-6"
          >
            <ArrowLeft size={18} />
            <span className="text-sm">{t('solutions.backToSolutions')}</span>
          </button>
          
          <SolutionFormInline
            user={user}
            existingSolution={solution}
            onSuccess={() => {
              handleCancelEdit();
              onRefresh();
            }}
            onCancel={handleCancelEdit}
          />
        </main>
      </div>
    );
  }

  // View mode with tabs
  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="solution-detail-page">
      <Navigation />
      
      <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
        {/* Back Button */}
        <button 
          onClick={onBack}
          className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-6"
        >
          <ArrowLeft size={18} />
          <span className="text-sm">{t('solutions.backToSolutions')}</span>
        </button>

        {/* Tabbed Interface */}
        <Tabs value={activeTab} onValueChange={handleTabChange} className="space-y-6">
          <TabsList className="bg-slate-100 p-1 rounded-lg">
            <TabsTrigger value="view" className="flex items-center gap-2" data-testid="tab-view">
              <Eye size={18} />
              {t('solutions.view')}
            </TabsTrigger>
            <TabsTrigger value="edit" className="flex items-center gap-2" data-testid="tab-edit" disabled={!isAuthorOrCollaborator}>
              <PencilSimple size={18} />
              {t('solutions.edit')}
            </TabsTrigger>
          </TabsList>
          
          <TabsContent value="view">
            <div className="grid lg:grid-cols-3 gap-8">
              {/* Main Content */}
              <div className="lg:col-span-2 space-y-6">
                {/* Header Card */}
                <div className="gcn-card p-6">
                  {/* Fork indicator */}
                  {solution.fork_of && (
                    <div className="flex items-center gap-2 text-sm text-slate-500 mb-3">
                      <GitFork size={16} />
                      <span>{t('solutions.forkedFrom')}</span>
                    </div>
                  )}
                  
                  {/* Tags */}
                  <div className="flex flex-wrap gap-2 mb-4">
                    {(solution.sector_tags || []).map(tag => (
                      <SectorBadge key={tag} sector={tag} showName />
                    ))}
                    <span className={`px-3 py-1 text-sm metric-${solution.metric_category} rounded capitalize`}>
                      {solution.metric_category}
                    </span>
                  </div>
                  
                  {/* Title */}
                  <h1 className="text-3xl font-serif font-bold text-slate-900 leading-tight">
                    {solution.title}
                  </h1>
                  
                  {/* Meta */}
                  <div className="flex flex-wrap items-center gap-4 mt-4 text-sm text-slate-500">
                    <span className="flex items-center gap-1">
                      <Clock size={16} />
                      {formatDate(solution.created_at)}
                    </span>
                    <span className="flex items-center gap-1">
                      <Eye size={16} />
                      {solution.view_count || 0} {t('solutions.views')}
                    </span>
                    <span className="flex items-center gap-1">
                      <Users size={16} />
                      {solution.collaborators?.length || 1} {t('solutions.collaborators')}
                    </span>
                  </div>
                  
                  {/* Author */}
                  <div className="flex items-center gap-3 mt-6 pt-6 border-t border-slate-100">
                    <UserAvatar 
                      user={{ 
                        full_name: solution.created_by_name, 
                        sector: solution.created_by_sector 
                      }} 
                      showSectorRing
                    />
                    <div>
                      <p className="font-medium text-slate-900">{solution.created_by_name}</p>
                      <p className="text-xs text-slate-500">
                        {t('solutions.author')} • {t(`sectors.${solution.created_by_sector}.name`, { defaultValue: SECTORS[solution.created_by_sector]?.name })}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Body Content */}
                <div className="gcn-card p-6">
                  <div className="prose prose-slate max-w-none">
                    <div className="whitespace-pre-wrap text-slate-700 leading-relaxed">
                      {solution.body}
                    </div>
                  </div>
                  
                  {/* Image Gallery */}
                  {(solution.images?.length > 0 || isAuthorOrCollaborator) && (
                    <div className="mt-6 pt-6 border-t border-slate-100">
                      <div className="flex items-center justify-between mb-4">
                        <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                          <ImageIcon size={18} />
                          {t('solutions.images')}
                        </h3>
                      </div>
                      
                      {solution.images?.length > 0 ? (
                        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                          {solution.images.map((imageUrl, index) => (
                            <div 
                              key={index}
                              className="relative group aspect-video rounded-lg overflow-hidden bg-slate-100 cursor-pointer"
                              onClick={() => {
                                setLightboxIndex(index);
                                setLightboxOpen(true);
                              }}
                            >
                              <img
                                src={imageUrl}
                                alt={`Solution image ${index + 1}`}
                                className="w-full h-full object-cover transition-transform group-hover:scale-105"
                              />
                              <div className="absolute inset-0 bg-black/0 group-hover:bg-black/20 transition-colors flex items-center justify-center">
                                <Eye size={24} className="text-white opacity-0 group-hover:opacity-100 transition-opacity" />
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : isAuthorOrCollaborator ? (
                        <div className="text-center py-8 bg-slate-50 rounded-lg border-2 border-dashed border-slate-200">
                          <ImageIcon size={32} className="mx-auto text-slate-300 mb-2" />
                          <p className="text-sm text-slate-500">{t('solutions.noImages')}</p>
                        </div>
                      ) : null}
                    </div>
                  )}
                </div>

                {/* Documents */}
                <PdfSection
                  pdfs={solution.documents || []}
                  canEdit={false}
                  solutionId={solutionId}
                  onView={(pdf) => setViewingPdf(pdf)}
                />

                {/* Videos */}
                <VideoSection
                  videos={solution.videos || []}
                  canEdit={false}
                  onPlay={(video) => setPlayingVideo(video)}
                />

                {/* Books */}
                <BookSection
                  books={solution.books || []}
                  canEdit={false}
                />

                {/* Collaborators */}
                <div className="gcn-card p-6">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                      <Users size={18} className="text-slate-500" />
                      {t('solutions.collaborators')}
                    </h3>
                    {isAuthor && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setInviteDialogOpen(true)}
                        data-testid="invite-collaborator-btn"
                      >
                        <Plus size={14} className="mr-1" />
                        {t('solutions.invite')}
                      </Button>
                    )}
                  </div>
                  {solution.collaborators_details?.length > 0 ? (
                    <div className="flex flex-wrap gap-3">
                      {solution.collaborators_details.map((collab) => (
                        <div 
                          key={collab.id}
                          className="flex items-center gap-2 px-3 py-2 bg-slate-50 rounded-lg group"
                        >
                          <button
                            onClick={() => navigate(`/profile/${collab.id}`)}
                            className="flex items-center gap-2 hover:opacity-80"
                          >
                            <UserAvatar user={collab} size="small" />
                            <span className="text-sm font-medium">{collab.full_name}</span>
                          </button>
                          <SectorBadge sector={collab.sector} size="small" />
                          {isAuthor && (
                            <button
                              onClick={() => handleRemoveCollaborator(collab.id)}
                              className="p-0.5 text-slate-400 hover:text-red-500 opacity-0 group-hover:opacity-100 transition-opacity"
                              title={t('solutions.removeCollaborator')}
                              data-testid={`remove-collab-${collab.id}`}
                            >
                              <X size={14} />
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-slate-500">{t('solutions.noCollaborators')}</p>
                  )}
                </div>

                {/* Pledges Section */}
                {pledges.length > 0 && (
                  <div className="gcn-card p-6">
                    <h3 className="font-semibold text-slate-900 mb-4">{t('solutions.pledges')}</h3>
                    <div className="space-y-3">
                      {pledges.slice(0, 5).map((pledge, i) => (
                        <div key={i} className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                          <p className="text-sm font-medium text-slate-800">{pledge.commitment}</p>
                          <p className="text-xs text-slate-500 mt-1">
                            {pledge.user_name || t('common.anonymous')} &bull; {new Date(pledge.created_at).toLocaleDateString()}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Sidebar */}
              <div className="space-y-6">
                {/* Consensus Panel */}
                <div className="gcn-card p-6">
                  <h3 className="font-semibold text-slate-900 mb-4 text-center">{t('solutions.consensusEngine')}</h3>
                  
                  <ConsensusRing
                    consensusScore={consensusState?.consensus_score || solution.consensus_score || 0}
                    votes={consensusState?.votes || solution.votes || {}}
                    sectorVotes={consensusState?.sector_votes || solution.sector_votes || {}}
                    threshold={consensusState?.threshold || 70}
                  />
                  
                  {/* Sector Vote Breakdown */}
                  <SectorVoteBreakdown
                    sectorVotes={consensusState?.sector_votes || solution.sector_votes || {}}
                  />
                  
                  {/* Voting Buttons */}
                  <div className="mt-6 pt-4 border-t border-slate-100">
                    <p className="text-sm text-slate-600 text-center mb-3">{t('solutions.castYourVote')}</p>
                    <div className="grid grid-cols-3 gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        className="flex flex-col items-center gap-1 h-auto py-3 text-green-600 hover:bg-green-50 hover:border-green-300"
                        onClick={() => handleVote('agree')}
                        disabled={voting}
                      >
                        <ThumbsUp size={20} weight="fill" />
                        <span className="text-xs font-medium">{t('solutions.agree')}</span>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        className="flex flex-col items-center gap-1 h-auto py-3 text-slate-500"
                        onClick={() => handleVote('abstain')}
                        disabled={voting}
                      >
                        <Minus size={20} weight="bold" />
                        <span className="text-xs font-medium">{t('solutions.abstain')}</span>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        className="flex flex-col items-center gap-1 h-auto py-3 text-red-600 hover:bg-red-50 hover:border-red-300"
                        onClick={() => handleVote('disagree')}
                        disabled={voting}
                      >
                        <ThumbsDown size={20} weight="fill" />
                        <span className="text-xs font-medium">{t('solutions.disagree')}</span>
                      </Button>
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <div className="gcn-card p-6">
                  <h3 className="font-semibold text-slate-900 mb-4">{t('solutions.actions')}</h3>
                  <div className="space-y-3">
                    <Button
                      variant="outline"
                      className="w-full justify-start text-amber-600 hover:bg-amber-50 hover:border-amber-300"
                      onClick={() => setShareDialogOpen(true)}
                    >
                      <ShareNetwork size={18} className="mr-2" />
                      {t('solutions.shareToFeed')}
                    </Button>
                    <Button
                      variant="outline"
                      className="w-full justify-start"
                      onClick={handleFork}
                    >
                      <GitFork size={18} className="mr-2" />
                      {t('solutions.forkRemix')}
                    </Button>
                    <Button
                      variant="outline"
                      className="w-full justify-start"
                      onClick={() => setPledgeOpen(!pledgeOpen)}
                    >
                      <HandCoins size={18} className="mr-2" />
                      {t('solutions.pledgeResources')}
                    </Button>
                  </div>
                  
                  {pledgeOpen && (
                    <PledgeForm 
                      solutionId={solutionId}
                      onSuccess={() => {
                        setPledgeOpen(false);
                        onRefresh();
                      }}
                    />
                  )}
                </div>

                {/* Related Solutions */}
                {relatedSolutions.length > 0 && (
                  <div className="lg:col-span-2 gcn-card p-6">
                    <h3 className="font-semibold text-slate-900 mb-4">{t('solutions.relatedSolutions')}</h3>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                      {relatedSolutions.map((rs) => (
                        <button
                          key={rs.id}
                          onClick={() => navigate(`/solutions/${rs.id}`)}
                          className="p-4 bg-slate-50 rounded-lg border border-slate-100 hover:border-[var(--gcn-brand-primary)] transition-colors text-left"
                          data-testid={`related-solution-${rs.id}`}
                        >
                          <h4 className="text-sm font-semibold text-slate-900 line-clamp-2">{rs.title}</h4>
                          <p className="text-xs text-slate-500 mt-1 line-clamp-2">{rs.body}</p>
                          <div className="flex gap-1 mt-2 flex-wrap">
                            {rs.sector_tags?.slice(0, 2).map(tag => (
                              <span key={tag} className={`sector-badge sector-${tag} text-[10px]`}>
                                {SECTORS[tag]?.shortName || tag}
                              </span>
                            ))}
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </TabsContent>
          
          <TabsContent value="edit">
            <SolutionFormInline
              user={user}
              existingSolution={solution}
              onSuccess={() => {
                handleTabChange('view');
                onRefresh();
              }}
              onCancel={() => handleTabChange('view')}
            />
          </TabsContent>
        </Tabs>
      </main>

      {/* Lightbox */}
      {lightboxOpen && solution.images?.length > 0 && (
        <ImageLightbox
          images={solution.images}
          initialIndex={lightboxIndex}
          onClose={() => setLightboxOpen(false)}
        />
      )}

      {/* PDF Viewer */}
      {viewingPdf && (
        <PdfViewer
          url={viewingPdf.url}
          title={viewingPdf.name}
          accessLevel={viewingPdf.access_level || 'read_only'}
          onClose={() => setViewingPdf(null)}
        />
      )}

      {/* Video Player */}
      <VideoModal
        video={playingVideo}
        open={!!playingVideo}
        onClose={() => setPlayingVideo(null)}
      />

      {/* Share To Feed Dialog */}
      <ShareToFeedDialog
        open={shareDialogOpen}
        onClose={() => setShareDialogOpen(false)}
        solutionId={solutionId}
        solutionTitle={solution.title}
      />

      {/* Invite Collaborator Dialog */}
      <InviteCollaboratorDialog
        solutionId={solutionId}
        open={inviteDialogOpen}
        onOpenChange={setInviteDialogOpen}
        onSuccess={onRefresh}
        existingCollaborators={solution.collaborators || []}
        solution={solution}
      />
    </div>
  );
};

//==============================================================================
// PLEDGE FORM COMPONENT
//==============================================================================
const PledgeForm = ({ solutionId, onSuccess }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    resource_type: 'time',
    amount: '',
    description: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await solutionsAPI.pledge(solutionId, formData);
      toast.success(t('solutions.pledgeAdded'));
      onSuccess();
    } catch (error) {
      toast.error(t(t('toast.errors_generic'), 'Failed to add pledge'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="mt-4 pt-4 border-t border-slate-100 space-y-3">
      <div>
        <label className="text-sm text-slate-600">{t('solutions.resourceType')}</label>
        <select
          className="w-full mt-1 px-3 py-2 border border-slate-200 rounded-md text-sm"
          value={formData.resource_type}
          onChange={(e) => setFormData({ ...formData, resource_type: e.target.value })}
        >
          <option value="time">{t('solutions.timeExpertise')}</option>
          <option value="funding">{t('solutions.funding')}</option>
          <option value="network">{t('solutions.networkAccess')}</option>
          <option value="other">{t('solutions.other')}</option>
        </select>
      </div>
      <div>
        <Textarea
          placeholder={t('solutions.describePledge')}
          className="min-h-[80px]"
          value={formData.description}
          onChange={(e) => setFormData({ ...formData, description: e.target.value })}
        />
      </div>
      <Button type="submit" className="w-full btn-primary" disabled={loading}>
        <CheckCircle size={18} className="mr-2" />
        {loading ? t('solutions.submitting') : t('solutions.confirmPledge')}
      </Button>
    </form>
  );
};

//==============================================================================
// SHARE TO FEED DIALOG COMPONENT
//==============================================================================
const ShareToFeedDialog = ({ open, onClose, solutionId, solutionTitle }) => {
  const { t } = useTranslation();
  const [visibility, setVisibility] = useState('public');
  const [comment, setComment] = useState('');
  const [loading, setLoading] = useState(false);

  const handleShare = async () => {
    setLoading(true);
    try {
      await solutionsAPI.shareToFeed(solutionId, {
        visibility,
        comment: comment.trim() || null
      });
      toast.success(t('solutions.solutionSharedToFeed'));
      setComment('');
      setVisibility('public');
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.errors_generic'), t('toast.failed_to_share_solution')));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <ShareNetwork size={20} className="text-amber-600" />
            {t('solutions.shareToFeed')}
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-4 mt-4">
          <div className="p-3 bg-slate-50 dark:bg-slate-700 rounded-lg border border-slate-200 dark:border-slate-600">
            <p className="text-sm font-medium text-slate-900 dark:text-slate-100 truncate">{solutionTitle}</p>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{t('solutions.solutionShared')}</p>
          </div>
          
          <div className="space-y-2">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">{t('solutions.whoCanSee')}</label>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setVisibility('public')}
                className={`flex flex-col items-center gap-2 p-4 rounded-lg border-2 transition-all ${
                  visibility === 'public'
                    ? 'border-amber-500 bg-amber-50 dark:bg-amber-900/20'
                    : 'border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600'
                }`}
              >
                <Globe size={24} className={visibility === 'public' ? 'text-amber-600' : 'text-slate-400'} />
                <span className="text-sm font-medium">{t('solutions.public')}</span>
              </button>
              <button
                type="button"
                onClick={() => setVisibility('connections')}
                className={`flex flex-col items-center gap-2 p-4 rounded-lg border-2 transition-all ${
                  visibility === 'connections'
                    ? 'border-amber-500 bg-amber-50 dark:bg-amber-900/20'
                    : 'border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600'
                }`}
              >
                <UsersThree size={24} className={visibility === 'connections' ? 'text-amber-600' : 'text-slate-400'} />
                <span className="text-sm font-medium">{t('solutions.connections')}</span>
              </button>
            </div>
          </div>
          
          <div>
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">{t('solutions.addComment')}</label>
            <Textarea
              placeholder={t('solutions.shareThoughts')}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              className="mt-1.5"
              rows={3}
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button variant="outline" onClick={onClose}>
              {t('solutions.cancel')}
            </Button>
            <Button
              className="btn-gold"
              onClick={handleShare}
              disabled={loading}
            >
              {loading ? (
                <span className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  {t('solutions.sharing')}
                </span>
              ) : (
                <>
                  <ShareNetwork size={16} className="mr-1.5" />
                  {t('solutions.share')}
                </>
              )}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default SolutionsPage;
