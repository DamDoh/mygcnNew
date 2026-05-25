// GCN Push Notification Service Worker
// Bump these on every meaningful frontend change so old clients self-update.
const CACHE_NAME = 'gcn-runtime-v4';
const STATIC_CACHE = 'gcn-static-v4';

// Install event - cache static assets
self.addEventListener('install', (event) => {
  console.log('[SW] Installing v4...');
  event.waitUntil(
    caches.open(STATIC_CACHE).then((cache) => {
      return cache.addAll([
        '/',
        '/manifest.json',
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
        '/icons/shortcut-tickets.png',
        '/offline.html'
      ]);
    })
  );
  self.skipWaiting();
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

// Fetch event:
// - API calls: bypass SW entirely (let network handle).
// - App shell (HTML/JS/CSS): network-first, fallback to cache, fallback to /offline.html.
// - Everything else (images, icons, fonts): cache-first.
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;

  const url = new URL(event.request.url);

  // Never intercept API calls — auth, mutations, real-time data must hit network.
  if (isApiUrl(url)) return;

  // Only handle same-origin requests
  if (url.origin !== self.location.origin) return;

  if (isAppShellUrl(url)) {
    // Network-first for app shell so a fresh deploy is picked up immediately.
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

  // Static assets (icons, fonts, images): cache-first
  event.respondWith(
    caches.match(event.request).then((cached) => {
      if (cached) return cached;
      return fetch(event.request).then((response) => {
        if (!response || response.status !== 200 || response.type !== 'basic') {
          return response;
        }
        const clone = response.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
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

// Enhanced fetch event with better caching strategies
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  
  // Don't sync non-GET requests
  if (event.request.method !== 'GET') {
    return fetch(event.request);
  }
  
  event.respondWith(
    caches.match(event.request).then((cached) => {
      // Return cached version if found
      if (cached) {
        // Still fetch update in background
        fetch(event.request).then((response) => {
          if (response && response.status === 200) {
            updateCache(event.request, response);
          }
        }).catch(() => {
          // Ignore fetch errors for background updates
        });
        return cached;
      }
      
      // Otherwise fetch from network
      return fetch(event.request).then((response) => {
        // Don't cache non-successful responses
        if (!response || response.status !== 200 || response.type !== 'basic') {
          return response;
        }
        
        // Clone response for caching
        const responseToCache = response.clone();
        updateCache(event.request, responseToCache);
        return response;
      }).catch(() => {
        // If network fails, try to return any cached version
        return caches.match(event.request);
      });
    })
  );
});

// Helper function to update cache with versioning
function updateCache(request, response) {
  return caches.open(CACHE_NAME).then((cache) => {
    cache.put(request, response);
  });
}

// Cache API responses with different strategies
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  
  const url = new URL(event.request.url);
  
  // Cache API responses with network-first strategy for fresh data
  if (url.pathname.startsWith('/api/')) {
    event.respondWith(
      fetch(event.request).then((response) => {
        // Don't cache non-successful responses
        if (!response || response.status !== 200 || response.type !== 'basic') {
          return response;
        }
        
        // Clone response for caching
        const responseToCache = response.clone();
        
        // Cache with shorter TTL for API responses (5 minutes)
        caches.open(CACHE_NAME).then((cache) => {
          cache.put(event.request, responseToCache);
          // Set expiration for API cache entries
          setTimeout(() => {
            caches.open(CACHE_NAME).then((cache) => {
              cache.delete(event.request);
            });
          }, 5 * 60 * 1000); // 5 minutes
        });
        
        return response;
      }).catch(() => {
        // If network fails, try cache
        return caches.match(event.request);
      })
    );
    return;
  }
  
  // Cache static assets with cache-first strategy
  if (url.pathname.startsWith('/icons/') || 
      url.pathname.endsWith('.js') || 
      url.pathname.endsWith('.css') ||
      url.pathname.endsWith('.png') ||
      url.pathname.endsWith('.jpg') ||
      url.pathname.endsWith('.jpeg') ||
      url.pathname.endsWith('.svg') ||
      url.pathname === '/' ||
      url.pathname === '/manifest.json') {
    event.respondWith(
      caches.match(event.request).then((cached) => {
        if (cached) return cached;
        
        return fetch(event.request).then((response) => {
          // Don't cache non-successful responses
          if (!response || response.status !== 200 || response.type !== 'basic') {
            return response;
          }
          
          // Clone response for caching
          const responseToCache = response.clone();
          caches.open(STATIC_CACHE).then((cache) => {
            cache.put(event.request, responseToCache);
          });
          return response;
        });
      })
    );
    return;
  }
  
  // Default to network-first for other requests
  event.respondWith(
    fetch(event.request).then((response) => {
      // Don't cache non-successful responses
      if (!response || response.status !== 200 || response.type !== 'basic') {
        return response;
      }
      
      // Clone response for caching
      const responseToCache = response.clone();
      caches.open(CACHE_NAME).then((cache) => {
        cache.put(event.request, responseToCache);
      });
      return response;
    }).catch(() => {
      // If network fails, try cache
      return caches.match(event.request);
    })
  );
});

// Push subscription change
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
