// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ChromeFrame } from "../components/ChromeFrame";
import { COLORS, FONT_SERIF, fadeSlideStyle, popSpring } from "../theme";

const AREAS = [
  { num: "1", nome: "Operação de Cadastro", foco: "Onde o processo trava e o PDF confunde" },
  { num: "2", nome: "Compras / Comercial", foco: "Canal de chegada e cobrança de erratas" },
  { num: "3", nome: "Vendas / Orçamentistas", foco: "Uso de IPI, COM (+8%) e sob consulta" },
  { num: "4", nome: "Sistema Interno (TI)", foco: "Formato de carga, códigos e vigência futura" },
  { num: "5", nome: "Financeiro / Fiscal", foco: "Regras tributárias e trava de margem" },
];

const PARETO_BARS = [
  { label: "Top 20%", pct: 80, highlight: true },
  { label: "40%", pct: 11, highlight: false },
  { label: "60%", pct: 5, highlight: false },
  { label: "80%", pct: 2.5, highlight: false },
  { label: "100%", pct: 1.5, highlight: false },
];

const KPIS = ["Tempo/tabela", "Atraso (SLA)", "Taxa de erro", "Autonomia (%)", "Custo/PDF"];

export const Scene02Discovery: React.FC<{ durationInFrames: number }> = ({
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Curva cumulativa Pareto desenhando ao vivo
  const curveLen = 540;
  const curveOffset = interpolate(frame, [160, 290], [curveLen, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <ChromeFrame
      sceneIndex={2}
      sceneLabel="02 · Discovery & 80/20"
      durationInFrames={durationInFrames}
    >
      <div style={fadeSlideStyle(frame, fps, 0, 18)}>
        <div style={{ fontSize: 17, fontWeight: 800, letterSpacing: "0.14em", color: COLORS.brandMid }}>
          01 · DISCOVERY ANTES DA TECNOLOGIA
        </div>
        <h2 style={{ fontFamily: FONT_SERIF, fontSize: 50, margin: "8px 0 10px", color: COLORS.ink }}>
          Ouvir 5 áreas, medir 5 KPIs e atacar o 80/20
        </h2>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.02fr 0.98fr", gap: 36, marginTop: 18 }}>
        {/* Esquerda: 5 stakeholders aparecendo em cascata */}
        <div
          style={{
            background: COLORS.paper,
            border: `1px solid ${COLORS.border}`,
            borderRadius: 18,
            padding: "28px 32px",
            boxShadow: "0 10px 26px rgba(20,35,28,0.05)",
          }}
        >
          <div
            style={{
              fontSize: 21,
              fontWeight: 800,
              color: COLORS.brand,
              marginBottom: 18,
              paddingBottom: 10,
              borderBottom: `2px solid ${COLORS.brandSoft}`,
            }}
          >
            Quem entrevistamos (visão ponta a ponta)
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            {AREAS.map((a, idx) => {
              const s = popSpring(frame, fps, 20 + idx * 18);
              return (
                <div
                  key={a.num}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 16,
                    padding: "12px 16px",
                    borderRadius: 12,
                    background: idx === 0 ? COLORS.brandSoft : "#F8FAF9",
                    border: `1px solid ${idx === 0 ? "#BBD6C9" : "#E5ECE8"}`,
                    opacity: s,
                    transform: `translateX(${interpolate(s, [0, 1], [-40, 0])}px)`,
                  }}
                >
                  <div
                    style={{
                      width: 38,
                      height: 38,
                      borderRadius: "50%",
                      background: COLORS.brand,
                      color: "#FFF",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontWeight: 800,
                      fontSize: 18,
                      flexShrink: 0,
                    }}
                  >
                    {a.num}
                  </div>
                  <div>
                    <div style={{ fontSize: 20, fontWeight: 800, color: COLORS.ink }}>{a.nome}</div>
                    <div style={{ fontSize: 16, color: COLORS.muted }}>{a.foco}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Direita: 5 KPIs + Gráfico de Pareto 80/20 animado */}
        <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          <div
            style={{
              background: COLORS.paper,
              border: `1px solid ${COLORS.border}`,
              borderRadius: 18,
              padding: "24px 28px",
            }}
          >
            <div style={{ fontSize: 20, fontWeight: 800, color: COLORS.brand, marginBottom: 14 }}>
              O que medimos para provar retorno
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
              {KPIS.map((k, idx) => {
                const s = popSpring(frame, fps, 115 + idx * 10);
                return (
                  <div
                    key={k}
                    style={{
                      padding: "10px 18px",
                      borderRadius: 999,
                      background: COLORS.brandSoft,
                      border: "1px solid #BCD7CA",
                      color: COLORS.brand,
                      fontSize: 18,
                      fontWeight: 800,
                      opacity: s,
                      transform: `scale(${interpolate(s, [0, 1], [0.7, 1])})`,
                    }}
                  >
                    ✓ {k}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Gráfico de Pareto (Curva ABC) animado */}
          <div
            style={{
              flex: 1,
              background: COLORS.paper,
              border: `1px solid ${COLORS.border}`,
              borderRadius: 18,
              padding: "24px 28px",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
              <span style={{ fontSize: 20, fontWeight: 800, color: COLORS.ink }}>
                Priorização 80/20 (Curva ABC de Fornecedores)
              </span>
              <span
                style={{
                  background: COLORS.brand,
                  color: "#FFF",
                  padding: "4px 12px",
                  borderRadius: 999,
                  fontSize: 14,
                  fontWeight: 800,
                }}
              >
                20% → 80% do volume
              </span>
            </div>

            <svg width="100%" height="260" viewBox="0 0 640 260" style={{ marginTop: 10 }}>
              {/* Eixos */}
              <line x1="48" y1="220" x2="610" y2="220" stroke="#CBD5CE" strokeWidth="2" />
              <line x1="48" y1="24" x2="48" y2="220" stroke="#CBD5CE" strokeWidth="2" />
              <line x1="48" y1="62" x2="610" y2="62" stroke="#D97706" strokeWidth="1.5" strokeDasharray="6 6" opacity="0.7" />
              <text x="530" y="54" fill="#B45309" fontSize="14" fontWeight="800">Meta 80%</text>

              {/* Barras subindo */}
              {PARETO_BARS.map((bar, idx) => {
                const s = popSpring(frame, fps, 155 + idx * 14);
                const maxH = 180;
                const h = Math.max(12, (bar.pct / 85) * maxH) * s;
                const x = 80 + idx * 105;
                const y = 220 - h;
                return (
                  <g key={bar.label}>
                    <rect
                      x={x}
                      y={y}
                      width="64"
                      height={h}
                      rx="8"
                      fill={bar.highlight ? COLORS.brand : "#B7CBC1"}
                    />
                    <text
                      x={x + 32}
                      y={y - 8}
                      textAnchor="middle"
                      fill={bar.highlight ? COLORS.brand : COLORS.muted}
                      fontSize="16"
                      fontWeight="800"
                      opacity={s}
                    >
                      {bar.pct}%
                    </text>
                    <text
                      x={x + 32}
                      y="246"
                      textAnchor="middle"
                      fill={COLORS.ink}
                      fontSize="15"
                      fontWeight="700"
                    >
                      {bar.label}
                    </text>
                  </g>
                );
              })}

              {/* Curva cumulativa */}
              <path
                d="M 112 62 Q 217 42 322 34 T 532 26"
                fill="none"
                stroke="#D97706"
                strokeWidth="4.5"
                strokeLinecap="round"
                strokeDasharray={curveLen}
                strokeDashoffset={curveOffset}
              />
              <circle
                cx="112"
                cy="62"
                r="8"
                fill="#D97706"
                stroke="#FFF"
                strokeWidth="3"
                opacity={interpolate(frame, [175, 195], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
              />
            </svg>
          </div>
        </div>
      </div>
    </ChromeFrame>
  );
};
