// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { ChromeFrame } from "../components/ChromeFrame";
import { COLORS, FONT_SERIF, countUp, fadeSlideStyle, formatIntBR, popSpring } from "../theme";

const JAT02_GRADES = [
  { label: "Grade 1", val: 12950, anomalia: false },
  { label: "Grade 2", val: 1389, anomalia: true },
  { label: "Grade 3", val: 15210, anomalia: false },
  { label: "Grade 4", val: 16240, anomalia: false },
  { label: "Couro", val: 20850, anomalia: false },
];

export const Scene03RaioX: React.FC<{ durationInFrames: number }> = ({
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Fase 1 (frames 0..330): PDF Pág. 2 real + Scanner + Gráfico das 5 grades + -R$ 12.500
  // Fase 2 (frames 330..end): Errata + Riscado + EOL + Pág. 5 escaneada real
  const phase2Start = Math.round(durationInFrames * 0.50);
  const phase2Progress = interpolate(frame, [phase2Start - 12, phase2Start + 18], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Feixe de scanner varrendo a pág. 2 real
  const scanY = interpolate(frame, [20, 145], [8, 86], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const showScanBeam = frame >= 20 && frame <= 160;
  const highlightJat = interpolate(frame, [105, 130], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Feixe de scanner na página 5 escaneada (Fase 2)
  const scanP5Y = interpolate(frame, [phase2Start + 55, phase2Start + 175], [8, 82], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const prejuizo = countUp(frame, 135, 225, 12500);
  const pulseRed = frame > 155 ? 1 + Math.sin((frame - 155) * 0.22) * 0.035 : 1;

  // Linha animada riscando o preço antigo da Banqueta Alecrim (Fase 2)
  const strikePct = interpolate(frame, [phase2Start + 45, phase2Start + 75], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <ChromeFrame
      sceneIndex={3}
      sceneLabel="03 · Raio-X Tabela nº 27"
      durationInFrames={durationInFrames}
    >
      <div style={fadeSlideStyle(frame, fps, 0, 18)}>
        <div style={{ fontSize: 17, fontWeight: 800, letterSpacing: "0.14em", color: COLORS.brandMid }}>
          02 · TESTE REAL NO PDF DA OFICINA MODELO MÓVEIS
        </div>
        <h2 style={{ fontFamily: FONT_SERIF, fontSize: 48, margin: "6px 0 8px", color: COLORS.ink }}>
          {phase2Progress < 0.5
            ? "O erro de R$ 12.500 que passaria despercebido"
            : "Errata, preço riscado, fim de linha e página escaneada"}
        </h2>
      </div>

      <div style={{ position: "relative", flex: 1, marginTop: 18 }}>
        {/* FASE 1: PDF Real Pág. 2 + Gráfico de Barras JAT-02 */}
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "grid",
            gridTemplateColumns: "1.05fr 0.95fr",
            gap: 32,
            opacity: 1 - phase2Progress,
            transform: `translateX(${interpolate(phase2Progress, [0, 1], [0, -70])}px)`,
          }}
        >
          {/* Imagem REAL da Página 2 sendo escaneada */}
          <div
            style={{
              background: COLORS.paper,
              border: `1px solid ${COLORS.border}`,
              borderRadius: 18,
              padding: 18,
              position: "relative",
              overflow: "hidden",
              boxShadow: "0 14px 32px rgba(20,35,28,0.08)",
              display: "flex",
              flexDirection: "column",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10 }}>
              <span style={{ fontSize: 15, fontWeight: 800, color: COLORS.brand }}>
                DOCUMENTO REAL · PÁGINA 2 (ESTOFADOS)
              </span>
              <span style={{ fontSize: 14, fontWeight: 700, color: COLORS.errFg }}>
                Anomalia detectada em JAT-02
              </span>
            </div>

            <div style={{ position: "relative", flex: 1, borderRadius: 10, overflow: "hidden", border: "1px solid #E2E8E4" }}>
              <Img
                src={staticFile("images/pdf_page2.jpg")}
                style={{ width: "100%", height: "100%", objectFit: "contain", background: "#FFF" }}
              />
              {/* Caixa vermelha piscando exatamente em cima da linha JAT-02 */}
              <div
                style={{
                  position: "absolute",
                  top: "31.2%",
                  left: "3.2%",
                  right: "3.2%",
                  height: "5.4%",
                  border: "4px solid #DC2626",
                  background: "rgba(239, 68, 68, 0.16)",
                  borderRadius: 6,
                  opacity: highlightJat,
                  transform: `scale(${pulseRed})`,
                }}
              />
              {/* Feixe laser do scanner */}
              {showScanBeam && (
                <div
                  style={{
                    position: "absolute",
                    left: 0,
                    right: 0,
                    top: `${scanY}%`,
                    height: 5,
                    background: "linear-gradient(90deg, transparent, #10B981, #34D399, transparent)",
                    boxShadow: "0 0 24px 6px rgba(16, 185, 129, 0.65)",
                  }}
                />
              )}
            </div>
          </div>

          {/* Direita: Gráfico de Barras das 5 grades + Alerta de Prejuízo Evitado */}
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div
              style={{
                background: "#FFF5F5",
                border: "2px solid #F3B7B4",
                borderLeft: `10px solid ${COLORS.errFg}`,
                borderRadius: 16,
                padding: "22px 26px",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
              }}
            >
              <div>
                <div style={{ fontSize: 14, fontWeight: 800, color: COLORS.errFg, letterSpacing: "0.08em" }}>
                  PREJUÍZO EVITADO EM 1 ÚNICO SOFÁ
                </div>
                <div style={{ fontFamily: FONT_SERIF, fontSize: 58, fontWeight: 700, color: COLORS.errFg, lineHeight: 1.05 }}>
                  -R$ {formatIntBR(prejuizo)}
                </div>
              </div>
              <div
                style={{
                  background: COLORS.errFg,
                  color: "#FFF",
                  padding: "12px 18px",
                  borderRadius: 12,
                  fontWeight: 800,
                  fontSize: 18,
                  textAlign: "center",
                  transform: `scale(${pulseRed})`,
                }}
              >
                BLOQUEADO
                <div style={{ fontSize: 13, fontWeight: 600, opacity: 0.9 }}>Sem inventar preço</div>
              </div>
            </div>

            {/* Gráfico de barras das 5 grades do Sofá Jatobá (JAT-02) */}
            <div
              style={{
                flex: 1,
                background: COLORS.paper,
                border: `1px solid ${COLORS.border}`,
                borderRadius: 18,
                padding: "22px 26px",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
              }}
            >
              <div style={{ fontSize: 20, fontWeight: 800, color: COLORS.ink, marginBottom: 8 }}>
                Sofá Jatobá 3 lugares (JAT-02) — Curva de Preços por Grade
              </div>
              <svg width="100%" height="380" viewBox="0 0 680 380">
                <line x1="36" y1="326" x2="650" y2="326" stroke="#CBD5CE" strokeWidth="2" />
                {JAT02_GRADES.map((g, idx) => {
                  const s = popSpring(frame, fps, 95 + idx * 14);
                  const maxH = 265;
                  const h = Math.max(22, (g.val / 21500) * maxH) * s;
                  const x = 58 + idx * 118;
                  const y = 326 - h;
                  return (
                    <g key={g.label}>
                      <rect
                        x={x}
                        y={y}
                        width="76"
                        height={h}
                        rx="8"
                        fill={g.anomalia ? COLORS.errFg : COLORS.brand}
                      />
                      <text
                        x={x + 38}
                        y={y - 12}
                        textAnchor="middle"
                        fill={g.anomalia ? COLORS.errFg : COLORS.ink}
                        fontSize={g.anomalia ? "19" : "16"}
                        fontWeight="800"
                        opacity={s}
                      >
                        R$ {formatIntBR(g.val)}
                      </text>
                      {g.anomalia && s > 0.6 && (
                        <text
                          x={x + 38}
                          y={y - 36}
                          textAnchor="middle"
                          fill={COLORS.errFg}
                          fontSize="15"
                          fontWeight="800"
                        >
                          ▼ -89,3%
                        </text>
                      )}
                      <text x={x + 38} y="358" textAnchor="middle" fill={COLORS.muted} fontSize="17" fontWeight="700">
                        {g.label}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>
          </div>
        </div>

        {/* FASE 2: Errata + Preço riscado + Fim de linha + Página 5 escaneada REAL */}
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "grid",
            gridTemplateColumns: "1.1fr 0.9fr",
            gap: 32,
            opacity: phase2Progress,
            transform: `translateX(${interpolate(phase2Progress, [0, 1], [70, 0])}px)`,
          }}
        >
          {/* 3 cards de armadilhas da Pág. 4 */}
          <div style={{ display: "flex", flexDirection: "column", gap: 20, justifyContent: "center" }}>
            <div
              style={{
                ...fadeSlideStyle(frame, fps, phase2Start + 10, 22),
                background: COLORS.paper,
                border: `1px solid ${COLORS.border}`,
                borderLeft: `8px solid ${COLORS.warnFg}`,
                borderRadius: 16,
                padding: "24px 28px",
              }}
            >
              <span style={{ background: COLORS.warnBg, color: COLORS.warnFg, padding: "4px 12px", borderRadius: 999, fontSize: 13, fontWeight: 800 }}>
                ERRATA PÁG. 4 → PÁG. 2
              </span>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 10 }}>
                <div style={{ fontSize: 24, fontWeight: 800 }}>Poltrona Cambará (Couro)</div>
                <div style={{ fontSize: 26, fontWeight: 800, color: COLORS.brand }}>
                  <span style={{ color: "#9CA3AF", textDecoration: "line-through", marginRight: 12 }}>R$ 7.490</span>
                  → R$ 7.940
                </div>
              </div>
              <div style={{ fontSize: 17, color: COLORS.muted, marginTop: 6 }}>
                Corrigido automaticamente mantendo o histórico do preço impresso.
              </div>
            </div>

            <div
              style={{
                ...fadeSlideStyle(frame, fps, phase2Start + 30, 22),
                background: COLORS.paper,
                border: `1px solid ${COLORS.border}`,
                borderLeft: `8px solid ${COLORS.warnFg}`,
                borderRadius: 16,
                padding: "24px 28px",
              }}
            >
              <span style={{ background: COLORS.warnBg, color: COLORS.warnFg, padding: "4px 12px", borderRadius: 999, fontSize: 13, fontWeight: 800 }}>
                PREÇO RISCADO + PROMOÇÃO TEMPORÁRIA
              </span>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 10 }}>
                <div style={{ fontSize: 24, fontWeight: 800 }}>Banqueta Alecrim (Freijó)</div>
                <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                  <span style={{ position: "relative", fontSize: 24, color: "#6B7280", fontWeight: 700 }}>
                    R$ 1.650
                    <span
                      style={{
                        position: "absolute",
                        left: 0,
                        top: "52%",
                        height: 3.5,
                        width: `${strikePct}%`,
                        background: COLORS.errFg,
                      }}
                    />
                  </span>
                  <span style={{ fontSize: 28, fontWeight: 800, color: COLORS.brand }}>R$ 1.390</span>
                </div>
              </div>
              <div style={{ fontSize: 17, color: COLORS.muted, marginTop: 6 }}>
                Válido até <strong>31/01/2027</strong> — alerta automático de reversão para R$ 1.650 em fevereiro.
              </div>
            </div>

            <div
              style={{
                ...fadeSlideStyle(frame, fps, phase2Start + 50, 22),
                background: COLORS.paper,
                border: `1px solid ${COLORS.border}`,
                borderLeft: `8px solid ${COLORS.warnFg}`,
                borderRadius: 16,
                padding: "24px 28px",
              }}
            >
              <span style={{ background: COLORS.warnBg, color: COLORS.warnFg, padding: "4px 12px", borderRadius: 999, fontSize: 13, fontWeight: 800 }}>
                DESCONTINUAÇÃO PROGRAMADA
              </span>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 10 }}>
                <div style={{ fontSize: 24, fontWeight: 800 }}>Mesa Quartzo (Travertino)</div>
                <div style={{ fontSize: 22, fontWeight: 800, color: COLORS.warnFg }}>Sai de linha 31/03/2027</div>
              </div>
              <div style={{ fontSize: 17, color: COLORS.muted, marginTop: 6 }}>
                Preço sem centavos (R$ 2.350) padronizado + data limite registrada para evitar vendas inválidas.
              </div>
            </div>
          </div>

          {/* Imagem REAL da Página 5 escaneada com scanner animado */}
          <div
            style={{
              background: COLORS.paper,
              border: `1px solid ${COLORS.border}`,
              borderRadius: 18,
              padding: 18,
              display: "flex",
              flexDirection: "column",
              boxShadow: "0 14px 32px rgba(20,35,28,0.08)",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10 }}>
              <span style={{ fontSize: 15, fontWeight: 800, color: COLORS.brand }}>
                PÁGINA 5 REAL · FOTO ESCANEADA (0 TEXTO)
              </span>
              <span style={{ fontSize: 14, fontWeight: 800, color: COLORS.okFg }}>
                100% Lida via Visão IA
              </span>
            </div>
            <div style={{ position: "relative", flex: 1, borderRadius: 10, overflow: "hidden", border: "1px solid #DCE3DF" }}>
              <Img
                src={staticFile("images/pdf_page5.jpg")}
                style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top" }}
              />
              <div
                style={{
                  position: "absolute",
                  left: 0,
                  right: 0,
                  top: `${scanP5Y}%`,
                  height: 5,
                  background: "linear-gradient(90deg, transparent, #10B981, #34D399, transparent)",
                  boxShadow: "0 0 24px 6px rgba(16, 185, 129, 0.7)",
                }}
              />
              <div
                style={{
                  position: "absolute",
                  bottom: 16,
                  left: 16,
                  right: 16,
                  background: "rgba(22, 32, 28, 0.92)",
                  color: "#FFFFFF",
                  padding: "14px 18px",
                  borderRadius: 12,
                  fontSize: 17,
                  fontWeight: 700,
                }}
              >
                ✓ Capturados: Poltrona Juçara (JUC-01) + Mesa Calcário (CAL-01)
              </div>
            </div>
          </div>
        </div>
      </div>
    </ChromeFrame>
  );
};
