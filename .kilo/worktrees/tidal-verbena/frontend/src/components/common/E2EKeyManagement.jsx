import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import api from '../../lib/api';
import {
  generateKeyPair,
  storePrivateKey,
  getPrivateKey,
  deletePrivateKey,
  hasPrivateKey
} from '../../lib/e2eCrypto';
import {
  Shield,
  Key,
  Lock,
  LockOpen,
  CheckCircle,
  Warning,
  Trash,
  Plus,
  Eye,
  EyeSlash,
  Copy,
  Check,
  Info,
  Fingerprint,
  ArrowsClockwise
} from '@phosphor-icons/react';

export function E2EKeyManagement() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [hasLocalKey, setHasLocalKey] = useState(false);
  const [serverKeyInfo, setServerKeyInfo] = useState(null);
  const [showPublicKey, setShowPublicKey] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  useEffect(() => {
    checkKeyStatus();
  }, [user]);

  const checkKeyStatus = async () => {
    if (!user?.id) return;
    
    setLoading(true);
    try {
      // Check local private key
      const localKeyExists = await hasPrivateKey(user.id);
      setHasLocalKey(localKeyExists);

      // Check server public key
      const response = await api.get('/crypto/keys');
      setServerKeyInfo(response.data);
    } catch (err) {
      console.error('Failed to check key status:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateKeys = async () => {
    if (!user?.id) return;
    
    setGenerating(true);
    setError(null);
    setSuccess(null);

    try {
      // Generate new key pair
      const keyPair = await generateKeyPair();

      // Store private key locally (NEVER sent to server)
      await storePrivateKey(user.id, keyPair.keyId, keyPair.privateKey);

      // Register public key with server
      await api.post('/crypto/keys/register', {
        public_key: keyPair.publicKey,
        algorithm: keyPair.algorithm,
        key_id: keyPair.keyId
      });

      setSuccess('E2E encryption keys generated successfully! Your private key is stored securely on this device.');
      await checkKeyStatus();
    } catch (err) {
      console.error('Failed to generate keys:', err);
      setError(err.message || 'Failed to generate encryption keys. Please try again.');
    } finally {
      setGenerating(false);
    }
  };

  const handleRevokeKeys = async () => {
    if (!user?.id) return;
    
    if (!window.confirm('Are you sure you want to revoke your E2E encryption keys? You will not be able to decrypt previously encrypted messages.')) {
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // Delete from server
      await api.delete('/crypto/keys');

      // Delete local private key
      await deletePrivateKey(user.id);

      setSuccess('Encryption keys revoked. Generate new keys to continue using E2E encryption.');
      await checkKeyStatus();
    } catch (err) {
      console.error('Failed to revoke keys:', err);
      setError('Failed to revoke keys. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const copyPublicKey = () => {
    if (serverKeyInfo?.public_key) {
      navigator.clipboard.writeText(JSON.stringify(serverKeyInfo.public_key, null, 2));
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const isFullyConfigured = hasLocalKey && serverKeyInfo?.has_keys;

  if (loading) {
    return (
      <div className="bg-slate-800/30 backdrop-blur-xl border border-white/5 rounded-2xl p-6">
        <div className="flex items-center justify-center py-8">
          <ArrowsClockwise size={24} className="text-amber-400 animate-spin" />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Status Banner */}
      <div className={`p-4 rounded-xl flex items-start gap-3 ${
        isFullyConfigured 
          ? 'bg-green-500/10 border border-green-500/30' 
          : 'bg-amber-500/10 border border-amber-500/30'
      }`}>
        {isFullyConfigured ? (
          <>
            <Shield size={24} className="text-green-400 shrink-0" weight="fill" />
            <div>
              <h3 className="text-green-400 font-semibold">E2E Encryption Active</h3>
              <p className="text-green-400/80 text-sm">
                Your messages are protected with end-to-end encryption. Only you and your recipients can read them.
              </p>
            </div>
          </>
        ) : (
          <>
            <Warning size={24} className="text-amber-400 shrink-0" weight="fill" />
            <div>
              <h3 className="text-amber-400 font-semibold">E2E Encryption Not Configured</h3>
              <p className="text-amber-400/80 text-sm">
                Generate encryption keys to enable secure, end-to-end encrypted messaging.
              </p>
            </div>
          </>
        )}
      </div>

      {/* Alerts */}
      {error && (
        <div className="p-4 bg-red-500/10 border border-red-500/30 rounded-xl">
          <p className="text-red-400 text-sm">{error}</p>
        </div>
      )}

      {success && (
        <div className="p-4 bg-green-500/10 border border-green-500/30 rounded-xl">
          <p className="text-green-400 text-sm">{success}</p>
        </div>
      )}

      {/* Key Status Cards */}
      <div className="grid md:grid-cols-2 gap-4">
        {/* Local Private Key Status */}
        <div className="bg-slate-800/30 backdrop-blur-xl border border-white/5 rounded-xl p-4">
          <div className="flex items-center gap-3 mb-3">
            {hasLocalKey ? (
              <Lock size={20} className="text-green-400" weight="fill" />
            ) : (
              <LockOpen size={20} className="text-slate-500" />
            )}
            <h4 className="text-white font-medium">Private Key</h4>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-400 text-sm">Stored on this device</span>
            <span className={`text-xs px-2 py-1 rounded-full ${
              hasLocalKey 
                ? 'bg-green-500/20 text-green-400' 
                : 'bg-slate-700 text-slate-400'
            }`}>
              {hasLocalKey ? 'Secured' : 'Not Found'}
            </span>
          </div>
          <p className="text-slate-500 text-xs mt-2">
            Your private key never leaves this device
          </p>
        </div>

        {/* Server Public Key Status */}
        <div className="bg-slate-800/30 backdrop-blur-xl border border-white/5 rounded-xl p-4">
          <div className="flex items-center gap-3 mb-3">
            {serverKeyInfo?.has_keys ? (
              <Key size={20} className="text-green-400" weight="fill" />
            ) : (
              <Key size={20} className="text-slate-500" />
            )}
            <h4 className="text-white font-medium">Public Key</h4>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-400 text-sm">Registered on server</span>
            <span className={`text-xs px-2 py-1 rounded-full ${
              serverKeyInfo?.has_keys 
                ? 'bg-green-500/20 text-green-400' 
                : 'bg-slate-700 text-slate-400'
            }`}>
              {serverKeyInfo?.has_keys ? 'Registered' : 'Not Found'}
            </span>
          </div>
          {serverKeyInfo?.has_keys && (
            <p className="text-slate-500 text-xs mt-2">
              Algorithm: {serverKeyInfo.algorithm} • Created: {new Date(serverKeyInfo.created_at).toLocaleDateString()}
            </p>
          )}
        </div>
      </div>

      {/* Public Key Display */}
      {serverKeyInfo?.has_keys && (
        <div className="bg-slate-800/30 backdrop-blur-xl border border-white/5 rounded-xl p-4">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Fingerprint size={18} className="text-amber-400" />
              <h4 className="text-white font-medium">Your Public Key</h4>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setShowPublicKey(!showPublicKey)}
                className="p-2 rounded-lg bg-slate-700/50 hover:bg-slate-700 text-slate-300 hover:text-white transition-colors"
                title={showPublicKey ? 'Hide' : 'Show'}
              >
                {showPublicKey ? <EyeSlash size={16} /> : <Eye size={16} />}
              </button>
              <button
                onClick={copyPublicKey}
                className="p-2 rounded-lg bg-slate-700/50 hover:bg-slate-700 text-slate-300 hover:text-white transition-colors"
                title={t('e2e.copyKey')}
              >
                {copied ? <Check size={16} className="text-green-400" /> : <Copy size={16} />}
              </button>
            </div>
          </div>
          
          {showPublicKey && (
            <div className="bg-slate-900/50 rounded-lg p-3 overflow-x-auto">
              <pre className="text-xs text-slate-400 font-mono whitespace-pre-wrap break-all">
                {JSON.stringify(serverKeyInfo.public_key, null, 2)}
              </pre>
            </div>
          )}
          
          <p className="text-slate-500 text-xs mt-2 flex items-center gap-1">
            <Info size={12} />
            Others use this key to encrypt messages only you can read
          </p>
        </div>
      )}

      {/* Actions */}
      <div className="flex flex-wrap gap-3">
        {!isFullyConfigured && (
          <button
            onClick={handleGenerateKeys}
            disabled={generating}
            className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-amber-500 to-yellow-600 hover:from-amber-600 hover:to-yellow-700 text-slate-900 font-medium rounded-lg transition-colors disabled:opacity-50"
          >
            {generating ? (
              <>
                <ArrowsClockwise size={18} className="animate-spin" />
                Generating...
              </>
            ) : (
              <>
                <Plus size={18} />
                Generate Encryption Keys
              </>
            )}
          </button>
        )}

        {isFullyConfigured && (
          <>
            <button
              onClick={handleGenerateKeys}
              disabled={generating}
              className="flex items-center gap-2 px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg transition-colors disabled:opacity-50"
            >
              {generating ? (
                <>
                  <ArrowsClockwise size={18} className="animate-spin" />
                  Regenerating...
                </>
              ) : (
                <>
                  <ArrowsClockwise size={18} />
                  Regenerate Keys
                </>
              )}
            </button>

            <button
              onClick={handleRevokeKeys}
              className="flex items-center gap-2 px-4 py-2 bg-red-500/20 hover:bg-red-500/30 text-red-400 rounded-lg transition-colors"
            >
              <Trash size={18} />
              Revoke Keys
            </button>
          </>
        )}
      </div>

      {/* Info Section */}
      <div className="bg-slate-800/20 rounded-xl p-4">
        <h4 className="text-white font-medium mb-3 flex items-center gap-2">
          <Shield size={18} className="text-amber-400" />
          How Zero-Knowledge E2E Encryption Works
        </h4>
        <ul className="space-y-2 text-slate-400 text-sm">
          <li className="flex items-start gap-2">
            <CheckCircle size={16} className="text-green-400 shrink-0 mt-0.5" />
            <span><strong className="text-white">Private key stays local:</strong> Your private key is generated and stored only on your device using IndexedDB.</span>
          </li>
          <li className="flex items-start gap-2">
            <CheckCircle size={16} className="text-green-400 shrink-0 mt-0.5" />
            <span><strong className="text-white">Public key shared:</strong> Only your public key is registered with the server so others can encrypt messages for you.</span>
          </li>
          <li className="flex items-start gap-2">
            <CheckCircle size={16} className="text-green-400 shrink-0 mt-0.5" />
            <span><strong className="text-white">Server can't read:</strong> The server never sees your private key or decrypted messages - true zero-knowledge.</span>
          </li>
          <li className="flex items-start gap-2">
            <CheckCircle size={16} className="text-green-400 shrink-0 mt-0.5" />
            <span><strong className="text-white">ECDH P-384:</strong> Uses elliptic curve Diffie-Hellman for secure key exchange with AES-GCM encryption.</span>
          </li>
        </ul>
      </div>
    </div>
  );
}

export default E2EKeyManagement;
