# Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
# Licensed exclusively for technical evaluation. See LICENSE for details.

"""Carregamento forense de PDFs com PyMuPDF: hash, orientação, detecção de scan e PNG."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pymupdf


@dataclass(frozen=True)
class PaginaPDF:
    numero: int
    largura_pt: float
    altura_pt: float
    orientacao: str  # "RETRATO" | "PAISAGEM"
    texto_nativo: str
    qtd_imagens: int
    eh_escaneada: bool
    imagem_png: bytes


@dataclass(frozen=True)
class DocumentoPDFCarregado:
    caminho: Path
    nome_arquivo: str
    sha256: str
    paginas: list[PaginaPDF]

    @property
    def total_paginas(self) -> int:
        return len(self.paginas)

    @property
    def paginas_escaneadas(self) -> list[int]:
        return [p.numero for p in self.paginas if p.eh_escaneada]

    @property
    def orientacoes_por_pagina(self) -> dict[str, str]:
        return {f"pag_{p.numero}": p.orientacao for p in self.paginas}


def calcular_sha256(caminho: Path) -> str:
    hasher = hashlib.sha256()
    with caminho.open("rb") as fh:
        for bloco in iter(lambda: fh.read(65536), b""):
            hasher.update(bloco)
    return hasher.hexdigest()


def carregar_pdf(
    caminho_pdf: Path,
    dpi_nativo: int = 150,
    dpi_scan: int = 200,
    limiar_caracteres_scan: int = 50,
) -> DocumentoPDFCarregado:
    """Abre um PDF, diagnostica cada página (nativa vs escaneada) e renderiza imagens otimizadas."""
    caminho = Path(caminho_pdf).resolve()
    if not caminho.exists():
        raise FileNotFoundError(f"PDF não encontrado: {caminho}")

    sha256 = calcular_sha256(caminho)
    paginas: list[PaginaPDF] = []

    with pymupdf.open(caminho) as doc:
        for idx, page in enumerate(doc, start=1):
            rect = page.rect
            orientacao = "PAISAGEM" if rect.width > rect.height else "RETRATO"
            texto = page.get_text("text") or ""
            imgs = page.get_images(full=True)
            eh_escaneada = len(texto.strip()) < limiar_caracteres_scan and len(imgs) > 0

            dpi = dpi_scan if eh_escaneada else dpi_nativo
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            png_bytes = pix.tobytes("jpeg", jpg_quality=88)

            paginas.append(
                PaginaPDF(
                    numero=idx,
                    largura_pt=round(float(rect.width), 1),
                    altura_pt=round(float(rect.height), 1),
                    orientacao=orientacao,
                    texto_nativo=texto,
                    qtd_imagens=len(imgs),
                    eh_escaneada=eh_escaneada,
                    imagem_png=png_bytes,
                )
            )

    return DocumentoPDFCarregado(
        caminho=caminho,
        nome_arquivo=caminho.name,
        sha256=sha256,
        paginas=paginas,
    )
