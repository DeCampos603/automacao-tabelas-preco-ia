// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ChromeFrame } from "../components/ChromeFrame";
import { COLORS, FONT_SERIF, fadeSlideStyle, popSpring } from "../theme";

export const Scene04Arquitetura: React.FC<{ durationInFrames: number }> = ({
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Pacotes luminosos fluindo nos conectores entre camadas
  const packet1 = (frame % 48) / 48;
  const packet2 = ((frame + 24) % 48) / 48;

  // Semáforo acendendo em sincronia com o final da fala
  const semBase = Math.round(durationInFrames * 0.62);
  const verdeOn = frame >= semBase;
  const amareloOn = frame >= semBase + 38;
  const vermelhoOn = frame >= semBase + 76;

  return (
    <ChromeFrame
      sceneIndex={4}
      sceneLabel="04 · IA + Regras + Humano"
      durationInFrames={durationInFrames}
    >
      <div style={fadeSlideStyle(frame, fps, 0, 18)}>
        <div style={{ fontSize: 17, fontWeight: 800, letterSpacing: "0.14em", color: COLORS.brandMid }}>
          03 · FRONTEIRA DE SEGURANÇA
        </div>
        <h2 style={{ fontFamily: FONT_SERIF, fontSize: 50, margin: "6px 0 8px", color: COLORS.ink }}>
          Onde entra a IA e onde entra a decisão humana
        </h2>
        <p style={{ fontSize: 22, color: COLORS.muted, marginBottom: 24 }}>
          A inteligência artificial lê o caos do PDF; regras fixas protegem o dinheiro; sua equipe aprova o risco.
        </p>
      </div>

      {/* 3 Camadas com dutos animados */}
      <div style={{ position: "relative" }}>
        {/* SVG conectores animados atrás dos cards */}
        <svg
          width="100%"
          height="100%"
          viewBox="0 0 1744 520"
          style={{ position: "absolute", inset: 0, pointerEvents: "none", zIndex: 1 }}
        >
          {/* Conector 1 -> 2 */}
          <line x1="540" y1="250" x2="612" y2="250" stroke="#93C5FD" strokeWidth="6" strokeDasharray="8 8" />
          <circle cx={540 + packet1 * 72} cy="250" r="9" fill={COLORS.blue} />
          {/* Conector 2 -> 3 */}
          <line x1="1132" y1="250" x2="1204" y2="250" stroke="#86EFAC" strokeWidth="6" strokeDasharray="8 8" />
          <circle cx={1132 + packet2 * 72} cy="250" r="9" fill={COLORS.brand} />
        </svg>

        <div style={{ position: "relative", zIndex: 2, display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 68 }}>
          {/* Camada 1: IA */}
          <div
            style={{
              ...fadeSlideStyle(frame, fps, 18, 30),
              background: COLORS.paper,
              border: `1px solid ${COLORS.border}`,
              borderTop: `9px solid ${COLORS.blue}`,
              borderRadius: 20,
              padding: "32px 30px",
              boxShadow: "0 14px 30px rgba(20,35,28,0.06)",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              minHeight: 500,
            }}
          >
            <div>
              <span style={{ background: COLORS.blueSoft, color: "#1E40AF", padding: "6px 14px", borderRadius: 999, fontSize: 14, fontWeight: 800 }}>
                CAMADA 1 · IA MULTIMODAL
              </span>
              <h3 style={{ fontFamily: FONT_SERIF, fontSize: 32, margin: "16px 0 16px" }}>Lê qualquer formato</h3>
              <ul style={{ paddingLeft: 22, fontSize: 20, color: "#36453E", lineHeight: 1.5, display: "flex", flexDirection: "column", gap: 12 }}>
                <li>Tabelas largas, cards em duas colunas e fotos de scanner.</li>
                <li>Enxerga preços riscados e datas de validade.</li>
                <li>Conecta produtos que continuam na página seguinte.</li>
              </ul>
            </div>
            <div style={{ background: "#EFF6FF", color: "#1E3A8A", padding: "14px 16px", borderRadius: 12, fontSize: 17, fontWeight: 700 }}>
              Proibido: inventar correção ou fazer conta de imposto.
            </div>
          </div>

          {/* Camada 2: Travas Automáticas */}
          <div
            style={{
              ...fadeSlideStyle(frame, fps, 70, 30),
              background: COLORS.paper,
              border: `1px solid ${COLORS.border}`,
              borderTop: `9px solid ${COLORS.brand}`,
              borderRadius: 20,
              padding: "32px 30px",
              boxShadow: "0 14px 30px rgba(20,35,28,0.06)",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              minHeight: 500,
            }}
          >
            <div>
              <span style={{ background: COLORS.brandSoft, color: COLORS.brand, padding: "6px 14px", borderRadius: 999, fontSize: 14, fontWeight: 800 }}>
                CAMADA 2 · TRAVAS FIXAS
              </span>
              <h3 style={{ fontFamily: FONT_SERIF, fontSize: 32, margin: "16px 0 16px" }}>Confere dinheiro</h3>
              <ul style={{ paddingLeft: 22, fontSize: 20, color: "#36453E", lineHeight: 1.5, display: "flex", flexDirection: "column", gap: 12 }}>
                <li>Checa cada preço contra o texto original do PDF.</li>
                <li>Detecta quedas absurdas entre grades (ex.: -89%).</li>
                <li>Aplica erratas com histórico e calcula IPI e COM.</li>
              </ul>
            </div>
            <div style={{ background: COLORS.brandSoft, color: COLORS.brand, padding: "14px 16px", borderRadius: 12, fontSize: 17, fontWeight: 700 }}>
              Matemática exata, repetível e 100% auditável.
            </div>
          </div>

          {/* Camada 3: Semáforo Humano */}
          <div
            style={{
              ...fadeSlideStyle(frame, fps, 125, 30),
              background: COLORS.paper,
              border: `1px solid ${COLORS.border}`,
              borderTop: `9px solid ${COLORS.warnFg}`,
              borderRadius: 20,
              padding: "32px 30px",
              boxShadow: "0 14px 30px rgba(20,35,28,0.06)",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              minHeight: 500,
            }}
          >
            <div>
              <span style={{ background: COLORS.warnBg, color: COLORS.warnFg, padding: "6px 14px", borderRadius: 999, fontSize: 14, fontWeight: 800 }}>
                CAMADA 3 · DECISÃO HUMANA
              </span>
              <h3 style={{ fontFamily: FONT_SERIF, fontSize: 32, margin: "16px 0 18px" }}>Semáforo simples</h3>

              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                {[
                  { on: verdeOn, bg: COLORS.okBg, fg: COLORS.okFg, dot: "#16A34A", title: "VERDE", desc: "Liberado automaticamente" },
                  { on: amareloOn, bg: COLORS.warnBg, fg: COLORS.warnFg, dot: "#D97706", title: "AMARELO", desc: "Revisão rápida de atenção" },
                  { on: vermelhoOn, bg: COLORS.errBg, fg: COLORS.errFg, dot: "#DC2626", title: "VERMELHO", desc: "Travado até confirmar fábrica" },
                ].map((luz, idx) => {
                  const sc = luz.on ? popSpring(frame, fps, semBase + idx * 38) : 0;
                  return (
                    <div
                      key={luz.title}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 14,
                        padding: "14px 16px",
                        borderRadius: 12,
                        background: luz.on ? luz.bg : "#F3F4F6",
                        color: luz.on ? luz.fg : "#9CA3AF",
                        border: `2px solid ${luz.on ? luz.dot : "transparent"}`,
                        transform: `scale(${luz.on ? interpolate(sc, [0, 1], [0.95, 1.03]) : 0.98})`,
                      }}
                    >
                      <div
                        style={{
                          width: 22,
                          height: 22,
                          borderRadius: "50%",
                          background: luz.on ? luz.dot : "#D1D5DB",
                          boxShadow: luz.on ? `0 0 14px ${luz.dot}` : "none",
                          flexShrink: 0,
                        }}
                      />
                      <div>
                        <div style={{ fontWeight: 800, fontSize: 18 }}>{luz.title}</div>
                        <div style={{ fontSize: 15, fontWeight: 600 }}>{luz.desc}</div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
            <div style={{ background: "#FFFBEB", color: COLORS.warnFg, padding: "14px 16px", borderRadius: 12, fontSize: 17, fontWeight: 700 }}>
              A palavra final antes de publicar é sempre humana.
            </div>
          </div>
        </div>
      </div>
    </ChromeFrame>
  );
};
