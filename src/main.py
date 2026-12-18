# Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
# Licensed exclusively for technical evaluation. See LICENSE for details.

"""CLI principal: executa o pipeline completo PDF -> IA Multimodal -> Auditoria -> Excel/CSV/JSON."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .auditor import auditar_extracao, formatar_brl_str
from .database import RepositorioCatalogo
from .exporter import exportar_csv, exportar_excel, exportar_json
from .extractor import DEFAULT_MODEL, extrair_documento_com_gemini
from .pdf_loader import carregar_pdf


def executar_pipeline(
    caminho_pdf: Path,
    pasta_saida: Path,
    modelo: str = DEFAULT_MODEL,
    forcar: bool = False,
) -> dict[str, Path]:
    """Executa todas as etapas do pipeline e retorna os caminhos dos artefatos gerados."""
    print(f"[1/4] Carregando e diagnosticando PDF: {caminho_pdf}")
    pdf = carregar_pdf(caminho_pdf)
    print(
        f"      -> {pdf.total_paginas} páginas | SHA-256: {pdf.sha256[:12]}... | "
        f"Escaneadas: {pdf.paginas_escaneadas or 'Nenhuma'} | Orientações: {pdf.orientacoes_por_pagina}"
    )

    print(f"[2/4] Extraindo estrutura multimodal via {modelo} (forcar={forcar})...")
    resultado = extrair_documento_com_gemini(
        pdf=pdf,
        modelo=modelo,
        cache_dir=pasta_saida / "cache",
        forcar_reprocessamento=forcar,
    )
    origem = "CACHE SHA-256" if resultado.usou_cache else f"API AO VIVO ({resultado.tempo_segundos}s)"
    print(
        f"      -> {len(resultado.dados.itens)} células extraídas | {len(resultado.dados.erratas)} erratas | "
        f"Origem: {origem} | Tokens: {resultado.tokens_entrada} in / {resultado.tokens_saida} out "
        f"(~US$ {resultado.custo_estimado_usd:.5f})"
    )

    print("[3/4] Executando motor determinístico de auditoria (Decimal + Regras R0..R7)...")
    relatorio = auditar_extracao(resultado.dados, pdf, resultado)
    md = relatorio.metadados
    print(
        f"      -> Vendáveis: {md.total_itens_vendaveis} | Indisponíveis ('—'): {md.total_itens_indisponiveis} | "
        f"VERDE: {md.total_verde_ok} | AMARELO: {md.total_amarelo_revisar} | VERMELHO: {md.total_vermelho_bloqueado}"
    )

    if relatorio.fila_revisao:
        print("\n      === FILA DE REVISÃO HUMANA (EXCEÇÕES) ===")
        for item in relatorio.fila_revisao:
            preco_str = (
                f"R$ {formatar_brl_str(item.preco_vigente)}"
                if item.preco_vigente is not None
                else item.status_comercial.value
            )
            regras = ", ".join(a.regra_id for a in item.alertas)
            print(
                f"      [{item.semaforo.value}] p.{item.pagina_origem} | {item.codigo} | "
                f"{item.produto} ({item.variacao_completa}) -> {preco_str} | {regras}"
            )

    slug = f"tabela_precos_oficina_modelo_v{relatorio.condicoes_gerais.numero_tabela or 'atual'}"
    xlsx_path = pasta_saida / f"{slug}.xlsx"
    csv_path = pasta_saida / f"{slug}.csv"
    json_path = pasta_saida / "extracao_auditada.json"
    db_path = pasta_saida / "catalogo_precos.db"

    print(f"\n[4/5] Persistindo lote versionado em SQLite ({db_path.name})...")
    repo = RepositorioCatalogo(db_path)
    tabela_id = repo.salvar_relatorio(relatorio)
    vencimentos = repo.listar_eventos_vencimento(tabela_id)
    print(f"      -> Lote persistido (tabela_id={tabela_id}) | Alertas de vencimento: {len(vencimentos)}")
    for ev in vencimentos:
        print(f"         • [{ev['tipo']}] {ev['codigo']} ({ev['variacao']}) até {ev['data_limite']} -> {ev['acao']}")

    print(f"\n[5/5] Exportando artefatos em {pasta_saida}...")
    exportar_excel(relatorio, xlsx_path)
    exportar_csv(relatorio, csv_path)
    exportar_json(relatorio, json_path)
    print(f"      -> Excel: {xlsx_path}")
    print(f"      -> CSV:   {csv_path}")
    print(f"      -> JSON:  {json_path}")
    print(f"      -> DB:    {db_path}")

    return {"xlsx": xlsx_path, "csv": csv_path, "json": json_path, "db": db_path}


def main(argv: list[str] | None = None) -> int:
    raiz = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Extração multimodal e auditoria determinística de tabelas de preço em PDF."
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        default=raiz / "data" / "Case_IA_Tabela_de_Precos_Exemplo.pdf",
        help="Caminho do PDF de tabela de preços.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=raiz / "outputs",
        help="Pasta de saída para Excel, CSV e JSON.",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=DEFAULT_MODEL,
        help=f"Modelo Gemini multimodal (padrão: {DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Ignora o cache SHA-256 e chama a API novamente.",
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Após processar, inicia o Cockpit Web FastAPI de Revisão Humana na porta 8000.",
    )
    args = parser.parse_args(argv)
    saidas = executar_pipeline(args.pdf, args.out, modelo=args.model, forcar=args.force)
    if args.serve:
        from .app_revisao import iniciar_servidor

        iniciar_servidor(caminho_db=saidas["db"], caminho_pdf=args.pdf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
