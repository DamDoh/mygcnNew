// PWA Install Handler
// Captures the beforeinstallprompt event for custom UI integration

if ('serviceWorker' in navigator) {
  window.addEventListener('beforeinstallprompt', (event) => {
    // Prevent the default browser install prompt
    event.preventDefault();

    // Store the event for later use by our custom UI
    window.deferredPrompt = event;

    // Dispatch custom event so our React components can react
    window.dispatchEvent(new CustomEvent('pwaInstallable'));

    console.log('[PWA] Install prompt captured and stored');
  });
}