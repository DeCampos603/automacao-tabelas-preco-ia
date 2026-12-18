// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { COLORS, FONT_SANS } from "../theme";

interface ChromeFrameProps {
  sceneIndex: number; // 1..8
  totalScenes?: number;
  sceneLabel: string;
  dark?: boolean;
  durationInFrames: number;
  children: React.ReactNode;
}

export const ChromeFrame: React.FC<ChromeFrameProps> = ({
  sceneIndex,
  totalScenes = 8,
  sceneLabel,
  dark = false,
  durationInFrames,
  children,
}) => {
  const frame = useCurrentFrame();
  const basePct = ((sceneIndex - 1) / totalScenes) * 100;
  const scenePct = (1 / totalScenes) * 100;
  const progress =
    basePct +
    interpolate(frame, [0, Math.max(1, durationInFrames)], [0, scenePct], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

  return (
    <AbsoluteFill
      style={{
        fontFamily: FONT_SANS,
        background: dark
          ? `linear-gradient(135deg, ${COLORS.brandDark} 0%, ${COLORS.brand} 58%, ${COLORS.brandMid} 100%)`
          : COLORS.bg,
        color: dark ? "#FFFFFF" : COLORS.ink,
        padding: "62px 88px 46px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        overflow: "hidden",
      }}
    >
      {/* Faixa superior de marca em cenas claras */}
      {!dark && (
        <div
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            right: 0,
            height: 9,
            background: COLORS.brand,
          }}
        />
      )}

      {/* Grade decorativa ultra-sutil */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          pointerEvents: "none",
          opacity: dark ? 0.06 : 0.035,
          backgroundImage: `radial-gradient(${dark ? "#FFFFFF" : COLORS.brand} 1.2px, transparent 1.2px)`,
          backgroundSize: "34px 34px",
        }}
      />

      <div
        style={{
          position: "relative",
          zIndex: 2,
          flex: 1,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
        }}
      >
        {children}
      </div>

      {/* Rodapé com barra de progresso contínua */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          paddingTop: 16,
          borderTop: `1px solid ${dark ? "rgba(255,255,255,0.2)" : COLORS.border}`,
          fontSize: 17,
          color: dark ? "#C5DFD4" : COLORS.muted,
        }}
      >
        <span style={{ fontWeight: 600 }}>
          Automação Inteligente de Tabelas de Preço · Case Novo Ambiente
        </span>
        <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
          <span style={{ fontWeight: 600 }}>
            {sceneLabel} ({sceneIndex}/{totalScenes})
          </span>
          <div
            style={{
              width: 300,
              height: 8,
              borderRadius: 999,
              background: dark ? "rgba(255,255,255,0.22)" : "#DCE3DF",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                height: "100%",
                width: `${progress}%`,
                background: dark ? COLORS.brandMint : COLORS.brand,
                borderRadius: 999,
              }}
            />
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
