import React, { useState, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { toast } from 'sonner';
import { 
  YoutubeLogo, 
  Video, 
  Link, 
  Trash, 
  Eye,
  Play,
  X,
  CaretRight
} from '@phosphor-icons/react';

// Video Embed Component for inline video viewing
export const VideoEmbed = ({ 
  url, 
  title, 
  thumbnail, 
  onRemove, 
  canDelete = false,
  autoplay = false 
}) => {
  const embedUrl = useMemo(() => {
    if (!url) return null;
    
    // YouTube patterns
    const youtubePatterns = [
      /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})/,
      /youtube\.com\/shorts\/([a-zA-Z0-9_-]{11})/
    ];
    
    for (const pattern of youtubePatterns) {
      const match = url.match(pattern);
      if (match) {
        const videoId = match[1];
        const autoplayParam = autoplay ? '&autoplay=1' : '';
        return `https://www.youtube.com/embed/${videoId}?rel=0${autoplayParam}`;
      }
    }
    
    // Vimeo patterns
    const vimeoMatch = url.match(/vimeo\.com\/(\d+)/);
    if (vimeoMatch) {
      return `https://player.vimeo.com/video/${vimeoMatch[1]}${autoplay ? '?autoplay=1' : ''}`;
    }
    
    // Direct video links - return as is for HTML5 video
    if (url.match(/\.(mp4|webm|ogg)(\?.*)?$/i)) {
      return url;
    }
    
    // If it's an iframe URL already
    if (url.includes('iframe')) {
      return url;
    }
    
    return null;
  }, [url, autoplay]);

  if (!embedUrl) return null;

  const isYoutube = embedUrl.includes('youtube.com/embed') || embedUrl.includes('youtu.be');
  const isVimeo = embedUrl.includes('vimeo.com');
  const isHtml5Video = embedUrl.match(/\.(mp4|webm|ogg)(\?.*)?$/i);

  return (
    <div className="relative group rounded-lg overflow-hidden bg-slate-900">
      {isHtml5Video ? (
        <video
          src={embedUrl}
          controls
          className="w-full aspect-video"
          preload="metadata"
        >
          Your browser does not support the video tag.
        </video>
      ) : (
        <iframe
          src={embedUrl}
          className="w-full aspect-video"
          frameBorder="0"
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
          allowFullScreen
          title={title || 'Video'}
        />
      )}
      
      {canDelete && (
        <Button
          variant="destructive"
          size="sm"
          className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity"
          onClick={onRemove}
        >
          <Trash size={14} />
        </Button>
      )}
    </div>
  );
};

// Video Thumbnail Card for displaying videos in a grid
export const VideoCard = ({ video, onPlay, onDelete, canDelete = false }) => {
  const thumbnailUrl = useMemo(() => {
    if (video.thumbnail) return video.thumbnail;
    
    // Extract YouTube thumbnail
    const youtubeMatch = video.url?.match(/(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})/);
    if (youtubeMatch) {
      return `https://img.youtube.com/vi/${youtubeMatch[1]}/mqdefault.jpg`;
    }
    
    return null;
  }, [video]);

  const getProvider = () => {
    if (video.url?.includes('youtube.com') || video.url?.includes('youtu.be')) {
      return 'youtube';
    }
    if (video.url?.includes('vimeo.com')) {
      return 'vimeo';
    }
    return 'other';
  };

  return (
    <div className="relative group cursor-pointer rounded-lg overflow-hidden bg-slate-100 border border-slate-200 hover:border-slate-300 transition-colors">
      {/* Thumbnail */}
      <div 
        className="aspect-video relative"
        onClick={() => onPlay?.(video)}
      >
        {thumbnailUrl ? (
          <img 
            src={thumbnailUrl} 
            alt={video.title || 'Video thumbnail'}
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center bg-slate-200">
            <Video size={32} className="text-slate-400" />
          </div>
        )}
        
        {/* Play Button Overlay */}
        <div className="absolute inset-0 flex items-center justify-center bg-black/30 group-hover:bg-black/40 transition-colors">
          <div className="w-12 h-12 rounded-full bg-white/90 flex items-center justify-center shadow-lg group-hover:scale-110 transition-transform">
            <Play size={20} className="text-slate-800 ml-0.5" weight="fill" />
          </div>
        </div>
        
        {/* Provider Badge */}
        {getProvider() === 'youtube' && (
          <div className="absolute bottom-2 right-2">
            <YoutubeLogo size={16} className="text-white drop-shadow" weight="fill" />
          </div>
        )}
      </div>
      
      {/* Info */}
      <div className="p-3">
        <p className="text-sm font-medium text-slate-900 line-clamp-2">
          {video.title || video.name || 'Video'}
        </p>
        {video.description && (
          <p className="text-xs text-slate-500 mt-1 line-clamp-1">
            {video.description}
          </p>
        )}
      </div>
      
      {/* Actions */}
      {canDelete && (
        <Button
          variant="ghost"
          size="sm"
          className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity text-white hover:bg-red-500"
          onClick={(e) => {
            e.stopPropagation();
            onDelete?.(video);
          }}
        >
          <X size={14} />
        </Button>
      )}
    </div>
  );
};

// Video Embed Modal for full-screen viewing
export const VideoModal = ({ video, open, onClose }) => {
  if (!video) return null;

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-4xl p-0 bg-black">
        <DialogHeader className="hidden" />
        <div className="relative">
          <VideoEmbed 
            url={video.url} 
            title={video.title}
            autoplay
          />
          <Button
            variant="ghost"
            className="absolute top-2 right-2 text-white hover:bg-white/20 z-10"
            onClick={onClose}
          >
            <X size={24} />
          </Button>
        </div>
        {video.title && (
          <div className="p-4 bg-slate-900 text-white">
            <h3 className="font-semibold">{video.title}</h3>
            {video.description && (
              <p className="text-sm text-slate-400 mt-1">{video.description}</p>
            )}
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

// Video Input Component for adding videos
export const VideoInput = ({ onAdd, disabled = false }) => {
  const { t } = useTranslation();
  const [url, setUrl] = useState('');
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(false);

  const handleAdd = async () => {
    if (!url.trim()) {
      toast.error(t('toast.please_enter_a_video_url'));
      return;
    }

    // Basic URL validation
    const validPatterns = [
      /youtube\.com/,
      /youtu\.be/,
      /vimeo\.com/,
      /\.(mp4|webm|ogg)(\?.*)?$/i
    ];
    
    const isValid = validPatterns.some(pattern => pattern.test(url));
    if (!isValid) {
      toast.error(t('solutions.validVideoUrl'));
      return;
    }

    setLoading(true);
    try {
      onAdd?.({
        url: url.trim(),
        title: title.trim() || 'Video',
        description: ''
      });
      setUrl('');
      setTitle('');
      toast.success(t('solutions.videoAdded'));
    } catch (error) {
      toast.error(t('solutions.failedToAddVideo'));
    } finally {
      setLoading(false);
    }
  };

  // YouTube link detection for preview
  const getYoutubeThumbnail = () => {
    const match = url.match(/(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})/);
    if (match) {
      return `https://img.youtube.com/vi/${match[1]}/mqdefault.jpg`;
    }
    return null;
  };

  const thumbnail = url ? getYoutubeThumbnail() : null;

  return (
    <div className="space-y-3">
      <Input
        placeholder="Video URL (YouTube, Vimeo, or direct video link)"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        disabled={disabled}
      />
      <Input
        placeholder="Video title (optional)"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        disabled={disabled}
      />
      
      {/* Preview thumbnail */}
      {thumbnail && (
        <div className="relative rounded-lg overflow-hidden bg-slate-100">
          <img 
            src={thumbnail} 
            alt="Video preview"
            className="w-full max-w-xs aspect-video object-cover"
          />
          <div className="absolute inset-0 flex items-center justify-center bg-black/30">
            <Play size={24} className="text-white" weight="fill" />
          </div>
        </div>
      )}
      
      <Button 
        onClick={handleAdd}
        disabled={disabled || loading || !url.trim()}
        className="w-full"
        variant="outline"
      >
        {loading ? 'Adding...' : (
          <>
            <CaretRight size={16} className="mr-1" />
            Add Video
          </>
        )}
      </Button>
    </div>
  );
};

// Video Section Component for solution detail page
export const VideoSection = ({ 
  videos = [], 
  onAdd, 
  onPlay, 
  onDelete, 
  canEdit = false 
}) => {
  const [showInput, setShowInput] = useState(false);

  return (
    <div className="gcn-card p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-slate-900 flex items-center gap-2">
          <YoutubeLogo size={18} className="text-red-500" weight="fill" />
          Videos
        </h3>
        {canEdit && !showInput && (
          <Button
            variant="outline"
            size="sm"
            onClick={() => setShowInput(true)}
          >
            Add Video
          </Button>
        )}
      </div>

      {/* Add Video Input */}
      {canEdit && showInput && (
        <div className="mb-4 p-4 bg-slate-50 rounded-lg">
          <VideoInput 
            onAdd={(video) => {
              onAdd?.(video);
              setShowInput(false);
            }}
          />
          <Button
            variant="ghost"
            size="sm"
            className="mt-2"
            onClick={() => setShowInput(false)}
          >
            Cancel
          </Button>
        </div>
      )}

      {/* Video Grid */}
      {videos.length > 0 ? (
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          {videos.map((video, index) => (
            <VideoCard
              key={video.id || index}
              video={video}
              onPlay={onPlay}
              onDelete={canEdit ? onDelete : undefined}
              canDelete={canEdit}
            />
          ))}
        </div>
      ) : canEdit ? (
        <div className="text-center py-8 bg-slate-50 rounded-lg border-2 border-dashed border-slate-200">
          <Video size={32} className="mx-auto text-slate-300 mb-2" />
          <p className="text-sm text-slate-500">
            No videos yet. Add YouTube or other video links.
          </p>
        </div>
      ) : (
        <p className="text-sm text-slate-500 text-center py-4">
          No videos shared yet.
        </p>
      )}
    </div>
  );
};

export default VideoEmbed;