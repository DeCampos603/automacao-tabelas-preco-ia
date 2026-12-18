// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ChromeFrame } from "../components/ChromeFrame";
import { COLORS, FONT_SERIF, popSpring } from "../theme";

const FRASES = [
  { texto: "Menos digitação.", cor: "#FFFFFF", delay: 45 },
  { texto: "Zero surpresa na venda.", cor: "#FFFFFF", delay: 80 },
  { texto: "Controle humano total.", cor: COLORS.brandMint, delay: 115 },
];

const SELOS = [
  "✓ 104 / 104 células lidas",
  "✓ R$ 12.500 em prejuízo travado",
  "✓ 12 / 12 testes aprovados",
];

export const Scene08Fechamento: React.FC<{ durationInFrames: number }> = ({
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const tagSpring = popSpring(frame, fps, 8);

  return (
    <ChromeFrame
      sceneIndex={8}
      sceneLabel="08 · Controle Total"
      dark
      durationInFrames={durationInFrames}
    >
      <div style={{ textAlign: "center", maxWidth: 1440, margin: "0 auto" }}>
        <div
          style={{
            display: "inline-block",
            padding: "10px 24px",
            borderRadius: 999,
            background: "rgba(255,255,255,0.14)",
            border: "1px solid rgba(255,255,255,0.28)",
            color: "#BEE5D5",
            fontSize: 17,
            fontWeight: 800,
            letterSpacing: "0.14em",
            marginBottom: 28,
            opacity: tagSpring,
            transform: `scale(${interpolate(tagSpring, [0, 1], [0.85, 1])})`,
          }}
        >
          PRONTO PARA RODAR E ESCALAR
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {FRASES.map((f) => {
            const s = popSpring(frame, fps, f.delay);
            return (
              <div
                key={f.texto}
                style={{
                  fontFamily: FONT_SERIF,
                  fontSize: 74,
                  fontWeight: 700,
                  lineHeight: 1.12,
                  color: f.cor,
                  opacity: s,
                  transform: `translateY(${interpolate(s, [0, 1], [42, 0])}px) scale(${interpolate(s, [0, 1], [0.94, 1])})`,
                }}
              >
                {f.texto}
              </div>
            );
          })}
        </div>

        <div style={{ display: "flex", justifyContent: "center", gap: 22, marginTop: 48 }}>
          {SELOS.map((selo, idx) => {
            const s = popSpring(frame, fps, 150 + idx * 14);
            return (
              <div
                key={selo}
                style={{
                  background: "rgba(255,255,255,0.14)",
                  border: "1px solid rgba(255,255,255,0.28)",
                  padding: "15px 28px",
                  borderRadius: 999,
                  fontSize: 22,
                  fontWeight: 700,
                  color: "#FFFFFF",
                  opacity: s,
                  transform: `scale(${interpolate(s, [0, 1], [0.75, 1])})`,
                }}
              >
                {selo}
              </div>
            );
          })}
        </div>
      </div>
    </ChromeFrame>
  );
};
