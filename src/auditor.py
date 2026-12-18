# Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
# Licensed exclusively for technical evaluation. See LICENSE for details.

"""Motor determinístico de normalização, cálculo em Decimal e auditoria de preços."""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Optional

from .extractor import ResultadoExtracao
from .pdf_loader import DocumentoPDFCarregado
from .schemas import (
    AlertaAuditoria,
    ItemAuditado,
    LinhaSimuladorCOM,
    MetadadosExecucao,
    NivelAlerta,
    RawErrata,
    RawExtracaoDocumento,
    RelatorioAuditoria,
    StatusComercial,
    StatusExtraido,
    TipoCorrecao,
)

CEM = Decimal("100")
DUAS_CASAS = Decimal("0.01")

ORDEM_GRADES: dict[str, int] = {
    "grade 1": 1,
    "grade 2": 2,
    "grade 3": 3,
    "grade 4": 4,
    "couro": 5,
}


def normalizar_texto_busca(texto: str) -> str:
    """Remove acentos, espaços extras e converte para minúsculas para matching seguro."""
    decomp = unicodedata.normalize("NFKD", texto or "")
    sem_acento = "".join(ch for ch in decomp if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", sem_acento).strip().lower()


def quantizar_brl(valor: Decimal) -> Decimal:
    return valor.quantize(DUAS_CASAS, rounding=ROUND_HALF_UP)


def formatar_brl_str(valor: Decimal) -> str:
    """Formata Decimal no padrão brasileiro (ex.: 9870.00 -> '9.870,00')."""
    q = quantizar_brl(valor)
    inteiro, frac = f"{q:.2f}".split(".")
    neg = inteiro.startswith("-")
    if neg:
        inteiro = inteiro[1:]
    grupos = []
    while len(inteiro) > 3:
        grupos.append(inteiro[-3:])
        inteiro = inteiro[:-3]
    grupos.append(inteiro)
    formatado = ".".join(reversed(grupos)) + "," + frac
    return f"-{formatado}" if neg else formatado


def parse_brl_decimal(raw: str | None) -> tuple[Optional[Decimal], StatusComercial]:
    """Converte string de preço brasileira (inclusive sem centavos, '—' e 'sob consulta') para Decimal."""
    if raw is None:
        return None, StatusComercial.INDISPONIVEL

    limpo = raw.strip()
    norm = normalizar_texto_busca(limpo)

    if not norm or norm in {"-", "—", "–", "n/a", "nd", "indisponivel"}:
        return None, StatusComercial.INDISPONIVEL

    if "consulta" in norm:
        return None, StatusComercial.SOB_CONSULTA

    # Remove prefixo R$, espaços e asteriscos
    num_str = re.sub(r"[Rr]\$|\s|\*", "", limpo)
    # Mantém apenas dígitos, ponto e vírgula
    num_str = re.sub(r"[^0-9.,]", "", num_str)
    if not num_str:
        return None, StatusComercial.INDISPONIVEL

    if "," in num_str:
        # Padrão brasileiro: pontos são milhar, vírgula é decimal
        num_str = num_str.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", num_str):
        # Ex.: "2.350" sem centavos -> separador de milhar brasileiro
        num_str = num_str.replace(".", "")

    try:
        valor = quantizar_brl(Decimal(num_str))
    except InvalidOperation as exc:
        raise ValueError(f"Não foi possível converter preço '{raw}' para Decimal.") from exc

    return valor, StatusComercial.ATIVO


def _extrair_chave_grade(acabamento_ou_grade: str) -> tuple[str, Optional[int]]:
    """Identifica o nível de grade (1..5) e eventual prefixo de estrutura (ex.: 'freijo')."""
    norm = normalizar_texto_busca(acabamento_ou_grade)
    for nome_grade, ordem in ORDEM_GRADES.items():
        if norm == nome_grade:
            return "", ordem
        if re.search(rf"\b{re.escape(nome_grade)}\b", norm):
            prefixo = re.sub(rf",?\s*(tecido\s*)?\b{re.escape(nome_grade)}\b", "", norm).strip(" ,-|")
            return prefixo, ordem
    return norm, None


def _existe_preco_no_texto(valor: Decimal, texto_pagina: str) -> bool:
    """Cross-check determinístico: verifica se o preço numérico consta literalmente no texto nativo."""
    if not texto_pagina:
        return False
    br_completo = formatar_brl_str(valor)  # ex.: 2.350,00
    candidatos = {br_completo}
    if br_completo.endswith(",00"):
        candidatos.add(br_completo[:-3])  # ex.: 2.350 (QUA-45 Travertino!)
        candidatos.add(br_completo[:-3].replace(".", ""))  # ex.: 2350
    texto_compacto = re.sub(r"\s+", " ", texto_pagina)
    return any(cand in texto_compacto for cand in candidatos)


def _promover_semaforo(atual: NivelAlerta, novo: NivelAlerta) -> NivelAlerta:
    prioridade = {
        NivelAlerta.VERDE_OK: 0,
        NivelAlerta.AMARELO_REVISAR: 1,
        NivelAlerta.VERMELHO_BLOQUEADO: 2,
    }
    return novo if prioridade[novo] > prioridade[atual] else atual


def _adicionar_alerta(item: ItemAuditado, alerta: AlertaAuditoria) -> None:
    # Consolida alertas com a mesma regra_id sem duplicar tags na fila de revisão
    for existente in item.alertas:
        if existente.regra_id == alerta.regra_id:
            if alerta.mensagem not in existente.mensagem:
                existente.mensagem = f"{existente.mensagem} | {alerta.mensagem}"
            if alerta.acao_sugerida not in existente.acao_sugerida:
                existente.acao_sugerida = f"{existente.acao_sugerida} | {alerta.acao_sugerida}"
            existente.severidade = _promover_semaforo(existente.severidade, alerta.severidade)
            item.semaforo = _promover_semaforo(item.semaforo, alerta.severidade)
            return
    item.alertas.append(alerta)
    item.semaforo = _promover_semaforo(item.semaforo, alerta.severidade)


def _match_errata_item(errata: RawErrata, item: ItemAuditado) -> bool:
    if normalizar_texto_busca(errata.codigo_produto) != normalizar_texto_busca(item.codigo):
        return False
    alvo = normalizar_texto_busca(errata.variacao_alvo)
    if not alvo:
        return True
    campos = normalizar_texto_busca(
        f"{item.acabamento_ou_grade} {item.configuracao} {item.variacao_completa}"
    )
    return alvo in campos


def auditar_extracao(
    raw: RawExtracaoDocumento,
    pdf: DocumentoPDFCarregado,
    resultado_extracao: ResultadoExtracao,
) -> RelatorioAuditoria:
    """Aplica normalização canônica, regras determinísticas (R0..R7) e cálculos exatos em Decimal."""
    ipi_pct = Decimal(re.sub(r"[^0-9.]", "", raw.condicoes_gerais.ipi_percentual or "5") or "5")
    com_pct = Decimal(
        re.sub(r"[^0-9.]", "", raw.condicoes_gerais.com_acrescimo_percentual or "8") or "8"
    )
    fator_ipi = Decimal("1") + (ipi_pct / CEM)
    fator_com = Decimal("1") + (com_pct / CEM)

    texto_por_pagina = {p.numero: p.texto_nativo for p in pdf.paginas}
    paginas_scan = set(pdf.paginas_escaneadas)

    # Mapa auxiliar de prefixo de código -> nome do produto (fallback contra produto órfão)
    produto_por_prefixo: dict[str, str] = {}
    for it in raw.itens:
        prod_limpo = (it.produto or "").strip()
        prefixo = it.codigo.split("-")[0].strip().upper()
        if prod_limpo and prefixo not in produto_por_prefixo:
            produto_por_prefixo[prefixo] = prod_limpo

    # Identifica produtos com múltiplos códigos sem configuração textual (ex.: BAS-180 vs BAS-220)
    codigos_por_produto: dict[str, set[str]] = defaultdict(set)
    for it in raw.itens:
        codigos_por_produto[normalizar_texto_busca(it.produto)].add(it.codigo.strip().upper())

    itens_todos: list[ItemAuditado] = []

    # --- R0: Conversão, Normalização e Parsing Monetário em Decimal ---
    for it in raw.itens:
        codigo = it.codigo.strip().upper()
        prefixo = codigo.split("-")[0]
        produto = (it.produto or "").strip() or produto_por_prefixo.get(prefixo, "")
        categoria = (it.categoria or "").strip()
        config = (it.configuracao or "").strip()
        if normalizar_texto_busca(config) in {"unica", "única", "-", "—", normalizar_texto_busca(codigo)}:
            config = ""
        # Cross-check anti-alucinação de configuração em páginas nativas:
        # se a string de configuração não existir no texto nativo da página, descarta ruído cruzado
        if config and it.pagina_origem not in paginas_scan:
            texto_pag_norm = normalizar_texto_busca(texto_por_pagina.get(it.pagina_origem, ""))
            if normalizar_texto_busca(config) not in texto_pag_norm:
                config = ""
        acabamento = (it.acabamento_ou_grade or "").strip()
        medidas = (it.medidas_cm or "").strip()

        preco_dec, status_parseado = parse_brl_decimal(it.preco_raw)
        if it.status_extraido == StatusExtraido.SOB_CONSULTA:
            status_comercial = StatusComercial.SOB_CONSULTA
            preco_dec = None
        elif it.status_extraido == StatusExtraido.INDISPONIVEL:
            status_comercial = StatusComercial.INDISPONIVEL
            preco_dec = None
        else:
            status_comercial = status_parseado

        # Montagem limpa de variacao_completa sem redundância e sem ambiguidade
        partes_var: list[str] = []
        if config:
            partes_var.append(config)
        elif len(codigos_por_produto[normalizar_texto_busca(produto)]) > 1 and medidas:
            # Ex.: Mesa de jantar Basalto (BAS-180 vs BAS-220) -> diferencia pela dimensão
            med_label = medidas if "cm" in medidas.lower() else f"{medidas} cm"
            partes_var.append(med_label)
        if acabamento:
            if not partes_var or normalizar_texto_busca(acabamento) not in normalizar_texto_busca(
                partes_var[0]
            ):
                partes_var.append(acabamento)
        variacao_completa = " | ".join(partes_var) if partes_var else acabamento or codigo

        preco_regular = preco_dec
        if it.preco_riscado_raw:
            riscado_dec, _ = parse_brl_decimal(it.preco_riscado_raw)
            if riscado_dec is not None:
                preco_regular = riscado_dec

        origem_scan = it.pagina_origem in paginas_scan
        chave_unica = f"{codigo}|{normalizar_texto_busca(variacao_completa)}"

        item = ItemAuditado(
            chave_unica=chave_unica,
            codigo=codigo,
            produto=produto or f"[[PREENCHER: Produto {codigo}]]",
            categoria=categoria,
            configuracao=config,
            acabamento_ou_grade=acabamento,
            variacao_completa=variacao_completa,
            medidas_cm=medidas,
            status_comercial=status_comercial,
            preco_impresso=preco_dec,
            preco_vigente=preco_dec,
            preco_regular=preco_regular,
            preco_com_ipi=(
                quantizar_brl(preco_dec * fator_ipi) if preco_dec is not None else None
            ),
            vigencia_preco_ate=it.promocao_valida_ate,
            pagina_origem=it.pagina_origem,
            origem_scan=origem_scan,
            observacoes=(it.observacao_item or "").strip(),
        )

        if not produto:
            _adicionar_alerta(
                item,
                AlertaAuditoria(
                    regra_id="R0_PRODUTO_ORFAO",
                    severidade=NivelAlerta.VERMELHO_BLOQUEADO,
                    mensagem=f"Código {codigo} extraído sem nome de produto associado.",
                    acao_sugerida="Confirmar nome do produto na página anterior/atual do PDF.",
                ),
            )

        # R3: Promoção / preço tachado detectado visualmente
        if it.eh_promocao or (it.preco_riscado_raw and preco_regular != preco_dec):
            ate_txt = f" até {it.promocao_valida_ate}" if it.promocao_valida_ate else ""
            reg_txt = f"R$ {formatar_brl_str(preco_regular)}" if preco_regular else "N/D"
            vig_txt = f"R$ {formatar_brl_str(preco_dec)}" if preco_dec else "N/D"
            _adicionar_alerta(
                item,
                AlertaAuditoria(
                    regra_id="R3_PROMOCAO_TEMPORARIA",
                    severidade=NivelAlerta.AMARELO_REVISAR,
                    mensagem=(
                        f"Promoção com preço riscado detectada ({reg_txt} -> {vig_txt}{ate_txt})."
                    ),
                    acao_sugerida=(
                        f"Agendar reversão automática para {reg_txt} após {it.promocao_valida_ate or 'fim da vigência'}."
                    ),
                ),
            )

        # R5: Página escaneada (sem camada de texto)
        if origem_scan:
            _adicionar_alerta(
                item,
                AlertaAuditoria(
                    regra_id="R5_ORIGEM_SCAN",
                    severidade=NivelAlerta.AMARELO_REVISAR,
                    mensagem=(
                        f"Extraído via Visão Multimodal de página escaneada sem texto nativo (pág. {it.pagina_origem})."
                    ),
                    acao_sugerida="Conferência visual rápida dos dígitos diretamente na página 5 do PDF.",
                ),
            )

        # R6: Item sob consulta
        if status_comercial == StatusComercial.SOB_CONSULTA:
            _adicionar_alerta(
                item,
                AlertaAuditoria(
                    regra_id="R6_SOB_CONSULTA",
                    severidade=NivelAlerta.AMARELO_REVISAR,
                    mensagem="Item comercializável sem preço fixo ('sob consulta').",
                    acao_sugerida="Manter ativo no catálogo sem preço e habilitar fluxo de cotação com o fornecedor.",
                ),
            )

        # R7: Cross-check reverso no texto nativo (anti-alucinação)
        if not origem_scan and preco_dec is not None:
            texto_pag = texto_por_pagina.get(it.pagina_origem, "")
            achou = _existe_preco_no_texto(preco_dec, texto_pag)
            item.validado_no_texto_nativo = achou
            if not achou:
                _adicionar_alerta(
                    item,
                    AlertaAuditoria(
                        regra_id="R7_CROSSCHECK_TEXTO",
                        severidade=NivelAlerta.VERMELHO_BLOQUEADO,
                        mensagem=(
                            f"Preço R$ {formatar_brl_str(preco_dec)} não encontrado literalmente no texto nativo da pág. {it.pagina_origem}."
                        ),
                        acao_sugerida="Possível erro de OCR/alucinação. Conferir valor original no PDF antes de aprovar.",
                    ),
                )

        itens_todos.append(item)

    # --- R0b: Unicidade da chave composta ---
    contagem_chaves: dict[str, list[ItemAuditado]] = defaultdict(list)
    for item in itens_todos:
        contagem_chaves[item.chave_unica].append(item)
    for chave, grupo in contagem_chaves.items():
        if len(grupo) > 1:
            for item in grupo:
                _adicionar_alerta(
                    item,
                    AlertaAuditoria(
                        regra_id="R0_CHAVE_DUPLICADA",
                        severidade=NivelAlerta.VERMELHO_BLOQUEADO,
                        mensagem=f"Chave composta duplicada detectada ({chave}).",
                        acao_sugerida="Verificar duplicidade na extração ou desambiguar variação antes de importar.",
                    ),
                )

    # --- R2 / R3 / R4: Aplicação determinística e auditada de Erratas Cross-Page ---
    for errata in raw.erratas:
        alvos = [it for it in itens_todos if _match_errata_item(errata, it)]
        for item in alvos:
            if errata.tipo_correcao == TipoCorrecao.CORRECAO_PRECO and errata.valor_corrigido_raw:
                novo_valor, _ = parse_brl_decimal(errata.valor_corrigido_raw)
                if novo_valor is not None:
                    antigo_txt = (
                        f"R$ {formatar_brl_str(item.preco_impresso)}"
                        if item.preco_impresso is not None
                        else "N/D"
                    )
                    item.preco_vigente = novo_valor
                    item.preco_regular = novo_valor
                    item.preco_com_ipi = quantizar_brl(novo_valor * fator_ipi)
                    nota = f"Errata pág. {errata.pagina_origem}: substituído {antigo_txt} por R$ {formatar_brl_str(novo_valor)}."
                    item.observacoes = f"{item.observacoes} | {nota}".strip(" |")
                    _adicionar_alerta(
                        item,
                        AlertaAuditoria(
                            regra_id="R2_ERRATA_APLICADA",
                            severidade=NivelAlerta.AMARELO_REVISAR,
                            mensagem=(
                                f"Errata cross-page aplicada (pág. {errata.pagina_origem} sobre pág. {item.pagina_origem}): "
                                f"{antigo_txt} -> R$ {formatar_brl_str(novo_valor)}."
                            ),
                            acao_sugerida="Confirmar vigência da errata e aprovar publicação do valor corrigido.",
                        ),
                    )
            elif errata.tipo_correcao == TipoCorrecao.DESCONTINUACAO:
                item.descontinuado_em = errata.data_limite
                nota = f"Sai de linha em {errata.data_limite or 'data informada na errata'}."
                item.observacoes = f"{item.observacoes} | {nota}".strip(" |")
                _adicionar_alerta(
                    item,
                    AlertaAuditoria(
                        regra_id="R4_FIM_DE_LINHA",
                        severidade=NivelAlerta.AMARELO_REVISAR,
                        mensagem=(
                            f"Descontinuação programada (pág. {errata.pagina_origem}): {errata.descricao_original}"
                        ),
                        acao_sugerida=f"Configurar bloqueio automático de novos pedidos a partir de {errata.data_limite or 'data limite'}.",
                    ),
                )
            elif errata.tipo_correcao == TipoCorrecao.REVERSAO_PROMOCAO:
                if errata.valor_corrigido_raw:
                    reg_val, _ = parse_brl_decimal(errata.valor_corrigido_raw)
                    if reg_val is not None:
                        item.preco_regular = reg_val
                if errata.data_limite and not item.vigencia_preco_ate:
                    item.vigencia_preco_ate = errata.data_limite
                nota = f"Promoção até {item.vigencia_preco_ate}; preço regular R$ {formatar_brl_str(item.preco_regular) if item.preco_regular else 'N/D'}."
                if nota not in item.observacoes:
                    item.observacoes = f"{item.observacoes} | {nota}".strip(" |")
                _adicionar_alerta(
                    item,
                    AlertaAuditoria(
                        regra_id="R3_PROMOCAO_TEMPORARIA",
                        severidade=NivelAlerta.AMARELO_REVISAR,
                        mensagem=(
                            f"Reversão de promoção programada (pág. {errata.pagina_origem}): {errata.descricao_original}"
                        ),
                        acao_sugerida=(
                            f"Agendar atualização de preço para R$ {formatar_brl_str(item.preco_regular) if item.preco_regular else 'N/D'} "
                            f"após {item.vigencia_preco_ate or 'data limite'}."
                        ),
                    ),
                )

    # --- R1: Regra Determinística de Monotonicidade de Grades (detecta JAT-02 Grade 2 = 1.389,00) ---
    grupos_grades: dict[tuple[str, str, str], list[tuple[int, ItemAuditado]]] = defaultdict(list)
    for item in itens_todos:
        if item.status_comercial != StatusComercial.ATIVO or item.preco_vigente is None:
            continue
        prefixo_estrutura, ordem = _extrair_chave_grade(item.acabamento_ou_grade)
        if ordem is not None:
            chave_grupo = (item.codigo, normalizar_texto_busca(item.configuracao), prefixo_estrutura)
            grupos_grades[chave_grupo].append((ordem, item))

    for _, lista in grupos_grades.items():
        lista.sort(key=lambda par: par[0])
        ultimo_valido = lista[0][1]
        for i in range(1, len(lista)):
            _, item_cur = lista[i]
            assert ultimo_valido.preco_vigente is not None and item_cur.preco_vigente is not None
            if item_cur.preco_vigente < ultimo_valido.preco_vigente:
                queda_pct = quantizar_brl(
                    ((ultimo_valido.preco_vigente - item_cur.preco_vigente) / ultimo_valido.preco_vigente) * CEM
                )
                prox_info = ""
                if i + 1 < len(lista) and lista[i + 1][1].preco_vigente is not None:
                    prox = lista[i + 1][1]
                    prox_info = f" e abaixo de {prox.acabamento_ou_grade} (R$ {formatar_brl_str(prox.preco_vigente)})"

                _adicionar_alerta(
                    item_cur,
                    AlertaAuditoria(
                        regra_id="R1_MONOTONICIDADE",
                        severidade=NivelAlerta.VERMELHO_BLOQUEADO,
                        mensagem=(
                            f"Anomalia crítica de preço: {item_cur.acabamento_ou_grade} "
                            f"(R$ {formatar_brl_str(item_cur.preco_vigente)}) está {queda_pct}% ABAIXO de "
                            f"{ultimo_valido.acabamento_ou_grade} (R$ {formatar_brl_str(ultimo_valido.preco_vigente)}){prox_info}."
                        ),
                        acao_sugerida=(
                            "BLOQUEAR publicação deste SKU. Valor preservado conforme impresso no PDF; "
                            "possível erro de digitação do fornecedor (ex.: omissão de dígito). "
                            "Confirmar preço oficial por escrito com o fornecedor."
                        ),
                    ),
                )
                # Não atualiza ultimo_valido para evitar falso positivo em cascata na grade seguinte
            else:
                alta_pct = quantizar_brl(
                    ((item_cur.preco_vigente - ultimo_valido.preco_vigente) / ultimo_valido.preco_vigente) * CEM
                )
                if alta_pct > Decimal("120.00"):
                    _adicionar_alerta(
                        item_cur,
                        AlertaAuditoria(
                            regra_id="R1_SALTO_ANOMALO",
                            severidade=NivelAlerta.AMARELO_REVISAR,
                            mensagem=(
                                f"Salto elevado de +{alta_pct}% entre {ultimo_valido.acabamento_ou_grade} "
                                f"e {item_cur.acabamento_ou_grade}."
                            ),
                            acao_sugerida="Conferir se não há dígito excedente no preço impresso.",
                        ),
                    )
                ultimo_valido = item_cur

    # --- Separação: Catálogo Vendável vs Itens Indisponíveis ('—') ---
    itens_vendaveis = [i for i in itens_todos if i.status_comercial != StatusComercial.INDISPONIVEL]
    itens_indisponiveis = [i for i in itens_todos if i.status_comercial == StatusComercial.INDISPONIVEL]

    # --- Fila de Revisão Humana ordenada por severidade (VERMELHO -> AMARELO) ---
    ordem_sev = {
        NivelAlerta.VERMELHO_BLOQUEADO: 0,
        NivelAlerta.AMARELO_REVISAR: 1,
        NivelAlerta.VERDE_OK: 2,
    }
    fila_revisao = sorted(
        [i for i in itens_vendaveis if i.semaforo != NivelAlerta.VERDE_OK],
        key=lambda x: (ordem_sev[x.semaforo], x.pagina_origem, x.codigo, x.variacao_completa),
    )

    # --- Simulador Determinístico COM (+8% sobre Grade 1) + IPI (+5%) ---
    simulador_com: list[LinhaSimuladorCOM] = []
    for item in itens_vendaveis:
        if item.status_comercial != StatusComercial.ATIVO or item.preco_vigente is None:
            continue
        prefixo_est, ordem = _extrair_chave_grade(item.acabamento_ou_grade)
        if ordem == 1:
            preco_com = quantizar_brl(item.preco_vigente * fator_com)
            preco_com_ipi = quantizar_brl(preco_com * fator_ipi)
            eh_estofado = "estofado" in normalizar_texto_busca(item.categoria) or "poltrona" in normalizar_texto_busca(
                item.produto
            )
            obs_com = (
                "Regra pág. 1/3: Grade 1 + 8% (cliente envia +10% de tecido)."
                if eh_estofado
                else f"Cadeira ({item.acabamento_ou_grade}): confirmar se fornecedor aceita COM fora da linha de estofados."
            )
            cfg_com = item.configuracao or (f"Estrutura {prefixo_est.title()}" if prefixo_est else "Única")
            simulador_com.append(
                LinhaSimuladorCOM(
                    codigo=item.codigo,
                    produto=item.produto,
                    categoria=item.categoria,
                    configuracao=cfg_com,
                    medidas_cm=item.medidas_cm,
                    preco_grade_1=item.preco_vigente,
                    preco_com_calculado=preco_com,
                    preco_com_com_ipi=preco_com_ipi,
                    observacao=obs_com,
                )
            )

    metadados = MetadadosExecucao(
        arquivo_pdf=pdf.nome_arquivo,
        sha256_pdf=pdf.sha256,
        total_paginas=pdf.total_paginas,
        paginas_escaneadas=pdf.paginas_escaneadas,
        orientacoes_paginas=pdf.orientacoes_por_pagina,
        modelo_ia=resultado_extracao.modelo,
        usou_cache=resultado_extracao.usou_cache,
        tempo_extracao_segundos=resultado_extracao.tempo_segundos,
        tokens_entrada=resultado_extracao.tokens_entrada,
        tokens_saida=resultado_extracao.tokens_saida,
        custo_estimado_usd=resultado_extracao.custo_estimado_usd,
        total_celulas_extraidas=len(itens_todos),
        total_itens_vendaveis=len(itens_vendaveis),
        total_itens_indisponiveis=len(itens_indisponiveis),
        total_verde_ok=sum(1 for i in itens_vendaveis if i.semaforo == NivelAlerta.VERDE_OK),
        total_amarelo_revisar=sum(1 for i in itens_vendaveis if i.semaforo == NivelAlerta.AMARELO_REVISAR),
        total_vermelho_bloqueado=sum(
            1 for i in itens_vendaveis if i.semaforo == NivelAlerta.VERMELHO_BLOQUEADO
        ),
    )

    return RelatorioAuditoria(
        metadados=metadados,
        condicoes_gerais=raw.condicoes_gerais,
        itens_vendaveis=itens_vendaveis,
        itens_indisponiveis=itens_indisponiveis,
        fila_revisao=fila_revisao,
        simulador_com=simulador_com,
        erratas_processadas=raw.erratas,
    )
