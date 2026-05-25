import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { toast } from 'sonner';
import { 
  FilePdf, 
  Upload, 
  X, 
  Eye, 
  DownloadSimple, 
  ArrowLeft, 
  ArrowRight,
  MagnifyingGlassPlus,
  MagnifyingGlassMinus,
  File as Page,
  Spinner
} from '@phosphor-icons/react';

const MAX_PDF_SIZE = 25 * 1024 * 1024; // 25MB
const ALLOWED_TYPES = ['application/pdf'];

// PDF Viewer Component
export const PdfViewer = ({ url, title = null, onClose, accessLevel = 'read_only' }) => {
  const { t } = useTranslation();
  const displayTitle = title || t('solutions.pdfDocument');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [zoom, setZoom] = useState(100);

  if (!url) return null;

  const canDownload = accessLevel === 'read_and_download';

  return (
    <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-5xl w-full max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-slate-200">
          <div className="flex items-center gap-2">
            <FilePdf size={24} className="text-red-500" />
            <h3 className="font-semibold text-slate-900 truncate max-w-md">{displayTitle}</h3>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setZoom(z => Math.max(50, z - 25))}
              disabled={zoom <= 50}
            >
              <MagnifyingGlassMinus size={16} />
            </Button>
            <span className="text-sm text-slate-600 min-w-[50px] text-center">{zoom}%</span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setZoom(z => Math.min(200, z + 25))}
              disabled={zoom >= 200}
            >
              <MagnifyingGlassPlus size={16} />
            </Button>
            {canDownload && (
              <Button variant="outline" size="sm" asChild>
                <a href={url} target="_blank" rel="noopener noreferrer">
                  <DownloadSimple size={16} className="mr-1" />
                  Download
                </a>
              </Button>
            )}
            <Button variant="ghost" size="sm" onClick={onClose}>
              <X size={20} />
            </Button>
          </div>
        </div>

        {/* PDF Content */}
        <div className="flex-1 overflow-auto bg-slate-100 p-4">
          {loading && (
            <div className="flex items-center justify-center h-full">
              <div className="flex flex-col items-center gap-2 text-slate-500">
                <Spinner size={32} className="animate-spin" />
                <span>{t('solutions.loadingPdf')}</span>
              </div>
            </div>
          )}
          {error ? (
            <div className="flex items-center justify-center h-full">
              <div className="text-center text-red-500">
                <FilePdf size={48} className="mx-auto mb-2 opacity-50" />
                <p>{error}</p>
              </div>
            </div>
          ) : (
            <iframe
              src={`${url}#zoom=${zoom}`}
              className="w-full h-full min-h-[600px] bg-white shadow-lg rounded"
              onLoad={() => setLoading(false)}
              onError={() => {
                setLoading(false);
                setError(t('solutions.failedToLoadPdf'));
              }}
              title={title}
            />
          )}
        </div>
      </div>
    </div>
  );
};

// PDF Upload Component
export const PdfUpload = ({ solutionId, onUploadSuccess, disabled = false, defaultAccessLevel = 'read_only' }) => {
  const { t } = useTranslation();
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [accessLevel, setAccessLevel] = useState(defaultAccessLevel);

  const handleFileSelect = async (file) => {
    if (!file) return;

    // Validate file type
    if (!ALLOWED_TYPES.includes(file.type)) {
      toast.error(t('solutions.invalidFileType') || 'Invalid file type. Please select a PDF file.');
      return;
    }

    // Validate file size
    if (file.size > MAX_PDF_SIZE) {
      toast.error(t('solutions.fileTooLarge') || `File too large. Maximum size is ${MAX_PDF_SIZE / 1024 / 1024}MB`);
      return;
    }

    setUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('access_level', accessLevel);
      
      console.log('PDF Upload: Posting to', `/api/solutions/${solutionId}/upload-pdf`);
      const response = await fetch(`/api/solutions/${solutionId}/upload-pdf`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: formData
      });

      if (!response.ok) {
        const errorText = await response.text();
        console.error('PDF upload error:', response.status, errorText);
        throw new Error(`Failed to upload PDF: ${response.status} - ${errorText}`);
      }

      const data = await response.json();
      toast.success(t('solutions.pdfUploaded') || 'PDF uploaded successfully');
      onUploadSuccess?.(data);
    } catch (error) {
      console.error('PDF upload error:', error);
      toast.error(t('solutions.failedToUploadPdf') || 'Failed to upload PDF');
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files[0];
    handleFileSelect(file);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragActive(true);
  };

  const handleDragLeave = () => {
    setDragActive(false);
  };

  return (
    <div
      className={`relative border-2 border-dashed rounded-lg p-6 text-center transition-colors ${
        dragActive 
          ? 'border-blue-400 bg-blue-50' 
          : 'border-slate-300 hover:border-slate-400'
      } ${disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
      onDrop={disabled ? undefined : handleDrop}
      onDragOver={disabled ? undefined : handleDragOver}
      onDragLeave={disabled ? undefined : handleDragLeave}
    >
      <input
        type="file"
        accept=".pdf,application/pdf"
        onChange={(e) => handleFileSelect(e.target.files[0])}
        className="hidden"
        id="pdf-upload"
        disabled={disabled}
      />
      <label htmlFor="pdf-upload" className="cursor-pointer flex flex-col items-center">
        <Button type="button" variant="outline" size="sm" disabled={uploading || disabled}>
          <Upload size={16} className="mr-2" />
          {uploading ? t('solutions.uploading') : t('solutions.uploadPdf')}
        </Button>
        <FilePdf size={32} className="mx-auto text-slate-400 mb-2 mt-3" />
        {uploading ? (
          <div className="flex items-center justify-center gap-2 text-slate-600">
            <Spinner size={20} className="animate-spin" />
            <span>Uploading...</span>
          </div>
        ) : (
          <>
            <p className="text-sm font-medium text-slate-700">
              {t('solutions.dropPdfHere')}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              {t('solutions.maxPdfSize')}
            </p>
            {/* Access Level Selector */}
            <div className="mt-4 flex items-center justify-center gap-4">
              <label className="flex items-center gap-2 text-sm text-slate-600">
                <input
                  type="radio"
                  name="access_level"
                  value="read_only"
                  checked={accessLevel === 'read_only'}
                  onChange={(e) => setAccessLevel(e.target.value)}
                  className="text-blue-600 focus:ring-blue-500"
                />
                {t('solutions.readOnly')}
              </label>
              <label className="flex items-center gap-2 text-sm text-slate-600">
                <input
                  type="radio"
                  name="access_level"
                  value="read_and_download"
                  checked={accessLevel === 'read_and_download'}
                  onChange={(e) => setAccessLevel(e.target.value)}
                  className="text-blue-600 focus:ring-blue-500"
                />
                {t('solutions.readAndDownload')}
              </label>
            </div>
          </>
        )}
      </label>
    </div>
  );
};

// PDF Card Component for displaying PDFs in solution
export const PdfCard = ({ pdf, onView, onDelete, canDelete = false, canDownload = false }) => {
  if (!pdf) return null;

  return (
    <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg hover:bg-slate-100 group">
      <div className="flex-shrink-0">
        <FilePdf size={24} className="text-red-500" />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-slate-900 truncate">
          {pdf.name || pdf.title || 'PDF Document'}
        </p>
        {pdf.size && (
          <p className="text-xs text-slate-500">
            {(pdf.size / 1024 / 1024).toFixed(1)} MB
          </p>
        )}
        {pdf.access_level && (
          <p className="text-xs text-slate-400 mt-0.5">
            {pdf.access_level === 'read_only' ? '🔒 Read Only' : '📥 Read & Download'}
          </p>
        )}
      </div>
      <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onView?.(pdf)}
          title="View PDF"
        >
          <Eye size={16} />
        </Button>
        {canDownload && pdf.access_level === 'read_and_download' && (
          <Button
            variant="ghost"
            size="sm"
            asChild
          >
            <a href={pdf.url} target="_blank" rel="noopener noreferrer" title="Download PDF">
              <DownloadSimple size={16} />
            </a>
          </Button>
        )}
        {canDelete && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onDelete?.(pdf)}
            className="text-red-500 hover:text-red-700 hover:bg-red-50"
            title="Delete PDF"
          >
            <X size={16} />
          </Button>
        )}
      </div>
    </div>
  );
};

// PDF Section Component for solution detail page
export const PdfSection = ({ 
  pdfs = [], 
  solutionId,
  onUpload, 
  onView, 
  onDelete, 
  canEdit = false 
}) => {
  return (
    <div className="gcn-card p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-slate-900 flex items-center gap-2">
          <FilePdf size={18} />
          Documents
        </h3>
        {canEdit && onUpload && (
          <PdfUpload 
            solutionId={solutionId} 
            onUploadSuccess={onUpload}
            defaultAccessLevel="read_and_download"
          />
        )}
      </div>

      {pdfs.length > 0 ? (
        <div className="space-y-2">
          {pdfs.map((pdf, index) => (
            <PdfCard
              key={pdf.id || index}
              pdf={pdf}
              onView={onView}
              onDelete={canEdit ? onDelete : undefined}
              canDelete={canEdit}
              canDownload={true}
            />
          ))}
        </div>
      ) : canEdit ? (
        <div className="text-center py-8 bg-slate-50 rounded-lg border-2 border-dashed border-slate-200">
          <FilePdf size={32} className="mx-auto text-slate-300 mb-2" />
          <p className="text-sm text-slate-500">
            No documents yet. Upload PDFs to share resources.
          </p>
        </div>
      ) : (
        <p className="text-sm text-slate-500 text-center py-4">
          No documents shared yet.
        </p>
      )}
    </div>
  );
};

export default PdfViewer;