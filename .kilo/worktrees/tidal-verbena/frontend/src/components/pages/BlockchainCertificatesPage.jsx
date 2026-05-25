import React, { useState, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { Navigation } from '../common/Navigation';
import { useAuth } from '../../context/AuthContext';
import api from '../../lib/api';
import { 
  Certificate, 
  Shield, 
  CheckCircle, 
  Download, 
  Share, 
  Link as LinkIcon,
  CalendarBlank,
  Lightning,
  Users,
  Lightbulb,
  Trophy,
  ChartLine,
  Cube,
  Eye,
  Copy,
  Check,
  Warning,
  Fingerprint,
  TreeStructure
} from '@phosphor-icons/react';

// Impact type icons and colors
const IMPACT_TYPES = {
  solution: { icon: Lightbulb, color: 'from-amber-500 to-yellow-600', label: 'Solution Contribution' },
  event: { icon: CalendarBlank, color: 'from-blue-500 to-indigo-600', label: 'Event Participation' },
  milestone: { icon: Trophy, color: 'from-purple-500 to-pink-600', label: 'Milestone Achievement' },
  connection: { icon: Users, color: 'from-green-500 to-emerald-600', label: 'Network Connection' },
  vote: { icon: ChartLine, color: 'from-cyan-500 to-blue-600', label: 'Consensus Vote' }
};

// Certificate Card Component
function CertificateCard({ receipt, onVerify, onDownload }) {
  const [copied, setCopied] = useState(false);
  const impactType = IMPACT_TYPES[receipt.impact_type] || IMPACT_TYPES.solution;
  const Icon = impactType.icon;

  const copyHash = () => {
    navigator.clipboard.writeText(receipt.receipt_hash);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    });
  };

  return (
    <div 
      data-testid={`certificate-${receipt.id}`}
      className="relative bg-gradient-to-br from-slate-800/80 to-slate-900/80 backdrop-blur-xl border border-white/10 rounded-2xl overflow-hidden hover:border-amber-500/30 transition-all duration-300 group"
    >
      {/* Certificate Header with Gradient */}
      <div className={`h-2 bg-gradient-to-r ${impactType.color}`} />
      
      <div className="p-6">
        {/* Header */}
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className={`p-3 rounded-xl bg-gradient-to-br ${impactType.color} shadow-lg`}>
              <Icon size={24} className="text-white" weight="fill" />
            </div>
            <div>
              <h3 className="text-white font-semibold">{impactType.label}</h3>
              <p className="text-slate-400 text-sm">Block #{receipt.block_number}</p>
            </div>
          </div>
          <div className="flex items-center gap-1">
            <Shield size={16} className="text-green-400" weight="fill" />
            <span className="text-green-400 text-xs font-medium">Verified</span>
          </div>
        </div>

        {/* Description */}
        <p className="text-slate-300 text-sm mb-4 line-clamp-2">
          {receipt.description || 'Impact contribution recorded on GCN blockchain'}
        </p>

        {/* Metrics */}
        {receipt.metrics && (
          <div className="flex flex-wrap gap-2 mb-4">
            {receipt.metrics.points_earned && (
              <span className="px-2 py-1 bg-amber-500/20 text-amber-400 rounded-full text-xs font-medium">
                +{receipt.metrics.points_earned} points
              </span>
            )}
            {receipt.metrics.sector && (
              <span className="px-2 py-1 bg-blue-500/20 text-blue-400 rounded-full text-xs font-medium">
                Sector {receipt.metrics.sector}
              </span>
            )}
            {receipt.metrics.category && (
              <span className="px-2 py-1 bg-purple-500/20 text-purple-400 rounded-full text-xs font-medium capitalize">
                {receipt.metrics.category}
              </span>
            )}
          </div>
        )}

        {/* Hash Display */}
        <div className="bg-slate-900/50 rounded-lg p-3 mb-4">
          <div className="flex items-center justify-between mb-1">
            <span className="text-slate-500 text-xs">Receipt Hash</span>
            <button 
              onClick={copyHash}
              className="text-slate-400 hover:text-white transition-colors"
              title={t('blockchain.copyHash')}
            >
              {copied ? <Check size={14} className="text-green-400" /> : <Copy size={14} />}
            </button>
          </div>
          <p className="text-slate-300 text-xs font-mono truncate">
            {receipt.receipt_hash}
          </p>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between">
          <span className="text-slate-500 text-xs">
            {formatDate(receipt.timestamp)}
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => onVerify(receipt)}
              className="p-2 rounded-lg bg-slate-700/50 hover:bg-slate-700 text-slate-300 hover:text-white transition-colors"
              title={t('blockchain.verifyCertificate')}
            >
              <Eye size={16} />
            </button>
            <button
              onClick={() => onDownload(receipt)}
              className="p-2 rounded-lg bg-slate-700/50 hover:bg-slate-700 text-slate-300 hover:text-white transition-colors"
              title={t('blockchain.downloadCertificate')}
            >
              <Download size={16} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// Verification Modal
function VerificationModal({ receipt, verificationData, onClose }) {
  if (!receipt) return null;

  const impactType = IMPACT_TYPES[receipt.impact_type] || IMPACT_TYPES.solution;

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-slate-900 border border-white/10 rounded-2xl max-w-lg w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className={`p-6 bg-gradient-to-r ${impactType.color}`}>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Certificate size={32} className="text-white" weight="fill" />
              <div>
                <h2 className="text-white text-xl font-bold">Certificate Verification</h2>
                <p className="text-white/80 text-sm">Block #{receipt.block_number}</p>
              </div>
            </div>
            <button onClick={onClose} className="text-white/80 hover:text-white">
              <span className="text-2xl">&times;</span>
            </button>
          </div>
        </div>

        <div className="p-6 space-y-4">
          {/* Verification Status */}
          {verificationData && (
            <div className={`p-4 rounded-xl ${
              verificationData.verification?.hash_valid && verificationData.verification?.chain_valid
                ? 'bg-green-500/10 border border-green-500/30'
                : 'bg-red-500/10 border border-red-500/30'
            }`}>
              <div className="flex items-center gap-3">
                {verificationData.verification?.hash_valid && verificationData.verification?.chain_valid ? (
                  <>
                    <CheckCircle size={24} className="text-green-400" weight="fill" />
                    <div>
                      <p className="text-green-400 font-semibold">Certificate Verified</p>
                      <p className="text-green-400/80 text-sm">This certificate is authentic and untampered</p>
                    </div>
                  </>
                ) : (
                  <>
                    <Warning size={24} className="text-red-400" weight="fill" />
                    <div>
                      <p className="text-red-400 font-semibold">Verification Failed</p>
                      <p className="text-red-400/80 text-sm">This certificate may have been tampered with</p>
                    </div>
                  </>
                )}
              </div>
            </div>
          )}

          {/* Certificate Details */}
          <div className="space-y-3">
            <h3 className="text-white font-semibold flex items-center gap-2">
              <Fingerprint size={18} className="text-amber-400" />
              Cryptographic Proof
            </h3>
            
            <div className="bg-slate-800/50 rounded-lg p-4 space-y-3">
              <div>
                <p className="text-slate-500 text-xs mb-1">Receipt Hash (SHA-256)</p>
                <p className="text-slate-300 text-xs font-mono break-all">{receipt.receipt_hash}</p>
              </div>
              
              <div>
                <p className="text-slate-500 text-xs mb-1">Previous Block Hash</p>
                <p className="text-slate-300 text-xs font-mono break-all">{receipt.prev_hash}</p>
              </div>

              {verificationData?.verification && (
                <div className="pt-2 border-t border-slate-700">
                  <p className="text-slate-500 text-xs mb-1">Computed Hash</p>
                  <p className="text-slate-300 text-xs font-mono break-all">{verificationData.verification.computed_hash}</p>
                  <div className="flex items-center gap-4 mt-2">
                    <span className={`text-xs ${verificationData.verification.hash_valid ? 'text-green-400' : 'text-red-400'}`}>
                      Hash: {verificationData.verification.hash_valid ? '✓ Valid' : '✗ Invalid'}
                    </span>
                    <span className={`text-xs ${verificationData.verification.chain_valid ? 'text-green-400' : 'text-red-400'}`}>
                      Chain: {verificationData.verification.chain_valid ? '✓ Valid' : '✗ Invalid'}
                    </span>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Impact Details */}
          <div className="space-y-3">
            <h3 className="text-white font-semibold flex items-center gap-2">
              <Lightning size={18} className="text-amber-400" />
              Impact Details
            </h3>
            
            <div className="bg-slate-800/50 rounded-lg p-4 space-y-2">
              <div className="flex justify-between">
                <span className="text-slate-400 text-sm">Type</span>
                <span className="text-white text-sm">{impactType.label}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400 text-sm">Contributor</span>
                <span className="text-white text-sm">{receipt.user_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400 text-sm">Timestamp</span>
                <span className="text-white text-sm">{new Date(receipt.timestamp).toLocaleString()}</span>
              </div>
              {receipt.description && (
                <div className="pt-2 border-t border-slate-700">
                  <span className="text-slate-400 text-sm">Description</span>
                  <p className="text-white text-sm mt-1">{receipt.description}</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// Download Certificate as Image
async function downloadCertificate(receipt) {
  const impactType = IMPACT_TYPES[receipt.impact_type] || IMPACT_TYPES.solution;
  
  // Create a canvas to generate the certificate image
  const canvas = document.createElement('canvas');
  canvas.width = 800;
  canvas.height = 600;
  const ctx = canvas.getContext('2d');

  // Background
  const gradient = ctx.createLinearGradient(0, 0, 800, 600);
  gradient.addColorStop(0, '#0f172a');
  gradient.addColorStop(1, '#1e293b');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 800, 600);

  // Border
  ctx.strokeStyle = '#d4af37';
  ctx.lineWidth = 4;
  ctx.strokeRect(20, 20, 760, 560);

  // Inner border
  ctx.strokeStyle = '#d4af3750';
  ctx.lineWidth = 1;
  ctx.strokeRect(35, 35, 730, 530);

  // Header
  ctx.fillStyle = '#d4af37';
  ctx.font = 'bold 36px serif';
  ctx.textAlign = 'center';
  ctx.fillText('IMPACT CERTIFICATE', 400, 80);

  // GCN Logo text
  ctx.fillStyle = '#94a3b8';
  ctx.font = '14px sans-serif';
  ctx.fillText('Global Council of Nations', 400, 110);

  // Decorative line
  ctx.beginPath();
  ctx.moveTo(200, 130);
  ctx.lineTo(600, 130);
  ctx.strokeStyle = '#d4af3750';
  ctx.lineWidth = 2;
  ctx.stroke();

  // Certificate body
  ctx.fillStyle = '#f1f5f9';
  ctx.font = '16px sans-serif';
  ctx.fillText('This certifies that', 400, 180);

  // User name
  ctx.fillStyle = '#ffffff';
  ctx.font = 'bold 28px serif';
  ctx.fillText(receipt.user_name, 400, 220);

  // Impact type
  ctx.fillStyle = '#f1f5f9';
  ctx.font = '16px sans-serif';
  ctx.fillText('has made a verified contribution of type', 400, 270);

  ctx.fillStyle = '#d4af37';
  ctx.font = 'bold 24px sans-serif';
  ctx.fillText(impactType.label.toUpperCase(), 400, 310);

  // Description
  if (receipt.description) {
    ctx.fillStyle = '#94a3b8';
    ctx.font = 'italic 14px sans-serif';
    const desc = receipt.description.length > 60 ? receipt.description.substring(0, 60) + '...' : receipt.description;
    ctx.fillText(`"${desc}"`, 400, 360);
  }

  // Metrics
  if (receipt.metrics?.points_earned) {
    ctx.fillStyle = '#22c55e';
    ctx.font = 'bold 18px sans-serif';
    ctx.fillText(`+${receipt.metrics.points_earned} Impact Points`, 400, 400);
  }

  // Hash
  ctx.fillStyle = '#64748b';
  ctx.font = '10px monospace';
  ctx.fillText(`Hash: ${receipt.receipt_hash}`, 400, 470);
  ctx.fillText(`Block #${receipt.block_number} | Chain: gcn-impact-chain`, 400, 490);

  // Date
  ctx.fillStyle = '#94a3b8';
  ctx.font = '14px sans-serif';
  ctx.fillText(new Date(receipt.timestamp).toLocaleDateString('en-US', { 
    year: 'numeric', month: 'long', day: 'numeric' 
  }), 400, 530);

  // Verified badge
  ctx.fillStyle = '#22c55e';
  ctx.font = 'bold 12px sans-serif';
  ctx.textAlign = 'right';
  ctx.fillText('✓ BLOCKCHAIN VERIFIED', 760, 560);

  // Download
  const link = document.createElement('a');
  link.download = `gcn-certificate-${receipt.id.substring(0, 8)}.png`;
  link.href = canvas.toDataURL('image/png');
  link.click();
}

// Main Page Component
export default function BlockchainCertificatesPage() {
  const { user } = useAuth();
  const [receipts, setReceipts] = useState([]);
  const [chainStats, setChainStats] = useState(null);
  const [merkleProof, setMerkleProof] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedReceipt, setSelectedReceipt] = useState(null);
  const [verificationData, setVerificationData] = useState(null);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [receiptsRes, statsRes] = await Promise.all([
        api.get('/blockchain/receipts?limit=50'),
        api.get('/blockchain/chain/stats')
      ]);
      setReceipts(receiptsRes.data.receipts || []);
      setChainStats(statsRes.data);

      // Fetch Merkle proof if user has receipts
      if (user?.id && receiptsRes.data.total > 0) {
        const merkleRes = await api.get(`/blockchain/merkle-proof/${user.id}`);
        setMerkleProof(merkleRes.data);
      }
    } catch (error) {
      console.error('Failed to fetch blockchain data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleVerify = async (receipt) => {
    try {
      const res = await api.get(`/blockchain/receipts/${receipt.id}/verify`);
      setVerificationData(res.data);
      setSelectedReceipt(receipt);
    } catch (error) {
      console.error('Failed to verify receipt:', error);
    }
  };

  const handleDownload = (receipt) => {
    downloadCertificate(receipt);
  };

  const filteredReceipts = filter === 'all' 
    ? receipts 
    : receipts.filter(r => r.impact_type === filter);

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-950">
      <Navigation />
      
      <main className="container mx-auto px-4 py-8 max-w-7xl">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-2">
            <div className="p-3 rounded-xl bg-gradient-to-br from-amber-500 to-yellow-600 shadow-lg shadow-amber-500/20">
              <Certificate size={28} className="text-white" weight="fill" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-white">Impact Certificates</h1>
              <p className="text-slate-400">Your blockchain-verified contributions</p>
            </div>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <div className="bg-slate-800/30 backdrop-blur-xl border border-white/5 rounded-xl p-4">
            <div className="flex items-center gap-3">
              <Cube size={24} className="text-amber-400" weight="duotone" />
              <div>
                <p className="text-slate-400 text-sm">Total Receipts</p>
                <p className="text-white text-2xl font-bold">{chainStats?.user_receipts || 0}</p>
              </div>
            </div>
          </div>
          
          <div className="bg-slate-800/30 backdrop-blur-xl border border-white/5 rounded-xl p-4">
            <div className="flex items-center gap-3">
              <Lightning size={24} className="text-green-400" weight="duotone" />
              <div>
                <p className="text-slate-400 text-sm">Latest Block</p>
                <p className="text-white text-2xl font-bold">#{chainStats?.user_latest_block || 0}</p>
              </div>
            </div>
          </div>
          
          <div className="bg-slate-800/30 backdrop-blur-xl border border-white/5 rounded-xl p-4">
            <div className="flex items-center gap-3">
              <Shield size={24} className="text-blue-400" weight="duotone" />
              <div>
                <p className="text-slate-400 text-sm">Chain</p>
                <p className="text-white text-lg font-semibold truncate">{chainStats?.chain || 'gcn-impact-chain'}</p>
              </div>
            </div>
          </div>
          
          <div className="bg-slate-800/30 backdrop-blur-xl border border-white/5 rounded-xl p-4">
            <div className="flex items-center gap-3">
              <TreeStructure size={24} className="text-purple-400" weight="duotone" />
              <div>
                <p className="text-slate-400 text-sm">Merkle Root</p>
                <p className="text-white text-xs font-mono truncate" title={merkleProof?.merkle_root}>
                  {merkleProof?.merkle_root?.substring(0, 16) || 'N/A'}...
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Filter Tabs */}
        <div className="flex flex-wrap gap-2 mb-6">
          <button
            onClick={() => setFilter('all')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              filter === 'all' 
                ? 'bg-amber-500 text-slate-900' 
                : 'bg-slate-800/50 text-slate-400 hover:text-white'
            }`}
          >
            All ({receipts.length})
          </button>
          {Object.entries(IMPACT_TYPES).map(([key, { label }]) => {
            const count = receipts.filter(r => r.impact_type === key).length;
            if (count === 0) return null;
            return (
              <button
                key={key}
                onClick={() => setFilter(key)}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  filter === key 
                    ? 'bg-amber-500 text-slate-900' 
                    : 'bg-slate-800/50 text-slate-400 hover:text-white'
                }`}
              >
                {label} ({count})
              </button>
            );
          })}
        </div>

        {/* Certificates Grid */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="w-12 h-12 border-2 border-amber-400 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : filteredReceipts.length === 0 ? (
          <div className="text-center py-20">
            <Certificate size={64} className="text-slate-600 mx-auto mb-4" />
            <h3 className="text-xl text-white font-semibold mb-2">No certificates yet</h3>
            <p className="text-slate-400">
              Start contributing to earn blockchain-verified impact certificates
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredReceipts.map(receipt => (
              <CertificateCard
                key={receipt.id}
                receipt={receipt}
                onVerify={handleVerify}
                onDownload={handleDownload}
              />
            ))}
          </div>
        )}
      </main>

      {/* Verification Modal */}
      {selectedReceipt && (
        <VerificationModal
          receipt={selectedReceipt}
          verificationData={verificationData}
          onClose={() => {
            setSelectedReceipt(null);
            setVerificationData(null);
          }}
        />
      )}
    </div>
  );
}
