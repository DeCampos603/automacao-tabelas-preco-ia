# Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
# Licensed exclusively for technical evaluation. See LICENSE for details.

"""Testes automatizados do pipeline de extração e auditoria determinística (11 armadilhas)."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import openpyxl
import pytest

from src.auditor import auditar_extracao, formatar_brl_str, parse_brl_decimal
from src.extractor import ResultadoExtracao
from src.pdf_loader import carregar_pdf
from src.schemas import (
    NivelAlerta,
    RawCondicoesGerais,
    RawErrata,
    RawExtracaoDocumento,
    RawItemExtraido,
    StatusComercial,
    StatusExtraido,
    TipoCorrecao,
)

RAIZ = Path(__file__).resolve().parent.parent
PDF_EXEMPLO = RAIZ / "data" / "Case_IA_Tabela_de_Precos_Exemplo.pdf"
JSON_AUDITADO = RAIZ / "outputs" / "extracao_auditada.json"
EXCEL_SAIDA = RAIZ / "outputs" / "tabela_precos_oficina_modelo_v27.xlsx"


# =============================================================================
# 1. Testes unitários do parser monetário BR (Decimal exato, sem float)
# =============================================================================


@pytest.mark.parametrize(
    "entrada,esperado_valor,esperado_status",
    [
        ("9.870,00", Decimal("9870.00"), StatusComercial.ATIVO),
        ("R$ 1.389,00", Decimal("1389.00"), StatusComercial.ATIVO),
        ("R$ 2.350", Decimal("2350.00"), StatusComercial.ATIVO),  # QUA-45 sem centavos!
        ("2.350", Decimal("2350.00"), StatusComercial.ATIVO),
        ("—", None, StatusComercial.INDISPONIVEL),
        ("-", None, StatusComercial.INDISPONIVEL),
        ("sob consulta", None, StatusComercial.SOB_CONSULTA),
        ("Sob Consulta", None, StatusComercial.SOB_CONSULTA),
    ],
)
def test_parse_brl_decimal(entrada, esperado_valor, esperado_status):
    valor, status = parse_brl_decimal(entrada)
    assert valor == esperado_valor
    assert status == esperado_status


def test_formatar_brl_str():
    assert formatar_brl_str(Decimal("12950.00")) == "12.950,00"
    assert formatar_brl_str(Decimal("1389.00")) == "1.389,00"
    assert formatar_brl_str(Decimal("950.5")) == "950,50"


# =============================================================================
# 2. Testes forenses do carregador PDF (orientação mista + pág. 5 escaneada)
# =============================================================================


def test_pdf_loader_detecta_orientacoes_e_pagina_escaneada():
    pdf = carregar_pdf(PDF_EXEMPLO)
    assert pdf.total_paginas == 5
    assert pdf.paginas_escaneadas == [5]
    assert pdf.orientacoes_por_pagina == {
        "pag_1": "RETRATO",
        "pag_2": "PAISAGEM",
        "pag_3": "PAISAGEM",
        "pag_4": "RETRATO",
        "pag_5": "RETRATO",
    }
    assert len(pdf.sha256) == 64


# =============================================================================
# 3. Teste unitário determinístico das regras R1..R7 (sem precisar de API)
# =============================================================================


def test_auditor_regras_criticas_sintetico():
    pdf = carregar_pdf(PDF_EXEMPLO)
    raw = RawExtracaoDocumento(
        condicoes_gerais=RawCondicoesGerais(
            fornecedor="Oficina Modelo Móveis",
            numero_tabela="27",
            substitui_tabela="26",
            vigencia_inicio="2027-01-04",
            ipi_percentual="5",
            com_acrescimo_percentual="8",
        ),
        itens=[
            # JAT-02 com erro de digitação (1.389,00 entre 12.950,00 e 15.210,00)
            RawItemExtraido(
                codigo="JAT-02",
                produto="Sofá Jatobá",
                categoria="Estofados",
                configuracao="3 lugares",
                acabamento_ou_grade="Grade 1",
                medidas_cm="220 × 95 × 80",
                preco_raw="12.950,00",
                status_extraido=StatusExtraido.PRECO_NUMERICO,
                pagina_origem=2,
            ),
            RawItemExtraido(
                codigo="JAT-02",
                produto="Sofá Jatobá",
                categoria="Estofados",
                configuracao="3 lugares",
                acabamento_ou_grade="Grade 2",
                medidas_cm="220 × 95 × 80",
                preco_raw="1.389,00",
                status_extraido=StatusExtraido.PRECO_NUMERICO,
                pagina_origem=2,
            ),
            RawItemExtraido(
                codigo="JAT-02",
                produto="Sofá Jatobá",
                categoria="Estofados",
                configuracao="3 lugares",
                acabamento_ou_grade="Grade 3",
                medidas_cm="220 × 95 × 80",
                preco_raw="15.210,00",
                status_extraido=StatusExtraido.PRECO_NUMERICO,
                pagina_origem=2,
            ),
            # CAM-01 com errata na pág. 4 e Grade 4 indisponível ('—')
            RawItemExtraido(
                codigo="CAM-01",
                produto="Poltrona Cambará",
                categoria="Estofados",
                configuracao="Única",
                acabamento_ou_grade="Grade 4",
                medidas_cm="78 × 82 × 95",
                preco_raw="—",
                status_extraido=StatusExtraido.INDISPONIVEL,
                pagina_origem=2,
            ),
            RawItemExtraido(
                codigo="CAM-01",
                produto="Poltrona Cambará",
                categoria="Estofados",
                configuracao="Única",
                acabamento_ou_grade="Couro",
                medidas_cm="78 × 82 × 95",
                preco_raw="7.490,00",
                status_extraido=StatusExtraido.PRECO_NUMERICO,
                pagina_origem=2,
            ),
            # ALE-65 com preço riscado + promoção até 31/01/2027
            RawItemExtraido(
                codigo="ALE-65",
                produto="Banqueta Alecrim",
                categoria="Mesas, cadeiras e aparadores",
                configuracao="Assento a 65 cm (balcão)",
                acabamento_ou_grade="Freijó",
                preco_raw="1.390,00",
                preco_riscado_raw="1.650,00",
                eh_promocao=True,
                promocao_valida_ate="2027-01-31",
                status_extraido=StatusExtraido.PRECO_NUMERICO,
                pagina_origem=4,
            ),
            # QUA-45 sem centavos + descontinuação em 31/03/2027
            RawItemExtraido(
                codigo="QUA-45",
                produto="Mesa lateral Quartzo",
                categoria="Mesas, cadeiras e aparadores",
                acabamento_ou_grade="Travertino",
                medidas_cm="Ø 45 × 55",
                preco_raw="2.350",
                status_extraido=StatusExtraido.PRECO_NUMERICO,
                pagina_origem=4,
            ),
            # Item da página 5 escaneada
            RawItemExtraido(
                codigo="CAL-01",
                produto="Mesa de centro Calcário",
                categoria="Lançamentos 2027",
                acabamento_ou_grade="Freijó",
                medidas_cm="100 × 60 × 35",
                preco_raw="3.780,00",
                status_extraido=StatusExtraido.PRECO_NUMERICO,
                pagina_origem=5,
            ),
        ],
        erratas=[
            RawErrata(
                codigo_produto="CAM-01",
                produto_nome="Poltrona Cambará",
                variacao_alvo="Couro",
                tipo_correcao=TipoCorrecao.CORRECAO_PRECO,
                valor_corrigido_raw="7.940,00",
                descricao_original="Poltrona Cambará (CAM-01), couro: R$ 7.940,00. O valor impresso na página 2 está errado.",
                pagina_origem=4,
            ),
            RawErrata(
                codigo_produto="QUA-45",
                produto_nome="Mesa lateral Quartzo",
                variacao_alvo="Travertino",
                tipo_correcao=TipoCorrecao.DESCONTINUACAO,
                data_limite="2027-03-31",
                descricao_original="Mesa lateral Quartzo em Travertino (QUA-45) sai de linha em 31/03/2027.",
                pagina_origem=4,
            ),
        ],
    )

    dummy_res = ResultadoExtracao(
        dados=raw,
        modelo="fixture-unit-test",
        usou_cache=True,
        tempo_segundos=0.0,
        tokens_entrada=0,
        tokens_saida=0,
        custo_estimado_usd=0.0,
    )
    rel = auditar_extracao(raw, pdf, dummy_res)

    # 1) JAT-02 Grade 2 bloqueado por monotonicidade, preservando valor impresso (sem alucinar!)
    jat02_g2 = next(i for i in rel.itens_vendaveis if i.codigo == "JAT-02" and "Grade 2" in i.variacao_completa)
    assert jat02_g2.preco_vigente == Decimal("1389.00")
    assert jat02_g2.semaforo == NivelAlerta.VERMELHO_BLOQUEADO
    assert any(a.regra_id == "R1_MONOTONICIDADE" for a in jat02_g2.alertas)

    # 2) CAM-01 Couro recebeu errata (7.490 -> 7.940) com trilha de auditoria
    cam_couro = next(i for i in rel.itens_vendaveis if i.codigo == "CAM-01" and "Couro" in i.variacao_completa)
    assert cam_couro.preco_impresso == Decimal("7490.00")
    assert cam_couro.preco_vigente == Decimal("7940.00")
    assert cam_couro.preco_com_ipi == Decimal("8337.00")
    assert any(a.regra_id == "R2_ERRATA_APLICADA" for a in cam_couro.alertas)

    # 3) CAM-01 Grade 4 ('—') separado em indisponíveis
    assert len(rel.itens_indisponiveis) == 1
    assert rel.itens_indisponiveis[0].codigo == "CAM-01"

    # 4) ALE-65 promoção preservada
    ale65 = next(i for i in rel.itens_vendaveis if i.codigo == "ALE-65")
    assert ale65.preco_vigente == Decimal("1390.00")
    assert ale65.preco_regular == Decimal("1650.00")
    assert ale65.vigencia_preco_ate == "2027-01-31"

    # 5) QUA-45 sem centavos + descontinuação
    qua45 = next(i for i in rel.itens_vendaveis if i.codigo == "QUA-45")
    assert qua45.preco_vigente == Decimal("2350.00")
    assert qua45.descontinuado_em == "2027-03-31"
    assert qua45.validado_no_texto_nativo is True

    # 6) Página 5 escaneada marcada para revisão visual
    cal01 = next(i for i in rel.itens_vendaveis if i.codigo == "CAL-01")
    assert cal01.origem_scan is True
    assert any(a.regra_id == "R5_ORIGEM_SCAN" for a in cal01.alertas)

    # 7) COM (+8%) em Decimal exato (12.950,00 * 1.08 = 13.986,00)
    com_jat = next(c for c in rel.simulador_com if c.codigo == "JAT-02")
    assert com_jat.preco_com_calculado == Decimal("13986.00")


# =============================================================================
# 4. Testes end-to-end no output real gerado pelo Gemini sobre o PDF do case
# =============================================================================


@pytest.mark.skipif(not JSON_AUDITADO.exists(), reason="Execute `py -3 -m src.main` antes.")
def test_output_real_cobre_100_por_cento_das_104_celulas_e_armadilhas():
    dados = json.loads(JSON_AUDITADO.read_text(encoding="utf-8"))
    md = dados["metadados"]

    # Gabarito matemático fechado do PDF
    assert md["total_celulas_extraidas"] == 104
    assert md["total_itens_vendaveis"] == 102
    assert md["total_itens_indisponiveis"] == 2
    assert md["total_vermelho_bloqueado"] == 1

    vendaveis = dados["itens_vendaveis"]

    # Continuação entre páginas: IPE-03 e IPE-04 devem herdar "Sofá Ipê"
    ipe_p3 = [i for i in vendaveis if i["codigo"] in {"IPE-03", "IPE-04"}]
    assert len(ipe_p3) == 10
    assert all("Ipê" in i["produto"] for i in ipe_p3)

    # Página 5 escaneada: JUC-01 (4 vendáveis) e CAL-01 (2 vendáveis)
    p5 = [i for i in vendaveis if i["pagina_origem"] == 5]
    assert len(p5) == 6
    assert {i["codigo"] for i in p5} == {"JUC-01", "CAL-01"}

    # Errata CAM-01 Couro aplicada (7.490 -> 7.940)
    cam_couro = next(i for i in vendaveis if i["codigo"] == "CAM-01" and "Couro" in i["variacao_completa"])
    assert Decimal(str(cam_couro["preco_vigente"])) == Decimal("7940.00")
    assert Decimal(str(cam_couro["preco_impresso"])) == Decimal("7490.00")

    # Anomalia JAT-02 Grade 2 bloqueada sem invenção
    jat02_g2 = next(i for i in vendaveis if i["codigo"] == "JAT-02" and "Grade 2" in i["variacao_completa"])
    assert Decimal(str(jat02_g2["preco_vigente"])) == Decimal("1389.00")
    assert jat02_g2["semaforo"] == "VERMELHO_BLOQUEADO"

    # Promoção ALE-65 Freijó
    ale65_f = next(i for i in vendaveis if i["codigo"] == "ALE-65" and "Freij" in i["variacao_completa"])
    assert Decimal(str(ale65_f["preco_vigente"])) == Decimal("1390.00")
    assert Decimal(str(ale65_f["preco_regular"])) == Decimal("1650.00")
    assert ale65_f["vigencia_preco_ate"] == "2027-01-31"

    # Descontinuação QUA-45 Travertino
    qua45_t = next(i for i in vendaveis if i["codigo"] == "QUA-45" and "Travertino" in i["variacao_completa"])
    assert Decimal(str(qua45_t["preco_vigente"])) == Decimal("2350.00")
    assert qua45_t["descontinuado_em"] == "2027-03-31"

    # Itens sob consulta preservados (sem virar zero!)
    sob_consulta = [i for i in vendaveis if i["status_comercial"] == "SOB_CONSULTA"]
    assert len(sob_consulta) == 2
    assert {i["codigo"] for i in sob_consulta} == {"IPE-01", "ARD-160"}
    assert all(i["preco_vigente"] is None for i in sob_consulta)

    # Excel final existe e tem as 4 abas estruturadas
    assert EXCEL_SAIDA.exists()
    wb = openpyxl.load_workbook(EXCEL_SAIDA)
    assert wb.sheetnames == [
        "Catalogo_Normalizado",
        "Fila_Revisao_Humana",
        "Simulador_COM_e_IPI",
        "Condicoes_e_Auditoria",
    ]
    assert wb["Catalogo_Normalizado"].max_row == 4 + 102


# =============================================================================
# 5. Testes do Banco SQLite Versionado, Diff v26 vs v27, Vencimentos e Cockpit API
# =============================================================================


def test_database_versionamento_revisao_diff_e_cockpit(tmp_path):
    from datetime import date
    from fastapi.testclient import TestClient

    from src.app_revisao import criar_app
    from src.database import RepositorioCatalogo

    pdf = carregar_pdf(PDF_EXEMPLO)
    db_path = tmp_path / "teste_catalogo.db"
    repo = RepositorioCatalogo(db_path)

    raw_v26 = RawExtracaoDocumento(
        condicoes_gerais=RawCondicoesGerais(
            fornecedor="Oficina Modelo Móveis",
            numero_tabela="26",
            vigencia_inicio="2026-07-01",
            ipi_percentual="5",
            com_acrescimo_percentual="8",
        ),
        itens=[
            RawItemExtraido(
                codigo="JAT-01",
                produto="Sofá Jatobá",
                categoria="Estofados",
                configuracao="2 lugares",
                acabamento_ou_grade="Grade 1",
                preco_raw="8.000,00",
                status_extraido=StatusExtraido.PRECO_NUMERICO,
                pagina_origem=2,
            ),
        ],
    )
    raw_v27 = RawExtracaoDocumento(
        condicoes_gerais=RawCondicoesGerais(
            fornecedor="Oficina Modelo Móveis",
            numero_tabela="27",
            substitui_tabela="26",
            vigencia_inicio="2027-01-04",
            ipi_percentual="5",
            com_acrescimo_percentual="8",
        ),
        itens=[
            RawItemExtraido(
                codigo="JAT-01",
                produto="Sofá Jatobá",
                categoria="Estofados",
                configuracao="2 lugares",
                acabamento_ou_grade="Grade 1",
                preco_raw="9.870,00",  # +23.38% vs v26!
                status_extraido=StatusExtraido.PRECO_NUMERICO,
                pagina_origem=2,
            ),
            RawItemExtraido(
                codigo="ALE-65",
                produto="Banqueta Alecrim",
                categoria="Mesas, cadeiras e aparadores",
                configuracao="Assento a 65 cm (balcão)",
                acabamento_ou_grade="Freijó",
                preco_raw="1.390,00",
                preco_riscado_raw="1.650,00",
                eh_promocao=True,
                promocao_valida_ate="2027-01-31",
                status_extraido=StatusExtraido.PRECO_NUMERICO,
                pagina_origem=4,
            ),
        ],
    )

    dummy_res = ResultadoExtracao(
        dados=raw_v26,
        modelo="unit-test",
        usou_cache=True,
        tempo_segundos=0.0,
        tokens_entrada=0,
        tokens_saida=0,
        custo_estimado_usd=0.0,
    )
    rel_v26 = auditar_extracao(raw_v26, pdf, dummy_res)
    rel_v26.metadados.sha256_pdf = "a" * 64
    id_v26 = repo.salvar_relatorio(rel_v26)

    rel_v27 = auditar_extracao(raw_v27, pdf, dummy_res)
    rel_v27.metadados.sha256_pdf = "b" * 64
    id_v27 = repo.salvar_relatorio(rel_v27)

    # Idempotência por SHA-256
    assert repo.salvar_relatorio(rel_v27) == id_v27

    # Diff v26 vs v27 captura variação > 15% e novo item
    diff = repo.comparar_tabelas(id_v26, id_v27, limiar_variacao_pct=Decimal("15.00"))
    assert diff["total_novos"] == 1
    assert diff["total_acima_limiar"] == 1
    assert diff["alertas_variacao"][0]["codigo"] == "JAT-01"

    # Vencimentos captura promoção da Banqueta Alecrim
    eventos = repo.listar_eventos_vencimento(id_v27, data_referencia=date(2027, 1, 20))
    assert len(eventos) == 1
    assert eventos[0]["tipo"] == "FIM_PROMOCAO"
    assert eventos[0]["status_prazo"] == "URGENTE"

    # Cockpit FastAPI (UI + API + Decisão Humana + Preview PDF + CSV)
    app = criar_app(caminho_db=db_path, caminho_pdf=PDF_EXEMPLO)
    client = TestClient(app)

    assert client.get("/").status_code == 200
    lote = client.get("/api/lote?semaforo=TODOS").json()
    assert lote["resumo"]["total_vendaveis"] == 2

    ale_id = next(i["id"] for i in lote["itens"] if i["codigo"] == "ALE-65")
    resp_dec = client.post(
        f"/api/itens/{ale_id}/decisao",
        json={"decisao": "APROVADO", "usuario": "alexandre", "justificativa": "Promo confirmada"},
    )
    assert resp_dec.status_code == 200
    assert resp_dec.json()["status_revisao"] == "APROVADO"

    # Preview real da página 2 do PDF
    resp_pdf = client.get("/api/pdf/pagina/2")
    assert resp_pdf.status_code == 200
    assert resp_pdf.headers["content-type"] == "image/jpeg"

    # Exportação CSV já com aprovação registrada
    resp_csv = client.get("/api/export/csv")
    assert resp_csv.status_code == 200
    assert "APROVADO" in resp_csv.text

