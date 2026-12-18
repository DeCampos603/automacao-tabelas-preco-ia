# Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
# Licensed exclusively for technical evaluation. See LICENSE for details.

"""Prepara assets reais para o vídeo Remotion:
1) Renderiza páginas 2 e 5 reais do PDF de exemplo em PNG nítido;
2) Gera narração PT-BR ágil (~2m40s) via Edge-TTS;
3) Sintetiza trilha ambiente suave e micro-SFX (sem copyright);
4) Gera src/timeline.ts com frames exatos sincronizados + SRT final.
"""

from __future__ import annotations

import asyncio
import json
import math
import struct
import subprocess
import wave
from pathlib import Path

import edge_tts
import pymupdf

ROOT_VIDEO = Path(__file__).resolve().parent.parent
ROOT_CASE = ROOT_VIDEO.parent
PDF_EXEMPLO = ROOT_CASE / "data" / "Case_IA_Tabela_de_Precos_Exemplo.pdf"
PUBLIC_AUDIO = ROOT_VIDEO / "public" / "audio"
PUBLIC_IMAGES = ROOT_VIDEO / "public" / "images"
TIMELINE_TS = ROOT_VIDEO / "src" / "timeline.ts"
SRT_OUT = ROOT_CASE / "apresentacao" / "Apresentacao_Video_Novo_Ambiente.srt"

FPS = 30
TRANSITION_FRAMES = 18  # 0.6s de transição suave entre cenas
VOZ = "pt-BR-AntonioNeural"
RATE = "+8%"

# Roteiro executivo enxuto, dinâmico e vendedor (~2m35s)
CENAS_ROTEIRO = [
    {
        "id": "01_gancho",
        "titulo": "O Problema",
        "fala": (
            "Todo mês chegam dezenas de tabelas de preço em PDF — cada fábrica num formato. "
            "Hoje alguém digita tudo na mão. E o custo não é só tempo perdido: "
            "basta um único dígito trocado para uma venda sair no prejuízo."
        ),
        "pad_ini": 0.35,
        "pad_fim": 0.85,
    },
    {
        "id": "02_discovery",
        "titulo": "Discovery & 80/20",
        "fala": (
            "Antes de automatizar, ouvimos cinco áreas: operação, compras, vendas, sistema interno e financeiro. "
            "Medimos tempo por tabela, atraso na publicação, erros, autonomia e custo — "
            "começando pelos vinte por cento de fornecedores que geram oitenta por cento do volume."
        ),
        "pad_ini": 0.35,
        "pad_fim": 0.85,
    },
    {
        "id": "03_raiox_pdf",
        "titulo": "Raio-X Tabela 27",
        "fala": (
            "Veja o que achamos na Tabela número vinte e sete. "
            "Na página dois, o Sofá Jatobá veio digitado por mil trezentos e oitenta e nove reais — "
            "quase noventa por cento abaixo do normal, um prejuízo evitado de doze mil e quinhentos reais. "
            "Pegamos também a errata da Poltrona Cambará, a promoção riscada que vence em janeiro, "
            "a mesa saindo de linha em março e a página cinco escaneada, onde leitores comuns perdem os lançamentos."
        ),
        "pad_ini": 0.35,
        "pad_fim": 0.90,
    },
    {
        "id": "04_arquitetura",
        "titulo": "IA + Regras + Humano",
        "fala": (
            "Nenhum preço vai direto da inteligência artificial para o seu sistema. "
            "Primeiro, a IA lê qualquer formato, inclusive páginas escaneadas e preços riscados. "
            "Depois, travas automáticas conferem cada número no texto original e calculam impostos sem chute. "
            "Por fim, sua equipe decide num semáforo simples: verde entra direto, amarelo pede olhar rápido e vermelho trava o risco."
        ),
        "pad_ini": 0.35,
        "pad_fim": 0.85,
    },
    {
        "id": "05_resultado",
        "titulo": "Prova Real",
        "fala": (
            "No teste ao vivo, das cento e quatro células do catálogo, cem por cento foram lidas. "
            "Noventa itens — oitenta e oito por cento — passaram liberados automaticamente. "
            "Em vez de digitar tudo, a equipe revisa apenas onze alertas amarelos e o único bloqueio vermelho, "
            "já entregue numa planilha em quatro abas pronta para uso."
        ),
        "pad_ini": 0.35,
        "pad_fim": 0.85,
    },
    {
        "id": "06_escala",
        "titulo": "Dia 3 · Mês 1 · Ano 1",
        "fala": (
            "E pensamos além do piloto. Nos primeiros dias, travas bloqueiam erros de leitura. "
            "No primeiro mês, com dezenas de fábricas, um vínculo fixo de códigos evita chuva de alertas. "
            "E ao longo de um ano, o sistema guarda o histórico de cada tabela, avisa quando promoções vencem "
            "e roda testes automáticos antes de qualquer atualização."
        ),
        "pad_ini": 0.35,
        "pad_fim": 0.85,
    },
    {
        "id": "07_roi",
        "titulo": "Retorno & 90 Dias",
        "fala": (
            "O resultado aparece no caixa: leitura completa em quarenta e três segundos, "
            "custo de cinco centavos por tabela e mais de setenta e cinco por cento menos esforço manual. "
            "Implantação em noventa dias — do piloto à integração com o sistema da loja — "
            "construído em Python, PyMuPDF, Google Gemini multimodal, Excel e testes automatizados."
        ),
        "pad_ini": 0.35,
        "pad_fim": 0.85,
    },
    {
        "id": "08_fechamento",
        "titulo": "Controle Total",
        "fala": (
            "Automação de verdade tira o trabalho braçal e protege a sua margem. "
            "Menos digitação, zero surpresa na venda e controle humano total. Obrigado!"
        ),
        "pad_ini": 0.35,
        "pad_fim": 1.40,
    },
]


def _extrair_imagens_pdf() -> None:
    PUBLIC_IMAGES.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(PDF_EXEMPLO) as doc:
        # Página 2 (índice 1) e Página 5 (índice 4)
        for pag_num in (2, 4, 5):
            pix = doc[pag_num - 1].get_pixmap(dpi=160, alpha=False)
            out = PUBLIC_IMAGES / f"pdf_page{pag_num}.jpg"
            pix.save(str(out), jpg_quality=90)
            print(f"  [PDF Asset] {out.name} ({pix.width}x{pix.height})")


async def _gerar_audios() -> list[tuple[str, float]]:
    PUBLIC_AUDIO.mkdir(parents=True, exist_ok=True)
    duracoes: list[tuple[str, float]] = []
    for item in CENAS_ROTEIRO:
        out_mp3 = PUBLIC_AUDIO / f"{item['id']}.mp3"
        comm = edge_tts.Communicate(text=item["fala"], voice=VOZ, rate=RATE)
        await comm.save(str(out_mp3))
        out = subprocess.check_output(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(out_mp3),
            ],
            text=True,
        ).strip()
        dur = float(out)
        duracoes.append((item["id"], dur))
        print(f"  [TTS] {out_mp3.name} -> {dur:.2f}s")
    return duracoes


def _gerar_pad_ambiente(caminho: Path, duracao_s: float, sr: int = 44100) -> None:
    """Sintetiza pad ambiente quente em <0.3s usando NumPy vetorizado."""
    import numpy as np

    acordes = [
        (220.00, 277.18, 329.63, 415.30),
        (164.81, 246.94, 329.63, 369.99),
        (185.00, 220.00, 277.18, 329.63),
        (146.83, 220.00, 277.18, 329.63),
    ]
    total = int(duracao_s * sr)
    bloco = 7.0
    t = np.arange(total, dtype=np.float32) / sr
    pos = np.mod(t, bloco)
    env_b = np.minimum(1.0, np.minimum(pos / 0.7, (bloco - pos) / 0.7))
    env_g = np.minimum(1.0, np.minimum(t / 1.5, np.maximum(0.0, (duracao_s - t) / 2.5)))
    env = (0.045 * env_b * env_g).astype(np.float32)

    idx_ac = (t // bloco).astype(np.int32) % len(acordes)
    left = np.zeros(total, dtype=np.float32)
    right = np.zeros(total, dtype=np.float32)
    for k, freqs in enumerate(acordes):
        mask = idx_ac == k
        if not np.any(mask):
            continue
        tm = t[mask]
        vl = np.zeros_like(tm)
        vr = np.zeros_like(tm)
        for j, f in enumerate(freqs):
            vl += np.sin(2.0 * math.pi * f * tm)
            vr += np.sin(2.0 * math.pi * (f * (1.0 + 0.0012 * (j - 1.5))) * tm)
        left[mask] = vl / len(freqs)
        right[mask] = vr / len(freqs)

    stereo = np.stack([np.clip(left * env, -1.0, 1.0), np.clip(right * env, -1.0, 1.0)], axis=1)
    pcm = (stereo * 32767.0).astype("<i2")
    with wave.open(str(caminho), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _fmt_srt(seg: float) -> str:
    ms_t = int(round(seg * 1000))
    h, r = divmod(ms_t, 3_600_000)
    m, r = divmod(r, 60_000)
    s, ms = divmod(r, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main() -> None:
    print("[1/3] Extraindo páginas reais do PDF para uso animado...")
    _extrair_imagens_pdf()

    print(f"[2/3] Gerando narração dinâmica ({VOZ}, {RATE})...")
    duracoes = asyncio.run(_gerar_audios())

    cenas_meta = []
    srt_linhas = []
    idx_sub = 1
    cursor_s = 0.0
    trans_s = TRANSITION_FRAMES / FPS

    for i, (item, (_, dur_voz)) in enumerate(zip(CENAS_ROTEIRO, duracoes)):
        pad_ini = item["pad_ini"]
        pad_fim = item["pad_fim"]
        dur_total = pad_ini + dur_voz + pad_fim
        frames = int(math.ceil(dur_total * FPS))
        delay_frames = int(round(pad_ini * FPS))

        cenas_meta.append(
            {
                "id": item["id"],
                "titulo": item["titulo"],
                "audioFile": f"audio/{item['id']}.mp3",
                "durationInFrames": frames,
                "audioDelayFrames": delay_frames,
                "voiceDurationSec": round(dur_voz, 2),
            }
        )

        # Legendas sincronizadas
        ini_sub = cursor_s + pad_ini
        fim_sub = ini_sub + dur_voz
        frases = [f.strip() for f in item["fala"].replace(" — ", ". ").split(". ") if f.strip()]
        chars = sum(len(f) for f in frases) or 1
        c_sub = ini_sub
        for k, fr in enumerate(frases):
            fr = fr[0].upper() + fr[1:] if fr else fr
            if not fr.endswith((".", "!", "?")):
                fr += "."
            t_fim = fim_sub if k == len(frases) - 1 else c_sub + dur_voz * (len(fr) / chars)
            srt_linhas.append(f"{idx_sub}\n{_fmt_srt(c_sub)} --> {_fmt_srt(t_fim)}\n{fr}\n")
            c_sub = t_fim
            idx_sub += 1

        cursor_s += (frames / FPS) - (trans_s if i < len(CENAS_ROTEIRO) - 1 else 0.0)

    total_frames = sum(c["durationInFrames"] for c in cenas_meta) - TRANSITION_FRAMES * (len(cenas_meta) - 1)
    dur_video_s = total_frames / FPS

    print(f"[3/3] Gerando pad ambiente ({dur_video_s:.1f}s) e src/timeline.ts...")
    _gerar_pad_ambiente(PUBLIC_AUDIO / "bg_pad.wav", dur_video_s + 1.0)
    SRT_OUT.write_text("\n".join(srt_linhas), encoding="utf-8")

    ts_content = f"""// Gerado automaticamente por scripts/prepare_assets.py
export const FPS = {FPS};
export const WIDTH = 1920;
export const HEIGHT = 1080;
export const TRANSITION_FRAMES = {TRANSITION_FRAMES};
export const TOTAL_FRAMES = {total_frames};

export interface SceneTiming {{
  id: string;
  titulo: string;
  audioFile: string;
  durationInFrames: number;
  audioDelayFrames: number;
  voiceDurationSec: number;
}}

export const SCENES: SceneTiming[] = {json.dumps(cenas_meta, ensure_ascii=False, indent=2)};
"""
    TIMELINE_TS.parent.mkdir(parents=True, exist_ok=True)
    TIMELINE_TS.write_text(ts_content, encoding="utf-8")
    print(f"PRONTO! Total: {total_frames} frames ({dur_video_s:.1f}s = {int(dur_video_s // 60)}m {int(dur_video_s % 60):02d}s)")


if __name__ == "__main__":
    main()
