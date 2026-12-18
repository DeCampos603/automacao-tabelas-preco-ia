// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ChromeFrame } from "../components/ChromeFrame";
import { COLORS, FONT_SERIF, countUp, fadeSlideStyle, popSpring } from "../theme";

const EXCEL_ROWS = [
  { prod: "Sofá Jatobá", vari: "2 lugares · Grade 1", preco: "R$ 9.870,00", badge: "OK · Liberado", kind: "ok" },
  { prod: "Sofá Jatobá", vari: "3 lugares · Grade 2", preco: "R$ 1.389,00", badge: "BLOQUEADO (-89%)", kind: "err" },
  { prod: "Poltrona Cambará", vari: "Couro (errata pág. 4)", preco: "R$ 7.940,00", badge: "REVISAR · Errata", kind: "warn" },
  { prod: "Banqueta Alecrim", vari: "65 cm · Freijó (até 31/01)", preco: "R$ 1.390,00", badge: "REVISAR · Promo", kind: "warn" },
  { prod: "Mesa Quartzo", vari: "Travertino (até 31/03)", preco: "R$ 2.350,00", badge: "REVISAR · Fim Linha", kind: "warn" },
  { prod: "Poltrona Juçara", vari: "Grade 1 (scan pág. 5)", preco: "R$ 5.290,00", badge: "REVISAR · Scan", kind: "warn" },
];

export const Scene05Resultado: React.FC<{ durationInFrames: number }> = ({
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Donut SVG animado (circunferência = 2 * pi * 110 ≈ 691.15)
  const R = 110;
  const C = 2 * Math.PI * R;
  const donutP = interpolate(frame, [25, 115], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const eased = 1 - Math.pow(1 - donutP, 3);

  const segVerde = C * 0.882 * eased;
  const segAmarelo = C * 0.108 * eased;
  const segVermelho = C * 0.01 * eased;

  const totalCount = countUp(frame, 20, 95, 104);
  const verdeCount = countUp(frame, 55, 125, 90);
  const pctVerde = countUp(frame, 55, 125, 88);

  const activeTab = Math.min(3, Math.floor(interpolate(frame, [160, durationInFrames - 30], [0, 3.99], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })));
  const tabs = ["1. Catálogo (102)", "2. Fila Revisão (12)", "3. COM & IPI", "4. Auditoria"];

  return (
    <ChromeFrame
      sceneIndex={5}
      sceneLabel="05 · Prova Real"
      durationInFrames={durationInFrames}
    >
      <div style={fadeSlideStyle(frame, fps, 0, 18)}>
        <div style={{ fontSize: 17, fontWeight: 800, letterSpacing: "0.14em", color: COLORS.brandMid }}>
          04 · PROVA REAL EXECUTADA AO VIVO
        </div>
        <h2 style={{ fontFamily: FONT_SERIF, fontSize: 48, margin: "6px 0 8px", color: COLORS.ink }}>
          100% lido · 88% liberado · Equipe revisa só 12 exceções
        </h2>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "0.78fr 1.22fr", gap: 34, marginTop: 22, alignItems: "stretch" }}>
        {/* Esquerda: Gráfico Donut animado + legenda viva */}
        <div
          style={{
            background: COLORS.paper,
            border: `1px solid ${COLORS.border}`,
            borderRadius: 20,
            padding: "28px 30px",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "space-between",
            boxShadow: "0 12px 28px rgba(20,35,28,0.05)",
          }}
        >
          <div style={{ fontSize: 20, fontWeight: 800, color: COLORS.ink, alignSelf: "flex-start" }}>
            Distribuição de Auditoria (102 vendáveis)
          </div>

          <div style={{ position: "relative", width: 290, height: 290, display: "flex", alignItems: "center", justifyContent: "center" }}>
            <svg width="290" height="290" viewBox="0 0 290 290" style={{ transform: "rotate(-90deg)" }}>
              <circle cx="145" cy="145" r={R} fill="none" stroke="#E8EEEA" strokeWidth="30" />
              {/* Verde 88.2% */}
              <circle
                cx="145"
                cy="145"
                r={R}
                fill="none"
                stroke="#15803D"
                strokeWidth="30"
                strokeDasharray={`${segVerde} ${C}`}
                strokeDashoffset={0}
              />
              {/* Amarelo 10.8% */}
              <circle
                cx="145"
                cy="145"
                r={R}
                fill="none"
                stroke="#D97706"
                strokeWidth="30"
                strokeDasharray={`${segAmarelo} ${C}`}
                strokeDashoffset={-segVerde}
              />
              {/* Vermelho 1% */}
              <circle
                cx="145"
                cy="145"
                r={R}
                fill="none"
                stroke="#DC2626"
                strokeWidth="30"
                strokeDasharray={`${Math.max(segVermelho, 6 * eased)} ${C}`}
                strokeDashoffset={-(segVerde + segAmarelo)}
              />
            </svg>
            <div style={{ position: "absolute", textAlign: "center" }}>
              <div style={{ fontFamily: FONT_SERIF, fontSize: 56, fontWeight: 700, color: COLORS.brand, lineHeight: 1 }}>
                {totalCount}
              </div>
              <div style={{ fontSize: 15, fontWeight: 800, color: COLORS.muted, marginTop: 4 }}>
                células lidas (100%)
              </div>
            </div>
          </div>

          <div style={{ width: "100%", display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ display: "flex", justifyContent: "space-between", background: COLORS.okBg, color: COLORS.okFg, padding: "10px 16px", borderRadius: 10, fontWeight: 800, fontSize: 18 }}>
              <span>● Liberados direto</span>
              <span>{verdeCount} ({pctVerde}%)</span>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", background: COLORS.warnBg, color: COLORS.warnFg, padding: "10px 16px", borderRadius: 10, fontWeight: 800, fontSize: 18 }}>
              <span>● Revisão rápida</span>
              <span>11 (11%)</span>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", background: COLORS.errBg, color: COLORS.errFg, padding: "10px 16px", borderRadius: 10, fontWeight: 800, fontSize: 18 }}>
              <span>● Bloqueio crítico</span>
              <span>1 (1%)</span>
            </div>
          </div>
        </div>

        {/* Direita: Planilha Excel construindo linha por linha */}
        <div
          style={{
            background: COLORS.paper,
            border: `1px solid ${COLORS.border}`,
            borderRadius: 20,
            overflow: "hidden",
            display: "flex",
            flexDirection: "column",
            boxShadow: "0 12px 28px rgba(20,35,28,0.06)",
          }}
        >
          {/* Barra de abas Excel iluminando em sequência */}
          <div style={{ display: "flex", background: COLORS.brand, padding: "14px 18px 0", gap: 8 }}>
            {tabs.map((t, idx) => (
              <div
                key={t}
                style={{
                  padding: "11px 18px",
                  borderRadius: "10px 10px 0 0",
                  fontSize: 16,
                  fontWeight: 800,
                  background: activeTab === idx ? "#FFFFFF" : "rgba(255,255,255,0.12)",
                  color: activeTab === idx ? COLORS.brand : "#D1E5DB",
                }}
              >
                {t}
              </div>
            ))}
          </div>

          <div style={{ padding: "16px 24px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center" }}>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "1.05fr 1.3fr 0.8fr 1fr",
                padding: "10px 14px",
                fontSize: 14,
                fontWeight: 800,
                color: COLORS.muted,
                letterSpacing: "0.06em",
                borderBottom: `2px solid ${COLORS.border}`,
              }}
            >
              <span>PRODUTO</span>
              <span>VARIAÇÃO</span>
              <span>PREÇO</span>
              <span>AUDITORIA</span>
            </div>

            {EXCEL_ROWS.map((r, idx) => {
              const s = popSpring(frame, fps, 65 + idx * 18);
              const bg = r.kind === "err" ? "#FFF5F5" : r.kind === "warn" ? "#FFFDF2" : "#FFFFFF";
              const pillBg = r.kind === "err" ? COLORS.errBg : r.kind === "warn" ? COLORS.warnBg : COLORS.okBg;
              const pillFg = r.kind === "err" ? COLORS.errFg : r.kind === "warn" ? COLORS.warnFg : COLORS.okFg;
              return (
                <div
                  key={`${r.prod}-${r.vari}`}
                  style={{
                    display: "grid",
                    gridTemplateColumns: "1.05fr 1.3fr 0.8fr 1fr",
                    alignItems: "center",
                    padding: "15px 14px",
                    background: bg,
                    borderBottom: "1px solid #E7ECE9",
                    fontSize: 18,
                    opacity: s,
                    transform: `translateX(${interpolate(s, [0, 1], [48, 0])}px)`,
                  }}
                >
                  <span style={{ fontWeight: 800, color: COLORS.ink }}>{r.prod}</span>
                  <span style={{ color: "#36453E" }}>{r.vari}</span>
                  <span style={{ fontWeight: 800, fontVariantNumeric: "tabular-nums" }}>{r.preco}</span>
                  <span
                    style={{
                      display: "inline-block",
                      justifySelf: "start",
                      padding: "5px 12px",
                      borderRadius: 999,
                      background: pillBg,
                      color: pillFg,
                      fontSize: 14,
                      fontWeight: 800,
                    }}
                  >
                    {r.badge}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </ChromeFrame>
  );
};
