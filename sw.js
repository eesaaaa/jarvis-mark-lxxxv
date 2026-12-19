const CACHE_NAME = "aether-hud-v2";
const ASSETS = [
  "./",
  "./index.html",
  "./manifest.json",
  "./icon-512.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  event.respondWith(
    caches.match(event.request).then((cached) => {
      return cached || fetch(event.request).catch(() => caches.match("./index.html"));
    })
  );
});

// One-off Background Sync (retries cached refresh when back online)
self.addEventListener("sync", (event) => {
  if (event.tag === "aether-sync") {
    event.waitUntil(
      caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS))
    );
  }
});

// Periodic Background Sync (keeps core app fresh in the background)
self.addEventListener("periodicsync", (event) => {
  if (event.tag === "aether-refresh") {
    event.waitUntil(
      caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS))
    );
  }
});

// Push Notifications
self.addEventListener("push", (event) => {
  const data = event.data ? event.data.text() : "Aether HUD has an update.";
  event.waitUntil(
    self.registration.showNotification("Aether HUD", {
      body: data,
      icon: "./icon-512.png",
      badge: "./icon-512.png"
    })
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(
    clients.openWindow("./index.html")
  );
});
