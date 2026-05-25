import React from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Button } from '../ui/button';
import { LanguageSelector } from '../common/LanguageSelector';
import { 
   Globe, 
   Users, 
   Lightning, 
   ChartLineUp, 
   ShieldCheck, 
   ArrowRight,
   Handshake,
   Target,
   Brain
 } from '@phosphor-icons/react';
import { Icon } from '../ui/icon';
import { SECTORS } from '../../lib/utils';
import GoogleOneTap from '../auth/GoogleOneTap';
import { useAuth } from '../../context/AuthContext';

const LandingPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { isLoggedIn } = useAuth();

  const features = [
    {
      icon: Users,
      title: t('landing.features.crossSector.title'),
      description: t('landing.features.crossSector.description')
    },
    {
      icon: Brain,
      title: t('landing.features.aiPulse.title'),
      description: t('landing.features.aiPulse.description')
    },
    {
      icon: Target,
      title: t('landing.features.livingSolutions.title'),
      description: t('landing.features.livingSolutions.description')
    },
    {
      icon: Lightning,
      title: t('landing.features.flashStrategy.title'),
      description: t('landing.features.flashStrategy.description')
    },
    {
      icon: ChartLineUp,
      title: t('landing.features.impactDashboard.title'),
      description: t('landing.features.impactDashboard.description')
    },
    {
      icon: ShieldCheck,
      title: t('landing.features.trustScore.title'),
      description: t('landing.features.trustScore.description')
    }
  ];

  const stats = [
    { value: '7', label: t('landing.stats.sectors') },
    { value: '5', label: t('landing.stats.metrics') },
    { value: '∞', label: t('landing.stats.possibilities') }
  ];

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]">
      {/* Google One-Tap prompt for returning users (invisible wrapper) */}
      <GoogleOneTap />

      {/* Header with Language Selector */}
      <header className="absolute top-0 left-0 right-0 z-20">
        <div className="max-w-7xl mx-auto px-6 py-4 flex justify-end">
          <LanguageSelector />
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative min-h-[90vh] flex items-center overflow-hidden">
        <div 
          className="absolute inset-0 z-0"
          style={{
            backgroundImage: 'url(https://images.unsplash.com/photo-1713930517076-18a9fd284cfb?w=1920&q=80)',
            backgroundSize: 'cover',
            backgroundPosition: 'center'
          }}
        >
          <div className="hero-gradient" />
        </div>
        
        <div className="relative z-10 max-w-7xl mx-auto px-6 py-20">
          <motion.div 
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            className="max-w-3xl"
          >
            <span className="inline-block px-4 py-1.5 bg-white/10 backdrop-blur-sm text-white/90 text-sm font-mono tracking-wider uppercase mb-6">
              {t('landing.tagline')}
            </span>
            
            <h1 className="text-5xl md:text-6xl lg:text-7xl font-serif font-bold text-white leading-tight tracking-tight">
              {t('landing.heroTitle').split(' ').slice(0, 3).join(' ')}<br />
              <span className="text-[var(--gcn-gold-accent)]">{t('landing.heroTitle').split(' ').slice(3).join(' ')}</span>
            </h1>

            <p className="mt-6 text-lg md:text-xl text-white/80 leading-relaxed max-w-2xl">
              {t('landing.heroSubtitle')}
            </p>
            
            <div className="mt-10 flex flex-col sm:flex-row gap-4">
              <Button
                onClick={() => navigate('/register')}
                className="btn-gold text-base px-8 py-4"
                data-testid="hero-join-btn"
              >
                {t('landing.cta.button')}
                <ArrowRight size={20} className="ml-2" />
              </Button>
              <Button
                variant="outline"
                onClick={() => navigate('/login')}
                className="text-white border-white/30 hover:bg-white/10 text-base px-8 py-4"
                data-testid="hero-login-btn"
              >
                {t('landing.cta.signIn')}
              </Button>
            </div>

            {!isLoggedIn && (
              <motion.div
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 1.2, duration: 0.6 }}
                className="mt-6 inline-flex items-center gap-2 text-white/70 text-sm"
                data-testid="google-onetap-hint"
              >
                <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">
                  <path fill="#FFFFFF" d="M21.35 11.1H12v2.86h5.36c-.23 1.49-1.73 4.38-5.36 4.38-3.22 0-5.85-2.67-5.85-5.96S8.78 6.42 12 6.42c1.84 0 3.06.78 3.76 1.45l2.57-2.47C16.69 3.88 14.6 3 12 3 6.98 3 3 6.98 3 12s3.98 9 9 9c5.19 0 8.63-3.65 8.63-8.79 0-.59-.06-1.04-.14-1.11z"/>
                </svg>
                <span>{t('landing.googleOneTapHint', { defaultValue: 'Signed in to Google? Look for the One-Tap prompt at the top-right.' })}</span>
              </motion.div>
            )}
          </motion.div>
        </div>
        
        {/* Floating Stats */}
        <motion.div
          initial={{ opacity: 0, x: 50 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.5, duration: 0.8 }}
          className="hidden lg:block absolute right-12 top-1/2 -translate-y-1/2 z-10"
        >
           <div className="border border-white/20 bg-white/10 backdrop-blur-sm p-6 rounded-lg">
             {stats.map((stat, idx) => (
               <div key={`stat-${stat.label}`} className={`text-center ${idx > 0 ? 'mt-6 pt-6 border-t border-white/10' : ''}`}>
                 <div className="text-4xl font-serif font-bold text-white">{stat.value}</div>
                 <div className="text-xs text-white/60 uppercase tracking-wider mt-1">{stat.label}</div>
               </div>
             ))}
           </div>
         </motion.div>
      </section>

      {/* Sectors Section */}
      <section className="py-24 px-6 bg-white">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <span className="text-sm font-mono text-[var(--gcn-gold-accent)] uppercase tracking-[0.2em]">
              {t('landing.sectors.title')}
            </span>
            <h2 className="mt-3 text-4xl md:text-5xl font-serif font-bold text-slate-900 tracking-tight">
              {t('landing.sectors.subtitle')}
            </h2>
            <p className="mt-4 text-lg text-slate-600 max-w-2xl mx-auto">
              {t('landing.sectors.description')}
            </p>
          </div>
          
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4">
            {Object.entries(SECTORS).map(([key, sector], idx) => (
              <motion.div
                key={key}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: idx * 0.1 }}
                className="group text-center p-6 border border-slate-200 hover:border-slate-300 transition-all hover:-translate-y-1"
                data-testid={`sector-card-${key}`}
              >
                <div 
                  className="w-14 h-14 mx-auto rounded-full flex items-center justify-center text-white text-xl font-bold font-serif transition-transform group-hover:scale-110"
                  style={{ backgroundColor: sector.color }}
                >
                  {key}
                </div>
                <h3 className="mt-4 font-semibold text-slate-900">{t(`sectors.${key}.shortName`)}</h3>
                <p className="mt-1 text-xs text-slate-500 leading-relaxed">{t(`sectors.${key}.name`)}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-24 px-6 bg-[var(--gcn-bg-base)]">
        <div className="max-w-7xl mx-auto">
          <div className="grid lg:grid-cols-2 gap-16 items-center">
            <div>
              <span className="text-sm font-mono text-[var(--gcn-gold-accent)] uppercase tracking-[0.2em]">
                {t('landing.features.title')}
              </span>
              <h2 className="mt-3 text-4xl md:text-5xl font-serif font-bold text-slate-900 tracking-tight gold-underline">
                {t('landing.features.subtitle')}
              </h2>
              <p className="mt-6 text-lg text-slate-600 leading-relaxed">
                {t('landing.features.description')}
              </p>
              
              <div className="mt-8 flex items-center gap-6">
                <Icon icon={Handshake} size={24} weight="duotone" className="text-[var(--gcn-brand-primary)]" />
                <div>
                  <p className="font-semibold text-slate-900">{t('landing.features.tagline')}</p>
                  <p className="text-sm text-slate-500">{t('landing.features.taglineDescription')}</p>
                </div>
              </div>
            </div>
            
             <div className="grid sm:grid-cols-2 gap-6">
               {features.map((feature, idx) => {
                 return (
                   <motion.div
                     key={`feature-${feature.title}`}
                     initial={{ opacity: 0, y: 20 }}
                     whileInView={{ opacity: 1, y: 0 }}
                     viewport={{ once: true }}
                     transition={{ delay: idx * 0.1 }}
                     className="gcn-card p-6"
                     data-testid={`feature-${idx}`}
                   >
                     <Icon icon={feature.icon} size={24} weight="duotone" className="text-[var(--gcn-brand-primary)]" />
                     <h3 className="mt-4 font-semibold text-slate-900">{feature.title}</h3>
                     <p className="mt-2 text-sm text-slate-600 leading-relaxed">{feature.description}</p>
                   </motion.div>
                 );
               })}
             </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-24 px-6 bg-[var(--gcn-brand-primary)]">
        <div className="max-w-4xl mx-auto text-center">
           <Icon icon={Globe} size={24} weight="duotone" className="mx-auto text-[var(--gcn-gold-accent)]" />
          <h2 className="mt-6 text-4xl md:text-5xl font-serif font-bold text-white tracking-tight">
            {t('landing.ctaSection.title')}
          </h2>
          <p className="mt-4 text-lg text-white/80 max-w-2xl mx-auto">
            {t('landing.ctaSection.description')}
          </p>
          <div className="mt-10">
            <Button 
              onClick={() => navigate('/register')}
              className="btn-gold text-lg px-10 py-5"
              data-testid="cta-join-btn"
            >
              {t('landing.ctaSection.button')}
              <ArrowRight size={24} className="ml-2" />
            </Button>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-12 px-6 bg-slate-900 text-white/60">
        <div className="max-w-7xl mx-auto flex flex-col gap-6">
          <div className="flex flex-col md:flex-row justify-between items-center gap-6">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 bg-white rounded flex items-center justify-center">
                <span className="text-[var(--gcn-brand-primary)] font-bold font-serif">G</span>
              </div>
              <span className="font-semibold text-white">Global Council of Nations</span>
            </div>
            <div className="flex items-center gap-4 text-sm">
              <a href="/terms" className="hover:text-white transition-colors">Terms</a>
              <a href="/privacy" className="hover:text-white transition-colors">Privacy</a>
              <a href="/cookies" className="hover:text-white transition-colors">Cookies</a>
              <a href="/acceptable-use" className="hover:text-white transition-colors">Acceptable Use</a>
              <span
                onClick={() => { localStorage.removeItem('gcn_cookie_consent'); window.location.reload(); }}
                className="hover:text-amber-400 cursor-pointer transition-colors"
                data-testid="landing-cookie-settings"
              >
                Cookie Settings
              </span>
            </div>
          </div>
          <p className="text-sm text-center">
            © {new Date().getFullYear()} GCN. {t('landing.footer')}
          </p>
        </div>
      </footer>
    </div>
  );
};

export default LandingPage;
