/**
 * @jest-environment jsdom
 */

import React from 'react';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { I18nextProvider } from 'react-i18next';
import i18n from 'i18n';
import { AuthProvider } from '../../context/AuthContext';
import { MobileComposeModal } from '../MobileComposeModal';
import { offlineQueue } from '../../lib/offlineQueue';

// Mock the offline queue
jest.mock('../../lib/offlineQueue', () => ({
  offlineQueue: {
    add: jest.fn(),
    getStats: jest.fn(() => ({ pending: 0, processing: 0, completed: 0, failed: 0 })),
  },
}));

// Mock feedAPI
jest.mock('../../lib/api', () => ({
  feedAPI: {
    createPost: jest.fn(),
  },
}));

describe('MobileComposeModal', () => {
  const defaultProps = {
    isOpen: true,
    onClose: jest.fn(),
    onPostCreated: jest.fn(),
  };

  const renderComponent = (props = {}) => {
    return render(
      <BrowserRouter>
        <AuthProvider>
          <I18nextProvider i18n={i18n}>
            <MobileComposeModal {...defaultProps} {...props} />
          </I18nextProvider>
        </AuthProvider>
      </BrowserRouter>
    );
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Rendering', () => {
    it('should not render when isOpen is false', () => {
      const { container } = render(
        <BrowserRouter>
          <AuthProvider>
            <I18nextProvider i18n={i18n}>
              <MobileComposeModal {...defaultProps} isOpen={false} />
            </I18nextProvider>
          </AuthProvider>
        </BrowserRouter>
      );
      expect(container.firstChild).toBeNull();
    });

    it('should render modal when isOpen is true', () => {
      renderComponent();
      expect(screen.getByRole('dialog')).toBeInTheDocument();
    });

    it('should render close button', () => {
      renderComponent();
      expect(screen.getByRole('button', { name: /close/i })).toBeInTheDocument();
    });

    it('should render post content textarea', () => {
      renderComponent();
      expect(screen.getByRole('textbox', { name: /what.*on your mind/i })).toBeInTheDocument();
    });

    it('should render character counter', () => {
      renderComponent();
      expect(screen.getByText(/0\/500/)).toBeInTheDocument();
    });

    it('should render image upload button', () => {
      renderComponent();
      expect(screen.getByRole('button', { name: /add image/i })).toBeInTheDocument();
    });

    it('should render poll creation button', () => {
      renderComponent();
      expect(screen.getByRole('button', { name: /add poll/i })).toBeInTheDocument();
    });

    it('should render visibility toggle', () => {
      renderComponent();
      expect(screen.getByRole('button', { name: /public/i })).toBeInTheDocument();
    });

    it('should render submit button', () => {
      renderComponent();
      const submitButton = screen.getByRole('button', { name: /post/i });
      expect(submitButton).toBeInTheDocument();
      expect(submitButton).toBeDisabled();
    });
  });

  describe('Form Validation', () => {
    it('should enable submit button when content is entered', () => {
      renderComponent();
      const textarea = screen.getByRole('textbox');
      fireEvent.change(textarea, { target: { value: 'Hello world' } });
      const submitButton = screen.getByRole('button', { name: /post/i });
      expect(submitButton).not.toBeDisabled();
    });

    it('should disable submit button when content is empty', () => {
      renderComponent();
      const textarea = screen.getByRole('textbox');
      fireEvent.change(textarea, { target: { value: 'Hello' } });
      fireEvent.change(textarea, { target: { value: '' } });
      const submitButton = screen.getByRole('button', { name: /post/i });
      expect(submitButton).toBeDisabled();
    });

    it('should show character count when typing', () => {
      renderComponent();
      const textarea = screen.getByRole('textbox');
      fireEvent.change(textarea, { target: { value: 'Hello' } });
      expect(screen.getByText(/5\/500/)).toBeInTheDocument();
    });

    it('should prevent typing more than 500 characters', () => {
      renderComponent();
      const textarea = screen.getByRole('textbox');
      const longText = 'a'.repeat(501);
      fireEvent.change(textarea, { target: { value: longText } });
      expect(textarea.value.length).toBeLessThanOrEqual(500);
    });
  });

  describe('Image Upload', () => {
    it('should handle image selection', async () => {
      renderComponent();
      const file = new File(['test'], 'test.png', { type: 'image/png' });
      const input = screen.getByLabelText(/add image/i).querySelector('input');
      
      await act(async () => {
        fireEvent.change(input, { target: { files: [file] } });
      });

      expect(screen.getByText(/test\.png/)).toBeInTheDocument();
    });

    it('should handle multiple image selection', async () => {
      renderComponent();
      const files = [
        new File(['test1'], 'test1.png', { type: 'image/png' }),
        new File(['test2'], 'test2.png', { type: 'image/png' }),
      ];
      const input = screen.getByLabelText(/add image/i).querySelector('input');
      
      await act(async () => {
        fireEvent.change(input, { target: { files } });
      });

      expect(screen.getAllByText(/test.*\.png/)).toHaveLength(2);
    });

    it('should remove image when remove button is clicked', async () => {
      renderComponent();
      const file = new File(['test'], 'test.png', { type: 'image/png' });
      const input = screen.getByLabelText(/add image/i).querySelector('input');
      
      await act(async () => {
        fireEvent.change(input, { target: { files: [file] } });
      });

      const removeButton = screen.getByRole('button', { name: /remove test\.png/i });
      fireEvent.click(removeButton);
      
      expect(screen.queryByText(/test\.png/)).not.toBeInTheDocument();
    });
  });

  describe('Poll Creation', () => {
    it('should toggle poll creator when button is clicked', () => {
      renderComponent();
      const pollButton = screen.getByRole('button', { name: /add poll/i });
      fireEvent.click(pollButton);
      expect(screen.getByText(/poll question/i)).toBeInTheDocument();
    });

    it('should add poll option when add option button is clicked', () => {
      renderComponent();
      fireEvent.click(screen.getByRole('button', { name: /add poll/i }));
      fireEvent.click(screen.getByRole('button', { name: /add option/i }));
      expect(screen.getAllByPlaceholderText(/option/i)).toHaveLength(3);
    });

    it('should remove poll option when remove button is clicked', () => {
      renderComponent();
      fireEvent.click(screen.getByRole('button', { name: /add poll/i }));
      fireEvent.click(screen.getByRole('button', { name: /add option/i }));
      const removeButtons = screen.getAllByRole('button', { name: /remove option/i });
      fireEvent.click(removeButtons[0]);
      expect(screen.getAllByPlaceholderText(/option/i)).toHaveLength(2);
    });
  });

  describe('Visibility Toggle', () => {
    it('should toggle between public and connections-only', () => {
      renderComponent();
      const visibilityButton = screen.getByRole('button', { name: /public/i });
      fireEvent.click(visibilityButton);
      expect(screen.getByRole('button', { name: /connections-only/i })).toBeInTheDocument();
    });
  });

  describe('Post Submission', () => {
    it('should create post when submit button is clicked', async () => {
      const { feedAPI } = require('../../lib/api');
      feedAPI.createPost.mockResolvedValue({
        id: '1',
        content: 'Test post',
        author: { id: '1', name: 'Test User' },
      });

      renderComponent();
      const textarea = screen.getByRole('textbox');
      fireEvent.change(textarea, { target: { value: 'Test post' } });
      fireEvent.click(screen.getByRole('button', { name: /post/i }));

      await waitFor(() => {
        expect(feedAPI.createPost).toHaveBeenCalledWith({
          content: 'Test post',
          visibility: 'public',
          images: [],
          poll: null,
        });
      });
    });

    it('should queue post when offline', async () => {
      const { feedAPI } = require('../../lib/api');
      feedAPI.createPost.mockRejectedValue(new Error('Network error'));

      renderComponent();
      const textarea = screen.getByRole('textbox');
      fireEvent.change(textarea, { target: { value: 'Test post' } });
      fireEvent.click(screen.getByRole('button', { name: /post/i }));

      await waitFor(() => {
        expect(offlineQueue.add).toHaveBeenCalled();
      });
    });

    it('should show error toast when post creation fails', async () => {
      const { feedAPI } = require('../../lib/api');
      feedAPI.createPost.mockRejectedValue(new Error('Failed to create post'));

      renderComponent();
      const textarea = screen.getByRole('textbox');
      fireEvent.change(textarea, { target: { value: 'Test post' } });
      fireEvent.click(screen.getByRole('button', { name: /post/i }));

      await waitFor(() => {
        expect(screen.getByText(/failed to create post/i)).toBeInTheDocument();
      });
    });

    it('should call onPostCreated callback after successful post', async () => {
      const onPostCreated = jest.fn();
      const { feedAPI } = require('../../lib/api');
      feedAPI.createPost.mockResolvedValue({
        id: '1',
        content: 'Test post',
        author: { id: '1', name: 'Test User' },
      });

      renderComponent({ onPostCreated });
      const textarea = screen.getByRole('textbox');
      fireEvent.change(textarea, { target: { value: 'Test post' } });
      fireEvent.click(screen.getByRole('button', { name: /post/i }));

      await waitFor(() => {
        expect(onPostCreated).toHaveBeenCalled();
      });
    });

    it('should close modal after successful post', async () => {
      const onClose = jest.fn();
      const { feedAPI } = require('../../lib/api');
      feedAPI.createPost.mockResolvedValue({
        id: '1',
        content: 'Test post',
        author: { id: '1', name: 'Test User' },
      });

      renderComponent({ onClose });
      const textarea = screen.getByRole('textbox');
      fireEvent.change(textarea, { target: { value: 'Test post' } });
      fireEvent.click(screen.getByRole('button', { name: /post/i }));

      await waitFor(() => {
        expect(onClose).toHaveBeenCalled();
      });
    });
  });

  describe('Close Modal', () => {
    it('should call onClose when close button is clicked', () => {
      renderComponent();
      fireEvent.click(screen.getByRole('button', { name: /close/i }));
      expect(defaultProps.onClose).toHaveBeenCalled();
    });

    it('should call onClose when clicking outside modal', () => {
      renderComponent();
      const backdrop = screen.getByTestId('modal-backdrop');
      fireEvent.click(backdrop);
      expect(defaultProps.onClose).toHaveBeenCalled();
    });
  });

  describe('Haptic Feedback', () => {
    it('should trigger haptic feedback on successful post', async () => {
      const { feedAPI } = require('../../lib/api');
      feedAPI.createPost.mockResolvedValue({
        id: '1',
        content: 'Test post',
        author: { id: '1', name: 'Test User' },
      });

      renderComponent();
      const textarea = screen.getByRole('textbox');
      fireEvent.change(textarea, { target: { value: 'Test post' } });
      fireEvent.click(screen.getByRole('button', { name: /post/i }));

      await waitFor(() => {
        expect(navigator.vibrate).toHaveBeenCalledWith(20);
      });
    });
  });
});
