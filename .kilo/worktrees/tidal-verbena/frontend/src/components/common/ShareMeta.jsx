import React from 'react';
import { Helmet } from 'react-helmet-async';

const API_BASE = process.env.REACT_APP_BACKEND_URL || '';

/**
 * Dynamic meta tags for social sharing
 */
export const ShareMeta = ({ 
  title, 
  description, 
  image, 
  url, 
  type = 'website',
  twitterCard = 'summary_large_image'
}) => {
  const fullUrl = url?.startsWith('http') ? url : `${window.location.origin}${url || ''}`;
  const fullImage = image?.startsWith('http') ? image : `${API_BASE}${image || ''}`;
  const pageTitle = title ? `${title} | GCN` : 'GCN';
  
  return (
    <Helmet>
      {/* Primary Meta Tags */}
      <title>{pageTitle}</title>
      <meta name="title" content={pageTitle} />
      <meta name="description" content={description || ''} />
      
      {/* Open Graph / Facebook */}
      <meta property="og:type" content={type} />
      <meta property="og:url" content={fullUrl} />
      <meta property="og:title" content={title || 'GCN'} />
      <meta property="og:description" content={description || ''} />
      <meta property="og:image" content={fullImage} />
      <meta property="og:site_name" content="Global Council of Nations" />
      
      {/* Twitter */}
      <meta name="twitter:card" content={twitterCard} />
      <meta name="twitter:url" content={fullUrl} />
      <meta name="twitter:title" content={title || 'GCN'} />
      <meta name="twitter:description" content={description || ''} />
      <meta name="twitter:image" content={fullImage} />
    </Helmet>
  );
};

/**
 * Profile share meta tags
 */
export const ProfileShareMeta = ({ user }) => {
  if (!user) return null;
  
  const title = user.full_name;
  const description = user.title && user.organization 
    ? `${user.title} at ${user.organization} • GCN ${getSectorName(user.sector)} Leader`
    : `GCN ${getSectorName(user.sector)} Leader`;
  
  return (
    <ShareMeta
      title={title}
      description={description}
      image={`/api/og/profile/${user.id}`}
      url={`/profile/${user.id}`}
      type="profile"
    />
  );
};

/**
 * Event share meta tags
 */
export const EventShareMeta = ({ event }) => {
  if (!event) return null;
  
  const date = event.starts_at 
    ? new Date(event.starts_at).toLocaleDateString('en-US', { 
        month: 'long', 
        day: 'numeric', 
        year: 'numeric' 
      })
    : 'Date TBD';
  
  const description = `${date} • ${event.location_name || 'Virtual Event'} • ${event.attendees_count || 0} attending`;
  
  return (
    <ShareMeta
      title={event.title}
      description={description}
      image={`/api/og/event/${event.id}`}
      url={`/events/${event.id}`}
      type="event"
    />
  );
};

/**
 * Solution share meta tags
 */
export const SolutionShareMeta = ({ solution }) => {
  if (!solution) return null;
  
  const contributors = solution.contributors?.length || 0;
  const description = `${contributors} contributors working on: ${solution.problem_statement?.slice(0, 100)}...`;
  
  return (
    <ShareMeta
      title={solution.title}
      description={description}
      image={`/api/og/solution/${solution.id}`}
      url={`/solutions/${solution.id}`}
      type="article"
    />
  );
};

/**
 * Impact story share meta tags
 */
export const ImpactShareMeta = ({ user }) => {
  if (!user) return null;
  
  const points = user.gamification?.total_points || 0;
  const description = `${user.full_name}'s GCN Impact Story • ${points.toLocaleString()} Impact Points`;
  
  return (
    <ShareMeta
      title={`${user.full_name}'s Impact Story`}
      description={description}
      image={`/api/og/impact/${user.id}`}
      url={`/profile/${user.id}/impact`}
      type="profile"
    />
  );
};

// Helper
const getSectorName = (sector) => {
  const sectors = {
    'A': 'Arts & Culture',
    'B': 'Business',
    'C': 'Civil Society',
    'D': 'Diplomacy',
    'E': 'Education',
    'F': 'Faith',
    'G': 'Government'
  };
  return sectors[sector] || 'Global';
};

export default ShareMeta;
