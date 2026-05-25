import React, { useState, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import PropTypes from 'prop-types';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { Label } from '../ui/label';
import { toast } from 'sonner';
import { 
  BookOpen, 
  Link as LinkIcon, 
  Plus, 
  X, 
  Trash,
  LinkBreak,
  ShoppingCart,
  CurrencyDollar,
  Image as ImageIcon
} from '@phosphor-icons/react';

// Common book platforms
const PLATFORMS = [
  { id: 'amazon', name: 'Amazon', icon: '🟠' },
  { id: 'barnes_noble', name: 'Barnes & Noble', icon: '🔵' },
  { id: 'apple_books', name: 'Apple Books', icon: '🍎' },
  { id: 'kobo', name: 'Kobo', icon: '🔴' },
  { id: 'gumroad', name: 'Gumroad', icon: '🟣' },
  { id: 'leanpub', name: 'Leanpub', icon: '🟢' },
  { id: 'other', name: 'Other Platform', icon: '⚪' }
];

// Book Card Component for displaying books in solution detail
export const BookCard = ({ book, onDelete, canDelete = false }) => {
  if (!book) return null;

  return (
    <div className="flex gap-4 p-4 bg-slate-50 rounded-lg hover:bg-slate-100 group">
      {/* Cover Image */}
      <div className="flex-shrink-0 w-20 h-28 bg-slate-200 rounded overflow-hidden">
        {book.cover_url ? (
          <img 
            src={book.cover_url} 
            alt={book.title} 
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center">
            <BookOpen size={24} className="text-slate-400" />
          </div>
        )}
      </div>

      {/* Book Info */}
      <div className="flex-1 min-w-0">
        <h4 className="font-semibold text-slate-900 truncate">{book.title}</h4>
        {book.author && (
          <p className="text-sm text-slate-600">by {book.author}</p>
        )}
        {book.description && (
          <p className="text-sm text-slate-500 mt-1 line-clamp-2">{book.description}</p>
        )}
        
        {/* Price & Platform */}
        <div className="flex items-center gap-3 mt-2">
          {book.price && (
            <span className="flex items-center gap-1 text-sm font-medium text-green-600">
              <CurrencyDollar size={14} />
              {book.price}
            </span>
          )}
          {book.platform && (
            <span className="text-xs text-slate-500">
              {/* Single lookup for platform info */}
              {(function() {
                const platform = PLATFORMS.find(p => p.id === book.platform);
                return platform ? `${platform.icon} ${platform.name}` : book.platform;
              })()}
            </span>
          )}
        </div>

        {/* Purchase Link */}
        {book.purchase_url && (
          <Button 
            variant="outline" 
            size="sm" 
            className="mt-2" 
            asChild
          >
            <a 
              href={book.purchase_url} 
              target="_blank" 
              rel="noopener noreferrer"
              className="flex items-center gap-1"
            >
              <ShoppingCart size={14} />
              Buy Now
              <LinkBreak size={12} />
            </a>
          </Button>
        )}
      </div>

      {/* Delete Button - Always visible for accessibility, with hover highlight */}
      {canDelete && (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onDelete?.(book)}
          className="text-red-500 hover:text-red-700 hover:bg-red-50 opacity-100 sm:opacity-0 sm:group-hover:opacity-100 transition-opacity"
          aria-label={`Delete ${book.title}`}
        >
          <X size={16} />
        </Button>
      )}
    </div>
  );
};

// Book Form Component for adding books
export const BookForm = ({ onAdd, onCancel, disabled = false }) => {
  const [formData, setFormData] = useState({
    title: '',
    author: '',
    description: '',
    cover_url: '',
    price: '',
    platform: 'amazon',
    purchase_url: ''
  });
  const [adding, setAdding] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.title.trim()) {
      toast.error(t('toast.please_enter_a_book_title'));
      return;
    }
    
    if (!formData.purchase_url.trim()) {
      toast.error(t('toast.please_enter_a_purchase_url'));
      return;
    }

    setAdding(true);
    try {
      await onAdd?.(formData);
      // Reset form on success
      setFormData({
        title: '',
        author: '',
        description: '',
        cover_url: '',
        price: '',
        platform: 'amazon',
        purchase_url: ''
      });
      toast.success(t('toast.book_added_successfully'));
    } catch (error) {
      console.error('Failed to add book:', error);
      toast.error(t('toast.failed_to_add_book_please_try_again'));
    } finally {
      setAdding(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4 p-4 bg-slate-50 rounded-lg">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Title */}
        <div>
          <Label htmlFor="book-title">Title *</Label>
          <Input
            id="book-title"
            placeholder="Book title"
            value={formData.title}
            onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            disabled={disabled}
            required
          />
        </div>

        {/* Author */}
        <div>
          <Label htmlFor="book-author">Author</Label>
          <Input
            id="book-author"
            placeholder="Author name"
            value={formData.author}
            onChange={(e) => setFormData({ ...formData, author: e.target.value })}
            disabled={disabled}
          />
        </div>
      </div>

      {/* Description */}
      <div>
        <Label htmlFor="book-description">Description</Label>
        <Textarea
          id="book-description"
          placeholder="Brief description of the book"
          value={formData.description}
          onChange={(e) => setFormData({ ...formData, description: e.target.value })}
          disabled={disabled}
          rows={2}
        />
      </div>

      {/* Cover URL */}
      <div>
        <Label htmlFor="book-cover">Cover Image URL</Label>
        <Input
          id="book-cover"
          placeholder="https://example.com/cover.jpg"
          value={formData.cover_url}
          onChange={(e) => setFormData({ ...formData, cover_url: e.target.value })}
          disabled={disabled}
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Price */}
        <div>
          <Label htmlFor="book-price">Price</Label>
          <Input
            id="book-price"
            placeholder="$9.99"
            value={formData.price}
            onChange={(e) => setFormData({ ...formData, price: e.target.value })}
            disabled={disabled}
          />
        </div>

        {/* Platform */}
        <div>
          <Label htmlFor="book-platform">Platform</Label>
          <select
            id="book-platform"
            className="w-full px-3 py-2 border border-slate-200 rounded-md text-sm"
            value={formData.platform}
            onChange={(e) => setFormData({ ...formData, platform: e.target.value })}
            disabled={disabled}
          >
            {PLATFORMS.map((platform) => (
              <option key={platform.id} value={platform.id}>
                {platform.icon} {platform.name}
              </option>
            ))}
          </select>
        </div>

        {/* Purchase URL */}
        <div>
          <Label htmlFor="book-url">Purchase URL *</Label>
          <Input
            id="book-url"
            placeholder="https://amazon.com/..."
            value={formData.purchase_url}
            onChange={(e) => setFormData({ ...formData, purchase_url: e.target.value })}
            disabled={disabled}
            required
          />
        </div>
      </div>

      {/* Actions */}
      <div className="flex justify-end gap-2">
        {onCancel && (
          <Button type="button" variant="ghost" onClick={onCancel} disabled={disabled}>
            <X size={18} className="mr-2" />
            Cancel
          </Button>
        )}
        <Button type="submit" disabled={disabled || adding}>
          {adding ? 'Adding...' : (
            <>
              <Plus size={16} className="mr-1" />
              Add Book
            </>
          )}
        </Button>
      </div>
    </form>
  );
};

// Books Section Component for solution detail page
export const BookSection = ({ 
  books = [], 
  onAdd, 
  onDelete, 
  canEdit = false 
}) => {
  const [showForm, setShowForm] = useState(false);

  const handleAddBook = (bookData) => {
    onAdd?.(bookData);
    setShowForm(false);
  };

  return (
    <div className="gcn-card p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-slate-900 flex items-center gap-2">
          <BookOpen size={18} className="text-amber-600" />
          Related Books & eBooks
        </h3>
        {canEdit && !showForm && (
          <Button
            variant="outline"
            size="sm"
            onClick={() => setShowForm(true)}
          >
            <Plus size={16} className="mr-1" />
            Add Book
          </Button>
        )}
      </div>

      {/* Add Book Form */}
      {canEdit && showForm && (
        <div className="mb-4">
          <BookForm 
            onAdd={handleAddBook}
            onCancel={() => setShowForm(false)}
          />
        </div>
      )}

      {/* Books List */}
      {books.length > 0 ? (
        <div className="space-y-3">
          {books.map((book, index) => (
            <BookCard
              key={book.id || index}
              book={book}
              onDelete={canEdit ? onDelete : undefined}
              canDelete={canEdit}
            />
          ))}
        </div>
      ) : canEdit ? (
        <div className="text-center py-8 bg-slate-50 rounded-lg border-2 border-dashed border-slate-200">
          <BookOpen size={32} className="mx-auto text-slate-300 mb-2" />
          <p className="text-sm text-slate-500">
            No books yet. Add books or eBooks you're selling.
          </p>
        </div>
      ) : (
        <p className="text-sm text-slate-500 text-center py-4">
          No related books or eBooks.
        </p>
      )}
    </div>
  );
};

// Compact Book Display for Solutions Page
export const BookBadge = ({ books }) => {
  if (!books || books.length === 0) return null;

  return (
    <div className="flex items-center gap-2 mt-2">
      <BookOpen size={14} className="text-amber-500" />
      <span className="text-xs text-slate-600">
        {books.length} Book{books.length !== 1 ? 's' : ''} Available
      </span>
    </div>
  );
};

// PropTypes for all components
BookCard.propTypes = {
  book: PropTypes.shape({
    id: PropTypes.oneOfType([PropTypes.string, PropTypes.number]),
    title: PropTypes.string.isRequired,
    author: PropTypes.string,
    description: PropTypes.string,
    cover_url: PropTypes.string,
    price: PropTypes.string,
    platform: PropTypes.string,
    purchase_url: PropTypes.string
  }),
  onDelete: PropTypes.func,
  canDelete: PropTypes.bool
};

BookForm.propTypes = {
  onAdd: PropTypes.func.isRequired,
  onCancel: PropTypes.func,
  disabled: PropTypes.bool
};

BookSection.propTypes = {
  books: PropTypes.arrayOf(PropTypes.object),
  onAdd: PropTypes.func,
  onDelete: PropTypes.func,
  canEdit: PropTypes.bool
};

BookBadge.propTypes = {
  books: PropTypes.arrayOf(PropTypes.object)
};

export default BookCard;