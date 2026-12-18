// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import { interpolate, spring } from "remotion";

export const COLORS = {
  bg: "#F6F5F1",
  paper: "#FFFFFF",
  ink: "#16201C",
  muted: "#506058",
  brand: "#1E4D3B",
  brandDark: "#133226",
  brandMid: "#2C6B52",
  brandSoft: "#E6F0EB",
  brandMint: "#86EFAC",
  border: "#D8E0DC",
  blue: "#2563EB",
  blueSoft: "#DBEAFE",
  okBg: "#DCFCE7",
  okFg: "#15803D",
  warnBg: "#FEF3C7",
  warnFg: "#B45309",
  errBg: "#FEE2E2",
  errFg: "#B91C1C",
};

export const FONT_SANS =
  '"Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif';
export const FONT_SERIF = 'Georgia, "Times New Roman", serif';

export function popSpring(frame: number, fps: number, delay = 0): number {
  return spring({
    frame: Math.max(0, frame - delay),
    fps,
    config: { damping: 16, stiffness: 120, mass: 0.8 },
  });
}

export function smoothSpring(frame: number, fps: number, delay = 0): number {
  return spring({
    frame: Math.max(0, frame - delay),
    fps,
    config: { damping: 24, stiffness: 80, mass: 0.9 },
  });
}

export function fadeSlideStyle(
  frame: number,
  fps: number,
  delay = 0,
  offsetY = 28
): React.CSSProperties {
  const p = smoothSpring(frame, fps, delay);
  return {
    opacity: interpolate(p, [0, 1], [0, 1]),
    transform: `translateY(${interpolate(p, [0, 1], [offsetY, 0])}px)`,
  };
}

export function countUp(
  frame: number,
  startFrame: number,
  endFrame: number,
  target: number
): number {
  const t = interpolate(frame, [startFrame, endFrame], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  // Ease out cubic
  const eased = 1 - Math.pow(1 - t, 3);
  return Math.round(target * eased);
}

export function formatIntBR(n: number): string {
  return n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}
