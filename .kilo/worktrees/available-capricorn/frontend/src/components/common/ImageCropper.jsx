import React, { useState, useRef, useCallback, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../ui/dialog';
import { Button } from '../ui/button';
import { Slider } from '../ui/slider';
import { 
  Crop, 
  ArrowsOut, 
  ArrowsIn,
  ArrowCounterClockwise,
  ArrowClockwise,
  Check,
  X
} from '@phosphor-icons/react';

/**
 * ImageCropper - Crop images before upload
 * 
 * Usage:
 * <ImageCropper 
 *   file={selectedFile}
 *   aspectRatio={1} // 1 for square, 16/9 for landscape, etc.
 *   onCrop={(blob, previewUrl) => handleCroppedImage(blob)}
 *   onCancel={() => setShowCropper(false)}
 * />
 */

// Aspect ratio presets
const ASPECT_PRESETS = [
  { label: 'Free', value: null, icon: 'free' },
  { label: '1:1', value: 1, icon: 'square' },
  { label: '4:3', value: 4/3, icon: 'landscape' },
  { label: '16:9', value: 16/9, icon: 'wide' },
  { label: '3:4', value: 3/4, icon: 'portrait' },
];

export const ImageCropper = ({ 
  file, 
  aspectRatio: initialAspectRatio = null,
  minWidth = 100,
  minHeight = 100,
  onCrop, 
  onCancel 
}) => {
  const { t } = useTranslation();
  const canvasRef = useRef(null);
  const imageRef = useRef(null);
  const containerRef = useRef(null);
  
  const [imageLoaded, setImageLoaded] = useState(false);
  const [imageSrc, setImageSrc] = useState(null);
  const [aspectRatio, setAspectRatio] = useState(initialAspectRatio);
  const [zoom, setZoom] = useState(1);
  const [rotation, setRotation] = useState(0);
  const [crop, setCrop] = useState({ x: 0, y: 0, width: 0, height: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const [processing, setProcessing] = useState(false);

  // Load image from file
  useEffect(() => {
    if (file) {
      const reader = new FileReader();
      reader.onload = (e) => {
        setImageSrc(e.target.result);
      };
      reader.readAsDataURL(file);
    }
  }, [file]);

  // Initialize crop area when image loads
  const handleImageLoad = useCallback(() => {
    const img = imageRef.current;
    if (!img) return;

    const containerWidth = 500;
    const containerHeight = 400;
    
    // Calculate initial crop area (centered, 80% of image)
    let cropWidth = Math.min(img.naturalWidth * 0.8, containerWidth);
    let cropHeight = Math.min(img.naturalHeight * 0.8, containerHeight);

    if (aspectRatio) {
      // Adjust to match aspect ratio
      if (cropWidth / cropHeight > aspectRatio) {
        cropWidth = cropHeight * aspectRatio;
      } else {
        cropHeight = cropWidth / aspectRatio;
      }
    }

    setCrop({
      x: (containerWidth - cropWidth) / 2,
      y: (containerHeight - cropHeight) / 2,
      width: cropWidth,
      height: cropHeight
    });

    setImageLoaded(true);
  }, [aspectRatio]);

  // Handle crop area dragging
  const handleMouseDown = (e) => {
    e.preventDefault();
    setIsDragging(true);
    setDragStart({ x: e.clientX - crop.x, y: e.clientY - crop.y });
  };

  const handleMouseMove = useCallback((e) => {
    if (!isDragging) return;

    const container = containerRef.current;
    if (!container) return;

    const rect = container.getBoundingClientRect();
    let newX = e.clientX - dragStart.x;
    let newY = e.clientY - dragStart.y;

    // Constrain to container bounds
    newX = Math.max(0, Math.min(newX, rect.width - crop.width));
    newY = Math.max(0, Math.min(newY, rect.height - crop.height));

    setCrop(prev => ({ ...prev, x: newX, y: newY }));
  }, [isDragging, dragStart, crop.width, crop.height]);

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  useEffect(() => {
    if (isDragging) {
      window.addEventListener('mousemove', handleMouseMove);
      window.addEventListener('mouseup', handleMouseUp);
      return () => {
        window.removeEventListener('mousemove', handleMouseMove);
        window.removeEventListener('mouseup', handleMouseUp);
      };
    }
  }, [isDragging, handleMouseMove]);

  // Update crop dimensions when aspect ratio changes
  useEffect(() => {
    if (!imageLoaded) return;
    
    if (aspectRatio) {
      setCrop(prev => {
        let newWidth = prev.width;
        let newHeight = prev.width / aspectRatio;
        
        // Make sure it fits in container
        if (newHeight > 400) {
          newHeight = 400;
          newWidth = newHeight * aspectRatio;
        }
        
        return {
          ...prev,
          width: newWidth,
          height: newHeight
        };
      });
    }
  }, [aspectRatio, imageLoaded]);

  // Rotate image
  const handleRotate = (direction) => {
    setRotation(prev => prev + (direction === 'left' ? -90 : 90));
  };

  // Generate cropped image
  const handleCrop = async () => {
    setProcessing(true);
    
    try {
      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');
      const img = imageRef.current;

      // Calculate actual crop coordinates based on displayed size
      const displayWidth = 500;
      const displayHeight = 400;
      const scaleX = img.naturalWidth / displayWidth;
      const scaleY = img.naturalHeight / displayHeight;

      const actualCrop = {
        x: crop.x * scaleX / zoom,
        y: crop.y * scaleY / zoom,
        width: crop.width * scaleX / zoom,
        height: crop.height * scaleY / zoom
      };

      // Set canvas size to crop size
      canvas.width = actualCrop.width;
      canvas.height = actualCrop.height;

      // Handle rotation
      if (rotation !== 0) {
        ctx.translate(canvas.width / 2, canvas.height / 2);
        ctx.rotate((rotation * Math.PI) / 180);
        ctx.translate(-canvas.width / 2, -canvas.height / 2);
      }

      // Draw cropped image
      ctx.drawImage(
        img,
        actualCrop.x,
        actualCrop.y,
        actualCrop.width,
        actualCrop.height,
        0,
        0,
        actualCrop.width,
        actualCrop.height
      );

      // Convert to blob
      canvas.toBlob((blob) => {
        const previewUrl = URL.createObjectURL(blob);
        onCrop(blob, previewUrl);
      }, 'image/jpeg', 0.92);

    } catch (error) {
      console.error('Crop failed:', error);
    } finally {
      setProcessing(false);
    }
  };

  return (
    <Dialog open={true} onOpenChange={onCancel}>
      <DialogContent className="sm:max-w-[600px] max-h-[90vh] overflow-hidden" data-testid="image-cropper-dialog">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Crop size={20} className="text-amber-600" />
            Crop Image
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-4">
          {/* Aspect Ratio Presets */}
          <div className="flex items-center gap-2 justify-center" data-testid="aspect-ratio-presets">
            {ASPECT_PRESETS.map((preset) => (
              <button
                key={preset.label}
                onClick={() => setAspectRatio(preset.value)}
                className={`px-3 py-1.5 text-sm rounded-lg transition-colors ${
                  aspectRatio === preset.value
                    ? 'bg-amber-500 text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
                data-testid={`aspect-ratio-${preset.label.replace(':', '-')}`}
              >
                {preset.label}
              </button>
            ))}
          </div>

          {/* Crop Area */}
          <div 
            ref={containerRef}
            className="relative w-full h-[400px] bg-slate-900 rounded-lg overflow-hidden"
          >
            {imageSrc && (
              <img
                ref={imageRef}
                src={imageSrc}
                alt={t('imageTools.cropPreviewAlt')}
                className="absolute inset-0 w-full h-full object-contain"
                style={{ 
                  transform: `scale(${zoom}) rotate(${rotation}deg)`,
                  transformOrigin: 'center'
                }}
                onLoad={handleImageLoad}
                draggable={false}
              />
            )}

            {/* Darkened overlay */}
            <div className="absolute inset-0 bg-black/50 pointer-events-none" />

            {/* Crop selection box */}
            {imageLoaded && (
              <div
                className="absolute border-2 border-white cursor-move"
                style={{
                  left: crop.x,
                  top: crop.y,
                  width: crop.width,
                  height: crop.height,
                  boxShadow: '0 0 0 9999px rgba(0,0,0,0.5)'
                }}
                onMouseDown={handleMouseDown}
              >
                {/* Corner handles */}
                <div className="absolute -top-1 -left-1 w-3 h-3 bg-white rounded-sm" />
                <div className="absolute -top-1 -right-1 w-3 h-3 bg-white rounded-sm" />
                <div className="absolute -bottom-1 -left-1 w-3 h-3 bg-white rounded-sm" />
                <div className="absolute -bottom-1 -right-1 w-3 h-3 bg-white rounded-sm" />
                
                {/* Grid lines */}
                <div className="absolute inset-0 pointer-events-none">
                  <div className="absolute top-1/3 left-0 right-0 border-t border-white/30" />
                  <div className="absolute top-2/3 left-0 right-0 border-t border-white/30" />
                  <div className="absolute left-1/3 top-0 bottom-0 border-l border-white/30" />
                  <div className="absolute left-2/3 top-0 bottom-0 border-l border-white/30" />
                </div>
              </div>
            )}
          </div>

          {/* Controls */}
          <div className="flex items-center justify-between">
            {/* Rotation */}
            <div className="flex items-center gap-2">
              <button
                onClick={() => handleRotate('left')}
                className="p-2 hover:bg-slate-100 rounded-lg transition-colors"
                title={t('imageTools.rotateLeft')}
                data-testid="rotate-left-btn"
              >
                <ArrowCounterClockwise size={20} />
              </button>
              <button
                onClick={() => handleRotate('right')}
                className="p-2 hover:bg-slate-100 rounded-lg transition-colors"
                title={t('imageTools.rotateRight')}
                data-testid="rotate-right-btn"
              >
                <ArrowClockwise size={20} />
              </button>
            </div>

            {/* Zoom */}
            <div className="flex items-center gap-3 flex-1 max-w-xs mx-4" data-testid="zoom-controls">
              <ArrowsIn size={18} className="text-slate-400" />
              <Slider
                value={[zoom]}
                onValueChange={([value]) => setZoom(value)}
                min={0.5}
                max={3}
                step={0.1}
                className="flex-1"
                data-testid="zoom-slider"
              />
              <ArrowsOut size={18} className="text-slate-400" />
              <span className="text-sm text-slate-500 w-12" data-testid="zoom-value">{Math.round(zoom * 100)}%</span>
            </div>

            {/* Reset */}
            <button
              onClick={() => {
                setZoom(1);
                setRotation(0);
              }}
              className="text-sm text-slate-500 hover:text-slate-700"
              data-testid="reset-btn"
            >
              Reset
            </button>
          </div>
        </div>

        <DialogFooter className="mt-4">
          <Button variant="outline" onClick={onCancel} data-testid="cancel-crop-btn">
            <X size={16} className="mr-1" />
            Cancel
          </Button>
          <Button 
            className="btn-gold" 
            onClick={handleCrop}
            disabled={processing || !imageLoaded}
            data-testid="apply-crop-btn"
          >
            {processing ? (
              <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />
            ) : (
              <Check size={16} className="mr-1" />
            )}
            Apply Crop
          </Button>
        </DialogFooter>

        {/* Hidden canvas for processing */}
        <canvas ref={canvasRef} className="hidden" />
      </DialogContent>
    </Dialog>
  );
};

export default ImageCropper;
