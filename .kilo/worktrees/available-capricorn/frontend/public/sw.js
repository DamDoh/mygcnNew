// GCN Push Notification Service Worker
// Bump these on every meaningful frontend change so old clients self-update.
const CACHE_NAME = 'gcn-runtime-v5';
const STATIC_CACHE = 'gcn-static-v5';
const PRECACHE_URLS = [
  '/',
  '/manifest.json',
  '/offline.html',
  '/icons/icon-72x72.png',
  '/icons/icon-96x96.png',
  '/icons/icon-128x128.png',
  '/icons/icon-144x144.png',
  '/icons/icon-152x152.png',
  '/icons/icon-192x192.png',
  '/icons/icon-384x384.png',
  '/icons/icon-512x512.png',
  '/icons/badge-72x72.png',
  '/icons/shortcut-events.png',
  '/icons/shortcut-feed.png',
  '/icons/shortcut-tickets.png'
];

// Install event - cache static assets
self.addEventListener('install', (event) => {
  console.log('[SW] Installing v5...');
  event.waitUntil(
    caches.open(STATIC_CACHE)
      .then((cache) => cache.addAll(PRECACHE_URLS))
      .then(() => self.skipWaiting())
      .catch(err => console.error('[SW] Precache failed:', err))
  );
});

// Activate event - clean old caches
self.addEventListener('activate', (event) => {
  console.log('[SW] Activating v5...');
  event.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.map((key) => {
          if (key !== STATIC_CACHE && key !== CACHE_NAME) {
            console.log('[SW] Deleting old cache:', key);
            return caches.delete(key);
          }
        })
      );
    }).then(() => self.clients.claim())
  );
});

// Helper: detect a URL that should ALWAYS be network-first (app shell + JS/CSS bundles)
function isAppShellUrl(url) {
  // Webpack-emitted bundles + HTML
  return (
    url.pathname === '/' ||
    url.pathname.endsWith('.html') ||
    url.pathname.startsWith('/static/js/') ||
    url.pathname.startsWith('/static/css/') ||
    url.pathname.endsWith('.js') ||
    url.pathname.endsWith('.css')
  );
}

// Helper: detect API requests — never cache these
function isApiUrl(url) {
  return url.pathname.startsWith('/api/') || url.pathname.startsWith('/auth/');
}

// Helper: check if request should include credentials
function shouldIncludeCredentials(url) {
  // Include credentials for same-origin requests
  return url.origin === self.location.origin;
}

// Network status check with timeout
async function checkNetworkStatus() {
  try {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 3000);
    
    const response = await fetch('/api/health', {
      method: 'HEAD',
      mode: 'no-cors',
      signal: controller.signal
    });
    clearTimeout(timeout);
    return true;
  } catch {
    return false;
  }
}

// Fetch event - unified caching strategy
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;

  const url = new URL(event.request.url);

  // 1. API calls: bypass SW cache, go to network directly
  if (isApiUrl(url)) {
    // But still provide offline fallback for GET requests
    if (event.request.method === 'GET') {
      event.respondWith(
        fetch(event.request)
          .catch(() => {
            // Return offline response for API GETs if completely offline
            return new Response(JSON.stringify({
              error: 'offline',
              message: 'Network unavailable'
            }), {
              status: 503,
              headers: { 'Content-Type': 'application/json' }
            });
          })
      );
    }
    return;
  }

  // 2. Only handle same-origin requests
  if (url.origin !== self.location.origin) {
    return fetch(event.request);
  }

  // 3. App shell (HTML/JS/CSS): network-first, fallback to cache, fallback to /offline.html
  if (isAppShellUrl(url)) {
    event.respondWith(
      fetch(event.request)
        .then((response) => {
          if (response && response.status === 200 && response.type === 'basic') {
            const clone = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
          }
          return response;
        })
        .catch(() => 
          caches.match(event.request).then((c) => c || caches.match('/offline.html'))
        )
    );
    return;
  }

  // 4. Static assets (icons, fonts, images): stale-while-revalidate
  event.respondWith(
    caches.match(event.request).then((cached) => {
      const fetchPromise = fetch(event.request).then((networkResponse) => {
        if (!networkResponse || networkResponse.status !== 200 || networkResponse.type !== 'basic') {
          return networkResponse;
        }
        const clone = networkResponse.clone();
        caches.open(STATIC_CACHE).then((cache) => cache.put(event.request, clone));
        return networkResponse;
      }).catch(() => null);
      
      // Return cached immediately if available, update in background
      return cached || fetchPromise;
    })
  );
});

// Push event - show notification
self.addEventListener('push', (event) => {
  console.log('[SW] Push received');
  
  let data = {
    title: 'GCN Notification',
    body: 'You have a new notification',
    icon: '/icons/icon-192x192.png',
    badge: '/icons/badge-72x72.png',
    data: { url: '/' }
  };

  if (event.data) {
    try {
      data = { ...data, ...event.data.json() };
    } catch (e) {
      data.body = event.data.text();
    }
  }

  const options = {
    body: data.body,
    icon: data.icon,
    badge: data.badge,
    vibrate: [100, 50, 100],
    data: data.data,
    actions: data.actions || [],
    tag: data.tag || 'gcn-notification',
    renotify: data.renotify || false,
    requireInteraction: data.requireInteraction || false
  };

  event.waitUntil(
    self.registration.showNotification(data.title, options)
  );
});

// Notification click event
self.addEventListener('notificationclick', (event) => {
  console.log('[SW] Notification clicked');
  event.notification.close();

  const url = event.notification.data?.url || '/';
  const focus = event.notification.data?.focus || true;

  event.waitUntil(
    self.clients.matchAll({ type: 'window' }).then((clients) => {
      // Check if there's already a window/tab open
      for (const client of clients) {
        if (client.url === url && 'focus' in client) {
          if (focus) client.focus();
          return;
        }
      }
      // Open new window
      if (clients.openWindow) {
        return clients.openWindow(url);
      }
    })
  );
});

// Background sync for offline actions
self.addEventListener('sync', (event) => {
  console.log('[SW] Background sync:', event.tag);
  if (event.tag === 'sync-offline-actions') {
    event.waitUntil(syncOfflineActions());
  }
});

// Enhanced sync function to process offline queue with conflict resolution
async function syncOfflineActions() {
  console.log('[SW] Syncing offline actions...');
  try {
    // Notify all clients to trigger sync
    const clients = await self.clients.matchAll({ type: 'window' });
    for (const client of clients) {
      if (client.url && client.url.includes('http')) {
        client.postMessage({ type: 'TRIGGER_OFFLINE_SYNC' });
      }
    }
    
    // Return success - clients will handle actual sync
    return Promise.resolve();
  } catch (error) {
    console.error('[SW] Sync preparation failed:', error);
  }
}

// Handle messages from main thread
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SYNC_OFFLINE_ACTIONS') {
    event.waitUntil(syncOfflineActions());
  }
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

// Push subscription change - re-subscribe when subscription expires/changes
self.addEventListener('pushsubscriptionchange', (event) => {
  console.log('[SW] Push subscription changed');
  event.waitUntil(
    self.registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: self.registration?.serverKey
    }).then((newSubscription) => {
      console.log('[SW] New subscription:', newSubscription);
      return fetch('/api/messages/push/subscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ subscription: newSubscription })
      });
    }).catch(err => console.error('[SW] Resubscribe failed:', err))
  );
});

// Activate event - clean old caches
self.addEventListener('activate', (event) => {
  console.log('[SW] Activating v4...');
  event.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.map((key) => {
          if (key !== STATIC_CACHE && key !== CACHE_NAME) {
            console.log('[SW] Deleting old cache:', key);
            return caches.delete(key);
          }
        })
      );
    })
  );
  self.clients.claim();
});

// Helper: detect a URL that should ALWAYS be network-first (app shell + JS/CSS bundles)
function isAppShellUrl(url) {
  // Webpack-emitted bundles + HTML
  return (
    url.pathname === '/' ||
    url.pathname.endsWith('.html') ||
    url.pathname.startsWith('/static/js/') ||
    url.pathname.startsWith('/static/css/') ||
    url.pathname.endsWith('.js') ||
    url.pathname.endsWith('.css')
  );
}

// Helper: detect API requests — never cache these
function isApiUrl(url) {
  return url.pathname.startsWith('/api/');
}

// Fetch event - unified caching strategy
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;

  const url = new URL(event.request.url);

  // 1. API calls: bypass SW entirely (let network handle).
  //    - Auth, mutations, real-time data must hit network
  //    - No caching of sensitive user data
  if (isApiUrl(url)) {
    return fetch(event.request);
  }

  // 2. Only handle same-origin requests
  if (url.origin !== self.location.origin) {
    return fetch(event.request);
  }

  // 3. App shell (HTML/JS/CSS): network-first, fallback to cache, fallback to /offline.html
  if (isAppShellUrl(url)) {
    event.respondWith(
      fetch(event.request)
        .then((response) => {
          if (response && response.status === 200 && response.type === 'basic') {
            const clone = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
          }
          return response;
        })
        .catch(() => caches.match(event.request).then((c) => c || caches.match('/offline.html')))
    );
    return;
  }

  // 4. Static assets (icons, fonts, images): cache-first
  event.respondWith(
    caches.match(event.request).then((cached) => {
      if (cached) return cached;
      return fetch(event.request).then((response) => {
        if (!response || response.status !== 200 || response.type !== 'basic') {
          return response;
        }
        const clone = response.clone();
        caches.open(STATIC_CACHE).then((cache) => cache.put(event.request, clone));
        return response;
      });
    })
  );
});

// Push event - show notification
self.addEventListener('push', (event) => {
  console.log('[SW] Push received');
  
  let data = {
    title: 'GCN Notification',
    body: 'You have a new notification',
    icon: '/icons/icon-192x192.png',
    badge: '/icons/badge-72x72.png',
    data: { url: '/' }
  };

  if (event.data) {
    try {
      data = { ...data, ...event.data.json() };
    } catch (e) {
      data.body = event.data.text();
    }
  }

  const options = {
    body: data.body,
    icon: data.icon,
    badge: data.badge,
    vibrate: [100, 50, 100],
    data: data.data,
    actions: data.actions || [],
    tag: data.tag || 'gcn-notification',
    renotify: data.renotify || false,
    requireInteraction: data.requireInteraction || false
  };

  event.waitUntil(
    self.registration.showNotification(data.title, options)
  );
});

// Notification click event
self.addEventListener('notificationclick', (event) => {
  console.log('[SW] Notification clicked');
  event.notification.close();

  const url = event.notification.data?.url || '/';
  const focus = event.notification.data?.focus || true;

  event.waitUntil(
    self.clients.matchAll({ type: 'window' }).then((clients) => {
      // Check if there's already a window/tab open
      for (const client of clients) {
        if (client.url === url && 'focus' in client) {
          if (focus) client.focus();
          return;
        }
      }
      // Open new window
      if (clients.openWindow) {
        return clients.openWindow(url);
      }
    })
  );
});

// Background sync for offline actions
self.addEventListener('sync', (event) => {
  console.log('[SW] Background sync:', event.tag);
  if (event.tag === 'sync-offline-actions') {
    event.waitUntil(syncOfflineActions());
  }
});

// Enhanced sync function to process offline queue with conflict resolution
async function syncOfflineActions() {
  console.log('[SW] Syncing offline actions...');
  try {
    // Send message to main thread to process the queue
    const clients = await self.clients.matchAll({ type: 'window' });
    for (const client of clients) {
      if (client.url && client.url.includes('http')) {
        client.postMessage({ type: 'TRIGGER_OFFLINE_SYNC' });
        break;
      }
    }
    
    // Also try to sync via fetch to trigger the queue processing
    await fetch('/api/offline/sync', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include'
    });
  } catch (error) {
    console.error('[SW] Sync failed:', error);
  }
}

// Handle messages from main thread
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SYNC_OFFLINE_ACTIONS') {
    event.waitUntil(syncOfflineActions());
  }
});

// Push subscription change - re-subscribe when subscription expires/changes
self.addEventListener('pushsubscriptionchange', (event) => {
  console.log('[SW] Push subscription changed');
  event.waitUntil(
    self.registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: self.registration?.serverKey
    }).then((newSubscription) => {
      console.log('[SW] New subscription:', newSubscription);
      // Send new subscription to server
      return fetch('/api/messages/push/subscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ subscription: newSubscription })
      });
    })
  );
});

console.log('[SW] Service Worker loaded');