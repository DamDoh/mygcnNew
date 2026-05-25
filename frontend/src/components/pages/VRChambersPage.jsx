import React, { useState, useEffect, Suspense } from 'react';
import { useTranslation } from 'react-i18next';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, Text, Stars, Float, Html } from '@react-three/drei';
import { Navigation } from '../common/Navigation';
import { useAuth } from '../../context/AuthContext';
import { useRealTime } from '../../context/WebSocketContext';
import { vrRoomsAPI } from '../../lib/api';
import { toast } from 'sonner';
import logger from '../../lib/logger';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '../ui/dialog';
import { Button } from '../ui/button';
import {
  VirtualReality,
  Microphone,
  MicrophoneSlash,
  VideoCamera,
  VideoCameraSlash,
  PhoneDisconnect,
  Users,
  ChatCircle,
  Globe,
  Shield,
  Lightning,
  Plus,
  Door,
  X,
  Lightbulb,
  Info,
  CheckCircle,
  ArrowRight,
  Sparkle
} from '@phosphor-icons/react';

// Chamber type configurations
const CHAMBER_TYPES = {
  council: {
    nameKey: 'vrChambers.council',
    descKey: 'vrChambers.councilDesc',
    name: 'Council Chamber',
    description: 'Formal meetings for global leaders',
    color: '#d4af37',
    maxParticipants: 7,
    icon: Shield,
    environment: 'city'
  },
  innovation: {
    nameKey: 'vrChambers.innovation',
    descKey: 'vrChambers.innovationDesc',
    name: 'Innovation Lab',
    description: 'Brainstorming and creative sessions',
    color: '#3b82f6',
    maxParticipants: 12,
    icon: Lightning,
    environment: 'sunset'
  },
  meditation: {
    nameKey: 'vrChambers.meditation',
    descKey: 'vrChambers.meditationDesc',
    name: 'Meditation Space',
    description: 'Mindful discussions and reflection',
    color: '#8b5cf6',
    maxParticipants: 5,
    icon: Globe,
    environment: 'night'
  }
};

// Quick Start Guide Modal Component
function QuickStartGuide({ isOpen, onClose, onComplete }) {
  const { t } = useTranslation();
  const [step, setStep] = useState(0);
  
  const steps = [
    {
      title: t('vrChambers.welcome'),
      description: t('vrChambers.welcomeDesc'),
      icon: VirtualReality,
      color: "#8b5cf6"
    },
    {
      title: t('vrChambers.chooseChapter'),
      description: t('vrChambers.chooseDesc'),
      icon: Lightbulb,
      color: "#d4af37"
    },
    {
      title: t('vrChambers.secureEncrypted'),
      description: t('vrChambers.secureEncryptedDesc'),
      icon: Shield,
      color: "#10b981"
    },
    {
      title: t('vrChambers.realTimeCollab'),
      description: t('vrChambers.realTimeDesc'),
      icon: Users,
      color: "#3b82f6"
    }
  ];

  const handleNext = () => {
    if (step < steps.length - 1) {
      setStep(step + 1);
    } else {
      onComplete();
    }
  };

  const handleSkip = () => {
    onComplete();
  };

  const currentStep = steps[step];
  const Icon = currentStep.icon;

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-lg bg-slate-900 border-slate-700 text-white">
        <DialogHeader>
          <DialogTitle className="text-white flex items-center gap-2">
            <Sparkle size={24} className="text-amber-400" weight="fill" />
            {t('vrChambers.quickGuide')}
          </DialogTitle>
          <DialogDescription className="text-slate-400">
            Step {step + 1} of {steps.length}
          </DialogDescription>
        </DialogHeader>
        
        <div className="py-6">
          {/* Step indicator */}
          <div className="flex justify-center gap-2 mb-8">
            {steps.map((s, idx) => (
              <div
                key={`guide-step-${s.title}`}
                className={`h-2 rounded-full transition-all ${
                  idx === step ? 'w-8 bg-amber-400' : 'w-2 bg-slate-600'
                }`}
              />
            ))}
          </div>
          
          {/* Step content */}
          <div className="text-center">
            <div 
              className="w-20 h-20 mx-auto mb-6 rounded-2xl flex items-center justify-center"
              style={{ backgroundColor: `${currentStep.color}20` }}
            >
              <Icon size={40} style={{ color: currentStep.color }} weight="duotone" />
            </div>
            
            <h3 className="text-xl font-semibold text-white mb-3">
              {currentStep.title}
            </h3>
            
            <p className="text-slate-400 leading-relaxed">
              {currentStep.description}
            </p>
          </div>
        </div>
        
        {/* Actions */}
        <div className="flex justify-between items-center pt-4 border-t border-slate-700">
          <button
            onClick={handleSkip}
            className="text-slate-400 hover:text-white text-sm transition-colors"
          >
            {t('vrChambers.skipGuide')}
          </button>
          
          <Button
            onClick={handleNext}
            className="bg-gradient-to-r from-amber-500 to-yellow-600 hover:from-amber-600 hover:to-yellow-700 text-slate-900 font-medium"
          >
            {step < steps.length - 1 ? (
              <>
                Next
                <ArrowRight size={18} className="ml-2" />
              </>
            ) : (
              <>
                Get Started
                <CheckCircle size={18} className="ml-2" />
              </>
            )}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}

// 3D Chamber Environment
function ChamberEnvironment({ chamberType, participants }) {
  const config = CHAMBER_TYPES[chamberType] || CHAMBER_TYPES.council;

  return (
    <>
      {/* Lighting */}
      <ambientLight intensity={0.4} />
      <pointLight position={[10, 10, 10]} intensity={0.8} color={config.color} />
      <pointLight position={[-10, 5, -10]} intensity={0.4} color="#ffffff" />
      <spotLight position={[0, 10, 0]} angle={0.3} penumbra={1} intensity={1} color={config.color} />

      {/* Stars background */}
      <Stars radius={100} depth={50} count={5000} factor={4} saturation={0} fade speed={1} />

      {/* Floor */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.5, 0]} receiveShadow>
        <circleGeometry args={[8, 64]} />
        <meshStandardMaterial 
          color="#1a1a2e" 
          metalness={0.8} 
          roughness={0.2}
          transparent
          opacity={0.9}
        />
      </mesh>

      {/* Center platform */}
      <mesh position={[0, -0.3, 0]} castShadow>
        <cylinderGeometry args={[3, 3.5, 0.4, 64]} />
        <meshStandardMaterial 
          color={config.color} 
          metalness={0.9} 
          roughness={0.1}
          emissive={config.color}
          emissiveIntensity={0.1}
        />
      </mesh>

      {/* Participant positions (circle arrangement) */}
      {participants.map((participant, i) => {
        const angle = (i / Math.max(participants.length, 1)) * Math.PI * 2;
        const radius = 4;
        const x = Math.cos(angle) * radius;
        const z = Math.sin(angle) * radius;
        
        return (
          <Float key={participant.user_id || i} speed={2} rotationIntensity={0.1} floatIntensity={0.3}>
            <group position={[x, 0.5, z]}>
              {/* Avatar sphere */}
              <mesh castShadow>
                <sphereGeometry args={[0.4, 32, 32]} />
                <meshStandardMaterial 
                  color={participant.color || config.color}
                  metalness={0.3}
                  roughness={0.7}
                />
              </mesh>
              
              {/* Name label */}
              <Html position={[0, 0.8, 0]} center>
                <div className="bg-black/60 backdrop-blur-sm px-2 py-1 rounded text-white text-xs whitespace-nowrap">
                  {participant.user_name}
                  {participant.mic_enabled && (
                    <span className="ml-1 inline-block w-2 h-2 bg-green-400 rounded-full animate-pulse" />
                  )}
                </div>
              </Html>
            </group>
          </Float>
        );
      })}

      {/* Center hologram */}
      <Float speed={1} rotationIntensity={0.5} floatIntensity={0.5}>
        <mesh position={[0, 1.5, 0]}>
          <icosahedronGeometry args={[0.5, 1]} />
          <meshStandardMaterial 
            color={config.color}
            wireframe
            emissive={config.color}
            emissiveIntensity={0.5}
          />
        </mesh>
      </Float>

      {/* Chamber title */}
      <Text
        position={[0, 4, -5]}
        fontSize={0.5}
        color={config.color}
        anchorX="center"
        anchorY="middle"
      >
        {config.name}
      </Text>

      <OrbitControls 
        enablePan={false} 
        maxPolarAngle={Math.PI / 2.1}
        minDistance={4}
        maxDistance={15}
      />
    </>
  );
}

// Error Boundary for 3D
class ThreeErrorBoundary extends React.Component {
  state = { hasError: false };
  
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  
  render() {
    if (this.state.hasError) {
      return (
        <div className="w-full h-full flex items-center justify-center bg-slate-900 text-slate-400">
          <div className="text-center">
            <VirtualReality size={48} className="mx-auto mb-4 opacity-50" />
            <p>3D visualization unavailable</p>
            <p className="text-sm mt-2">The session is still active</p>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

// Chamber Card Component
function ChamberCard({ type, config, activeSessions, onJoin, onCreate, loading }) {
  const { t } = useTranslation();
  const Icon = config.icon;
  const chamberName = config.nameKey ? t(config.nameKey) : config.name;
  const chamberDesc = config.descKey ? t(config.descKey) : config.description;
  
  return (
    <div 
      className="bg-slate-800/30 backdrop-blur-xl border border-white/5 rounded-2xl overflow-hidden hover:border-white/20 transition-all group"
      data-testid={`chamber-card-${type}`}
    >
      <div 
        className="h-2 w-full" 
        style={{ background: `linear-gradient(90deg, ${config.color}, ${config.color}80)` }}
      />
      <div className="p-5">
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-3">
            <div 
              className="p-3 rounded-xl"
              style={{ backgroundColor: `${config.color}20` }}
            >
              <Icon size={24} style={{ color: config.color }} weight="duotone" />
            </div>
            <div>
              <h3 className="text-white font-semibold">{chamberName}</h3>
              <p className="text-slate-400 text-sm">{chamberDesc}</p>
            </div>
          </div>
        </div>
        
        <div className="flex items-center gap-2 mb-4">
          <Users size={14} className="text-slate-500" />
          <span className="text-slate-400 text-sm">Up to {config.maxParticipants} participants</span>
        </div>

        {activeSessions > 0 && (
          <div className="mb-4 p-3 bg-green-500/10 border border-green-500/20 rounded-lg">
            <p className="text-green-400 text-sm">
              {t('vrChambers.activeSession', { count: activeSessions })}
            </p>
          </div>
        )}
        
        <div className="flex gap-2">
          <button
            onClick={() => onCreate(type)}
            disabled={loading}
            className="flex-1 flex items-center justify-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors disabled:opacity-50"
            style={{ 
              backgroundColor: `${config.color}20`,
              color: config.color
            }}
            data-testid={`create-room-${type}`}
          >
            <Plus size={16} />
            Create Room
          </button>
          {activeSessions > 0 && (
            <button
              onClick={() => onJoin(type)}
              disabled={loading}
              className="flex items-center justify-center gap-2 px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg text-sm font-medium transition-colors disabled:opacity-50"
              data-testid={`join-room-${type}`}
            >
              <Door size={16} />
              Join
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

// Room Selection Modal
function RoomSelectionModal({ isOpen, onClose, rooms, onSelect, chamberType }) {
  const config = CHAMBER_TYPES[chamberType] || CHAMBER_TYPES.council;
  
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-md bg-slate-900 border-slate-700 text-white">
        <DialogHeader>
          <DialogTitle className="text-white">Join a {config.name}</DialogTitle>
          <DialogDescription className="text-slate-400">
            Select a room to join
          </DialogDescription>
        </DialogHeader>
        
        <div className="py-4 space-y-3 max-h-80 overflow-y-auto">
          {rooms.length === 0 ? (
            <p className="text-slate-400 text-center py-4">No active rooms available</p>
          ) : (
            rooms.map(room => (
              <div
                key={room.id}
                onClick={() => onSelect(room)}
                className="p-4 bg-slate-800/50 rounded-xl border border-slate-700 hover:border-amber-500/50 cursor-pointer transition-all"
              >
                <h4 className="text-white font-medium">{room.title}</h4>
                <div className="flex items-center gap-4 mt-2 text-sm text-slate-400">
                  <span className="flex items-center gap-1">
                    <Users size={14} />
                    {room.participants?.length || 0}/{room.max_participants}
                  </span>
                  <span>by {room.creator_name}</span>
                </div>
              </div>
            ))
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}

// Allowed emoji reactions
const ALLOWED_REACTIONS = ["👍", "❤️", "😂", "🎉", "🤔", "👏", "🔥", "💡"];

// Chat Message Component with Reactions and Read Receipts
function ChatMessage({ msg, isOwnMessage, user, onAddReaction, onRemoveReaction, formatTime, participants }) {
  const [showReactionPicker, setShowReactionPicker] = useState(false);
  const reactions = msg.reactions || {};
  const readBy = msg.read_by || [];
  
  const handleReaction = async (emoji) => {
    // Check if user already reacted with this emoji
    const userReacted = reactions[emoji]?.includes(user?.id);
    
    if (userReacted) {
      await onRemoveReaction(msg.id, emoji);
    } else {
      await onAddReaction(msg.id, emoji);
    }
    setShowReactionPicker(false);
  };
  
  const hasReactions = Object.keys(reactions).length > 0;
  
  // Calculate read status for own messages
  // Filter out the message sender from read_by count
  const otherReaders = readBy.filter(id => id !== msg.user_id);
  const readCount = otherReaders.length;
  
  // Get other participants count (excluding sender)
  const otherParticipants = participants?.filter(p => p.user_id !== msg.user_id) || [];
  const totalOthers = otherParticipants.length;
  
  // Determine read status
  const isRead = readCount > 0;
  const isReadByAll = totalOthers > 0 && readCount >= totalOthers;
  
  return (
    <div 
      className={`group ${isOwnMessage ? 'ml-6' : 'mr-6'}`}
      data-message-id={msg.id}
    >
      <div 
        className={`rounded-xl px-3 py-2 relative ${
          isOwnMessage 
            ? 'bg-amber-500/20 border border-amber-500/30' 
            : 'bg-slate-700/50 border border-slate-600/30'
        }`}
      >
        {!isOwnMessage && (
          <p className="text-xs font-medium text-amber-400 mb-1">
            {msg.user_name}
          </p>
        )}
        <p className="text-white text-sm break-words">
          {msg.content}
        </p>
        
        {/* Reactions display */}
        {hasReactions && (
          <div className="flex flex-wrap gap-1 mt-2">
            {Object.entries(reactions).map(([emoji, userIds]) => (
              <button
                key={emoji}
                onClick={() => handleReaction(emoji)}
                className={`px-1.5 py-0.5 rounded-full text-xs flex items-center gap-1 transition-colors ${
                  userIds.includes(user?.id)
                    ? 'bg-amber-500/30 border border-amber-500/50'
                    : 'bg-slate-600/50 border border-slate-500/30 hover:bg-slate-500/50'
                }`}
              >
                <span>{emoji}</span>
                <span className="text-slate-300">{userIds.length}</span>
              </button>
            ))}
          </div>
        )}
        
        <div className="flex items-center justify-between mt-1">
          <p className="text-[10px] text-slate-500 flex items-center gap-1">
            {formatTime(msg.created_at)}
            {/* Read receipt indicator for own messages */}
            {isOwnMessage && (
              <span 
                className={`ml-1 ${isReadByAll ? 'text-blue-400' : isRead ? 'text-slate-400' : 'text-slate-600'}`}
                title={isReadByAll ? 'Read by all' : isRead ? `Read by ${readCount}` : 'Sent'}
                data-testid={`read-receipt-${msg.id}`}
              >
                {isReadByAll ? (
                  // Double check for read by all
                  <svg width="14" height="10" viewBox="0 0 14 10" fill="currentColor">
                    <path d="M1 5l3 3L9 2M5 5l3 3L13 2" stroke="currentColor" strokeWidth="1.5" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                ) : isRead ? (
                  // Double check for read by some
                  <svg width="14" height="10" viewBox="0 0 14 10" fill="currentColor">
                    <path d="M1 5l3 3L9 2M5 5l3 3L13 2" stroke="currentColor" strokeWidth="1.5" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                ) : (
                  // Single check for sent
                  <svg width="10" height="10" viewBox="0 0 10 10" fill="currentColor">
                    <path d="M1 5l3 3L9 2" stroke="currentColor" strokeWidth="1.5" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                )}
              </span>
            )}
          </p>
          
          {/* Reaction button */}
          <button
            onClick={() => setShowReactionPicker(!showReactionPicker)}
            className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-white text-xs transition-opacity"
            data-testid={`reaction-btn-${msg.id}`}
          >
            😀
          </button>
        </div>
        
        {/* Reaction picker */}
        {showReactionPicker && (
          <div className="absolute bottom-full left-0 mb-1 bg-slate-800 border border-slate-600 rounded-lg p-1.5 flex gap-1 shadow-xl z-10">
            {ALLOWED_REACTIONS.map((emoji) => (
              <button
                key={emoji}
                onClick={() => handleReaction(emoji)}
                className={`w-7 h-7 flex items-center justify-center rounded hover:bg-slate-700 transition-colors ${
                  reactions[emoji]?.includes(user?.id) ? 'bg-amber-500/30' : ''
                }`}
                data-testid={`reaction-emoji-${emoji}`}
              >
                {emoji}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// Active Session View
function ActiveSession({ room, onLeave, onUpdateStatus, onSendMessage, messages, onLoadMessages, onAddReaction, onRemoveReaction, onTyping, typingUsers, onMarkMessagesRead }) {
  const { user } = useAuth();
  const [micEnabled, setMicEnabled] = useState(true);
  const [videoEnabled, setVideoEnabled] = useState(true);
  const [showChat, setShowChat] = useState(false);
  const [leaving, setLeaving] = useState(false);
  const [messageInput, setMessageInput] = useState('');
  const [sendingMessage, setSendingMessage] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const typingTimeoutRef = React.useRef(null);
  const chatEndRef = React.useRef(null);
  const config = CHAMBER_TYPES[room.chamber_type] || CHAMBER_TYPES.council;

  // Load messages when chat opens
  useEffect(() => {
    if (showChat && messages.length === 0) {
      onLoadMessages();
    }
  }, [showChat]);

  // Mark messages as read when chat is opened or new messages arrive
  useEffect(() => {
    if (showChat && messages.length > 0) {
      // Small delay to ensure messages are visible
      const timeout = setTimeout(() => {
        onMarkMessagesRead();
      }, 500);
      return () => clearTimeout(timeout);
    }
  }, [showChat, messages.length]);

  // Auto-scroll chat to bottom
  useEffect(() => {
    if (chatEndRef.current) {
      chatEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages]);

  // Clean up typing timeout on unmount
  useEffect(() => {
    return () => {
      if (typingTimeoutRef.current) {
        clearTimeout(typingTimeoutRef.current);
      }
    };
  }, []);

  const handleToggleMic = async () => {
    const newState = !micEnabled;
    setMicEnabled(newState);
    try {
      await onUpdateStatus({ mic_enabled: newState });
    } catch (err) {
      console.error('Failed to update mic status:', err);
    }
  };

  const handleToggleVideo = async () => {
    const newState = !videoEnabled;
    setVideoEnabled(newState);
    try {
      await onUpdateStatus({ video_enabled: newState });
    } catch (err) {
      console.error('Failed to update video status:', err);
    }
  };

  const handleLeave = async () => {
    setLeaving(true);
    await onLeave();
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!messageInput.trim() || sendingMessage) return;
    
    // Stop typing indicator when sending
    if (isTyping) {
      setIsTyping(false);
      onTyping(false);
    }
    if (typingTimeoutRef.current) {
      clearTimeout(typingTimeoutRef.current);
    }
    
    setSendingMessage(true);
    try {
      await onSendMessage(messageInput.trim());
      setMessageInput('');
    } catch (err) {
      console.error('Failed to send message:', err);
    } finally {
      setSendingMessage(false);
    }
  };

  const handleInputChange = (e) => {
    const value = e.target.value;
    setMessageInput(value);
    
    // Trigger typing indicator
    if (value.trim() && !isTyping) {
      setIsTyping(true);
      onTyping(true);
    }
    
    // Clear existing timeout
    if (typingTimeoutRef.current) {
      clearTimeout(typingTimeoutRef.current);
    }
    
    // Set timeout to stop typing indicator after 2 seconds of inactivity
    typingTimeoutRef.current = setTimeout(() => {
      if (isTyping) {
        setIsTyping(false);
        onTyping(false);
      }
    }, 2000);
    
    // If input is empty, stop typing immediately
    if (!value.trim()) {
      setIsTyping(false);
      onTyping(false);
    }
  };

  const formatTime = (dateStr) => {
    const date = new Date(dateStr);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const isCreator = room.created_by === user?.id;

  return (
    <div className="h-[calc(100vh-4rem)] flex flex-col" data-testid="active-session">
      {/* 3D View */}
      <div className="flex-1 relative">
        <ThreeErrorBoundary>
          <Canvas
            camera={{ position: [0, 2, 8], fov: 60 }}
            gl={{ antialias: true, alpha: true }}
            dpr={[1, 2]}
          >
            <Suspense fallback={null}>
              <ChamberEnvironment 
                chamberType={room.chamber_type} 
                participants={room.participants || []}
              />
            </Suspense>
          </Canvas>
        </ThreeErrorBoundary>

        {/* Overlay UI */}
        <div className="absolute top-4 left-4 bg-black/60 backdrop-blur-sm rounded-xl p-4">
          <h2 className="text-white font-semibold flex items-center gap-2">
            <VirtualReality size={20} style={{ color: config.color }} />
            {room.title}
          </h2>
          <p className="text-slate-400 text-sm mt-1">
            {room.participants?.length || 0} participant{(room.participants?.length || 0) !== 1 ? 's' : ''}
            {isCreator && <span className="ml-2 text-amber-400">(Host)</span>}
          </p>
        </div>

        {/* Participants sidebar */}
        <div className="absolute top-4 right-4 bg-black/60 backdrop-blur-sm rounded-xl p-4 w-52">
          <h3 className="text-white text-sm font-medium mb-3">Participants</h3>
          <div className="space-y-2 max-h-48 overflow-y-auto">
            {(room.participants || []).map((p, i) => (
              <div key={p.user_id || i} className="flex items-center gap-2">
                <div 
                  className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-medium text-white"
                  style={{ backgroundColor: config.color }}
                >
                  {p.user_name?.[0] || '?'}
                </div>
                <span className="text-white text-sm truncate flex-1">{p.user_name}</span>
                {p.mic_enabled && (
                  <Microphone size={12} className="text-green-400" />
                )}
                {p.is_creator && (
                  <span className="text-[10px] text-amber-400">HOST</span>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Chat panel */}
        {showChat && (
          <div className="absolute bottom-20 right-4 w-80 bg-black/80 backdrop-blur-sm rounded-xl overflow-hidden shadow-2xl border border-white/10" data-testid="chat-panel">
            <div className="p-3 border-b border-white/10 flex items-center justify-between">
              <h3 className="text-white text-sm font-medium flex items-center gap-2">
                <ChatCircle size={16} className="text-amber-400" />
                Chamber Chat
              </h3>
              <button onClick={() => setShowChat(false)} className="text-slate-400 hover:text-white transition-colors">
                <X size={16} />
              </button>
            </div>
            
            {/* Messages container */}
            <div className="h-64 p-3 overflow-y-auto space-y-3 scrollbar-thin scrollbar-thumb-slate-600">
              {messages.length === 0 ? (
                <p className="text-slate-500 text-sm text-center py-8">
                  No messages yet. Start the conversation!
                </p>
              ) : (
                messages.map((msg) => (
                  <ChatMessage
                    key={msg.id}
                    msg={msg}
                    isOwnMessage={msg.user_id === user?.id}
                    user={user}
                    onAddReaction={onAddReaction}
                    onRemoveReaction={onRemoveReaction}
                    formatTime={formatTime}
                    participants={room.participants}
                  />
                ))
              )}
              <div ref={chatEndRef} />
            </div>
            
            {/* Typing indicator */}
            {typingUsers && typingUsers.length > 0 && (
              <div className="px-3 py-1.5 border-t border-white/5 bg-slate-800/50">
                <p className="text-slate-400 text-xs flex items-center gap-2" data-testid="typing-indicator">
                  <span className="flex gap-1">
                    <span className="w-1.5 h-1.5 bg-amber-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <span className="w-1.5 h-1.5 bg-amber-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <span className="w-1.5 h-1.5 bg-amber-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                  </span>
                  <span>
                    {typingUsers.length === 1 
                      ? `${typingUsers[0]} is typing...`
                      : typingUsers.length === 2
                        ? `${typingUsers[0]} and ${typingUsers[1]} are typing...`
                        : `${typingUsers[0]} and ${typingUsers.length - 1} others are typing...`
                    }
                  </span>
                </p>
              </div>
            )}
            
            {/* Message input */}
            <form onSubmit={handleSendMessage} className="p-3 border-t border-white/10">
              <div className="flex gap-2">
                <input
                  type="text"
                  value={messageInput}
                  onChange={handleInputChange}
                  placeholder={t('common.typeMessage')}
                  maxLength={1000}
                  className="flex-1 px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm placeholder:text-slate-500 focus:outline-none focus:border-amber-500/50"
                  data-testid="chat-input"
                />
                <button
                  type="submit"
                  disabled={!messageInput.trim() || sendingMessage}
                  className="px-3 py-2 bg-amber-500 hover:bg-amber-600 disabled:bg-slate-600 disabled:opacity-50 text-slate-900 rounded-lg transition-colors"
                  data-testid="send-message-btn"
                >
                  <ArrowRight size={18} weight="bold" />
                </button>
              </div>
            </form>
          </div>
        )}
      </div>

      {/* Controls Bar */}
      <div className="bg-slate-900 border-t border-white/10 p-4">
        <div className="flex items-center justify-center gap-4">
          <button
            onClick={handleToggleMic}
            className={`p-4 rounded-full transition-colors ${
              micEnabled 
                ? 'bg-slate-700 hover:bg-slate-600 text-white' 
                : 'bg-red-500 hover:bg-red-600 text-white'
            }`}
            data-testid="toggle-mic"
          >
            {micEnabled ? <Microphone size={24} /> : <MicrophoneSlash size={24} />}
          </button>
          
          <button
            onClick={handleToggleVideo}
            className={`p-4 rounded-full transition-colors ${
              videoEnabled 
                ? 'bg-slate-700 hover:bg-slate-600 text-white' 
                : 'bg-red-500 hover:bg-red-600 text-white'
            }`}
            data-testid="toggle-video"
          >
            {videoEnabled ? <VideoCamera size={24} /> : <VideoCameraSlash size={24} />}
          </button>

          <button
            onClick={() => setShowChat(!showChat)}
            className={`p-4 rounded-full transition-colors ${
              showChat 
                ? 'bg-amber-500 text-slate-900' 
                : 'bg-slate-700 hover:bg-slate-600 text-white'
            }`}
            data-testid="toggle-chat"
          >
            <ChatCircle size={24} />
          </button>

          <button
            onClick={handleLeave}
            disabled={leaving}
            className="p-4 rounded-full bg-red-500 hover:bg-red-600 text-white disabled:opacity-50"
            data-testid="leave-room"
          >
            <PhoneDisconnect size={24} />
          </button>
        </div>
      </div>
    </div>
  );
}

// Main VR Chambers Page
export default function VRChambersPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const { subscribeVRRoom, unsubscribeVRRoom, sendTypingIndicator, connectionStatus } = useRealTime();
  const [activeRoom, setActiveRoom] = useState(null);
  const [rooms, setRooms] = useState([]);
  const [activeCounts, setActiveCounts] = useState({});
  const [loading, setLoading] = useState(false);
  const [showGuide, setShowGuide] = useState(false);
  const [showRoomSelection, setShowRoomSelection] = useState(false);
  const [selectedChamberType, setSelectedChamberType] = useState(null);
  const [filteredRooms, setFilteredRooms] = useState([]);
  const [chatMessages, setChatMessages] = useState([]);
  const [typingUsers, setTypingUsers] = useState({}); // {user_id: {name, timeout}}

  // Check if first visit
  useEffect(() => {
    const hasSeenGuide = localStorage.getItem('gcn_vr_guide_seen');
    if (!hasSeenGuide) {
      setShowGuide(true);
    }
  }, []);

  // Fetch active rooms
  useEffect(() => {
    fetchRooms();
    // Poll every 30 seconds for updates (as backup)
    const interval = setInterval(fetchRooms, 30000);
    return () => clearInterval(interval);
  }, []);

  // Clear chat messages and typing users when leaving room
  useEffect(() => {
    if (!activeRoom) {
      setChatMessages([]);
      setTypingUsers({});
    }
  }, [activeRoom]);

  // Subscribe to VR room WebSocket events when in a room
  useEffect(() => {
    if (activeRoom?.id) {
      subscribeVRRoom(activeRoom.id);
      
      // Listen for VR room events
      const handleVRRoomEvent = (event) => {
        const { event: eventType, room_id, data } = event.detail;
        
        if (room_id !== activeRoom?.id) return;
        
        switch (eventType) {
          case 'participant_joined':
            toast.success(`${data.participant?.user_name || t('toast.someone')} joined the room`);
            setActiveRoom(data.room);
            break;
          
          case 'participant_left':
            toast.info(`${data.user_name || t('toast.someone')} left the room`);
            setActiveRoom(data.room);
            break;
          
          case 'participant_status_changed':
            // Silently update room state for mic/video changes
            setActiveRoom(data.room);
            break;
          
          case 'chat_message':
            // Add new message to chat (avoid duplicates)
            setChatMessages(prev => {
              const exists = prev.some(m => m.id === data.message.id);
              if (exists) return prev;
              return [...prev, data.message];
            });
            break;
          
          case 'chat_message_deleted':
            // Remove deleted message
            setChatMessages(prev => prev.filter(m => m.id !== data.message_id));
            break;
          
          case 'reaction_added':
          case 'reaction_removed':
            // Update message reactions
            setChatMessages(prev => prev.map(m => 
              m.id === data.message_id 
                ? { ...m, reactions: data.reactions }
                : m
            ));
            break;
          
          case 'typing_indicator':
            // Handle typing indicator
            if (data.is_typing) {
              setTypingUsers(prev => {
                // Clear existing timeout for this user
                if (prev[data.user_id]?.timeout) {
                  clearTimeout(prev[data.user_id].timeout);
                }
                // Set new timeout to auto-clear after 3 seconds
                const timeout = setTimeout(() => {
                  setTypingUsers(p => {
                    const updated = { ...p };
                    delete updated[data.user_id];
                    return updated;
                  });
                }, 3000);
                return {
                  ...prev,
                  [data.user_id]: {
                    name: data.user_name,
                    timeout
                  }
                };
              });
            } else {
              setTypingUsers(prev => {
                if (prev[data.user_id]?.timeout) {
                  clearTimeout(prev[data.user_id].timeout);
                }
                const updated = { ...prev };
                delete updated[data.user_id];
                return updated;
              });
            }
            break;
          
          case 'messages_read':
            // Update read_by for messages that were read
            setChatMessages(prev => prev.map(m => {
              if (data.message_ids.includes(m.id)) {
                const readBy = m.read_by || [];
                if (!readBy.includes(data.user_id)) {
                  return { ...m, read_by: [...readBy, data.user_id] };
                }
              }
              return m;
            }));
            break;
          
          case 'room_closed':
          case 'room_ended':
            toast.warning(t('toast.the_room_has_ended'));
            setActiveRoom(null);
            fetchRooms();
            break;
          
          default:
            logger.log('Unknown VR room event:', eventType);
        }
      };
      
      window.addEventListener('ws:vr_room_event', handleVRRoomEvent);
      
      return () => {
        unsubscribeVRRoom(activeRoom.id);
        window.removeEventListener('ws:vr_room_event', handleVRRoomEvent);
      };
    }
  }, [activeRoom?.id, subscribeVRRoom, unsubscribeVRRoom]);

  const fetchRooms = async () => {
    try {
      const response = await vrRoomsAPI.list({ status: 'active' });
      setRooms(response.data.rooms || []);
      setActiveCounts(response.data.active_counts || {});
    } catch (err) {
      console.error('Failed to fetch VR rooms:', err);
    }
  };

  const handleGuideComplete = () => {
    localStorage.setItem('gcn_vr_guide_seen', 'true');
    setShowGuide(false);
  };

  const handleCreateRoom = async (type) => {
    setLoading(true);
    try {
      const response = await vrRoomsAPI.create({ chamber_type: type });
      setActiveRoom(response.data.room);
      toast.success(t('toast.vrRoomCreated'));
      fetchRooms();
    } catch (err) {
      toast.error(err.response?.data?.detail || t('toast.failed_to_create_room'));
    } finally {
      setLoading(false);
    }
  };

  const handleJoinClick = (type) => {
    const typeRooms = rooms.filter(r => r.chamber_type === type);
    setFilteredRooms(typeRooms);
    setSelectedChamberType(type);
    setShowRoomSelection(true);
  };

  const handleJoinRoom = async (room) => {
    setLoading(true);
    setShowRoomSelection(false);
    try {
      const response = await vrRoomsAPI.join(room.id);
      setActiveRoom(response.data.room);
      toast.success(t('toast.joinedVrRoom'));
    } catch (err) {
      toast.error(err.response?.data?.detail || t('toast.failed_to_join_room'));
    } finally {
      setLoading(false);
    }
  };

  const handleLeaveRoom = async () => {
    if (!activeRoom) return;
    
    try {
      await vrRoomsAPI.leave(activeRoom.id);
      setActiveRoom(null);
      toast.success(t('toast.leftVrRoom'));
      fetchRooms();
    } catch (err) {
      toast.error(err.response?.data?.detail || t('toast.failed_to_leave_room'));
      setActiveRoom(null);
    }
  };

  const handleUpdateStatus = async (statusData) => {
    if (!activeRoom) return;
    
    try {
      const response = await vrRoomsAPI.updateStatus(activeRoom.id, statusData);
      setActiveRoom(response.data.room);
    } catch (err) {
      console.error('Failed to update status:', err);
    }
  };

  const handleSendMessage = async (content) => {
    if (!activeRoom) return;
    
    try {
      const response = await vrRoomsAPI.sendMessage(activeRoom.id, content);
      // Add our own message to the list immediately (optimistic update)
      setChatMessages(prev => {
        const exists = prev.some(m => m.id === response.data.chat_message.id);
        if (exists) return prev;
        return [...prev, response.data.chat_message];
      });
    } catch (err) {
      toast.error(err.response?.data?.detail || t('toast.failed_to_send_message'));
      throw err;
    }
  };

  const handleLoadMessages = async () => {
    if (!activeRoom) return;
    
    try {
      const response = await vrRoomsAPI.getMessages(activeRoom.id, { limit: 100 });
      setChatMessages(response.data.messages || []);
    } catch (err) {
      console.error('Failed to load messages:', err);
    }
  };

  const handleAddReaction = async (messageId, emoji) => {
    if (!activeRoom) return;
    
    try {
      const response = await vrRoomsAPI.addReaction(activeRoom.id, messageId, emoji);
      // Optimistic update
      setChatMessages(prev => prev.map(m => 
        m.id === messageId 
          ? { ...m, reactions: response.data.reactions }
          : m
      ));
    } catch (err) {
      if (err.response?.status !== 400) {
        toast.error(err.response?.data?.detail || t('toast.failed_to_add_reaction'));
      }
    }
  };

  const handleRemoveReaction = async (messageId, emoji) => {
    if (!activeRoom) return;
    
    try {
      const response = await vrRoomsAPI.removeReaction(activeRoom.id, messageId, emoji);
      // Optimistic update
      setChatMessages(prev => prev.map(m => 
        m.id === messageId 
          ? { ...m, reactions: response.data.reactions }
          : m
      ));
    } catch (err) {
      if (err.response?.status !== 400) {
        toast.error(err.response?.data?.detail || t('toast.failed_to_remove_reaction'));
      }
    }
  };

  const handleTyping = (isTyping) => {
    if (!activeRoom) return;
    sendTypingIndicator(activeRoom.id, isTyping);
  };

  const handleMarkMessagesRead = async () => {
    if (!activeRoom || chatMessages.length === 0) return;
    
    // Get unread messages from others
    const unreadMessageIds = chatMessages
      .filter(m => m.user_id !== user?.id && !(m.read_by || []).includes(user?.id))
      .map(m => m.id);
    
    if (unreadMessageIds.length === 0) return;
    
    try {
      await vrRoomsAPI.markMessagesRead(activeRoom.id, { message_ids: unreadMessageIds });
      // Optimistic update
      setChatMessages(prev => prev.map(m => {
        if (unreadMessageIds.includes(m.id)) {
          const readBy = m.read_by || [];
          if (!readBy.includes(user?.id)) {
            return { ...m, read_by: [...readBy, user?.id] };
          }
        }
        return m;
      }));
    } catch (err) {
      console.error('Failed to mark messages as read:', err);
    }
  };

  // Get typing users list (exclude self)
  const typingUsersList = Object.entries(typingUsers)
    .filter(([id]) => id !== user?.id)
    .map(([_, data]) => data.name);

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-950" data-testid="vr-chambers-page">
      <Navigation />
      
      {/* Quick Start Guide Modal */}
      <QuickStartGuide 
        isOpen={showGuide} 
        onClose={() => setShowGuide(false)}
        onComplete={handleGuideComplete}
      />

      {/* Room Selection Modal */}
      <RoomSelectionModal
        isOpen={showRoomSelection}
        onClose={() => setShowRoomSelection(false)}
        rooms={filteredRooms}
        onSelect={handleJoinRoom}
        chamberType={selectedChamberType}
      />
      
      {activeRoom ? (
        <ActiveSession 
          room={activeRoom}
          onLeave={handleLeaveRoom}
          onUpdateStatus={handleUpdateStatus}
          onSendMessage={handleSendMessage}
          messages={chatMessages}
          onLoadMessages={handleLoadMessages}
          onAddReaction={handleAddReaction}
          onRemoveReaction={handleRemoveReaction}
          onTyping={handleTyping}
          typingUsers={typingUsersList}
          onMarkMessagesRead={handleMarkMessagesRead}
        />
      ) : (
        <main className="container mx-auto px-4 py-8 max-w-6xl">
          {/* Header */}
          <div className="mb-8 flex items-start justify-between">
            <div className="flex items-center gap-3">
              <div className="p-3 rounded-xl bg-gradient-to-br from-purple-500 to-indigo-600 shadow-lg shadow-purple-500/20">
                <VirtualReality size={28} className="text-white" weight="fill" />
              </div>
              <div>
                <h1 className="text-3xl font-bold text-white">VR Consultation Chambers</h1>
                <p className="text-slate-400">Immersive meeting spaces for global leaders</p>
              </div>
            </div>
            
            <button
              onClick={() => setShowGuide(true)}
              className="flex items-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-sm transition-colors"
              data-testid="show-guide-btn"
            >
              <Info size={18} />
              Quick Guide
            </button>
          </div>

          {/* Info Banner */}
          <div className="mb-8 p-4 bg-gradient-to-r from-purple-500/10 to-indigo-500/10 border border-purple-500/20 rounded-xl">
            <div className="flex items-start gap-3">
              <Shield size={24} className="text-purple-400 shrink-0" />
              <div>
                <h3 className="text-white font-medium">Secure Virtual Spaces</h3>
                <p className="text-slate-400 text-sm mt-1">
                  All VR chamber sessions are end-to-end encrypted and protected with your E2E keys. 
                  Conversations remain private between participants.
                </p>
              </div>
            </div>
          </div>

          {/* Chamber Types */}
          <div className="grid md:grid-cols-3 gap-6">
            {Object.entries(CHAMBER_TYPES).map(([type, config]) => (
              <ChamberCard
                key={type}
                type={type}
                config={config}
                activeSessions={activeCounts[type] || 0}
                onJoin={handleJoinClick}
                onCreate={handleCreateRoom}
                loading={loading}
              />
            ))}
          </div>

          {/* Features */}
          <div className="mt-12 grid md:grid-cols-3 gap-6">
            <div className="text-center p-6">
              <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-amber-500/20 flex items-center justify-center">
                <Globe size={24} className="text-amber-400" />
              </div>
              <h3 className="text-white font-medium mb-2">Global Connectivity</h3>
              <p className="text-slate-400 text-sm">
                Connect with leaders from all 7 sectors in immersive 3D environments
              </p>
            </div>
            
            <div className="text-center p-6">
              <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-blue-500/20 flex items-center justify-center">
                <Shield size={24} className="text-blue-400" />
              </div>
              <h3 className="text-white font-medium mb-2">E2E Encrypted</h3>
              <p className="text-slate-400 text-sm">
                All communications protected with zero-knowledge encryption
              </p>
            </div>
            
            <div className="text-center p-6">
              <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-purple-500/20 flex items-center justify-center">
                <Lightning size={24} className="text-purple-400" />
              </div>
              <h3 className="text-white font-medium mb-2">Real-Time Collaboration</h3>
              <p className="text-slate-400 text-sm">
                Voice, video, and spatial presence for natural interactions
              </p>
            </div>
          </div>
        </main>
      )}
    </div>
  );
}
