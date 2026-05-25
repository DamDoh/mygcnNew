// Mobile UI Enterprise Types
// Comprehensive type definitions for all mobile UI components and features

// ============================================================
// CORE TYPES
// ============================================================

export interface BaseComponentProps {
  className?: string;
  'data-testid'?: string;
  children?: React.ReactNode;
}

export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  status?: number;
}

export interface ApiResponse<T = any> {
  data: T;
  message: string;
  status: 'success' | 'error';
}

// ============================================================
// AUTH & USER TYPES
// ============================================================

export interface User {
  id: string;
  email: string;
  name: string;
  avatar?: string;
  headline?: string;
  bio?: string;
  sector?: string;
  trustScore?: number;
  isConnected?: boolean;
}

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}

// ============================================================
// POST & FEED TYPES
// ============================================================

export interface Post {
  id: string;
  content: string;
  author: User;
  images?: string[];
  poll?: Poll;
  visibility: 'public' | 'connections';
  createdAt: string;
  updatedAt: string;
  likes: Like[];
  comments: Comment[];
  shares: number;
  isLiked: boolean;
  isBookmarked: boolean;
}

export interface Comment {
  id: string;
  content: string;
  author: User;
  postId: string;
  parentId?: string;
  isReply: boolean;
  createdAt: string;
  likes: Like[];
  replies?: Comment[];
}

export interface Like {
  id: string;
  userId: string;
  type: 'post' | 'comment' | 'reply';
  targetId: string;
}

export interface Poll {
  id: string;
  question: string;
  options: PollOption[];
  closesAt?: string;
  multipleChoice: boolean;
}

export interface PollOption {
  id: string;
  text: string;
  votes: number;
}

// ============================================================
// OFFLINE QUEUE TYPES
// ============================================================

export type ActionType =
  | 'POST_CREATE'
  | 'POST_LIKE'
  | 'POST_UNLIKE'
  | 'COMMENT_CREATE'
  | 'COMMENT_LIKE'
  | 'COMMENT_UNLIKE'
  | 'REPLY_CREATE'
  | 'CONNECTION_REQUEST'
  | 'CONNECTION_ACCEPT'
  | 'CONNECTION_DECLINE';

export interface QueuedAction {
  id: string;
  type: ActionType;
  payload: Record<string, unknown>;
  priority: 'high' | 'normal' | 'low';
  retryCount: number;
  maxRetries: number;
  createdAt: string;
  executeAt?: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  error?: ApiError;
  metadata?: Record<string, unknown>;
}

export interface OfflineQueueStats {
  pending: number;
  processing: number;
  completed: number;
  failed: number;
  lastSync: string | null;
}

// ============================================================
// MOBILE COMPONENT PROPS
// ============================================================

export interface MobileComposeModalProps extends BaseComponentProps {
  isOpen: boolean;
  onClose: () => void;
  onPostCreated?: (post: Post) => void;
  initialContent?: string;
  initialImages?: string[];
}

export interface FeedPageProps extends BaseComponentProps {
  initialPosts?: Post[];
  postId?: string;
  enablePullToRefresh?: boolean;
}

export interface CommentsSectionProps extends BaseComponentProps {
  post: Post;
  onCommentAdded?: (comment: Comment) => void;
  onCommentDeleted?: (commentId: string) => void;
  maxDepth?: number;
}

export interface MobileTopBarProps extends BaseComponentProps {
  showSearch?: boolean;
  showNotifications?: boolean;
  title?: string;
}

export interface MobileBottomTabBarProps extends BaseComponentProps {
  activeTab?: string;
  onTabChange?: (tab: string) => void;
}

export interface MobileBottomSheetProps extends BaseComponentProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  height?: string;
  snapPoints?: string[];
}

// ============================================================
// PERFORMANCE TYPES
// ============================================================

export interface CoreWebVitals {
  LCP: number | null;
  FID: number | null;
  CLS: number | null;
  INP: number | null;
  TTFB: number | null;
}

export interface PerformanceMetrics {
  pageLoadTime: number;
  timeToInteractive: number;
  firstContentfulPaint: number;
  firstMeaningfulPaint: number;
  componentRenderTimes: Record<string, number>;
  memoryUsage: number;
  bundleSize: number;
}

export interface PerformanceBudget {
  maxBundleSize: number;
  maxLCP: number;
  maxCLS: number;
  maxFID: number;
}

// ============================================================
// ACCESSIBILITY TYPES
// ============================================================

export interface A11yProps extends BaseComponentProps {
  'aria-label'?: string;
  'aria-describedby'?: string;
  'aria-labelledby'?: string;
  'aria-hidden'?: boolean;
  role?: string;
  tabIndex?: number;
}

export interface A11yViolation {
  id: string;
  impact: 'critical' | 'serious' | 'moderate' | 'minor';
  description: string;
  help: string;
  helpUrl: string;
  element?: string;
  fix?: string;
}

// ============================================================
// I18N TYPES
// ============================================================

export interface Locale {
  code: string;
  name: string;
  nativeName: string;
  direction: 'ltr' | 'rtl';
  currency: string;
  dateFormat: string;
  timeFormat: string;
  decimalSeparator: string;
  thousandSeparator: string;
}

export interface Translation {
  [key: string]: string | Translation;
}

export interface Translations {
  [locale: string]: Translation;
}

// ============================================================
// ANALYTICS TYPES
// ============================================================

export interface AnalyticsEvent {
  name: string;
  category: string;
  label?: string;
  value?: number;
  timestamp: string;
  sessionId: string;
  userId?: string;
  properties?: Record<string, unknown>;
}

export interface FunnelStep {
  name: string;
  count: number;
  conversionRate: number;
  dropOffRate: number;
}

export interface Funnel {
  id: string;
  name: string;
  steps: FunnelStep[];
  startDate: string;
  endDate: string;
}

// ============================================================
// ERROR BOUNDARY TYPES
// ============================================================

export interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  errorInfo: React.ErrorInfo | null;
}

export interface ErrorBoundaryProps extends BaseComponentProps {
  fallback?: React.ReactNode;
  onError?: (error: Error, errorInfo: React.ErrorInfo) => void;
  resetKeys?: any[];
}

export interface ErrorReport {
  error: string;
  stack: string;
  componentStack: string;
  timestamp: string;
  url: string;
  userAgent: string;
  userId?: string;
  sessionId: string;
}

// ============================================================
// HAPTIC FEEDBACK TYPES
// ============================================================

export type HapticPattern =
  | 'light'
  | 'medium'
  | 'heavy'
  | 'success'
  | 'error'
  | 'warning'
  | 'selection'
  | 'impact';

export interface HapticFeedback {
  isSupported: boolean;
  trigger: (pattern: HapticPattern | number | number[]) => void;
  light: () => void;
  medium: () => void;
  heavy: () => void;
  success: () => void;
  error: () => void;
  warning: () => void;
  selection: () => void;
  impact: () => void;
}

// ============================================================
// RESPONSIVE DESIGN TYPES
// ============================================================

export interface Breakpoint {
  sm: number;
  md: number;
  lg: number;
  xl: number;
  '2xl': number;
}

export interface ResponsiveValue<T> {
  base?: T;
  sm?: T;
  md?: T;
  lg?: T;
  xl?: T;
  '2xl'?: T;
}

// ============================================================
// TESTING TYPES
// ============================================================

export interface TestScenario {
  name: string;
  description: string;
  steps: TestStep[];
  expected: string;
}

export interface TestStep {
  action: string;
  selector?: string;
  input?: string;
  wait?: number;
}

export interface TestResult {
  passed: boolean;
  duration: number;
  error?: string;
  coverage?: CoverageReport;
}

export interface CoverageReport {
  lines: number;
  statements: number;
  functions: number;
  branches: number;
  lineCoverage: number;
  statementCoverage: number;
  functionCoverage: number;
  branchCoverage: number;
}
