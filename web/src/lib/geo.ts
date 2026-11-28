/**
 * Shared GPS helper: attempts high-accuracy fix first (up to 10s), then falls back
 * cleanly to cached / network geolocation so mobile check-ins don't silently miss GPS.
 */
export function getCurrentGps(): Promise<{ lat: number; lng: number } | null> {
  if (typeof navigator === 'undefined' || !navigator.geolocation) {
    return Promise.resolve(null);
  }
  return new Promise((resolve) => {
    navigator.geolocation.getCurrentPosition(
      (pos) => resolve({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
      () => {
        navigator.geolocation.getCurrentPosition(
          (pos) => resolve({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
          () => resolve(null),
          { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 },
        );
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 },
    );
  });
}

/**
 * Ensures external URLs pasted without a protocol (e.g. "www.google.com/maps/..." or
 * "maps.app.goo.gl/...") open externally instead of resolving as a relative portal path.
 */
export function safeExternalUrl(raw?: string | null): string | undefined {
  const value = raw?.trim();
  if (!value) return undefined;
  if (/^https?:\/\//i.test(value)) return value;
  if (/^[^\s]+\.[^\s]+/.test(value)) return `https://${value.replace(/^\/+/, '')}`;
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(value)}`;
}
