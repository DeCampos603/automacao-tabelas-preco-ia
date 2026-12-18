# Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
# Licensed exclusively for technical evaluation. See LICENSE for details.

"""Exportação da planilha Excel executiva (4 abas), CSV limpo e JSON auditado."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .schemas import NivelAlerta, RelatorioAuditoria

# Paleta corporativa sóbria (inspirada no PDF Oficina Modelo Móveis)
COR_PRIMARIA = "1E4D3B"      # Verde floresta escuro
COR_SECUNDARIA = "2F6B54"    # Verde médio
COR_ZEBRA = "F6F9F7"         # Cinza-esverdeado muito claro
COR_BORDA = "D1DBD6"
COR_TEXTO = "1F2937"
COR_TEXTO_SUAVE = "4B5563"

SEMAFORO_ESTILOS = {
    NivelAlerta.VERDE_OK: ("DCFCE7", "166534", "OK - Liberado"),
    NivelAlerta.AMARELO_REVISAR: ("FEF3C7", "92400E", "REVISAR"),
    NivelAlerta.VERMELHO_BLOQUEADO: ("FEE2E2", "991B1B", "BLOQUEADO"),
}

FMT_BRL = '"R$ "#,##0.00'


def _borda_fina() -> Border:
    lado = Side(style="thin", color=COR_BORDA)
    return Border(left=lado, right=lado, top=lado, bottom=lado)


def _estilizar_cabecalho(ws, row_idx: int, col_count: int) -> None:
    fill = PatternFill("solid", fgColor=COR_PRIMARIA)
    font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    borda = _borda_fina()
    ws.row_dimensions[row_idx].height = 28
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = fill
        cell.font = font
        cell.border = borda
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _estilizar_banner(ws, titulo: str, subtitulo: str, max_col: int) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)

    c1 = ws.cell(row=1, column=1, value=titulo)
    c1.font = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
    c1.fill = PatternFill("solid", fgColor=COR_PRIMARIA)
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30

    c2 = ws.cell(row=2, column=1, value=subtitulo)
    c2.font = Font(name="Calibri", size=10, italic=True, color="E5F0EB")
    c2.fill = PatternFill("solid", fgColor=COR_SECUNDARIA)
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 20


def _auto_largura(ws, min_width: int = 11, max_width: int = 52) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        maior = min_width
        for cell in col:
            if cell.row in (1, 2):
                continue
            val = str(cell.value or "")
            if val.startswith("="):
                val = "R$ 99.999,00"
            linhas = val.split("\n")
            comp = max(len(l) for l in linhas)
            if comp + 3 > maior:
                maior = comp + 3
        ws.column_dimensions[col_letter].width = min(maior, max_width)


def exportar_excel(relatorio: RelatorioAuditoria, caminho_xlsx: Path) -> Path:
    """Gera a planilha Excel formatada com 4 abas operacionais e de auditoria."""
    caminho_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()

    cg = relatorio.condicoes_gerais
    md = relatorio.metadados
    borda = _borda_fina()
    font_base = Font(name="Calibri", size=10, color=COR_TEXTO)
    font_bold = Font(name="Calibri", size=10, bold=True, color=COR_TEXTO)
    zebra_fill = PatternFill("solid", fgColor=COR_ZEBRA)

    # =========================================================================
    # ABA 1: Catalogo_Normalizado (102 itens vendáveis — colunas pedidas em foco)
    # =========================================================================
    ws1 = wb.active
    ws1.title = "Catalogo_Normalizado"
    ws1.views.sheetView[0].showGridLines = True

    _estilizar_banner(
        ws1,
        f"{cg.fornecedor} — Tabela nº {cg.numero_tabela} (Catálogo Normalizado)",
        (
            f"Vigência a partir de {cg.vigencia_inicio or 'N/D'} | Preços em {cg.moeda} sem IPI "
            f"(IPI {cg.ipi_percentual or '5'}% à parte) | {md.total_itens_vendaveis} itens vendáveis "
            f"({md.total_verde_ok} OK · {md.total_amarelo_revisar} revisar · {md.total_vermelho_bloqueado} bloqueado)"
        ),
        max_col=13,
    )

    headers_1 = [
        "Produto",
        "Variação",
        "Preço Vigente (R$)",
        "Código",
        "Categoria",
        "Medidas (cm)",
        "Status",
        "Preço Regular (R$)",
        "Preço c/ IPI 5% (R$)",
        "Validade / Fim de Linha",
        "Pág.",
        "Auditoria",
        "Observações / Alertas",
    ]
    header_row = 4
    for col_idx, titulo in enumerate(headers_1, start=1):
        ws1.cell(row=header_row, column=col_idx, value=titulo)
    _estilizar_cabecalho(ws1, header_row, len(headers_1))

    for idx, item in enumerate(relatorio.itens_vendaveis, start=header_row + 1):
        validade = ""
        if item.vigencia_preco_ate:
            validade = f"Promo até {item.vigencia_preco_ate}"
        if item.descontinuado_em:
            validade = f"{validade} | Sai de linha {item.descontinuado_em}".strip(" |")

        bg_sem, fg_sem, label_sem = SEMAFORO_ESTILOS[item.semaforo]
        alertas_txt = " | ".join(f"[{a.regra_id}] {a.mensagem}" for a in item.alertas)
        obs_final = " | ".join(p for p in [item.observacoes, alertas_txt] if p)

        valores = [
            item.produto,
            item.variacao_completa,
            float(item.preco_vigente) if item.preco_vigente is not None else None,
            item.codigo,
            item.categoria,
            item.medidas_cm,
            item.status_comercial.value,
            float(item.preco_regular) if item.preco_regular is not None else None,
            f"=IF(ISNUMBER(C{idx}),ROUND(C{idx}*1.05,2),\"\")",
            validade,
            item.pagina_origem,
            label_sem,
            obs_final,
        ]

        is_zebra = (idx % 2 == 0)
        for col_idx, val in enumerate(valores, start=1):
            cell = ws1.cell(row=idx, column=col_idx, value=val)
            cell.font = font_bold if col_idx in (1, 3) else font_base
            cell.border = borda
            if is_zebra:
                cell.fill = zebra_fill

            if col_idx in (3, 8, 9):
                cell.number_format = FMT_BRL
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx in (4, 7, 11, 12):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=(col_idx == 13))

            if col_idx == 12:
                cell.fill = PatternFill("solid", fgColor=bg_sem)
                cell.font = Font(name="Calibri", size=10, bold=True, color=fg_sem)

        ws1.row_dimensions[idx].height = 22 if len(obs_final) < 95 else 34

    ws1.freeze_panes = "A5"
    ws1.auto_filter.ref = f"A4:M{header_row + len(relatorio.itens_vendaveis)}"
    _auto_largura(ws1)
    ws1.column_dimensions["M"].width = 56

    # =========================================================================
    # ABA 2: Fila_Revisao_Humana (Human-in-the-Loop orientado a exceção)
    # =========================================================================
    ws2 = wb.create_sheet("Fila_Revisao_Humana")
    _estilizar_banner(
        ws2,
        "Fila de Conferência Humana por Exceção (Human-in-the-Loop)",
        (
            f"{len(relatorio.fila_revisao)} itens exigem conferência humana antes da publicação no ERP "
            f"({md.total_vermelho_bloqueado} BLOQUEADO · {md.total_amarelo_revisar} REVISAR) — "
            f"{md.total_verde_ok} itens passaram 100% nas travas automáticas."
        ),
        max_col=12,
    )

    headers_2 = [
        "Severidade",
        "Regra(s)",
        "Código",
        "Produto",
        "Variação",
        "Pág.",
        "Preço Impresso (R$)",
        "Preço Sugerido/Vigente (R$)",
        "Diagnóstico Automático",
        "Ação Sugerida",
        "Decisão Operador",
        "Valor Final Aprovado (R$)",
    ]
    for col_idx, titulo in enumerate(headers_2, start=1):
        ws2.cell(row=4, column=col_idx, value=titulo)
    _estilizar_cabecalho(ws2, 4, len(headers_2))

    for idx, item in enumerate(relatorio.fila_revisao, start=5):
        bg_sem, fg_sem, label_sem = SEMAFORO_ESTILOS[item.semaforo]
        regras_txt = ", ".join(a.regra_id for a in item.alertas)
        diag_txt = "\n".join(a.mensagem for a in item.alertas)
        acao_txt = "\n".join(a.acao_sugerida for a in item.alertas)

        valores = [
            label_sem,
            regras_txt,
            item.codigo,
            item.produto,
            item.variacao_completa,
            item.pagina_origem,
            float(item.preco_impresso) if item.preco_impresso is not None else item.status_comercial.value,
            float(item.preco_vigente) if item.preco_vigente is not None else item.status_comercial.value,
            diag_txt,
            acao_txt,
            "PENDENTE",
            None,
        ]
        for col_idx, val in enumerate(valores, start=1):
            cell = ws2.cell(row=idx, column=col_idx, value=val)
            cell.font = font_base
            cell.border = borda
            if col_idx == 1:
                cell.fill = PatternFill("solid", fgColor=bg_sem)
                cell.font = Font(name="Calibri", size=10, bold=True, color=fg_sem)
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif col_idx in (7, 8, 12):
                if isinstance(val, (int, float)):
                    cell.number_format = FMT_BRL
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                else:
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                if col_idx == 12:
                    cell.fill = PatternFill("solid", fgColor="FFFBEB")
                    cell.number_format = FMT_BRL
            elif col_idx in (3, 6, 11):
                cell.alignment = Alignment(horizontal="center", vertical="center")
                if col_idx == 11:
                    cell.fill = PatternFill("solid", fgColor="FFFBEB")
                    cell.font = Font(name="Calibri", size=10, bold=True, color="92400E")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        ws2.row_dimensions[idx].height = max(30, 18 * max(len(item.alertas), 2))

    ws2.freeze_panes = "A5"
    if relatorio.fila_revisao:
        ws2.auto_filter.ref = f"A4:L{4 + len(relatorio.fila_revisao)}"
    _auto_largura(ws2)
    ws2.column_dimensions["I"].width = 48
    ws2.column_dimensions["J"].width = 48

    # =========================================================================
    # ABA 3: Simulador_COM_e_IPI (Fórmulas Excel vivas sobre Grade 1)
    # =========================================================================
    ws3 = wb.create_sheet("Simulador_COM_e_IPI")
    _estilizar_banner(
        ws3,
        "Simulador Determinístico — Tecido do Cliente (COM +8%) e IPI (+5%)",
        "Regra pág. 1: COM = Preço da Grade 1 + 8% (cliente envia +10% de tecido). Fórmulas Excel vivas auditadas contra cálculo Decimal.",
        max_col=9,
    )

    headers_3 = [
        "Código",
        "Produto",
        "Categoria",
        "Configuração",
        "Medidas (cm)",
        "Preço Grade 1 (R$)",
        "Preço COM (+8%) (R$)",
        "COM c/ IPI (+5%) (R$)",
        "Observação Comercial",
    ]
    for col_idx, titulo in enumerate(headers_3, start=1):
        ws3.cell(row=4, column=col_idx, value=titulo)
    _estilizar_cabecalho(ws3, 4, len(headers_3))

    for idx, linha in enumerate(relatorio.simulador_com, start=5):
        valores = [
            linha.codigo,
            linha.produto,
            linha.categoria,
            linha.configuracao,
            linha.medidas_cm,
            float(linha.preco_grade_1),
            f"=ROUND(F{idx}*1.08,2)",
            f"=ROUND(G{idx}*1.05,2)",
            linha.observacao,
        ]
        is_zebra = (idx % 2 == 0)
        for col_idx, val in enumerate(valores, start=1):
            cell = ws3.cell(row=idx, column=col_idx, value=val)
            cell.font = font_bold if col_idx in (2, 7) else font_base
            cell.border = borda
            if is_zebra:
                cell.fill = zebra_fill
            if col_idx in (6, 7, 8):
                cell.number_format = FMT_BRL
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx in (1, 5):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=(col_idx == 9))
        ws3.row_dimensions[idx].height = 22

    ws3.freeze_panes = "A5"
    _auto_largura(ws3)
    ws3.column_dimensions["I"].width = 50

    # =========================================================================
    # ABA 4: Condicoes_e_Auditoria (Governança, Itens Indisponíveis e Telemetria)
    # =========================================================================
    ws4 = wb.create_sheet("Condicoes_e_Auditoria")
    _estilizar_banner(
        ws4,
        "Condições Comerciais, Itens Indisponíveis e Trilha de Auditoria",
        "Metadados globais da Tabela nº 27, exclusões justificadas ('—') e telemetria técnica da execução.",
        max_col=5,
    )

    row = 4

    def _secao(titulo: str) -> None:
        nonlocal row
        ws4.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
        c = ws4.cell(row=row, column=1, value=titulo)
        c.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=COR_PRIMARIA)
        c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws4.row_dimensions[row].height = 24
        row += 1

    def _kv(chave: str, valor: str) -> None:
        nonlocal row
        ws4.merge_cells(start_row=row, start_column=2, end_row=row, end_column=5)
        c_k = ws4.cell(row=row, column=1, value=chave)
        c_v = ws4.cell(row=row, column=2, value=valor)
        c_k.font = font_bold
        c_v.font = font_base
        c_k.fill = zebra_fill
        for col_i in range(1, 6):
            ws4.cell(row=row, column=col_i).border = borda
        c_k.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        c_v.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws4.row_dimensions[row].height = 21
        row += 1

    _secao("1. Condições Gerais da Tabela")
    _kv("Fornecedor", cg.fornecedor)
    _kv("Tabela / Substituição", f"Tabela nº {cg.numero_tabela} (substitui tabela nº {cg.substitui_tabela or 'N/D'})")
    _kv("Vigência", cg.vigencia_inicio or "Não informada")
    _kv("Impostos (IPI)", f"Preços em {cg.moeda} {'com' if cg.preco_inclui_ipi else 'sem'} IPI; IPI de {cg.ipi_percentual or '5'}% destacado na NF.")
    _kv("Entrega / Frete", cg.regra_frete or "N/D")
    _kv("Prazo de Produção", cg.prazo_producao or "N/D")
    _kv("Pagamento", cg.condicao_pagamento or "N/D")
    _kv("Tecido do Cliente (COM)", cg.regra_com_descricao or "N/D")
    _kv("Tolerância de Medidas", cg.variacao_medidas or "N/D")
    for obs in cg.observacoes_gerais:
        _kv("Observação", obs)

    row += 1
    _secao("2. Grades de Tecido")
    for g in cg.grades_tecido:
        _kv(g.grade, g.descricao)

    row += 1
    _secao("3. Itens Indisponíveis ('—') — Excluídos do Catálogo Vendável com Rastreabilidade")
    for col_idx, titulo in enumerate(["Código", "Produto", "Variação", "Pág.", "Motivo"], start=1):
        c = ws4.cell(row=row, column=col_idx, value=titulo)
        c.font = font_bold
        c.fill = zebra_fill
        c.border = borda
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws4.row_dimensions[row].height = 22
    row += 1
    for ind in relatorio.itens_indisponiveis:
        vals = [
            ind.codigo,
            ind.produto,
            ind.variacao_completa,
            ind.pagina_origem,
            "Indisponível na grade ('—' impresso no PDF) — não cadastrado como SKU vendável.",
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws4.cell(row=row, column=col_idx, value=v)
            c.font = font_base
            c.border = borda
            c.alignment = Alignment(horizontal="center" if col_idx in (1, 4) else "left", vertical="center")
        ws4.row_dimensions[row].height = 21
        row += 1

    row += 1
    _secao("4. Telemetria Técnica & Governança da Execução")
    _kv("Arquivo PDF", md.arquivo_pdf)
    _kv("Hash SHA-256 (Idempotência)", md.sha256_pdf)
    _kv("Páginas / Orientações", f"{md.total_paginas} páginas — {json.dumps(md.orientacoes_paginas, ensure_ascii=False)}")
    _kv("Páginas Escaneadas Detectadas", str(md.paginas_escaneadas or "Nenhuma"))
    _kv("Modelo IA Utilizado", f"{md.modelo_ia} ({'cache SHA-256' if md.usou_cache else f'chamada ao vivo em {md.tempo_extracao_segundos}s'})")
    _kv("Consumo de Tokens / Custo Est.", f"{md.tokens_entrada:,} entrada · {md.tokens_saida:,} saída · ~US$ {md.custo_estimado_usd:.5f}")
    _kv(
        "Resumo de Auditoria",
        (
            f"{md.total_celulas_extraidas} células lidas = {md.total_itens_vendaveis} vendáveis + "
            f"{md.total_itens_indisponiveis} indisponíveis | "
            f"{md.total_verde_ok} OK · {md.total_amarelo_revisar} Revisar · {md.total_vermelho_bloqueado} Bloqueado"
        ),
    )

    ws4.column_dimensions["A"].width = 30
    ws4.column_dimensions["B"].width = 24
    ws4.column_dimensions["C"].width = 24
    ws4.column_dimensions["D"].width = 10
    ws4.column_dimensions["E"].width = 56

    wb.save(caminho_xlsx)
    return caminho_xlsx


def exportar_csv(relatorio: RelatorioAuditoria, caminho_csv: Path) -> Path:
    """Exporta CSV UTF-8-SIG pronto para ingestão em ERP/BI."""
    caminho_csv.parent.mkdir(parents=True, exist_ok=True)
    colunas = [
        "codigo",
        "produto",
        "variacao",
        "preco_vigente",
        "preco_regular",
        "preco_com_ipi_5pct",
        "status",
        "categoria",
        "medidas_cm",
        "vigencia_preco_ate",
        "descontinuado_em",
        "pagina_origem",
        "semaforo_auditoria",
        "regras_alerta",
        "observacoes",
    ]
    with caminho_csv.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=colunas, delimiter=";")
        writer.writeheader()
        for item in relatorio.itens_vendaveis:
            writer.writerow(
                {
                    "codigo": item.codigo,
                    "produto": item.produto,
                    "variacao": item.variacao_completa,
                    "preco_vigente": f"{item.preco_vigente:.2f}" if item.preco_vigente is not None else "",
                    "preco_regular": f"{item.preco_regular:.2f}" if item.preco_regular is not None else "",
                    "preco_com_ipi_5pct": f"{item.preco_com_ipi:.2f}" if item.preco_com_ipi is not None else "",
                    "status": item.status_comercial.value,
                    "categoria": item.categoria,
                    "medidas_cm": item.medidas_cm,
                    "vigencia_preco_ate": item.vigencia_preco_ate or "",
                    "descontinuado_em": item.descontinuado_em or "",
                    "pagina_origem": item.pagina_origem,
                    "semaforo_auditoria": item.semaforo.value,
                    "regras_alerta": "|".join(a.regra_id for a in item.alertas),
                    "observacoes": item.observacoes,
                }
            )
    return caminho_csv


def exportar_json(relatorio: RelatorioAuditoria, caminho_json: Path) -> Path:
    """Persiste o relatório completo auditado em JSON estruturado."""
    caminho_json.parent.mkdir(parents=True, exist_ok=True)
    caminho_json.write_text(
        json.dumps(relatorio.model_dump(mode="json"), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return caminho_json
