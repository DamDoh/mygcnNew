import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { gamificationAPI } from '../../lib/api';
import { SECTORS, formatNumber } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { TrustScoreBadge } from '../common/TrustScoreBadge';
import { Button } from '../ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { useNavigate } from 'react-router-dom';
import {
  Trophy,
  Medal,
  Lightning,
  Crown,
  Star,
  CaretLeft,
  CaretRight
} from '@phosphor-icons/react';

const LeaderboardPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [leaderboard, setLeaderboard] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sectorFilter, setSectorFilter] = useState('');
  const [page, setPage] = useState(1);
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 1 });

  useEffect(() => {
    fetchLeaderboard();
  }, [sectorFilter, page]);

  const fetchLeaderboard = async () => {
    setLoading(true);
    try {
      const params = { limit: 20, page };
      if (sectorFilter) params.sector = sectorFilter;
      
      const response = await gamificationAPI.getLeaderboard(params);
      setLeaderboard(response.data.leaderboard || []);
      if (response.data.pagination) {
        setPagination(response.data.pagination);
      }
    } catch (error) {
      console.error('Failed to fetch leaderboard:', error);
    } finally {
      setLoading(false);
    }
  };

  const getRankIcon = (rank) => {
    if (rank === 1) return <Crown size={24} weight="fill" className="text-amber-500" />;
    if (rank === 2) return <Medal size={24} weight="fill" className="text-slate-400" />;
    if (rank === 3) return <Medal size={24} weight="fill" className="text-amber-700" />;
    return <span className="font-mono text-lg font-bold text-slate-400">{rank}</span>;
  };

  const getRankStyle = (rank) => {
    if (rank === 1) return 'bg-gradient-to-r from-amber-50 to-yellow-50 border-amber-200';
    if (rank === 2) return 'bg-slate-50 border-slate-200';
    if (rank === 3) return 'bg-amber-50/50 border-amber-100';
    return 'border-slate-100';
  };

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="leaderboard-page">
      <Navigation />
      
      <main className="max-w-4xl mx-auto px-2 sm:px-4 py-6 md:py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-amber-100 rounded-full mb-4">
            <Trophy size={32} weight="fill" className="text-amber-600" />
          </div>
          <h1 className="text-3xl font-serif font-bold text-slate-900 tracking-tight">{t('leaderboard.title')}</h1>
          <p className="text-slate-600 mt-2">{t('leaderboard.subtitle')}</p>
        </div>

        {/* Filter */}
        <div className="gcn-card p-4 mb-6 flex justify-between items-center">
          <span className="text-sm font-medium text-slate-700">{t('leaderboard.filterBySector')}</span>
          <Select value={sectorFilter || "all"} onValueChange={(v) => setSectorFilter(v === "all" ? "" : v)}>
            <SelectTrigger className="w-48" data-testid="leaderboard-sector-filter">
              <SelectValue placeholder={t('common.allSectors')} />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">{t('common.allSectors')}</SelectItem>
              {Object.entries(SECTORS).map(([key, info]) => (
                <SelectItem key={key} value={key}>{t(`sectors.${key}.name`, { defaultValue: info.name })}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* Leaderboard */}
        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(i => (
              <div key={i} className="gcn-card p-4 animate-pulse">
                <div className="flex items-center gap-4">
                  <div className="w-10 h-10 rounded-full bg-slate-200" />
                  <div className="flex-1">
                    <div className="h-4 bg-slate-200 rounded w-1/3 mb-2" />
                    <div className="h-3 bg-slate-100 rounded w-1/4" />
                  </div>
                  <div className="h-6 w-16 bg-slate-100 rounded" />
                </div>
              </div>
            ))}
          </div>
        ) : leaderboard.length === 0 ? (
          <div className="gcn-card p-12 text-center">
            <Trophy size={48} className="mx-auto text-slate-300" />
            <h3 className="mt-4 font-semibold text-slate-700">{t('leaderboard.noLeaders')}</h3>
            <p className="text-sm text-slate-500 mt-1">
              {sectorFilter ? t('leaderboard.tryDifferentSector') : t('leaderboard.beFirst')}
            </p>
          </div>
        ) : (
          <>
            <div className="space-y-3">
              {leaderboard.map((leader, index) => {
                const rank = (page - 1) * 20 + index + 1;
              
              return (
                <div 
                  key={leader.id}
                  className={`gcn-card leaderboard-row p-4 flex items-center gap-4 cursor-pointer border ${getRankStyle(rank)}`}
                  onClick={() => navigate(`/profile/${leader.id}`)}
                  data-testid={`leaderboard-row-${rank}`}
                >
                  {/* Rank */}
                  <div className="w-10 h-10 flex items-center justify-center">
                    {getRankIcon(rank)}
                  </div>
                  
                  {/* Avatar */}
                  <UserAvatar user={leader} showSectorRing />
                  
                  {/* Info */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="font-semibold text-slate-900 truncate">{leader.full_name}</p>
                      {rank <= 3 && (
                        <Star size={14} weight="fill" className="text-amber-500" />
                      )}
                    </div>
                    <div className="flex items-center gap-2 mt-0.5">
                      <SectorBadge sector={leader.sector} size="small" />
                      <span className="text-xs text-slate-500 truncate">{leader.headline}</span>
                    </div>
                  </div>
                  
                  {/* Trust Score */}
                  <div className="hidden sm:block">
                    <TrustScoreBadge score={leader.trust_score || 0} size="small" />
                  </div>
                  
                  {/* Impact Points */}
                  <div className="text-right">
                    <div className="flex items-center gap-1 justify-end">
                      <Lightning size={18} weight="fill" className="text-amber-500" />
                      <span className="font-mono font-bold text-lg text-slate-900">
                        {formatNumber(leader.impact_points || 0)}
                      </span>
                    </div>
                    <span className="text-xs text-slate-500">{t('leaderboard.points')}</span>
                  </div>
                </div>
              );
            })}
          </div>
          </>
        )}

        {/* Pagination */}
        {pagination.pages > 1 && (
          <div className="flex items-center justify-center gap-2 mt-6">
            <Button
              variant="outline"
              size="sm"
              disabled={page === 1}
              onClick={() => setPage(p => Math.max(1, p - 1))}
            >
              <CaretLeft size={16} className="mr-1" />
              Previous
            </Button>
            <span className="text-sm text-slate-600">
              Page {page} of {pagination.pages} ({pagination.total} leaders)
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= pagination.pages}
              onClick={() => setPage(p => p + 1)}
            >
              Next
              <CaretRight size={16} className="ml-1" />
            </Button>
          </div>
        )}

        {/* Info */}
        <div className="mt-8 gcn-card p-6 bg-slate-50">
          <h3 className="font-semibold text-slate-900 mb-3">{t('leaderboard.howPointsEarned')}</h3>
          <div className="grid sm:grid-cols-2 gap-4 text-sm">
            <div className="flex items-center gap-2">
              <span className="font-mono text-green-600">+50</span>
              <span className="text-slate-600">{t('leaderboard.creatingSolution')}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-green-600">+30</span>
              <span className="text-slate-600">{t('leaderboard.organizingEvent')}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-green-600">+25</span>
              <span className="text-slate-600">{t('leaderboard.completingMilestone')}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-green-600">+20</span>
              <span className="text-slate-600">{t('leaderboard.purchasingTicket')}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-green-600">+10</span>
              <span className="text-slate-600">{t('leaderboard.makingConnection')}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-green-600">+5</span>
              <span className="text-slate-600">{t('leaderboard.votingOnSolutions')}</span>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default LeaderboardPage;
