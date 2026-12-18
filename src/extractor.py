# Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
# Licensed exclusively for technical evaluation. See LICENSE for details.

"""Extração multimodal paginada com carry-over de contexto via Google Gemini."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from .pdf_loader import DocumentoPDFCarregado, PaginaPDF
from .schemas import RawCondicoesGerais, RawExtracaoDocumento, RawExtracaoPagina

DEFAULT_MODEL = "gemini-3.5-flash-lite"

# Preços públicos de referência Gemini Flash-Lite (USD por 1M tokens)
PRICE_INPUT_PER_1M = 0.10
PRICE_OUTPUT_PER_1M = 0.40

T = TypeVar("T", bound=BaseModel)

PROMPT_CAPA = """Você é especialista em extração estruturada de tabelas de preços industriais.
Extraia com precisão absoluta as condições gerais, metadados da tabela (fornecedor, nº da tabela, tabela substituída, vigência em YYYY-MM-DD, IPI, frete, prazo, pagamento, desconto à vista, regra COM e grades de tecido) presentes nesta página de capa/condições."""

PROMPT_PAGINA_ITENS = """Você é especialista em extração estruturada de tabelas de preços industriais (móveis e estofados).
Extraia TODOS os produtos, variações, preços e eventuais erratas/correções DESTA PÁGINA para o schema JSON.

REGRAS INEGOCIÁVEIS:
1. NUNCA CORRIJA ERROS APARENTES DE PREÇO: se um valor parecer errado (ex.: '1.389,00' entre 12.950 e 15.210), transcreva EXATAMENTE '1.389,00'. Um motor determinístico posterior fará a auditoria.
2. NÃO APLIQUE ERRATAS SOBRE OS PREÇOS IMPRESSOS: se esta página contiver um quadro de 'Correções desta edição', coloque cada item da caixa no array `erratas` (tipo_correcao: CORRECAO_PRECO, DESCONTINUACAO ou REVERSAO_PROMOCAO, com `data_limite` em YYYY-MM-DD e `valor_corrigido_raw`).
3. NORMALIZAÇÃO (UNPIVOT / FORMATO LONGO): em tabelas matriciais (linhas × colunas de Grade 1, Grade 2, Grade 3, Grade 4, Couro), gere 1 objeto em `itens` para CADA célula:
   - Travessão ('—' ou '-'): inclua com `preco_raw='—'` e `status_extraido='INDISPONIVEL'`.
   - 'sob consulta': inclua com `preco_raw='sob consulta'` e `status_extraido='SOB_CONSULTA'`.
4. HERANÇA VERTICAL E ENTRE PÁGINAS: se a coluna Produto estiver em branco numa linha (ex.: JAT-02, JAT-03, ING-02, IPE-02, PER-02, SEI-02, segunda linha de CAL-01) ou se esta página for continuação da anterior (ex.: IPE-03, IPE-04 sem nome de produto), herde o nome do produto anterior informado no contexto!
5. PREÇO RISCADO (STRIKETHROUGH) E PROMOÇÃO: examine a IMAGEM! Se houver um preço tachado ao lado do preço vigente (ex.: ~~R$ 1.650,00~~ R$ 1.390,00), coloque o vigente ('1.390,00') em `preco_raw`, o tachado ('1.650,00') em `preco_riscado_raw`, `eh_promocao=true` e a data limite do rodapé em `promocao_valida_ate` ('YYYY-MM-DD').
6. PÁGINA ESCANEADA (SEM TEXTO): leia cuidadosamente a imagem da página, capturando TODOS os layouts/tabelas presentes (mesmo que haja mais de uma tabela com colunas diferentes na mesma página).
7. CARDS EM DUAS COLUNAS: leia todos os cards da coluna esquerda e da coluna direita, preservando códigos, medidas (`medidas_cm`), variações e preços exatos (ex.: '2.350' se sem centavos). NÃO coloque o código do produto (ex.: 'BAS-180', 'SAL-01', 'ARD-160') no campo `configuracao`, e NÃO misture textos de um card com outro (ex.: 'Assento a 65 cm' pertence apenas à Banqueta Alecrim; deixe `configuracao` vazio/null quando o card listar apenas código e medidas).
8. Preencha `pagina_origem` com o número exato desta página e informe `ultimo_produto_pagina` e `ultima_categoria_pagina` para carry-over.
"""


@dataclass(frozen=True)
class ResultadoExtracao:
    dados: RawExtracaoDocumento
    modelo: str
    usou_cache: bool
    tempo_segundos: float
    tokens_entrada: int
    tokens_saida: int
    custo_estimado_usd: float


def _carregar_env_se_necessario() -> None:
    """Carrega GEMINI_API_KEY de arquivos .env locais ou do diretório pai sem expor segredos."""
    if os.environ.get("GEMINI_API_KEY"):
        return
    candidatos = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parent.parent / ".env",
        Path(__file__).resolve().parent.parent.parent / ".env",
    ]
    for env_path in candidatos:
        if env_path.exists():
            for linha in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                linha = linha.strip()
                if not linha or linha.startswith("#") or "=" not in linha:
                    continue
                chave, valor = linha.split("=", 1)
                chave = chave.strip()
                valor = valor.strip().strip('"').strip("'")
                if chave and chave not in os.environ:
                    os.environ[chave] = valor
            if os.environ.get("GEMINI_API_KEY"):
                return


def _estimar_custo_usd(tokens_in: int, tokens_out: int) -> float:
    return round(
        (tokens_in / 1_000_000) * PRICE_INPUT_PER_1M
        + (tokens_out / 1_000_000) * PRICE_OUTPUT_PER_1M,
        6,
    )


def _chamar_gemini_estruturado(
    client: genai.Client,
    modelo: str,
    system_prompt: str,
    contents: list[types.Part | str],
    schema_cls: type[T],
    max_tentativas: int = 3,
) -> tuple[T, int, int]:
    ultimo_erro: Exception | None = None
    for tentativa in range(1, max_tentativas + 1):
        try:
            response = client.models.generate_content(
                model=modelo,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.0,
                    response_mime_type="application/json",
                    response_schema=schema_cls,
                    max_output_tokens=16384,
                ),
            )
            if not response.text:
                raise ValueError("Resposta vazia retornada pelo modelo Gemini.")
            objeto = schema_cls.model_validate_json(response.text)
            usage = getattr(response, "usage_metadata", None)
            t_in = int(getattr(usage, "prompt_token_count", 0) or 0)
            t_out = int(getattr(usage, "candidates_token_count", 0) or 0)
            return objeto, t_in, t_out
        except Exception as exc:  # noqa: BLE001
            ultimo_erro = exc
            if tentativa < max_tentativas:
                time.sleep(2 ** tentativa)
    raise RuntimeError(f"Falha após {max_tentativas} tentativas ({schema_cls.__name__}): {ultimo_erro}")


def _montar_partes_pagina(pag: PaginaPDF, instrucao: str) -> list[types.Part | str]:
    modo = "ESCANEADA (SEM TEXTO NATIVO — LEIA PELA IMAGEM)" if pag.eh_escaneada else "NATIVA"
    partes: list[types.Part | str] = [
        f"{instrucao}\n--- PÁGINA {pag.numero} [{pag.orientacao} | {modo}] ---",
        types.Part.from_bytes(data=pag.imagem_png, mime_type="image/jpeg"),
    ]
    if pag.texto_nativo.strip():
        partes.append(f"[Texto nativo da página {pag.numero}]:\n{pag.texto_nativo}")
    return partes


def extrair_documento_com_gemini(
    pdf: DocumentoPDFCarregado,
    modelo: str | None = None,
    cache_dir: Path | None = None,
    forcar_reprocessamento: bool = False,
    max_tentativas: int = 3,
) -> ResultadoExtracao:
    """Extrai o PDF página-a-página com carry-over de contexto (escalável para PDFs longos)."""
    modelo_escolhido = modelo or os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    cache_path: Path | None = None
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        modelo_slug = modelo_escolhido.replace("/", "_").replace(":", "_")
        cache_path = cache_dir / f"cache_{pdf.sha256[:12]}_{modelo_slug}.json"
        if cache_path.exists() and not forcar_reprocessamento:
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            return ResultadoExtracao(
                dados=RawExtracaoDocumento.model_validate(payload["dados"]),
                modelo=payload.get("modelo", modelo_escolhido),
                usou_cache=True,
                tempo_segundos=0.0,
                tokens_entrada=int(payload.get("tokens_entrada", 0)),
                tokens_saida=int(payload.get("tokens_saida", 0)),
                custo_estimado_usd=float(payload.get("custo_estimado_usd", 0.0)),
            )

    _carregar_env_se_necessario()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY não encontrada. Configure no arquivo .env ou nas variáveis de ambiente."
        )

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=60000),
    )

    inicio = time.perf_counter()
    total_in = 0
    total_out = 0

    # 1. Página 1: Condições Gerais e Metadados da Tabela
    pag1 = pdf.paginas[0]
    t0 = time.perf_counter()
    condicoes, tin, tout = _chamar_gemini_estruturado(
        client=client,
        modelo=modelo_escolhido,
        system_prompt=PROMPT_CAPA,
        contents=_montar_partes_pagina(pag1, "Extraia as condições gerais e grades de tecido desta página 1."),
        schema_cls=RawCondicoesGerais,
        max_tentativas=max_tentativas,
    )
    total_in += tin
    total_out += tout
    print(f"      -> Pág. 1 (Condições Gerais): OK em {time.perf_counter() - t0:.1f}s", flush=True)

    # 2. Páginas 2..N: Itens e Erratas com carry-over de produto/categoria entre páginas
    todos_itens = []
    todas_erratas = []
    ultimo_produto = ""
    ultima_categoria = ""

    for pag in pdf.paginas[1:]:
        t_pag = time.perf_counter()
        ctx_carry = ""
        if ultimo_produto or ultima_categoria:
            ctx_carry = (
                f"CONTEXTO DE CONTINUAÇÃO (carry-over da pág. {pag.numero - 1}): "
                f"última categoria='{ultima_categoria}', último produto='{ultimo_produto}'. "
                f"Se as primeiras linhas desta pág. {pag.numero} continuarem a tabela sem repetir o nome do produto, "
                f"herde '{ultimo_produto}'."
            )
        instrucao = (
            f"Extraia todos os itens/variações e eventuais erratas da página {pag.numero} "
            f"(defina pagina_origem={pag.numero} em todos os registros). {ctx_carry}"
        )
        res_pag, tin, tout = _chamar_gemini_estruturado(
            client=client,
            modelo=modelo_escolhido,
            system_prompt=PROMPT_PAGINA_ITENS,
            contents=_montar_partes_pagina(pag, instrucao),
            schema_cls=RawExtracaoPagina,
            max_tentativas=max_tentativas,
        )
        total_in += tin
        total_out += tout

        # Garante pagina_origem correta
        for it in res_pag.itens:
            it.pagina_origem = pag.numero
        for err in res_pag.erratas:
            err.pagina_origem = pag.numero

        todos_itens.extend(res_pag.itens)
        todas_erratas.extend(res_pag.erratas)

        if res_pag.ultimo_produto_pagina:
            ultimo_produto = res_pag.ultimo_produto_pagina
        elif res_pag.itens:
            ultimo_produto = res_pag.itens[-1].produto
        if res_pag.ultima_categoria_pagina:
            ultima_categoria = res_pag.ultima_categoria_pagina
        elif res_pag.itens:
            ultima_categoria = res_pag.itens[-1].categoria

        print(
            f"      -> Pág. {pag.numero} ({'SCAN' if pag.eh_escaneada else pag.orientacao}): "
            f"{len(res_pag.itens)} células, {len(res_pag.erratas)} erratas em {time.perf_counter() - t_pag:.1f}s",
            flush=True,
        )

    duracao = round(time.perf_counter() - inicio, 2)
    custo = _estimar_custo_usd(total_in, total_out)
    dados = RawExtracaoDocumento(
        condicoes_gerais=condicoes,
        itens=todos_itens,
        erratas=todas_erratas,
    )

    if cache_path is not None:
        cache_payload = {
            "modelo": modelo_escolhido,
            "sha256_pdf": pdf.sha256,
            "tokens_entrada": total_in,
            "tokens_saida": total_out,
            "custo_estimado_usd": custo,
            "dados": dados.model_dump(mode="json"),
        }
        cache_path.write_text(
            json.dumps(cache_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    return ResultadoExtracao(
        dados=dados,
        modelo=modelo_escolhido,
        usou_cache=False,
        tempo_segundos=duracao,
        tokens_entrada=total_in,
        tokens_saida=total_out,
        custo_estimado_usd=custo,
    )
