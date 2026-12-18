// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

// Gerado automaticamente por scripts/prepare_assets.py
export const FPS = 30;
export const WIDTH = 1920;
export const HEIGHT = 1080;
export const TRANSITION_FRAMES = 18;
export const TOTAL_FRAMES = 4799;

export interface SceneTiming {
  id: string;
  titulo: string;
  audioFile: string;
  durationInFrames: number;
  audioDelayFrames: number;
  voiceDurationSec: number;
}

export const SCENES: SceneTiming[] = [
  {
    "id": "01_gancho",
    "titulo": "O Problema",
    "audioFile": "audio/01_gancho.mp3",
    "durationInFrames": 446,
    "audioDelayFrames": 10,
    "voiceDurationSec": 13.66
  },
  {
    "id": "02_discovery",
    "titulo": "Discovery & 80/20",
    "audioFile": "audio/02_discovery.mp3",
    "durationInFrames": 561,
    "audioDelayFrames": 10,
    "voiceDurationSec": 17.5
  },
  {
    "id": "03_raiox_pdf",
    "titulo": "Raio-X Tabela 27",
    "audioFile": "audio/03_raiox_pdf.mp3",
    "durationInFrames": 795,
    "audioDelayFrames": 10,
    "voiceDurationSec": 25.22
  },
  {
    "id": "04_arquitetura",
    "titulo": "IA + Regras + Humano",
    "audioFile": "audio/04_arquitetura.mp3",
    "durationInFrames": 775,
    "audioDelayFrames": 10,
    "voiceDurationSec": 24.62
  },
  {
    "id": "05_resultado",
    "titulo": "Prova Real",
    "audioFile": "audio/05_resultado.mp3",
    "durationInFrames": 634,
    "audioDelayFrames": 10,
    "voiceDurationSec": 19.92
  },
  {
    "id": "06_escala",
    "titulo": "Dia 3 · Mês 1 · Ano 1",
    "audioFile": "audio/06_escala.mp3",
    "durationInFrames": 676,
    "audioDelayFrames": 10,
    "voiceDurationSec": 21.31
  },
  {
    "id": "07_roi",
    "titulo": "Retorno & 90 Dias",
    "audioFile": "audio/07_roi.mp3",
    "durationInFrames": 667,
    "audioDelayFrames": 10,
    "voiceDurationSec": 21.0
  },
  {
    "id": "08_fechamento",
    "titulo": "Controle Total",
    "audioFile": "audio/08_fechamento.mp3",
    "durationInFrames": 371,
    "audioDelayFrames": 10,
    "voiceDurationSec": 10.58
  }
];
