"use client";

import { useEffect, useRef } from "react";

import "leaflet/dist/leaflet.css";

interface MapCanvasProps {
  latitude: number;
  longitude: number;
  zoom?: number;
  points?: { lat: number; lon: number; label: string; color?: string }[];
  pickable?: boolean;
  onPick?: (lat: number, lon: number) => void;
}

const STATUS_COLORS: Record<string, string> = {
  SUBMITTED: "#64748b",
  UNDER_REVIEW: "#d97706",
  VERIFIED: "#0284c7",
  ASSIGNED: "#6366f1",
  IN_PROGRESS: "#2563eb",
  RESOLVED: "#059669",
  CLOSED: "#047857",
  REOPENED: "#ea580c",
};

export default function MapCanvas({
  latitude,
  longitude,
  zoom = 14,
  points = [],
  pickable = false,
  onPick,
}: MapCanvasProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<unknown>(null);

  useEffect(() => {
    let cancelled = false;
    let cleanup: () => void = () => {};

    (async () => {
      const L = (await import("leaflet")).default;
      if (cancelled || !containerRef.current || mapRef.current) return;

      const map = L.map(containerRef.current).setView([latitude, longitude], zoom);
      mapRef.current = map;
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(map);

      for (const point of points) {
        L.circleMarker([point.lat, point.lon], {
          radius: 7,
          color: "#ffffff",
          weight: 1.5,
          fillColor: point.color ?? STATUS_COLORS.RESOLVED ?? "#3385f7",
          fillOpacity: 0.95,
        })
          .bindPopup(point.label)
          .addTo(map);
      }

      if (pickable && onPick) {
        let marker: L.CircleMarker | null = null;
        const handler = (event: L.LeafletMouseEvent) => {
          const { lat, lng } = event.latlng;
          if (marker) marker.remove();
          marker = L.circleMarker([lat, lng], {
            radius: 9,
            color: "#ffffff",
            weight: 2,
            fillColor: "#3385f7",
            fillOpacity: 1,
          }).addTo(map);
          onPick(lat, lng);
        };
        map.on("click", handler);
        cleanup = () => map.off("click", handler);
      }
    })();

    return () => {
      cancelled = true;
      cleanup();
      if (mapRef.current) {
        (mapRef.current as { remove: () => void }).remove();
        mapRef.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div
      ref={containerRef}
      className="h-full min-h-[320px] w-full overflow-hidden rounded-xl border border-slate-200"
      role="application"
      aria-label="Interactive map"
    />
  );
}
