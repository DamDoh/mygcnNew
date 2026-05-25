import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { trendingAPI } from '../../lib/api';
import { TrendUp, Hash, Fire } from '@phosphor-icons/react';

const TrendingTopicsWidget = ({ currentSector = null }) => {
  const { t } = useTranslation();
  const [hashtags, setHashtags] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchTrendingHashtags();
  }, [currentSector]);

  const fetchTrendingHashtags = async () => {
    try {
      setLoading(true);
      const response = await trendingAPI.getTrendingHashtags(10, currentSector);
      setHashtags(response.data.hashtags || []);
    } catch (err) {
      console.error('Failed to fetch trending hashtags:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="gcn-card p-4">
        <div className="flex items-center gap-2 mb-3">
          <Fire size={20} className="text-orange-500" />
          <h3 className="font-semibold text-slate-900 dark:text-white">
            {t('feed.trendingTopics') || 'Trending Topics'}
          </h3>
        </div>
        <div className="animate-pulse space-y-2">
          {[1, 2, 3, 4, 5].map(i => (
            <div key={i} className="h-8 bg-slate-200 dark:bg-slate-700 rounded" />
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="gcn-card p-4">
        <div className="flex items-center gap-2 mb-3">
          <Fire size={20} className="text-orange-500" />
          <h3 className="font-semibold text-slate-900 dark:text-white">
            {t('feed.trendingTopics') || 'Trending Topics'}
          </h3>
        </div>
        <p className="text-sm text-slate-500">{t('feed.trendingUnavailable') || 'Trending topics temporarily unavailable'}</p>
      </div>
    );
  }

  return (
    <div className="gcn-card p-4">
      <div className="flex items-center gap-2 mb-3">
        <Fire size={20} className="text-orange-500" />
        <h3 className="font-semibold text-slate-900 dark:text-white">
          {t('feed.trendingTopics') || 'Trending Topics'}
        </h3>
      </div>
      
      {hashtags.length === 0 ? (
        <p className="text-sm text-slate-500">
          {t('feed.noTrendingTopics') || 'No trending topics yet'}
        </p>
      ) : (
        <div className="space-y-2">
          {hashtags.map((tag, index) => (
            <a
              key={tag.hashtag}
              href={`/feed?hashtag=${encodeURIComponent(tag.hashtag)}`}
              className="flex items-center justify-between p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors group"
            >
              <div className="flex items-center gap-2">
                <span className="text-xs text-slate-400 w-4">{index + 1}</span>
                <Hash size={14} className="text-blue-500 group-hover:text-blue-600" />
                <span className="font-medium text-blue-600 dark:text-blue-400 group-hover:underline">
                  {tag.hashtag}
                </span>
              </div>
              <span className="text-xs text-slate-500">
                {tag.posts_count} {t('feed.posts') || 'posts'}
              </span>
            </a>
          ))}
        </div>
      )}
      
      <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-700">
        <a 
          href="/feed?view=trending"
          className="flex items-center justify-center gap-1 text-sm text-blue-600 dark:text-blue-400 hover:underline"
        >
          <TrendUp size={16} />
          {t('feed.viewAllTrending') || 'View All Trending'}
        </a>
      </div>
    </div>
  );
};

export default TrendingTopicsWidget;