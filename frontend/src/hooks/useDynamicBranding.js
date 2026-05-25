import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';

/**
 * Hook to dynamically update the document title and meta tags based on current language
 */
export const useDynamicBranding = () => {
  const { t, i18n } = useTranslation();

  useEffect(() => {
    // Update document title
    const title = `${t('brand.fullName')} - ${t('brand.fullNameLong')}`;
    document.title = title;

    // Update meta description
    const metaDescription = document.querySelector('meta[name="description"]');
    if (metaDescription) {
      metaDescription.setAttribute('content',
        `${t('brand.fullName')} - ${t('brand.fullNameLong')}: Professional action-network for global transformation leaders`
      );
    }

    // Update application-name meta tag
    const appNameMeta = document.querySelector('meta[name="application-name"]');
    if (appNameMeta) {
      appNameMeta.setAttribute('content', t('brand.fullName'));
    }

    // Update apple-mobile-web-app-title meta tag
    const appleTitleMeta = document.querySelector('meta[name="apple-mobile-web-app-title"]');
    if (appleTitleMeta) {
      appleTitleMeta.setAttribute('content', t('brand.fullName'));
    }

  }, [t, i18n.language]);
};