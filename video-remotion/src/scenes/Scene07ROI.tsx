// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ChromeFrame } from "../components/ChromeFrame";
import { COLORS, FONT_SERIF, countUp, fadeSlideStyle, popSpring } from "../theme";

const FASES = [
  { dias: "DIAS 1 – 30", nome: "Piloto Curva A", desc: "5 principais fornecedores + validação real com a equipe", left: 0, width: 34, delay: 140 },
  { dias: "DIAS 31 – 60", nome: "Entrada Automática", desc: "Captura no e-mail + vínculo fixo de códigos + diff", left: 32, width: 36, delay: 175 },
  { dias: "DIAS 61 – 90", nome: "Escala & Sistema", desc: "Integração direta com o ERP + alertas de vencimento", left: 66, width: 34, delay: 210 },
];

export const Scene07ROI: React.FC<{ durationInFrames: number }> = ({
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const segs = countUp(frame, 18, 70, 43);
  const centavos = countUp(frame, 35, 85, 5);
  const reducao = countUp(frame, 55, 110, 75);

  const barManual = popSpring(frame, fps, 30);
  const barAuto = popSpring(frame, fps, 65);

  return (
    <ChromeFrame
      sceneIndex={7}
      sceneLabel="07 · Retorno & 90 Dias"
      durationInFrames={durationInFrames}
    >
      <div style={fadeSlideStyle(frame, fps, 0, 18)}>
        <div style={{ fontSize: 17, fontWeight: 800, letterSpacing: "0.14em", color: COLORS.brandMid }}>
          06 · RETORNO NO CAIXA &amp; PLANO EM 90 DIAS
        </div>
        <h2 style={{ fontFamily: FONT_SERIF, fontSize: 48, margin: "6px 0 18px", color: COLORS.ink }}>
          Custo de centavos, velocidade imediata e implantação sem trauma
        </h2>
      </div>

      {/* 3 grandes números com count-up */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 26, marginBottom: 24 }}>
        {[
          { val: `${segs}s`, lbl: "Leitura completa da Tabela nº 27", delay: 15 },
          { val: `~R$ 0,0${centavos}`, lbl: "Custo médio de IA por tabela", delay: 32 },
          { val: `-${reducao}%+`, lbl: "Redução de esforço operacional", delay: 49 },
        ].map((k) => {
          const s = popSpring(frame, fps, k.delay);
          return (
            <div
              key={k.lbl}
              style={{
                background: COLORS.brand,
                color: "#FFF",
                borderRadius: 18,
                padding: "24px 30px",
                transform: `scale(${interpolate(s, [0, 1], [0.88, 1])})`,
                opacity: s,
              }}
            >
              <div style={{ fontFamily: FONT_SERIF, fontSize: 58, fontWeight: 700, color: COLORS.brandMint, lineHeight: 1.05 }}>
                {k.val}
              </div>
              <div style={{ fontSize: 19, color: "#DCEEE5", marginTop: 6, fontWeight: 600 }}>{k.lbl}</div>
            </div>
          );
        })}
      </div>

      {/* Comparativo Antes × Depois + Gantt 90 Dias */}
      <div style={{ display: "grid", gridTemplateColumns: "0.9fr 1.1fr", gap: 28, marginBottom: 20 }}>
        {/* Comparativo de tempo */}
        <div
          style={{
            background: COLORS.paper,
            border: `1px solid ${COLORS.border}`,
            borderRadius: 18,
            padding: "24px 28px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            gap: 20,
          }}
        >
          <div style={{ fontSize: 20, fontWeight: 800, color: COLORS.ink }}>
            Comparativo de Tempo por Tabela
          </div>

          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 17, fontWeight: 700, marginBottom: 8 }}>
              <span style={{ color: COLORS.errFg }}>Hoje (Digitação Manual)</span>
              <span style={{ color: COLORS.errFg }}>~120 a 180 min</span>
            </div>
            <div style={{ height: 34, background: "#F3F4F6", borderRadius: 10, overflow: "hidden" }}>
              <div style={{ height: "100%", width: `${94 * barManual}%`, background: "#EF4444", borderRadius: 10 }} />
            </div>
          </div>

          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 17, fontWeight: 700, marginBottom: 8 }}>
              <span style={{ color: COLORS.okFg }}>Com o Sistema (Leitura + Revisão)</span>
              <span style={{ color: COLORS.okFg }}>43s leitura + ~5 min revisão</span>
            </div>
            <div style={{ height: 34, background: "#F3F4F6", borderRadius: 10, overflow: "hidden" }}>
              <div style={{ height: "100%", width: `${12 * barAuto}%`, background: COLORS.okFg, borderRadius: 10 }} />
            </div>
          </div>
        </div>

        {/* Gantt animado 30-60-90 dias */}
        <div
          style={{
            background: COLORS.paper,
            border: `1px solid ${COLORS.border}`,
            borderRadius: 18,
            padding: "24px 28px",
            display: "flex",
            flexDirection: "column",
            gap: 14,
          }}
        >
          <div style={{ fontSize: 20, fontWeight: 800, color: COLORS.ink }}>
            Roadmap de Implantação (90 Dias)
          </div>
          {FASES.map((f) => {
            const s = popSpring(frame, fps, f.delay);
            return (
              <div key={f.dias} style={{ opacity: s }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 16, fontWeight: 700, marginBottom: 6 }}>
                  <span style={{ color: COLORS.brand }}>{f.dias} · {f.nome}</span>
                  <span style={{ color: COLORS.muted, fontWeight: 600 }}>{f.desc}</span>
                </div>
                <div style={{ height: 22, background: "#EDF2EF", borderRadius: 999, position: "relative", overflow: "hidden" }}>
                  <div
                    style={{
                      position: "absolute",
                      left: `${f.left}%`,
                      width: `${f.width * s}%`,
                      height: "100%",
                      background: COLORS.brand,
                      borderRadius: 999,
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Selo limpo de ferramentas */}
      <div
        style={{
          ...fadeSlideStyle(frame, fps, 240, 16),
          background: COLORS.brandSoft,
          border: "1px solid #C5D9CE",
          borderRadius: 12,
          padding: "14px 24px",
          fontSize: 18,
          color: COLORS.brand,
          textAlign: "center",
          fontWeight: 700,
        }}
      >
        Ferramentas do Protótipo: Python · PyMuPDF · Google Gemini Multimodal · Excel (openpyxl) · Testes Automatizados (pytest)
      </div>
    </ChromeFrame>
  );
};
