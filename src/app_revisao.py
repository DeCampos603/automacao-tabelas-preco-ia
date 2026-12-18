# Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
# Licensed exclusively for technical evaluation. See LICENSE for details.

"""Cockpit Web de Conferência Humana por Exceção (Human-in-the-Loop) em FastAPI.

Permite ao operador:
- Visualizar KPIs do lote, semáforo e alertas de vencimento (promoções / fim de linha);
- Inspecionar cada exceção lado a lado com a página real do PDF original;
- Aprovar, ajustar preço ou rejeitar itens gravando trilha imutável no SQLite;
- Cadastrar o De-Para (código do fornecedor <-> SKU interno ERP);
- Exportar o CSV final já refletindo as decisões humanas aprovadas.
"""

from __future__ import annotations

import csv
import io
from decimal import Decimal
from pathlib import Path
from typing import Optional

import pymupdf
import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from pydantic import BaseModel

from .auditor import parse_brl_decimal
from .database import RepositorioCatalogo

RAIZ = Path(__file__).resolve().parent.parent
DEFAULT_DB = RAIZ / "outputs" / "catalogo_precos.db"
DEFAULT_PDF = RAIZ / "data" / "Case_IA_Tabela_de_Precos_Exemplo.pdf"


class DecisaoPayload(BaseModel):
    decisao: str  # APROVADO | AJUSTADO | REJEITADO
    usuario: str = "operador"
    valor_aprovado: Optional[str] = None
    justificativa: str = ""


class DeParaPayload(BaseModel):
    fornecedor: str
    chave_fornecedor: str
    codigo_fornecedor: str
    variacao_fornecedor: str
    sku_interno_erp: str
    usuario: str = "operador"


def criar_app(
    caminho_db: Path = DEFAULT_DB,
    caminho_pdf: Path = DEFAULT_PDF,
) -> FastAPI:
    app = FastAPI(
        title="Cockpit de Revisão Humana — Tabelas de Preço",
        description="Interface operacional Human-in-the-Loop para conferência e aprovação de tabelas de fornecedores.",
        version="1.0.0",
    )
    repo = RepositorioCatalogo(caminho_db)

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return HTML_COCKPIT

    @app.get("/api/lote")
    def obter_lote(semaforo: str = Query("EXCECOES")) -> dict:
        tabela = repo.obter_tabela_mais_recente()
        if not tabela:
            raise HTTPException(
                status_code=404,
                detail="Nenhum lote encontrado no banco. Execute `python -m src.main` primeiro.",
            )
        tid = int(tabela["id"])
        todos = repo.listar_itens_com_alertas(tid, "TODOS")
        if semaforo == "EXCECOES":
            itens = [i for i in todos if i["semaforo"] != "VERDE_OK"]
        elif semaforo in {"VERMELHO_BLOQUEADO", "AMARELO_REVISAR", "VERDE_OK"}:
            itens = [i for i in todos if i["semaforo"] == semaforo]
        else:
            itens = todos

        resumo = {
            "total_vendaveis": len(todos),
            "verde": sum(1 for i in todos if i["semaforo"] == "VERDE_OK"),
            "amarelo": sum(1 for i in todos if i["semaforo"] == "AMARELO_REVISAR"),
            "vermelho": sum(1 for i in todos if i["semaforo"] == "VERMELHO_BLOQUEADO"),
            "pendentes": sum(1 for i in todos if i["status_revisao"] == "PENDENTE"),
            "aprovados_manual": sum(
                1 for i in todos if i["status_revisao"] in {"APROVADO", "AJUSTADO"}
            ),
        }
        return {
            "tabela": tabela,
            "resumo": resumo,
            "itens": itens,
            "vencimentos": repo.listar_eventos_vencimento(tid),
            "trilha": repo.listar_trilha(tid)[:30],
        }

    @app.post("/api/itens/{item_id}/decisao")
    def decidir_item(item_id: int, payload: DecisaoPayload) -> dict:
        val_dec: Optional[Decimal] = None
        if payload.valor_aprovado and payload.valor_aprovado.strip():
            val_dec, _ = parse_brl_decimal(payload.valor_aprovado)
        try:
            return repo.registrar_decisao_humana(
                item_id=item_id,
                decisao=payload.decisao,
                usuario=payload.usuario,
                valor_aprovado=val_dec,
                justificativa=payload.justificativa,
            )
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/depara")
    def salvar_depara(payload: DeParaPayload) -> dict:
        repo.salvar_depara_sku(
            fornecedor=payload.fornecedor,
            chave_fornecedor=payload.chave_fornecedor,
            codigo_fornecedor=payload.codigo_fornecedor,
            variacao_fornecedor=payload.variacao_fornecedor,
            sku_interno_erp=payload.sku_interno_erp,
            usuario=payload.usuario,
        )
        return {"ok": True}

    @app.get("/api/pdf/pagina/{pagina_num}")
    def renderizar_pagina_pdf(pagina_num: int) -> Response:
        if not caminho_pdf.exists():
            raise HTTPException(status_code=404, detail="Arquivo PDF original não localizado.")
        with pymupdf.open(caminho_pdf) as doc:
            if pagina_num < 1 or pagina_num > len(doc):
                raise HTTPException(status_code=404, detail="Página inválida.")
            pix = doc[pagina_num - 1].get_pixmap(dpi=150, alpha=False)
            return Response(content=pix.tobytes("jpeg", jpg_quality=88), media_type="image/jpeg")

    @app.get("/api/export/csv")
    def exportar_csv_aprovado() -> StreamingResponse:
        tabela = repo.obter_tabela_mais_recente()
        if not tabela:
            raise HTTPException(status_code=404, detail="Nenhum lote disponível.")
        itens = repo.listar_itens_com_alertas(int(tabela["id"]), "TODOS")
        buf = io.StringIO()
        campos = [
            "codigo",
            "sku_interno_erp",
            "produto",
            "variacao_completa",
            "preco_vigente",
            "valor_aprovado",
            "preco_regular",
            "status_comercial",
            "semaforo",
            "status_revisao",
            "revisado_por",
            "vigencia_preco_ate",
            "descontinuado_em",
        ]
        writer = csv.DictWriter(buf, fieldnames=campos, delimiter=";")
        writer.writeheader()
        for it in itens:
            writer.writerow({k: it.get(k) or "" for k in campos})
        conteudo = "\ufeff" + buf.getvalue()
        return StreamingResponse(
            io.BytesIO(conteudo.encode("utf-8")),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="catalogo_aprovado_v{tabela["numero_tabela"]}.csv"'
            },
        )

    return app


HTML_COCKPIT = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Cockpit de Revisão Humana · Tabelas de Preço</title>
  <style>
    :root {
      --bg: #F6F5F1; --paper: #FFFFFF; --ink: #16201C; --muted: #506058;
      --brand: #1E4D3B; --brand-soft: #E6F0EB; --border: #D8E0DC;
      --ok-bg: #DCFCE7; --ok-fg: #15803D;
      --warn-bg: #FEF3C7; --warn-fg: #B45309;
      --err-bg: #FEE2E2; --err-fg: #B91C1C;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: "Segoe UI", system-ui, sans-serif; background: var(--bg); color: var(--ink); }
    header {
      background: var(--brand); color: #FFF; padding: 16px 28px;
      display: flex; justify-content: space-between; align-items: center;
    }
    header h1 { font-family: Georgia, serif; font-size: 22px; }
    header .sub { font-size: 13px; color: #C5DFD4; margin-top: 2px; }
    .btn {
      border: 1px solid var(--border); background: #FFF; color: var(--ink);
      padding: 8px 14px; border-radius: 8px; font-weight: 700; font-size: 13px; cursor: pointer;
    }
    .btn.primary { background: var(--brand); color: #FFF; border-color: var(--brand); }
    .btn.ok { background: var(--ok-fg); color: #FFF; border-color: var(--ok-fg); }
    .btn.err { background: var(--err-fg); color: #FFF; border-color: var(--err-fg); }
    .wrap { max-width: 1520px; margin: 20px auto; padding: 0 24px 40px; }
    .kpis { display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; margin-bottom: 18px; }
    .kpi { background: var(--paper); border: 1px solid var(--border); border-radius: 12px; padding: 14px 18px; }
    .kpi .v { font-family: Georgia, serif; font-size: 28px; font-weight: 700; color: var(--brand); }
    .kpi.err .v { color: var(--err-fg); }
    .kpi.warn .v { color: var(--warn-fg); }
    .kpi .l { font-size: 12px; color: var(--muted); font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; }
    .main-grid { display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 18px; align-items: start; }
    .card { background: var(--paper); border: 1px solid var(--border); border-radius: 14px; padding: 18px; }
    .toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; gap: 8px; flex-wrap: wrap; }
    .tabs { display: flex; gap: 6px; }
    .tab { padding: 6px 12px; border-radius: 999px; font-size: 12.5px; font-weight: 700; border: 1px solid var(--border); background: var(--bg); cursor: pointer; }
    .tab.active { background: var(--brand); color: #FFF; border-color: var(--brand); }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th { text-align: left; padding: 9px 10px; background: #F0F4F2; color: var(--muted); font-size: 11.5px; text-transform: uppercase; }
    td { padding: 10px; border-bottom: 1px solid #EAEFED; vertical-align: middle; }
    tr.row-click { cursor: pointer; }
    tr.row-click:hover { background: #F5FAF7; }
    tr.selected { background: #E6F2EC !important; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 800; }
    .pill.VERDE_OK { background: var(--ok-bg); color: var(--ok-fg); }
    .pill.AMARELO_REVISAR { background: var(--warn-bg); color: var(--warn-fg); }
    .pill.VERMELHO_BLOQUEADO { background: var(--err-bg); color: var(--err-fg); }
    .pdf-box img { width: 100%; border-radius: 8px; border: 1px solid var(--border); margin-top: 10px; }
    .field { margin-top: 10px; }
    .field label { display: block; font-size: 12px; font-weight: 700; color: var(--muted); margin-bottom: 4px; }
    .field input { width: 100%; padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px; font-size: 13.5px; }
    .alert-box { background: #FFF8EB; border-left: 4px solid var(--warn-fg); padding: 10px 12px; border-radius: 6px; margin-top: 8px; font-size: 12.5px; }
    .alert-box.err { background: #FFF5F5; border-left-color: var(--err-fg); }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Cockpit de Revisão Humana · Tabelas de Preço</h1>
      <div class="sub" id="loteMeta">Carregando lote auditado...</div>
    </div>
    <div style="display:flex; gap:10px;">
      <a href="/api/export/csv" class="btn" style="text-decoration:none;">⬇ Exportar CSV Aprovado</a>
      <button class="btn" onclick="carregar()">↻ Atualizar</button>
    </div>
  </header>

  <div class="wrap">
    <div class="kpis" id="kpis"></div>

    <div class="main-grid">
      <div class="card">
        <div class="toolbar">
          <div class="tabs">
            <button class="tab active" data-f="EXCECOES" onclick="setFiltro(this)">Fila de Exceções</button>
            <button class="tab" data-f="VERMELHO_BLOQUEADO" onclick="setFiltro(this)">Bloqueados</button>
            <button class="tab" data-f="AMARELO_REVISAR" onclick="setFiltro(this)">Revisar</button>
            <button class="tab" data-f="TODOS" onclick="setFiltro(this)">Catálogo Completo</button>
          </div>
          <span style="font-size:12px; color:var(--muted);">Clique em uma linha para abrir o PDF original ao lado</span>
        </div>
        <div style="max-height:620px; overflow:auto;">
          <table>
            <thead>
              <tr><th>Semáforo</th><th>Código</th><th>Produto / Variação</th><th>Preço</th><th>Revisão</th></tr>
            </thead>
            <tbody id="tbodyItens"></tbody>
          </table>
        </div>
      </div>

      <div style="display:flex; flex-direction:column; gap:16px;">
        <div class="card" id="painelDetalhe">
          <h3 style="font-size:16px; color:var(--brand);">Inspeção &amp; Decisão Humana</h3>
          <p style="font-size:13px; color:var(--muted); margin-top:6px;">Selecione um item da fila à esquerda para ver a página real do PDF e registrar sua decisão.</p>
        </div>

        <div class="card">
          <h3 style="font-size:15px; color:var(--brand); margin-bottom:8px;">Alertas de Vigência &amp; Fim de Linha</h3>
          <div id="boxVencimentos" style="font-size:13px;"></div>
        </div>
      </div>
    </div>
  </div>

  <script>
    let filtroAtual = 'EXCECOES';
    let dadosLote = null;
    let itemSelecionado = null;

    function fmtBRL(v) {
      if (v === null || v === undefined || v === '') return 'SOB CONSULTA';
      const n = Number(v);
      return isNaN(n) ? v : n.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
    }

    function setFiltro(btn) {
      document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      filtroAtual = btn.dataset.f;
      carregar();
    }

    async function carregar() {
      const res = await fetch('/api/lote?semaforo=' + filtroAtual);
      dadosLote = await res.json();
      const t = dadosLote.tabela;
      const r = dadosLote.resumo;
      document.getElementById('loteMeta').textContent =
        `${t.fornecedor} · Tabela nº ${t.numero_tabela} · Vigência ${t.vigencia_inicio || 'N/D'} · Status: ${t.status_lote}`;

      document.getElementById('kpis').innerHTML = `
        <div class="kpi"><div class="l">Itens Vendáveis</div><div class="v">${r.total_vendaveis}</div></div>
        <div class="kpi"><div class="l">Liberados Auto</div><div class="v">${r.verde}</div></div>
        <div class="kpi warn"><div class="l">Revisão Rápida</div><div class="v">${r.amarelo}</div></div>
        <div class="kpi err"><div class="l">Bloqueados</div><div class="v">${r.vermelho}</div></div>
        <div class="kpi warn"><div class="l">Pendentes</div><div class="v">${r.pendentes}</div></div>
      `;

      const tbody = document.getElementById('tbodyItens');
      tbody.innerHTML = dadosLote.itens.map(it => `
        <tr class="row-click ${itemSelecionado && itemSelecionado.id === it.id ? 'selected' : ''}" onclick="selecionar(${it.id})">
          <td><span class="pill ${it.semaforo}">${it.semaforo.replace('_', ' ')}</span></td>
          <td><strong>${it.codigo}</strong><div style="font-size:11px;color:var(--muted)">pág. ${it.pagina_origem}</div></td>
          <td><strong>${it.produto}</strong><div style="font-size:12px;color:var(--muted)">${it.variacao_completa}</div></td>
          <td><strong>${fmtBRL(it.valor_aprovado || it.preco_vigente)}</strong></td>
          <td><span style="font-size:12px;font-weight:700">${it.status_revisao}</span></td>
        </tr>
      `).join('');

      const venc = dadosLote.vencimentos || [];
      document.getElementById('boxVencimentos').innerHTML = venc.length
        ? venc.map(v => `<div class="alert-box"><strong>${v.tipo}</strong> · ${v.codigo} (${v.produto} — ${v.variacao}) até <strong>${v.data_limite}</strong>. ${v.acao}</div>`).join('')
        : '<span style="color:var(--muted)">Nenhum vencimento programado.</span>';

      if (!itemSelecionado && dadosLote.itens.length > 0) selecionar(dadosLote.itens[0].id);
    }

    function selecionar(id) {
      itemSelecionado = dadosLote.itens.find(x => x.id === id);
      if (!itemSelecionado) return;
      const it = itemSelecionado;
      const alertasHtml = (it.alertas || []).map(a =>
        `<div class="alert-box ${a.severidade === 'VERMELHO_BLOQUEADO' ? 'err' : ''}">
          <strong>[${a.regra_id}]</strong> ${a.mensagem}<br/>
          <em>Ação sugerida:</em> ${a.acao_sugerida}
        </div>`
      ).join('');

      document.getElementById('painelDetalhe').innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <h3 style="font-size:17px;color:var(--brand);">${it.codigo} · ${it.produto}</h3>
          <span class="pill ${it.semaforo}">${it.semaforo}</span>
        </div>
        <div style="font-size:13px;color:var(--muted);margin-top:4px;">${it.variacao_completa} · Medidas: ${it.medidas_cm || 'N/D'} · Página ${it.pagina_origem}</div>
        ${alertasHtml}
        <div class="field">
          <label>Valor Final Aprovado (R$ — deixe como está para manter ${fmtBRL(it.preco_vigente)})</label>
          <input id="inpValor" value="${it.valor_aprovado || it.preco_vigente || ''}" placeholder="Ex.: 13890.00" />
        </div>
        <div class="field">
          <label>Justificativa / Registro de Auditoria</label>
          <input id="inpJust" value="${it.justificativa_revisao || ''}" placeholder="Ex.: Confirmado por e-mail com fornecedor em 18/12" />
        </div>
        <div class="field">
          <label>De-Para SKU Interno ERP (opcional)</label>
          <div style="display:flex;gap:8px;">
            <input id="inpSku" value="${it.sku_interno_erp || ''}" placeholder="Ex.: NA-SOF-JAT02-G2" />
            <button class="btn" onclick="salvarSku()">Salvar De-Para</button>
          </div>
        </div>
        <div style="display:flex;gap:8px;margin-top:14px;">
          <button class="btn ok" onclick="decidir('APROVADO')">✓ Aprovar</button>
          <button class="btn primary" onclick="decidir('AJUSTADO')">✎ Salvar Ajuste</button>
          <button class="btn err" onclick="decidir('REJEITADO')">✕ Rejeitar</button>
        </div>
        <div class="pdf-box">
          <div style="font-size:12px;font-weight:700;color:var(--muted);margin-top:14px;">EVIDÊNCIA ORIGINAL · PÁGINA ${it.pagina_origem} DO PDF</div>
          <img src="/api/pdf/pagina/${it.pagina_origem}" alt="Página ${it.pagina_origem} do PDF" />
        </div>
      `;
    }

    async function decidir(tipo) {
      if (!itemSelecionado) return;
      const valor = document.getElementById('inpValor').value;
      const just = document.getElementById('inpJust').value;
      await fetch(`/api/itens/${itemSelecionado.id}/decisao`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decisao: tipo, usuario: 'operador_cockpit', valor_aprovado: valor, justificativa: just }),
      });
      await carregar();
      selecionar(itemSelecionado.id);
    }

    async function salvarSku() {
      if (!itemSelecionado || !dadosLote) return;
      const sku = document.getElementById('inpSku').value;
      await fetch('/api/depara', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          fornecedor: dadosLote.tabela.fornecedor,
          chave_fornecedor: itemSelecionado.chave_unica,
          codigo_fornecedor: itemSelecionado.codigo,
          variacao_fornecedor: itemSelecionado.variacao_completa,
          sku_interno_erp: sku,
          usuario: 'operador_cockpit',
        }),
      });
      await carregar();
    }

    carregar();
  </script>
</body>
</html>"""


def iniciar_servidor(
    caminho_db: Path = DEFAULT_DB,
    caminho_pdf: Path = DEFAULT_PDF,
    host: str = "127.0.0.1",
    port: int = 8000,
) -> None:
    app = criar_app(caminho_db=caminho_db, caminho_pdf=caminho_pdf)
    print(f"Cockpit de Revisão Humana disponível em http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    iniciar_servidor()
