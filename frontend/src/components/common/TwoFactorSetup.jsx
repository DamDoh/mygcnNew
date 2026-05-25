/**
 * Two-Factor Authentication Setup Component
 * Allows users to enable/disable 2FA with TOTP authenticator apps
 */
import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../../context/AuthContext';
import { authAPI } from '../../lib/api';
import { toast } from 'react-toastify';
import QRCode from 'qrcode';
import { useTranslation } from 'react-i18next';

export default function TwoFactorSetup({ onClose, onSuccess }) {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [step, setStep] = useState('idle'); // idle | setup | verify | backup-codes
  const [secret, setSecret] = useState(null);
  const [qrCodeUrl, setQrCodeUrl] = useState(null);
  const [code, setCode] = useState('');
  const [backupCodes, setBackupCodes] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showSecret, setShowSecret] = useState(false);
  const qrCanvasRef = useRef(null);

  // Start 2FA setup
  const startSetup = async () => {
    setLoading(true);
    try {
      const res = await authAPI.setup2FA();
      setSecret(res.data.secret);
      setQrCodeUrl(res.data.provisioning_uri);

      // Generate QR code
      if (qrCanvasRef.current) {
        await QRCode.toCanvas(qrCanvasRef.current, res.data.provisioning_uri, {
          width: 200,
          margin: 2
        });
      }

      setStep('setup');
    } catch (err) {
      toast.error(err.response?.data?.detail || t('toast.twofactor_setupfailed'));
    } finally {
      setLoading(false);
    }
  };

  // Verify TOTP code
  const verifyCode = async () => {
    if (!code || code.length !== 6) {
      toast.error(t('twoFactor.invalidCodeFormat'));
      return;
    }

    setLoading(true);
    try {
      const res = await authAPI.verify2FA(code);
      toast.success(t('twoFactor.enabledSuccess'));

      // Fetch backup codes
      const codesRes = await authAPI.getBackupCodes();
      setBackupCodes(codesRes.data.codes);
      setStep('backup-codes');

      onSuccess?.();
    } catch (err) {
      toast.error(err.response?.data?.detail || t('toast.twofactor_verificationfailed'));
    } finally {
      setLoading(false);
    }
  };

  // Disable 2FA
  const disable2FA = async (password) => {
    setLoading(true);
    try {
      await authAPI.disable2FA(password);
      toast.success(t('twoFactor.disabledSuccess'));
      onClose?.();
    } catch (err) {
      toast.error(err.response?.data?.detail || t('toast.twofactor_disablefailed'));
    } finally {
      setLoading(false);
    }
  };

  // Copy backup codes to clipboard
  const copyBackupCodes = () => {
    navigator.clipboard.writeText(backupCodes.join('\n'));
    toast.success(t('twoFactor.backupCodesCopied'));
  };

  // Download backup codes as text file
  const downloadBackupCodes = () => {
    const blob = new Blob([backupCodes.join('\n')], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'gcn-2fa-backup-codes.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  if (step === 'backup-codes') {
    return (
      <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
        <div className="bg-white rounded-lg p-6 max-w-lg w-full max-h-[90vh] overflow-y-auto">
          <h2 className="text-2xl font-bold mb-4">{t('twoFactor.backupCodesTitle')}</h2>
          <p className="text-gray-600 mb-4">
            {t('twoFactor.backupCodesWarning')}
          </p>

          <div className="bg-yellow-50 border border-yellow-200 rounded p-4 mb-4">
            <p className="text-sm text-yellow-800">
              <strong>{t('twoFactor.important')}:</strong> {t('twoFactor.backupCodesStoreSafely')}
            </p>
          </div>

          <div className="grid grid-cols-2 gap-2 mb-4">
            {backupCodes.map((code, idx) => (
              <code key={idx} className="bg-gray-100 p-2 text-center font-mono text-lg">
                {code}
              </code>
            ))}
          </div>

          <div className="flex gap-2">
            <button
              onClick={copyBackupCodes}
              className="flex-1 bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700"
            >
              {t('twoFactor.copyCodes')}
            </button>
            <button
              onClick={downloadBackupCodes}
              className="flex-1 bg-gray-600 text-white py-2 px-4 rounded hover:bg-gray-700"
            >
              {t('twoFactor.downloadCodes')}
            </button>
          </div>

          <button
            onClick={onClose}
            className="w-full mt-4 bg-green-600 text-white py-2 px-4 rounded hover:bg-green-700"
          >
            {t('common.done')}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg p-6 max-w-lg w-full">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-2xl font-bold">
            {step === 'setup' ? t('twoFactor.scanQR') : t('twoFactor.enable2FA')}
          </h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-700">
            ✕
          </button>
        </div>

         {step === 'idle' && (
           <div className="max-h-[90vh] overflow-y-auto">
             <p className="text-gray-600 mb-4">
               {t('twoFactor.setupDescription')}
             </p>
             <div className="flex gap-2">
               <button
                 onClick={startSetup}
                 disabled={loading}
                 className="flex-1 bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700 disabled:opacity-50"
               >
                 {loading ? t('common.loading') : t('twoFactor.startSetup')}
               </button>
               {onClose && (
                 <button
                   onClick={onClose}
                   className="px-4 py-2 border border-gray-300 rounded hover:bg-gray-50"
                 >
                   {t('common.cancel')}
                 </button>
               )}
             </div>
           </div>
         )}

         {step === 'setup' && (
           <div className="max-h-[90vh] overflow-y-auto">
             <p className="text-gray-600 mb-4">
               {t('twoFactor.scanQRInstructions')}
             </p>

             {/* QR Code */}
             <div className="flex justify-center mb-4">
               <canvas ref={qrCanvasRef} />
             </div>

             {/* Manual entry secret */}
             <div className="mb-4">
               <label className="block text-sm font-medium mb-1">
                 {t('twoFactor.manualEntrySecret')}
               </label>
               <div className="flex gap-2">
                 <input
                   type={showSecret ? 'text' : 'password'}
                   value={secret}
                   readOnly
                   className="flex-1 p-2 border rounded font-mono text-sm"
                 />
                 <button
                   type="button"
                   onClick={() => setShowSecret(!showSecret)}
                   className="px-3 py-2 border rounded"
                 >
                   {showSecret ? '🙈' : '👁️'}
                 </button>
               </div>
             </div>

             {/* Verification code input */}
             <div className="mb-4">
               <label className="block text-sm font-medium mb-1">
                 {t('twoFactor.enterVerificationCode')}
               </label>
               <input
                 type="text"
                 value={code}
                 onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                 placeholder="000000"
                 className="w-full p-3 border rounded text-center text-2xl font-mono tracking-widest"
                 maxLength={6}
                 autoFocus
               />
               <p className="text-xs text-gray-500 mt-1">
                 {t('twoFactor.openAuthenticatorApp')}
               </p>
             </div>

             <div className="flex gap-2">
               <button
                 onClick={verifyCode}
                 disabled={loading || code.length !== 6}
                 className="flex-1 bg-green-600 text-white py-2 px-4 rounded hover:bg-green-700 disabled:opacity-50"
               >
                 {loading ? t('common.verifying') : t('common.verify')}
               </button>
               <button
                 onClick={() => setStep('idle')}
                 className="px-4 py-2 border border-gray-300 rounded hover:bg-gray-50"
               >
                 {t('common.back')}
               </button>
             </div>
           </div>
         )}
      </div>
    </div>
  );
}
