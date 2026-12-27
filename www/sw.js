/**
 * High-Performance Service Worker for CineSport Hub
 *
 * Provides:
 * 1. 0ms local Cache-First / Stale-While-Revalidate for TMDB Posters & Backdrops.
 * 2. Static Asset & Font Caching with LRU management.
 * 3. Cached images and static assets remain available offline.
 */

const CACHE_NAME = 'cinesport-hub-static-v20'
const IMAGE_CACHE_NAME = 'cinesport-hub-images-v4'
const MAX_IMAGE_ENTRIES = 200
const MAX_OPAQUE_IMAGE_ENTRIES = 60
const IMAGE_REVALIDATE_AFTER_MS = 7 * 24 * 60 * 60 * 1000
const CACHED_AT_HEADER = 'X-CineSport-Cached-At'
const IMAGE_HOSTS = new Set([
  'image.tmdb.org',
  'images.metahub.space',
  'img.youtube.com',
  'i.ytimg.com',
  'api.dicebear.com',
])

const PRECACHE_ASSETS = [
  './index.html',
  './manifest.json',
]

// Install event: cache core shell
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(PRECACHE_ASSETS).catch(() => {})
    }).then(() => self.skipWaiting())
  )
})

// Activate event: clean old caches unconditionally
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys
          .filter((key) => key !== CACHE_NAME && key !== IMAGE_CACHE_NAME)
          .map((key) => {
            console.log(`[SW] Purging obsolete cache key: ${key}`)
            return caches.delete(key)
          })
      )
    }).then(() => self.clients.claim())
  )
})

// Fetch event
self.addEventListener('fetch', (event) => {
  const { request } = event
  const url = new URL(request.url)

  if (url.hostname.includes('cloudflareinsights.com') || url.pathname.includes('beacon.min.js')) {
    return
  }

  if (request.method !== 'GET' || request.headers.has('range') || url.pathname.startsWith('/vault/')) {
    return
  }

  if (
    url.pathname.match(/\.(js|css|mjs|woff2|woff|ttf|map)$/i) ||
    url.searchParams.has('retry') ||
    url.searchParams.has('v') ||
    url.pathname.includes('/assets/')
  ) {
    return
  }

  // Images (TMDB, posters, backdrops) -> Cache-First with Stale-While-Revalidate
  if (
    IMAGE_HOSTS.has(url.hostname) ||
    url.pathname.match(/\.(jpg|jpeg|png|webp|avif|svg)$/i) ||
    url.pathname.includes('/t/p/')
  ) {
    const task = createImageFetchTask(request)
    event.respondWith(task.response)
    event.waitUntil(task.lifetime)
    return
  }

  // Fonts & Core assets -> Cache-First
  if (
    url.hostname.includes('fonts.googleapis.com') ||
    url.hostname.includes('fonts.gstatic.com') ||
    url.pathname.match(/\.(woff2|woff|ttf|eot)$/i) ||
    url.pathname.startsWith('/fonts/')
  ) {
    const task = createCacheFirstTask(request, CACHE_NAME)
    event.respondWith(task.response)
    event.waitUntil(task.lifetime)
    return
  }
})

function createImageFetchTask(request) {
  const operation = caches.open(IMAGE_CACHE_NAME).then(async (imageCache) => {
    const cachedResponse = await imageCache.match(request)

    if (cachedResponse) {
      if (cachedResponse.type === 'opaque') {
        return { response: cachedResponse, background: Promise.resolve() }
      }

      const cachedAt = Number(cachedResponse.headers.get(CACHED_AT_HEADER)) || 0
      const background = Date.now() - cachedAt > IMAGE_REVALIDATE_AFTER_MS
        ? fetch(request)
            .then((networkResponse) => {
              if (!networkResponse || (!networkResponse.ok && networkResponse.type !== 'opaque')) return
              return imageCache.put(
                request,
                networkResponse.type === 'opaque' ? networkResponse : withCachedAt(networkResponse),
              )
            })
            .catch(() => {})
        : Promise.resolve()

      return { response: cachedResponse, background }
    }

    try {
      const networkResponse = await fetch(request)
      const cacheable = networkResponse.ok || networkResponse.type === 'opaque'
      const background = cacheable
        ? imageCache
            .put(
              request,
              networkResponse.type === 'opaque'
                ? networkResponse.clone()
                : withCachedAt(networkResponse.clone()),
            )
            .then(() => trimCache(IMAGE_CACHE_NAME, MAX_IMAGE_ENTRIES))
            .catch(() => {})
        : Promise.resolve()
      return { response: networkResponse, background }
    } catch {
      return { response: new Response('', { status: 408 }), background: Promise.resolve() }
    }
  })

  return {
    response: operation.then((result) => result.response),
    lifetime: operation.then((result) => result.background),
  }
}

function createCacheFirstTask(request, cacheName) {
  const operation = caches.open(cacheName).then(async (cache) => {
    const cachedResponse = await cache.match(request)
    if (cachedResponse && (cachedResponse.ok || cachedResponse.type === 'opaque')) {
      return { response: cachedResponse, background: Promise.resolve() }
    }
    if (cachedResponse && !cachedResponse.ok) {
      await cache.delete(request).catch(() => {})
    }

    try {
      const networkResponse = await fetch(request)
      const cacheable = networkResponse.ok || networkResponse.type === 'opaque'
      const background = cacheable
        ? cache.put(request, networkResponse.clone()).catch(() => {})
        : Promise.resolve()
      return { response: networkResponse, background }
    } catch {
      return { response: new Response('', { status: 408 }), background: Promise.resolve() }
    }
  })

  return {
    response: operation.then((result) => result.response),
    lifetime: operation.then((result) => result.background),
  }
}

function withCachedAt(response) {
  const headers = new Headers(response.headers)
  headers.set(CACHED_AT_HEADER, String(Date.now()))
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  })
}

async function trimCache(cacheName, maxItems) {
  const cache = await caches.open(cacheName)
  const keys = await cache.keys()
  if (keys.length > maxItems) {
    const deleteCount = keys.length - maxItems
    for (let i = 0; i < deleteCount; i++) {
      await cache.delete(keys[i])
    }
  }
  if (cacheName === IMAGE_CACHE_NAME) {
    const remaining = await cache.keys()
    const opaqueKeys = []
    for (const req of remaining) {
      const res = await cache.match(req)
      if (res && res.type === 'opaque') opaqueKeys.push(req)
    }
    if (opaqueKeys.length > MAX_OPAQUE_IMAGE_ENTRIES) {
      const excess = opaqueKeys.length - MAX_OPAQUE_IMAGE_ENTRIES
      for (let i = 0; i < excess; i++) {
        await cache.delete(opaqueKeys[i])
      }
    }
  }
}
