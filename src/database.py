# Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
# Licensed exclusively for technical evaluation. See LICENSE for details.

"""Camada de persistência relacional versionada (SQLite -> migração direta para PostgreSQL).

Responsável por:
- Versionamento imutável de tabelas por SHA-256 (idempotência);
- Armazenamento de itens auditados e alertas determinísticos;
- Fila de revisão humana com trilha imutável de aprovações (quem, quando, antes -> depois);
- Tabela persistente de De-Para de SKUs (código fornecedor <-> SKU interno ERP);
- Diff automático contra a tabela anterior do mesmo fornecedor (ex.: v26 vs v27);
- Monitoramento de vencimentos (promoções temporárias e produtos saindo de linha).
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional

from .auditor import quantizar_brl
from .schemas import NivelAlerta, RelatorioAuditoria

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS tabelas_preco (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fornecedor TEXT NOT NULL,
    numero_tabela TEXT NOT NULL,
    substitui_tabela TEXT,
    vigencia_inicio TEXT,
    arquivo_pdf TEXT NOT NULL,
    sha256_pdf TEXT NOT NULL UNIQUE,
    modelo_ia TEXT NOT NULL,
    custo_estimado_usd REAL DEFAULT 0.0,
    status_lote TEXT NOT NULL DEFAULT 'EM_REVISAO',
    total_vendaveis INTEGER NOT NULL DEFAULT 0,
    total_indisponiveis INTEGER NOT NULL DEFAULT 0,
    criado_em TEXT NOT NULL,
    aprovado_por TEXT,
    aprovado_em TEXT
);

CREATE TABLE IF NOT EXISTS itens_catalogo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tabela_id INTEGER NOT NULL REFERENCES tabelas_preco(id) ON DELETE CASCADE,
    chave_unica TEXT NOT NULL,
    codigo TEXT NOT NULL,
    produto TEXT NOT NULL,
    categoria TEXT NOT NULL,
    configuracao TEXT DEFAULT '',
    acabamento_ou_grade TEXT NOT NULL,
    variacao_completa TEXT NOT NULL,
    medidas_cm TEXT DEFAULT '',
    status_comercial TEXT NOT NULL,
    preco_impresso TEXT,
    preco_vigente TEXT,
    preco_regular TEXT,
    preco_com_ipi TEXT,
    vigencia_preco_ate TEXT,
    descontinuado_em TEXT,
    pagina_origem INTEGER NOT NULL,
    origem_scan INTEGER NOT NULL DEFAULT 0,
    semaforo TEXT NOT NULL,
    status_revisao TEXT NOT NULL DEFAULT 'AUTO_LIBERADO',
    valor_aprovado TEXT,
    revisado_por TEXT,
    revisado_em TEXT,
    justificativa_revisao TEXT DEFAULT '',
    observacoes TEXT DEFAULT '',
    UNIQUE(tabela_id, chave_unica)
);

CREATE TABLE IF NOT EXISTS alertas_auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES itens_catalogo(id) ON DELETE CASCADE,
    regra_id TEXT NOT NULL,
    severidade TEXT NOT NULL,
    mensagem TEXT NOT NULL,
    acao_sugerida TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS depara_sku (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fornecedor TEXT NOT NULL,
    chave_fornecedor TEXT NOT NULL,
    codigo_fornecedor TEXT NOT NULL,
    variacao_fornecedor TEXT NOT NULL,
    sku_interno_erp TEXT NOT NULL,
    atualizado_por TEXT NOT NULL,
    atualizado_em TEXT NOT NULL,
    UNIQUE(fornecedor, chave_fornecedor)
);

CREATE TABLE IF NOT EXISTS trilha_aprovacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tabela_id INTEGER NOT NULL REFERENCES tabelas_preco(id) ON DELETE CASCADE,
    item_id INTEGER REFERENCES itens_catalogo(id) ON DELETE SET NULL,
    acao TEXT NOT NULL,
    valor_anterior TEXT,
    valor_novo TEXT,
    usuario TEXT NOT NULL,
    justificativa TEXT DEFAULT '',
    timestamp_utc TEXT NOT NULL
);
"""


def _agora_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dec_str(val: Optional[Decimal]) -> Optional[str]:
    return f"{quantizar_brl(val):.2f}" if val is not None else None


class RepositorioCatalogo:
    """Repositório transacional SQLite para staging, revisão humana e publicação."""

    def __init__(self, caminho_db: Path) -> None:
        self.caminho_db = Path(caminho_db)
        self.caminho_db.parent.mkdir(parents=True, exist_ok=True)
        self._inicializar()

    def _conectar(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.caminho_db)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _inicializar(self) -> None:
        with self._conectar() as conn:
            conn.executescript(SCHEMA_SQL)

    def salvar_relatorio(self, relatorio: RelatorioAuditoria) -> int:
        """Persiste um lote auditado de forma idempotente (pelo SHA-256 do PDF)."""
        cg = relatorio.condicoes_gerais
        md = relatorio.metadados
        agora = _agora_utc()

        with self._conectar() as conn:
            existente = conn.execute(
                "SELECT id FROM tabelas_preco WHERE sha256_pdf = ?",
                (md.sha256_pdf,),
            ).fetchone()

            if existente:
                tabela_id = int(existente["id"])
                # Atualiza metadados sem perder decisões humanas já registradas, ou regrava se não houver revisão
                tem_revisao = conn.execute(
                    "SELECT COUNT(*) AS c FROM trilha_aprovacoes WHERE tabela_id = ?",
                    (tabela_id,),
                ).fetchone()["c"]
                if tem_revisao > 0:
                    return tabela_id
                conn.execute("DELETE FROM itens_catalogo WHERE tabela_id = ?", (tabela_id,))
                conn.execute(
                    """
                    UPDATE tabelas_preco
                    SET fornecedor=?, numero_tabela=?, substitui_tabela=?, vigencia_inicio=?,
                        modelo_ia=?, custo_estimado_usd=?, total_vendaveis=?, total_indisponiveis=?
                    WHERE id=?
                    """,
                    (
                        cg.fornecedor,
                        cg.numero_tabela,
                        cg.substitui_tabela,
                        cg.vigencia_inicio,
                        md.modelo_ia,
                        md.custo_estimado_usd,
                        md.total_itens_vendaveis,
                        md.total_itens_indisponiveis,
                        tabela_id,
                    ),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO tabelas_preco (
                        fornecedor, numero_tabela, substitui_tabela, vigencia_inicio,
                        arquivo_pdf, sha256_pdf, modelo_ia, custo_estimado_usd,
                        status_lote, total_vendaveis, total_indisponiveis, criado_em
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cg.fornecedor,
                        cg.numero_tabela,
                        cg.substitui_tabela,
                        cg.vigencia_inicio,
                        md.arquivo_pdf,
                        md.sha256_pdf,
                        md.modelo_ia,
                        md.custo_estimado_usd,
                        "EM_REVISAO" if relatorio.fila_revisao else "PRONTO_PUBLICACAO",
                        md.total_itens_vendaveis,
                        md.total_itens_indisponiveis,
                        agora,
                    ),
                )
                tabela_id = int(cur.lastrowid)

            for item in relatorio.itens_vendaveis + relatorio.itens_indisponiveis:
                status_rev = (
                    "AUTO_LIBERADO"
                    if item.semaforo == NivelAlerta.VERDE_OK
                    else "PENDENTE"
                )
                cur_it = conn.execute(
                    """
                    INSERT INTO itens_catalogo (
                        tabela_id, chave_unica, codigo, produto, categoria,
                        configuracao, acabamento_ou_grade, variacao_completa, medidas_cm,
                        status_comercial, preco_impresso, preco_vigente, preco_regular,
                        preco_com_ipi, vigencia_preco_ate, descontinuado_em,
                        pagina_origem, origem_scan, semaforo, status_revisao,
                        valor_aprovado, observacoes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tabela_id,
                        item.chave_unica,
                        item.codigo,
                        item.produto,
                        item.categoria,
                        item.configuracao,
                        item.acabamento_ou_grade,
                        item.variacao_completa,
                        item.medidas_cm,
                        item.status_comercial.value,
                        _dec_str(item.preco_impresso),
                        _dec_str(item.preco_vigente),
                        _dec_str(item.preco_regular),
                        _dec_str(item.preco_com_ipi),
                        item.vigencia_preco_ate,
                        item.descontinuado_em,
                        item.pagina_origem,
                        1 if item.origem_scan else 0,
                        item.semaforo.value,
                        status_rev,
                        _dec_str(item.preco_vigente) if status_rev == "AUTO_LIBERADO" else None,
                        item.observacoes,
                    ),
                )
                item_id = int(cur_it.lastrowid)
                for alerta in item.alertas:
                    conn.execute(
                        """
                        INSERT INTO alertas_auditoria (item_id, regra_id, severidade, mensagem, acao_sugerida)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            item_id,
                            alerta.regra_id,
                            alerta.severidade.value,
                            alerta.mensagem,
                            alerta.acao_sugerida,
                        ),
                    )

        return tabela_id

    def registrar_decisao_humana(
        self,
        item_id: int,
        decisao: str,
        usuario: str,
        valor_aprovado: Optional[Decimal] = None,
        justificativa: str = "",
    ) -> dict[str, Any]:
        """Registra aprovação, ajuste manual ou rejeição de um item com trilha imutável."""
        decisao_norm = decisao.strip().upper()
        if decisao_norm not in {"APROVADO", "AJUSTADO", "REJEITADO"}:
            raise ValueError("Decisão deve ser APROVADO, AJUSTADO ou REJEITADO.")

        agora = _agora_utc()
        with self._conectar() as conn:
            row = conn.execute(
                "SELECT id, tabela_id, preco_vigente, valor_aprovado FROM itens_catalogo WHERE id = ?",
                (item_id,),
            ).fetchone()
            if not row:
                raise KeyError(f"Item {item_id} não encontrado.")

            valor_final = (
                _dec_str(valor_aprovado)
                if valor_aprovado is not None
                else (row["preco_vigente"] if decisao_norm != "REJEITADO" else None)
            )
            novo_ipi = (
                _dec_str(Decimal(valor_final) * Decimal("1.05"))
                if valor_final is not None
                else None
            )

            conn.execute(
                """
                UPDATE itens_catalogo
                SET status_revisao = ?, valor_aprovado = ?, preco_com_ipi = COALESCE(?, preco_com_ipi),
                    revisado_por = ?, revisado_em = ?, justificativa_revisao = ?
                WHERE id = ?
                """,
                (decisao_norm, valor_final, novo_ipi, usuario.strip() or "operador", agora, justificativa.strip(), item_id),
            )

            conn.execute(
                """
                INSERT INTO trilha_aprovacoes (
                    tabela_id, item_id, acao, valor_anterior, valor_novo,
                    usuario, justificativa, timestamp_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row["tabela_id"],
                    item_id,
                    decisao_norm,
                    row["valor_aprovado"] or row["preco_vigente"],
                    valor_final,
                    usuario.strip() or "operador",
                    justificativa.strip(),
                    agora,
                ),
            )

            # Atualiza status do lote caso não haja mais itens pendentes bloqueados
            pendentes = conn.execute(
                """
                SELECT COUNT(*) AS c FROM itens_catalogo
                WHERE tabela_id = ? AND status_comercial != 'INDISPONIVEL' AND status_revisao = 'PENDENTE'
                """,
                (row["tabela_id"],),
            ).fetchone()["c"]
            if pendentes == 0:
                conn.execute(
                    "UPDATE tabelas_preco SET status_lote = 'APROVADA', aprovado_por = ?, aprovado_em = ? WHERE id = ?",
                    (usuario.strip() or "operador", agora, row["tabela_id"]),
                )

        return {"item_id": item_id, "status_revisao": decisao_norm, "valor_aprovado": valor_final, "revisado_em": agora}

    def salvar_depara_sku(
        self,
        fornecedor: str,
        chave_fornecedor: str,
        codigo_fornecedor: str,
        variacao_fornecedor: str,
        sku_interno_erp: str,
        usuario: str = "operador",
    ) -> None:
        agora = _agora_utc()
        with self._conectar() as conn:
            conn.execute(
                """
                INSERT INTO depara_sku (
                    fornecedor, chave_fornecedor, codigo_fornecedor,
                    variacao_fornecedor, sku_interno_erp, atualizado_por, atualizado_em
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(fornecedor, chave_fornecedor) DO UPDATE SET
                    sku_interno_erp = excluded.sku_interno_erp,
                    atualizado_por = excluded.atualizado_por,
                    atualizado_em = excluded.atualizado_em
                """,
                (fornecedor, chave_fornecedor, codigo_fornecedor, variacao_fornecedor, sku_interno_erp.strip(), usuario, agora),
            )

    def listar_eventos_vencimento(self, tabela_id: int, data_referencia: Optional[date] = None) -> list[dict[str, Any]]:
        """Lista promoções com prazo limite e descontinuações programadas (ex.: ALE-65 e QUA-45)."""
        ref = data_referencia or date.today()
        eventos: list[dict[str, Any]] = []
        with self._conectar() as conn:
            rows = conn.execute(
                """
                SELECT id, codigo, produto, variacao_completa, preco_vigente, preco_regular,
                       vigencia_preco_ate, descontinuado_em
                FROM itens_catalogo
                WHERE tabela_id = ? AND (vigencia_preco_ate IS NOT NULL OR descontinuado_em IS NOT NULL)
                ORDER BY COALESCE(vigencia_preco_ate, descontinuado_em)
                """,
                (tabela_id,),
            ).fetchall()

        for r in rows:
            if r["vigencia_preco_ate"]:
                dt = date.fromisoformat(r["vigencia_preco_ate"])
                dias = (dt - ref).days
                eventos.append(
                    {
                        "item_id": r["id"],
                        "tipo": "FIM_PROMOCAO",
                        "codigo": r["codigo"],
                        "produto": r["produto"],
                        "variacao": r["variacao_completa"],
                        "data_limite": r["vigencia_preco_ate"],
                        "dias_restantes": dias,
                        "status_prazo": "VENCIDO" if dias < 0 else ("URGENTE" if dias <= 15 else "AGENDADO"),
                        "acao": f"Reverter preço de R$ {r['preco_vigente']} para R$ {r['preco_regular']}.",
                    }
                )
            if r["descontinuado_em"]:
                dt = date.fromisoformat(r["descontinuado_em"])
                dias = (dt - ref).days
                eventos.append(
                    {
                        "item_id": r["id"],
                        "tipo": "FIM_DE_LINHA",
                        "codigo": r["codigo"],
                        "produto": r["produto"],
                        "variacao": r["variacao_completa"],
                        "data_limite": r["descontinuado_em"],
                        "dias_restantes": dias,
                        "status_prazo": "VENCIDO" if dias < 0 else ("URGENTE" if dias <= 30 else "AGENDADO"),
                        "acao": "Bloquear novos pedidos no ERP após data limite.",
                    }
                )
        return eventos

    def comparar_tabelas(
        self,
        tabela_anterior_id: int,
        tabela_nova_id: int,
        limiar_variacao_pct: Decimal = Decimal("15.00"),
    ) -> dict[str, Any]:
        """Executa diff determinístico entre duas edições (ex.: Tabela 26 vs Tabela 27)."""
        with self._conectar() as conn:
            ant = {
                r["chave_unica"]: dict(r)
                for r in conn.execute(
                    "SELECT * FROM itens_catalogo WHERE tabela_id = ? AND status_comercial != 'INDISPONIVEL'",
                    (tabela_anterior_id,),
                ).fetchall()
            }
            nov = {
                r["chave_unica"]: dict(r)
                for r in conn.execute(
                    "SELECT * FROM itens_catalogo WHERE tabela_id = ? AND status_comercial != 'INDISPONIVEL'",
                    (tabela_nova_id,),
                ).fetchall()
            }

        novos = [v for k, v in nov.items() if k not in ant]
        removidos = [v for k, v in ant.items() if k not in nov]
        alterados = []
        alertas_variacao = []

        for chave, item_n in nov.items():
            if chave not in ant:
                continue
            p_ant = ant[chave]["preco_vigente"]
            p_nov = item_n["preco_vigente"]
            if p_ant and p_nov and p_ant != p_nov:
                d_ant = Decimal(p_ant)
                d_nov = Decimal(p_nov)
                pct = quantizar_brl(((d_nov - d_ant) / d_ant) * Decimal("100"))
                reg = {
                    "codigo": item_n["codigo"],
                    "produto": item_n["produto"],
                    "variacao": item_n["variacao_completa"],
                    "preco_anterior": p_ant,
                    "preco_novo": p_nov,
                    "variacao_pct": float(pct),
                }
                alterados.append(reg)
                if abs(pct) >= limiar_variacao_pct:
                    alertas_variacao.append(reg)

        return {
            "total_novos": len(novos),
            "total_removidos": len(removidos),
            "total_alterados": len(alterados),
            "total_acima_limiar": len(alertas_variacao),
            "limiar_pct": float(limiar_variacao_pct),
            "novos": novos,
            "removidos": removidos,
            "alterados": alterados,
            "alertas_variacao": alertas_variacao,
        }

    def obter_tabela_mais_recente(self) -> Optional[dict[str, Any]]:
        with self._conectar() as conn:
            row = conn.execute("SELECT * FROM tabelas_preco ORDER BY id DESC LIMIT 1").fetchone()
            return dict(row) if row else None

    def listar_itens_com_alertas(self, tabela_id: int, filtro_semaforo: Optional[str] = None) -> list[dict[str, Any]]:
        with self._conectar() as conn:
            sql = """
                SELECT i.*, d.sku_interno_erp
                FROM itens_catalogo i
                LEFT JOIN tabelas_preco t ON t.id = i.tabela_id
                LEFT JOIN depara_sku d ON d.fornecedor = t.fornecedor AND d.chave_fornecedor = i.chave_unica
                WHERE i.tabela_id = ? AND i.status_comercial != 'INDISPONIVEL'
            """
            params: list[Any] = [tabela_id]
            if filtro_semaforo and filtro_semaforo != "TODOS":
                sql += " AND i.semaforo = ?"
                params.append(filtro_semaforo)
            sql += """
                ORDER BY
                    CASE i.semaforo
                        WHEN 'VERMELHO_BLOQUEADO' THEN 0
                        WHEN 'AMARELO_REVISAR' THEN 1
                        ELSE 2
                    END,
                    i.pagina_origem, i.codigo, i.variacao_completa
            """
            itens = [dict(r) for r in conn.execute(sql, params).fetchall()]
            for it in itens:
                it["alertas"] = [
                    dict(a)
                    for a in conn.execute(
                        "SELECT regra_id, severidade, mensagem, acao_sugerida FROM alertas_auditoria WHERE item_id = ?",
                        (it["id"],),
                    ).fetchall()
                ]
            return itens

    def listar_trilha(self, tabela_id: int) -> list[dict[str, Any]]:
        with self._conectar() as conn:
            return [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT tr.*, i.codigo, i.produto, i.variacao_completa
                    FROM trilha_aprovacoes tr
                    LEFT JOIN itens_catalogo i ON i.id = tr.item_id
                    WHERE tr.tabela_id = ?
                    ORDER BY tr.id DESC
                    """,
                    (tabela_id,),
                ).fetchall()
            ]
