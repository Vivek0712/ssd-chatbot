/**
 * Service Worker for AWS SCD Assistant PWA
 * Implements offline-first caching strategy with version management
 */

const CACHE_VERSION = 'v1.0.0';
const CACHE_NAME = `scd-assistant-${CACHE_VERSION}`;
const RUNTIME_CACHE = `scd-runtime-${CACHE_VERSION}`;
const API_CACHE = `scd-api-${CACHE_VERSION}`;

// Assets to cache immediately on install
const PRECACHE_URLS = [
    '/',
    '/index.html',
    '/manifest.json',
    '/css/styles.css',
    '/js/app.js',
    '/js/chat.js',
    '/js/theme.js',
    '/assets/icons/icon-192.png',
    '/assets/icons/icon-512.png',
    '/assets/offline.html',
    // Tailwind CDN (fallback to cache)
    'https://cdn.tailwindcss.com'
];

// Routes that should always be fetched from network
const NETWORK_ONLY_ROUTES = [
    '/api/',
    '/invocations'
];

// Cache duration for different resource types (in seconds)
const CACHE_DURATIONS = {
    images: 7 * 24 * 60 * 60,      // 7 days
    scripts: 24 * 60 * 60,         // 1 day
    styles: 24 * 60 * 60,          // 1 day
    api: 5 * 60,                   // 5 minutes (for cacheable API responses)
    default: 60 * 60               // 1 hour
};

/**
 * Install Event - Cache static assets
 */
self.addEventListener('install', (event) => {
    console.log('[SW] Installing service worker...');
    
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => {
                console.log('[SW] Precaching static assets');
                return cache.addAll(PRECACHE_URLS);
            })
            .then(() => {
                console.log('[SW] Skip waiting - activate immediately');
                return self.skipWaiting();
            })
            .catch((error) => {
                console.error('[SW] Precaching failed:', error);
            })
    );
});

/**
 * Activate Event - Clean up old caches
 */
self.addEventListener('activate', (event) => {
    console.log('[SW] Activating service worker...');
    
    event.waitUntil(
        caches.keys()
            .then((cacheNames) => {
                return Promise.all(
                    cacheNames
                        .filter((name) => {
                            // Delete old cache versions
                            return name.startsWith('scd-') && name !== CACHE_NAME && name !== RUNTIME_CACHE && name !== API_CACHE;
                        })
                        .map((name) => {
                            console.log('[SW] Deleting old cache:', name);
                            return caches.delete(name);
                        })
                );
            })
            .then(() => {
                console.log('[SW] Claiming clients');
                return self.clients.claim();
            })
    );
});

/**
 * Fetch Event - Implement caching strategies
 */
self.addEventListener('fetch', (event) => {
    const { request } = event;
    const url = new URL(request.url);
    
    // Skip non-GET requests
    if (request.method !== 'GET') {
        return;
    }
    
    // Network-only routes (API calls)
    if (NETWORK_ONLY_ROUTES.some(route => url.pathname.startsWith(route))) {
        event.respondWith(networkOnlyWithOfflineFallback(request));
        return;
    }
    
    // Cache-first for static assets
    if (isStaticAsset(url)) {
        event.respondWith(cacheFirstWithNetworkFallback(request));
        return;
    }
    
    // Network-first for HTML pages
    if (request.headers.get('accept').includes('text/html')) {
        event.respondWith(networkFirstWithCacheFallback(request));
        return;
    }
    
    // Default: Cache-first strategy
    event.respondWith(cacheFirstWithNetworkFallback(request));
});

/**
 * Cache-First Strategy with Network Fallback
 * Best for: Static assets that rarely change
 */
async function cacheFirstWithNetworkFallback(request) {
    try {
        const cache = await caches.open(RUNTIME_CACHE);
        const cachedResponse = await cache.match(request);
        
        if (cachedResponse) {
            // Check if cache is still fresh
            const cacheTime = new Date(cachedResponse.headers.get('sw-cache-time') || 0);
            const now = new Date();
            const age = (now - cacheTime) / 1000;
            const maxAge = getCacheDuration(request.url);
            
            if (age < maxAge) {
                console.log('[SW] Serving from cache:', request.url);
                return cachedResponse;
            }
        }
        
        // Fetch from network and update cache
        const networkResponse = await fetch(request);
        
        if (networkResponse.status === 200) {
            const responseToCache = networkResponse.clone();
            const headers = new Headers(responseToCache.headers);
            headers.append('sw-cache-time', new Date().toISOString());
            
            const cachedResponseWithTime = new Response(responseToCache.body, {
                status: responseToCache.status,
                statusText: responseToCache.statusText,
                headers: headers
            });
            
            cache.put(request, cachedResponseWithTime);
            console.log('[SW] Cached from network:', request.url);
        }
        
        return networkResponse;
        
    } catch (error) {
        console.error('[SW] Cache-first failed:', error);
        
        // Try cache as final fallback
        const cache = await caches.open(CACHE_NAME);
        const cachedResponse = await cache.match(request);
        
        if (cachedResponse) {
            return cachedResponse;
        }
        
        // Return offline page for navigation requests
        if (request.mode === 'navigate') {
            return caches.match('/assets/offline.html');
        }
        
        throw error;
    }
}

/**
 * Network-First Strategy with Cache Fallback
 * Best for: HTML pages that should be fresh
 */
async function networkFirstWithCacheFallback(request) {
    try {
        const networkResponse = await fetch(request);
        
        if (networkResponse.status === 200) {
            const cache = await caches.open(RUNTIME_CACHE);
            cache.put(request, networkResponse.clone());
            console.log('[SW] Updated cache from network:', request.url);
        }
        
        return networkResponse;
        
    } catch (error) {
        console.log('[SW] Network failed, trying cache:', error);
        
        const cache = await caches.open(RUNTIME_CACHE);
        const cachedResponse = await cache.match(request);
        
        if (cachedResponse) {
            return cachedResponse;
        }
        
        // Return offline page
        return caches.match('/assets/offline.html');
    }
}

/**
 * Network-Only with Offline Fallback
 * Best for: API calls that should always be fresh
 */
async function networkOnlyWithOfflineFallback(request) {
    try {
        const networkResponse = await fetch(request);
        return networkResponse;
        
    } catch (error) {
        console.log('[SW] Network-only request failed:', error);
        
        // Return error response for API calls
        return new Response(
            JSON.stringify({ 
                error: 'Offline', 
                message: 'You appear to be offline. Please check your connection and try again.' 
            }),
            { 
                status: 503,
                statusText: 'Service Unavailable',
                headers: { 'Content-Type': 'application/json' } 
            }
        );
    }
}

/**
 * Check if URL is a static asset
 */
function isStaticAsset(url) {
    const staticExtensions = ['.css', '.js', '.png', '.jpg', '.jpeg', '.svg', '.ico', '.woff', '.woff2', '.ttf'];
    return staticExtensions.some(ext => url.pathname.endsWith(ext));
}

/**
 * Get cache duration based on resource type
 */
function getCacheDuration(url) {
    if (url.includes('.png') || url.includes('.jpg') || url.includes('.jpeg') || url.includes('.svg')) {
        return CACHE_DURATIONS.images;
    }
    if (url.includes('.js')) {
        return CACHE_DURATIONS.scripts;
    }
    if (url.includes('.css')) {
        return CACHE_DURATIONS.styles;
    }
    if (url.includes('/api/')) {
        return CACHE_DURATIONS.api;
    }
    return CACHE_DURATIONS.default;
}

/**
 * Message Event - Handle messages from clients
 */
self.addEventListener('message', (event) => {
    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
    
    if (event.data && event.data.type === 'CLEAR_CACHE') {
        event.waitUntil(
            caches.keys().then((cacheNames) => {
                return Promise.all(
                    cacheNames.map((name) => caches.delete(name))
                );
            }).then(() => {
                return self.clients.matchAll();
            }).then((clients) => {
                clients.forEach((client) => {
                    client.postMessage({ type: 'CACHE_CLEARED' });
                });
            })
        );
    }
});

/**
 * Background Sync (if supported)
 */
self.addEventListener('sync', (event) => {
    if (event.tag === 'sync-messages') {
        event.waitUntil(syncMessages());
    }
});

async function syncMessages() {
    // Implement message sync logic if needed
    console.log('[SW] Background sync triggered');
}

/**
 * Push Notification (if needed in future)
 */
self.addEventListener('push', (event) => {
    const options = {
        body: event.data ? event.data.text() : 'New notification',
        icon: '/assets/icons/icon-192.png',
        badge: '/assets/icons/badge-72.png',
        vibrate: [200, 100, 200],
        data: {
            dateOfArrival: Date.now(),
            primaryKey: 1
        }
    };
    
    event.waitUntil(
        self.registration.showNotification('AWS SCD Assistant', options)
    );
});

/**
 * Notification Click
 */
self.addEventListener('notificationclick', (event) => {
    event.notification.close();
    event.waitUntil(
        clients.openWindow('/')
    );
});

console.log('[SW] Service Worker loaded successfully');

