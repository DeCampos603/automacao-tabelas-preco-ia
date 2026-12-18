// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ChromeFrame } from "../components/ChromeFrame";
import { COLORS, FONT_SERIF, fadeSlideStyle, popSpring } from "../theme";

const HORIZONTES = [
  {
    tag: "PRIMEIROS 3 DIAS · PILOTO",
    titulo: "Zero erro silencioso",
    cor: COLORS.brand,
    risco: "Perder páginas escaneadas ou deixar passar um dígito trocado.",
    solucao: "Conferência cruzada no texto original + visão de scans + testes prontos.",
    delay: 25,
  },
  {
    tag: "PRIMEIRO MÊS · 30+ FÁBRICAS",
    titulo: "Sem chuva de alertas",
    cor: COLORS.warnFg,
    risco: "Fornecedores mudam nomes de itens e alertas em excesso cansam a equipe.",
    solucao: "Vínculo fixo de códigos fábrica ↔ loja + revisão focada só em desvios reais.",
    delay: 115,
  },
  {
    tag: "EM 1 ANO · ESCALA",
    titulo: "Memória e controle",
    cor: COLORS.blue,
    risco: "Promoções vencidas ficam no ar e falta histórico de preços antigos.",
    solucao: "Histórico imutável de tabelas, avisos de vencimento e bateria fixa de testes.",
    delay: 215,
  },
];

export const Scene06Escala: React.FC<{ durationInFrames: number }> = ({
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Progresso da linha do tempo horizontal
  const linePct = interpolate(frame, [20, 260], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <ChromeFrame
      sceneIndex={6}
      sceneLabel="06 · Dia 3 · Mês 1 · Ano 1"
      durationInFrames={durationInFrames}
    >
      <div style={fadeSlideStyle(frame, fps, 0, 18)}>
        <div style={{ fontSize: 17, fontWeight: 800, letterSpacing: "0.14em", color: COLORS.brandMid }}>
          05 · CONSTRUÍDO PARA DURAR
        </div>
        <h2 style={{ fontFamily: FONT_SERIF, fontSize: 50, margin: "6px 0 10px", color: COLORS.ink }}>
          Como a operação se mantém confiável ao longo do tempo
        </h2>
        <p style={{ fontSize: 22, color: COLORS.muted, marginBottom: 28 }}>
          Antecipamos o que costuma quebrar depois que o piloto acaba.
        </p>
      </div>

      {/* Trilha animada superior */}
      <div style={{ position: "relative", height: 48, marginBottom: 20, display: "flex", alignItems: "center" }}>
        <div style={{ position: "absolute", left: "16%", right: "16%", height: 6, background: "#DCE3DF", borderRadius: 999 }}>
          <div
            style={{
              height: "100%",
              width: `${linePct}%`,
              background: `linear-gradient(90deg, ${COLORS.brand}, ${COLORS.warnFg}, ${COLORS.blue})`,
              borderRadius: 999,
            }}
          />
        </div>
        {[16, 50, 84].map((pos, idx) => {
          const ativo = frame >= HORIZONTES[idx].delay;
          const s = ativo ? popSpring(frame, fps, HORIZONTES[idx].delay) : 0;
          return (
            <div
              key={pos}
              style={{
                position: "absolute",
                left: `${pos}%`,
                transform: `translateX(-50%) scale(${ativo ? interpolate(s, [0, 1], [0.6, 1.1]) : 0.85})`,
                width: 34,
                height: 34,
                borderRadius: "50%",
                background: ativo ? HORIZONTES[idx].cor : "#CBD5CE",
                border: "5px solid #F6F5F1",
                boxShadow: ativo ? `0 0 0 3px ${HORIZONTES[idx].cor}` : "none",
              }}
            />
          );
        })}
      </div>

      {/* 3 Cards saltando em sequência */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 28 }}>
        {HORIZONTES.map((h) => {
          const s = popSpring(frame, fps, h.delay);
          return (
            <div
              key={h.tag}
              style={{
                background: COLORS.paper,
                border: `1px solid ${COLORS.border}`,
                borderTop: `8px solid ${h.cor}`,
                borderRadius: 20,
                padding: "30px 28px",
                boxShadow: "0 14px 30px rgba(20,35,28,0.06)",
                opacity: s,
                transform: `translateY(${interpolate(s, [0, 1], [44, 0])}px) scale(${interpolate(s, [0, 1], [0.94, 1])})`,
              }}
            >
              <div style={{ fontSize: 14, fontWeight: 800, letterSpacing: "0.1em", color: h.cor }}>
                {h.tag}
              </div>
              <h3 style={{ fontFamily: FONT_SERIF, fontSize: 33, margin: "12px 0 20px", color: COLORS.ink }}>
                {h.titulo}
              </h3>
              <div style={{ background: "#FFF6F6", color: "#7F1D1D", padding: "16px 18px", borderRadius: 12, fontSize: 19, lineHeight: 1.4, marginBottom: 16 }}>
                <strong>Risco:</strong> {h.risco}
              </div>
              <div style={{ background: "#F1F8F4", color: COLORS.brand, padding: "16px 18px", borderRadius: 12, fontSize: 19, lineHeight: 1.4 }}>
                <strong>Proteção:</strong> {h.solucao}
              </div>
            </div>
          );
        })}
      </div>
    </ChromeFrame>
  );
};
