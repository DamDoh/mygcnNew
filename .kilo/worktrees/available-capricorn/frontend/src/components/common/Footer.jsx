import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import api from '../lib/api';
import { LanguageSelector } from './LanguageSelector';
import { Globe, Scales, Shield, FileText, Heart, Cookie } from '@phosphor-icons/react';
import { CookieSettingsButton } from './CookieConsentBanner';

export function Footer({ variant = 'default' }) {
  const { t, i18n } = useTranslation();
  const [footerLinks, setFooterLinks] = useState([]);
  const [badges, setBadges] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadFooterData();
  }, []);

  const loadFooterData = async () => {
    try {
      const countryCode = localStorage.getItem('user_country') || null;
      const [linksResponse, badgesResponse] = await Promise.all([
        api.get(`/compliance/footer-links?region=${countryCode || ''}`),
        api.get(`/compliance/badges?region=${countryCode || ''}`)
      ]);
      
      setFooterLinks(linksResponse.data.links || []);
      setBadges(badgesResponse.data.badges || []);
    } catch (error) {
      console.error('Failed to load footer data:', error);
    }
    setLoading(false);
  };

  // Default links if none configured
  const defaultLinks = [
    { id: '1', title: 'Terms of Service', url: '/terms', order: 1 },
    { id: '2', title: 'Privacy Policy', url: '/privacy', order: 2 },
    { id: '3', title: 'Cookie Policy', url: '/cookies', order: 3 },
    { id: '4', title: 'Acceptable Use', url: '/acceptable-use', order: 4 },
  ];

  const displayLinks = footerLinks.length > 0 ? footerLinks : defaultLinks;

  // Get icon for each footer link based on its content
  const getLinkIcon = (title) => {
    const lowerTitle = title.toLowerCase();
    if (lowerTitle.includes('terms')) return <Scales size={14} />;
    if (lowerTitle.includes('privacy')) return <Shield size={14} />;
    if (lowerTitle.includes('cookie')) return <Heart size={14} />;
    if (lowerTitle.includes('acceptable')) return <FileText size={14} />;
    return <Globe size={14} />;
  };

  return (
    <footer className={`footer ${variant === 'minimal' ? 'footer-minimal' : ''}`}>
      <div className="footer-container">
        {/* Compliance Badges */}
        {badges.length > 0 && (
          <div className="footer-badges">
            {badges.map(badge => (
              <div key={badge.id} className="footer-badge" title={badge.description}>
                {badge.image_url ? (
                  <img src={badge.image_url} alt={badge.name} />
                ) : (
                  <span className="badge-text">{badge.name}</span>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Footer Links */}
        <nav className="footer-links">
          {displayLinks
            .sort((a, b) => a.order - b.order)
            .map(link => (
              <Link 
                key={link.id} 
                to={link.url} 
                className="footer-link"
              >
                <span className="footer-link-icon">{getLinkIcon(link.title)}</span>
                {link.title}
              </Link>
            ))}
        </nav>

        {/* Copyright */}
        <div className="footer-copyright">
          <p>© {new Date().getFullYear()} Global Council of Nations. All rights reserved.</p>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '1rem', marginTop: '0.5rem' }}>
            {variant !== 'minimal' && (
              <p className="footer-tagline" style={{ margin: 0 }}>
                Building bridges across sectors for global impact
              </p>
            )}
            <CookieSettingsButton />
          </div>
        </div>
      </div>

      <style>{`
        .footer {
          background: linear-gradient(to bottom, var(--bg-primary), var(--bg-secondary));
          border-top: 1px solid rgba(255, 255, 255, 0.1);
          padding: 2rem 1rem;
          margin-top: auto;
        }

        .footer-minimal {
          padding: 1.5rem 1rem;
        }

        .footer-container {
          max-width: 1200px;
          margin: 0 auto;
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 1.5rem;
        }

        .footer-badges {
          display: flex;
          flex-wrap: wrap;
          justify-content: center;
          gap: 1rem;
        }

        .footer-badge {
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 0.5rem 1rem;
          background: rgba(255, 255, 255, 0.05);
          border: 1px solid rgba(255, 255, 255, 0.1);
          border-radius: 4px;
        }

        .footer-badge img {
          max-height: 32px;
          max-width: 80px;
        }

        .footer-badge .badge-text {
          font-size: 0.75rem;
          color: var(--text-secondary);
        }

        .footer-links {
          display: flex;
          flex-wrap: wrap;
          justify-content: center;
          gap: 1.5rem;
        }

        .footer-link {
          color: var(--text-secondary);
          text-decoration: none;
          font-size: 0.875rem;
          transition: color 0.2s ease;
          display: flex;
          align-items: center;
          gap: 0.5rem;
        }

        .footer-link-icon {
          display: flex;
          align-items: center;
          opacity: 0.7;
        }

        .footer-link:hover {
          color: var(--brand-primary);
        }

        .footer-link:hover .footer-link-icon {
          opacity: 1;
        }

        .footer-copyright {
          text-align: center;
          color: var(--text-secondary);
          font-size: 0.75rem;
        }

        .footer-tagline {
          margin-top: 0.5rem;
          font-style: italic;
          opacity: 0.7;
        }

        @media (max-width: 640px) {
          .footer-links {
            flex-direction: column;
            align-items: center;
            gap: 1rem;
          }
        }
      `}</style>
    </footer>
  );
}