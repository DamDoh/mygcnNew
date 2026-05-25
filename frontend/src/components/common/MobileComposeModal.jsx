import React, { useState, useRef, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { feedAPI } from '../../lib/api';
import { offlineQueue, ACTION_TYPES } from '../../lib/offlineQueue';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { toast } from 'sonner';
import { useHapticFeedback } from '../../hooks/useHapticFeedback';
import {
  X,
  Image,
  ChartBar,
  Globe,
  UsersThree,
  Plus,
  Minus,
  Calendar,
  PaperPlaneTilt,
  Camera
} from '@phosphor-icons/react';

export const MobileComposeModal = ({ isOpen, onClose }) => {
  const { t } = useTranslation();
  const { user } = useAuth();
  const haptics = useHapticFeedback();
  const [newPost, setNewPost] = useState('');
  const [postImages, setPostImages] = useState([]);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [visibility, setVisibility] = useState('public');
  const [showPollCreator, setShowPollCreator] = useState(false);
  const [pollQuestion, setPollQuestion] = useState('');
  const [pollOptions, setPollOptions] = useState(['', '']);
  const [pollClosesAt, setPollClosesAt] = useState('');
  const [posting, setPosting] = useState(false);
  const [lastPostTime, setLastPostTime] = useState(0);
  const [keyboardHeight, setKeyboardHeight] = useState(0);

  const imageInputRef = useRef(null);

  // Handle keyboard appearance on mobile
  useEffect(() => {
    if (!isOpen || typeof window === 'undefined' || !window.visualViewport) return;

    const handleViewportChange = () => {
      const viewport = window.visualViewport;
      const screenHeight = window.screen.height;
      const viewportHeight = viewport.height;
      const keyboardOpen = screenHeight - viewportHeight > 150;
      setKeyboardHeight(keyboardOpen ? screenHeight - viewportHeight : 0);
    };

    window.visualViewport.addEventListener('resize', handleViewportChange);
    window.visualViewport.addEventListener('scroll', handleViewportChange);
    
    return () => {
      window.visualViewport.removeEventListener('resize', handleViewportChange);
      window.visualViewport.removeEventListener('scroll', handleViewportChange);
      setKeyboardHeight(0);
    };
  }, [isOpen]);

  if (!isOpen) return null;

  const handleImageSelect = async (e) => {
    const files = Array.from(e.target.files);
    if (files.length === 0) return;

    setUploadingImage(true);
    try {
      const uploadPromises = files.map(async (file) => {
        const formData = new FormData();
        formData.append('file', file);
        const response = await fetch('/api/storage/upload', {
          method: 'POST',
          body: formData,
          credentials: 'include'
        });
        if (!response.ok) throw new Error('Upload failed');
        const data = await response.json();
        return data.url;
      });

      const urls = await Promise.all(uploadPromises);
      setPostImages(prev => [...prev, ...urls].slice(0, 4)); // Max 4 images
    } catch (error) {
      toast.error(t('feed.imageUploadFailed'));
    } finally {
      setUploadingImage(false);
    }
  };

  const removeImage = (index) => {
    setPostImages(prev => prev.filter((_, i) => i !== index));
  };

  const handleCreatePost = async () => {
    if (!newPost.trim() && postImages.length === 0 && !showPollCreator) return;
    if (posting) return;
    if (Date.now() - lastPostTime < 5000) {
      haptics.warning();
      toast.error(t('feed.postCooldown', { seconds: 5 }));
      return;
    }
    
    haptics.medium();

    // Prepare post data
    const postData = {
      content: newPost.trim(),
      visibility: visibility,
      images: postImages
    };

    if (showPollCreator) {
      const validOptions = pollOptions.filter(o => o.trim());
      if (validOptions.length < 2) {
        toast.error(t('feed.pollMinOptions'));
        return;
      }
      postData.poll_question = pollQuestion.trim();
      postData.poll_options = validOptions;
      if (pollClosesAt) {
        postData.poll_expires_at = new Date(pollClosesAt).toISOString();
      }
    }

    // If offline, queue the action
    if (!navigator.onLine) {
      try {
        await offlineQueue.queueAction({
          type: ACTION_TYPES.POST_CREATE,
          endpoint: '/api/feed/posts',
          method: 'POST',
          data: postData,
          priority: 'high',
          metadata: {
            content: newPost.substring(0, 100),
            hasImages: postImages.length > 0,
            isPoll: showPollCreator
          }
        });
        haptics.success();
        toast.success(t('feed.postQueuedOffline'));
        setNewPost('');
        setPostImages([]);
        setVisibility('public');
        setShowPollCreator(false);
        setPollOptions(['', '']);
        setPollClosesAt('');
        setLastPostTime(Date.now());
        onClose();
      } catch (error) {
        haptics.error();
        toast.error(t('feed.offlineQueueFailed'));
      }
      return;
    }

    // Online: attempt direct API call
    setPosting(true);
    try {
      const response = await feedAPI.create(postData);
      haptics.success();
      toast.success(t('feed.postPublished'));
      setNewPost('');
      setPostImages([]);
      setVisibility('public');
      setShowPollCreator(false);
      setPollOptions(['', '']);
      setPollClosesAt('');
      setLastPostTime(Date.now());
      onClose();
    } catch (error) {
      haptics.error();
      if (error.response && error.response.status === 429) {
        const retryAfter = error.response.headers.get('Retry-After') || 60;
        toast.error(t('feed.rateLimitExceeded', { seconds: retryAfter }));
      } else {
        toast.error(t('feed.postFailed'));
      }
    } finally {
      setPosting(false);
    }
  };

  const handleClose = () => {
    if (newPost.trim() || postImages.length > 0 || showPollCreator) {
      if (!confirm(t('feed.confirmDelete'))) return;
    }
    setNewPost('');
    setPostImages([]);
    setShowPollCreator(false);
    setPollOptions(['', '']);
    setPollClosesAt('');
    onClose();
  };

  return (
    <div className="mobile-compose-modal fixed inset-0 z-50 bg-[var(--gcn-bg-base)] md:hidden">
      {/* Header */}
      <div className="sticky top-0 z-10 bg-[var(--gcn-bg-surface)] border-b border-[var(--border)] px-4 py-3 flex items-center justify-between">
        <button
          onClick={handleClose}
          className="h-11 w-11 flex items-center justify-center hover:bg-[var(--accent)] rounded-full transition-colors"
          aria-label={t('common.close')}
        >
          <X size={24} />
        </button>
        <h2 className="text-lg font-semibold">{t('feed.createPost')}</h2>
        <Button
          onClick={handleCreatePost}
          disabled={(!newPost.trim() && postImages.length === 0 && !showPollCreator) || posting}
          className="btn-primary px-4"
          data-testid="mobile-post-submit"
        >
          <PaperPlaneTilt size={18} className="mr-1" />
          {posting ? t('common.loading') : t('common.share')}
        </Button>
      </div>

      {/* Content */}
      <div className="p-4 overflow-y-auto" style={{ maxHeight: 'calc(100vh - 120px)' }}>
        {/* User info */}
        <div className="flex gap-3 mb-4">
          <div className="w-10 h-10 rounded-full bg-slate-200 flex items-center justify-center flex-shrink-0">
            {user?.avatar_url ? (
              <img src={user.avatar_url} alt="" className="w-full h-full rounded-full object-cover" />
            ) : (
              <span className="text-slate-500 text-sm">{user?.full_name?.charAt(0) || '?'}</span>
            )}
          </div>
          <div className="flex-1">
            <Textarea
              placeholder={t('feed.shareInsight')}
              className="min-h-[150px] resize-none border-0 bg-transparent focus:ring-0 text-base p-0"
              value={newPost}
              onChange={(e) => setNewPost(e.target.value)}
              autoFocus
            />
          </div>
        </div>

        {/* Image previews */}
        {postImages.length > 0 && (
          <div className="mt-4 grid grid-cols-2 gap-2">
            {postImages.map((img, index) => (
              <div key={index} className="relative aspect-square">
                <img
                  src={img}
                  alt={`Upload ${index + 1}`}
                  className="w-full h-full object-cover rounded-lg"
                />
                 <button
                   onClick={() => removeImage(index)}
                   className="absolute -top-2 -right-2 h-11 w-11 flex items-center justify-center bg-red-500 text-white rounded-full shadow-md"
                   aria-label="Remove image"
                 >
                   <X size={20} />
                 </button>
              </div>
            ))}
          </div>
        )}

        {/* Poll Creator */}
        {showPollCreator && (
          <div className="mt-4 p-4 rounded-xl border-2 border-dashed border-amber-300 bg-amber-50/50">
            <h4 className="text-sm font-semibold text-slate-800 mb-3 flex items-center gap-2">
              <ChartBar size={16} className="text-amber-600" />
              {t('feed.createPoll')}
            </h4>

            <div className="space-y-3">
              <div>
                <label className="text-xs text-slate-500 mb-1 block">{t('feed.pollQuestion')}</label>
                <Input
                  value={pollQuestion}
                  onChange={(e) => setPollQuestion(e.target.value)}
                  placeholder={t('feed.pollQuestion')}
                  className="text-sm"
                />
              </div>

              <div>
                <label className="text-xs text-slate-500 mb-1 block">{t('feed.pollOptions')}</label>
                <div className="space-y-2">
                  {pollOptions.map((option, index) => (
                    <div key={index} className="flex items-center gap-2">
                      <span className="text-xs font-mono text-slate-400 w-5">{index + 1}.</span>
                      <Input
                        value={option}
                        onChange={(e) => {
                          const updated = [...pollOptions];
                          updated[index] = e.target.value;
                          setPollOptions(updated);
                        }}
                        placeholder={`${t('feed.pollOption')} ${index + 1}`}
                        className="flex-1 text-sm"
                      />
                      {pollOptions.length > 2 && (
                        <button
                          onClick={() => setPollOptions(pollOptions.filter((_, i) => i !== index))}
                          className="p-2 text-slate-400 hover:text-red-500 transition-colors"
                        >
                          <Minus size={14} />
                        </button>
                      )}
                    </div>
                  ))}
                </div>
                {pollOptions.length < 6 && (
                  <button
                    onClick={() => setPollOptions([...pollOptions, ''])}
                    className="mt-2 flex items-center gap-1 text-xs text-amber-600 hover:text-amber-700 font-medium"
                  >
                    <Plus size={14} />
                    {t('feed.addOption')}
                  </button>
                )}
              </div>

              <div>
                <label className="text-xs text-slate-500 mb-1 block">{t('feed.pollCloses')}</label>
                <input
                  type="datetime-local"
                  value={pollClosesAt}
                  onChange={(e) => setPollClosesAt(e.target.value)}
                  min={new Date().toISOString().slice(0, 16)}
                  className="text-xs px-2 py-1 rounded border border-slate-200 bg-white text-slate-700 w-full"
                />
              </div>
            </div>
          </div>
        )}

        {/* Action buttons */}
        <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-200 pt-4">
          {/* Image Upload */}
          <input
            type="file"
            ref={imageInputRef}
            onChange={handleImageSelect}
            accept="image/*"
            capture="environment"
            multiple
            className="hidden"
          />
          <button
            onClick={() => {
              haptics.light();
              imageInputRef.current?.click();
            }}
            disabled={uploadingImage || postImages.length >= 4 || showPollCreator}
            className="flex items-center gap-2 px-3 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {uploadingImage ? (
              <div className="w-5 h-5 border-2 border-slate-300 border-t-amber-500 rounded-full animate-spin" />
            ) : (
              <Image size={20} />
            )}
            <span>{t('common.photo')}</span>
          </button>

          {/* Poll Button */}
          <button
            onClick={() => {
              haptics.light();
              setShowPollCreator(!showPollCreator);
            }}
            disabled={postImages.length > 0}
            className={`flex items-center gap-2 px-3 py-2 text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed rounded-lg ${
              showPollCreator ? 'text-amber-600 bg-amber-50' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            <ChartBar size={20} />
            <span>{t('feed.poll')}</span>
          </button>

          {/* Visibility Toggle */}
          <button
            onClick={() => {
              haptics.light();
              setVisibility(visibility === 'public' ? 'connections' : 'public');
            }}
            className="flex items-center gap-2 px-3 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
          >
            {visibility === 'public' ? (
              <>
                <Globe size={20} />
                <span>{t('feed.public')}</span>
              </>
            ) : (
              <>
                <UsersThree size={20} />
                <span>{t('feed.connectionsOnly')}</span>
              </>
            )}
          </button>

          <div className="flex-1" />

          <span className="text-xs text-slate-400">
            {newPost.length}/500
          </span>
        </div>
      </div>

      {/* Safe area padding for iOS */}
      <div className="h-safe-inset-bottom md:hidden" />
    </div>
  );
};
