// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ChromeFrame } from "../components/ChromeFrame";
import { COLORS, FONT_SERIF, countUp, fadeSlideStyle, popSpring } from "../theme";

export const Scene01Gancho: React.FC<{ durationInFrames: number }> = ({
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Simulação do erro de digitação acontecendo ao vivo no segundo 6 (frame ~180)
  const dropPhase = interpolate(frame, [195, 240], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const isErrorActive = frame >= 195;
  const pulse = isErrorActive ? 1 + Math.sin((frame - 195) * 0.25) * 0.03 : 1;

  // Linha de margem SVG (verde estável -> despenca em vermelho no erro)
  const pathLength = 520;
  const lineDraw = interpolate(frame, [60, 260], [pathLength, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const pdfCards = [
    { label: "Fornecedor A · Matriz PDF", rot: -6, delay: 12, color: "#D9EAE2" },
    { label: "Fornecedor B · Cards 2 Col.", rot: 4, delay: 24, color: "#EBF4F0" },
    { label: "Fornecedor C · Foto Scanner", rot: -2, delay: 36, color: "#FFFFFF" },
  ];

  const horasMes = countUp(frame, 40, 145, 38);

  return (
    <ChromeFrame
      sceneIndex={1}
      sceneLabel="01 · O Problema"
      dark
      durationInFrames={durationInFrames}
    >
      <div style={{ display: "grid", gridTemplateColumns: "1.15fr 0.85fr", gap: 56, alignItems: "center" }}>
        {/* Coluna Esquerda: Headline + Proposta */}
        <div>
          <div
            style={{
              ...fadeSlideStyle(frame, fps, 0, 20),
              display: "inline-block",
              padding: "10px 22px",
              borderRadius: 999,
              background: "rgba(255,255,255,0.13)",
              border: "1px solid rgba(255,255,255,0.26)",
              color: "#BEE5D5",
              fontSize: 16,
              fontWeight: 800,
              letterSpacing: "0.12em",
              marginBottom: 22,
            }}
          >
            CASE PRÁTICO · NOVO AMBIENTE
          </div>

          <h1
            style={{
              ...fadeSlideStyle(frame, fps, 10, 32),
              fontFamily: FONT_SERIF,
              fontSize: 70,
              lineHeight: 1.08,
              color: "#FFFFFF",
              margin: 0,
            }}
          >
            De horas digitando PDFs para{" "}
            <span style={{ color: COLORS.brandMint }}>minutos protegendo margem.</span>
          </h1>

          <p
            style={{
              ...fadeSlideStyle(frame, fps, 24, 24),
              fontSize: 25,
              lineHeight: 1.45,
              color: "#D8EAE2",
              marginTop: 24,
              maxWidth: 880,
            }}
          >
            Cada fábrica manda sua tabela num formato diferente. Digitar tudo na mão trava a equipe — e um único dígito errado vira prejuízo imediato.
          </p>

          {/* 3 mini-badges de impacto */}
          <div
            style={{
              display: "flex",
              gap: 18,
              marginTop: 34,
              ...fadeSlideStyle(frame, fps, 40, 20),
            }}
          >
            <div
              style={{
                background: "rgba(255,255,255,0.1)",
                border: "1px solid rgba(255,255,255,0.2)",
                borderRadius: 14,
                padding: "16px 22px",
              }}
            >
              <div style={{ fontSize: 14, color: "#A7D7C5", fontWeight: 700, letterSpacing: "0.08em" }}>
                ESFORÇO MANUAL
              </div>
              <div style={{ fontSize: 32, fontWeight: 800, color: "#FFFFFF", marginTop: 4 }}>
                ~{horasMes}h / mês
              </div>
            </div>

            <div
              style={{
                background: isErrorActive ? "rgba(239,68,68,0.25)" : "rgba(255,255,255,0.1)",
                border: `1px solid ${isErrorActive ? "#FCA5A5" : "rgba(255,255,255,0.2)"}`,
                borderRadius: 14,
                padding: "16px 22px",
                transform: `scale(${pulse})`,
              }}
            >
              <div style={{ fontSize: 14, color: isErrorActive ? "#FECACA" : "#A7D7C5", fontWeight: 700, letterSpacing: "0.08em" }}>
                1 DÍGITO TROCADO
              </div>
              <div style={{ fontSize: 32, fontWeight: 800, color: isErrorActive ? "#FEE2E2" : "#FFFFFF", marginTop: 4 }}>
                {isErrorActive ? "-R$ 12.500" : "Risco oculto"}
              </div>
            </div>
          </div>
        </div>

        {/* Coluna Direita: Motion Visual (PDFs em cascata + Simulação de erro na margem) */}
        <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          {/* Pilha animada de PDFs */}
          <div style={{ position: "relative", height: 220 }}>
            {pdfCards.map((c, idx) => {
              const s = popSpring(frame, fps, c.delay);
              return (
                <div
                  key={c.label}
                  style={{
                    position: "absolute",
                    top: idx * 38,
                    left: idx * 24,
                    right: (2 - idx) * 24,
                    background: c.color,
                    color: COLORS.ink,
                    borderRadius: 14,
                    padding: "20px 24px",
                    boxShadow: "0 14px 30px rgba(0,0,0,0.24)",
                    transform: `translateY(${interpolate(s, [0, 1], [-80, 0])}px) rotate(${c.rot}deg) scale(${interpolate(s, [0, 1], [0.85, 1])})`,
                    opacity: s,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                    <div
                      style={{
                        background: COLORS.errFg,
                        color: "#FFF",
                        fontWeight: 800,
                        fontSize: 13,
                        padding: "5px 10px",
                        borderRadius: 6,
                      }}
                    >
                      PDF
                    </div>
                    <span style={{ fontWeight: 700, fontSize: 20 }}>{c.label}</span>
                  </div>
                  <span style={{ fontSize: 14, color: COLORS.muted, fontWeight: 600 }}>Layout #{idx + 1}</span>
                </div>
              );
            })}
          </div>

          {/* Card animado de preço quebrando a margem */}
          <div
            style={{
              ...fadeSlideStyle(frame, fps, 55, 24),
              background: "rgba(10, 26, 20, 0.72)",
              border: `1px solid ${isErrorActive ? "#F87171" : "rgba(255,255,255,0.2)"}`,
              borderRadius: 18,
              padding: "24px 28px",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <span style={{ fontSize: 15, fontWeight: 700, color: "#A7D7C5", letterSpacing: "0.08em" }}>
                IMPACTO DE 1 ERRO NA TABELA
              </span>
              <span
                style={{
                  fontSize: 22,
                  fontWeight: 800,
                  color: isErrorActive ? "#FCA5A5" : "#86EFAC",
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                {isErrorActive ? "R$ 13.890 → R$ 1.389 !" : "R$ 13.890,00"}
              </span>
            </div>

            <svg width="100%" height="140" viewBox="0 0 540 140">
              {/* Grid lines */}
              <line x1="0" y1="30" x2="540" y2="30" stroke="rgba(255,255,255,0.12)" strokeDasharray="5 5" />
              <line x1="0" y1="80" x2="540" y2="80" stroke="rgba(255,255,255,0.12)" strokeDasharray="5 5" />
              <line x1="0" y1="125" x2="540" y2="125" stroke="rgba(255,255,255,0.18)" />
              {/* Curva de margem */}
              <path
                d="M 10 38 L 120 35 L 230 32 L 310 36 L 370 118 L 530 122"
                fill="none"
                stroke={dropPhase > 0.2 ? "#F87171" : "#86EFAC"}
                strokeWidth="5"
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeDasharray={pathLength}
                strokeDashoffset={lineDraw}
              />
              {isErrorActive && (
                <g opacity={dropPhase}>
                  <circle cx="370" cy="118" r="9" fill="#EF4444" stroke="#FFF" strokeWidth="3" />
                  <text x="388" y="108" fill="#FECACA" fontSize="16" fontWeight="800">
                    Margem destruída
                  </text>
                </g>
              )}
            </svg>
          </div>
        </div>
      </div>
    </ChromeFrame>
  );
};
