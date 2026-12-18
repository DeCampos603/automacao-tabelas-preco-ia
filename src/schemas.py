# Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
# Licensed exclusively for technical evaluation. See LICENSE for details.

"""Contratos de dados (Pydantic) para extração bruta e auditoria determinística."""

from __future__ import annotations

from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class StatusExtraido(str, Enum):
    PRECO_NUMERICO = "PRECO_NUMERICO"
    SOB_CONSULTA = "SOB_CONSULTA"
    INDISPONIVEL = "INDISPONIVEL"


class TipoCorrecao(str, Enum):
    CORRECAO_PRECO = "CORRECAO_PRECO"
    DESCONTINUACAO = "DESCONTINUACAO"
    REVERSAO_PROMOCAO = "REVERSAO_PROMOCAO"
    OUTRO = "OUTRO"


class NivelAlerta(str, Enum):
    VERDE_OK = "VERDE_OK"
    AMARELO_REVISAR = "AMARELO_REVISAR"
    VERMELHO_BLOQUEADO = "VERMELHO_BLOQUEADO"


class StatusComercial(str, Enum):
    ATIVO = "ATIVO"
    SOB_CONSULTA = "SOB_CONSULTA"
    INDISPONIVEL = "INDISPONIVEL"


# --- Camada 1: Schema estrito retornado pelo modelo multimodal (IA) ---


class GradeTecido(BaseModel):
    grade: str = Field(..., description="Nome da grade, ex.: 'Grade 1', 'Couro'.")
    descricao: str = Field(..., description="Composição/tecido da grade, ex.: 'Linho misto e algodão'.")


class RawCondicoesGerais(BaseModel):
    fornecedor: str = Field(..., description="Nome do fornecedor no cabeçalho.")
    numero_tabela: str = Field(..., description="Número ou identificador da tabela, ex.: '27'.")
    substitui_tabela: Optional[str] = Field(None, description="Tabela anterior substituída, ex.: '26'.")
    vigencia_inicio: Optional[str] = Field(None, description="Data de início de vigência no formato YYYY-MM-DD.")
    moeda: str = Field("BRL", description="Código da moeda, ex.: 'BRL'.")
    ipi_percentual: Optional[str] = Field(None, description="Percentual de IPI informado, ex.: '5'.")
    preco_inclui_ipi: bool = Field(False, description="True se os preços já incluem IPI.")
    regra_frete: Optional[str] = Field(None, description="Condição de entrega/frete.")
    prazo_producao: Optional[str] = Field(None, description="Prazo de produção informado.")
    condicao_pagamento: Optional[str] = Field(None, description="Regras de sinal, saldo e parcelamento.")
    desconto_avista_percentual: Optional[str] = Field(None, description="Percentual de desconto à vista, ex.: '3'.")
    regra_com_descricao: Optional[str] = Field(None, description="Regra para tecido do cliente (COM).")
    com_acrescimo_percentual: Optional[str] = Field(None, description="Acréscimo percentual do COM sobre Grade 1, ex.: '8'.")
    variacao_medidas: Optional[str] = Field(None, description="Tolerância dimensional informada.")
    observacoes_gerais: list[str] = Field(default_factory=list, description="Demais condições ou rodapés globais.")
    grades_tecido: list[GradeTecido] = Field(default_factory=list, description="Tabela de grades de tecido.")


class RawItemExtraido(BaseModel):
    codigo: str = Field(..., description="Código do produto do fornecedor, ex.: 'JAT-01', 'SAL-01'.")
    produto: str = Field(
        ...,
        description="Nome do produto herdado quando a célula estiver vazia (inclusive entre páginas), ex.: 'Sofá Ipê'.",
    )
    categoria: str = Field(..., description="Seção/categoria do catálogo, ex.: 'Estofados', 'Mesas, cadeiras e aparadores', 'Lançamentos 2027'.")
    configuracao: Optional[str] = Field(
        None,
        description="Configuração/modelo da linha, ex.: '2 lugares', 'Módulo chaise', 'Assento a 65 cm (balcão)', '180 × 90 × 76 cm'. Deixe vazio se for 'Única'.",
    )
    acabamento_ou_grade: str = Field(
        ...,
        description="Variação de revestimento/acabamento/grade, ex.: 'Grade 1', 'Couro', 'Freijó', 'Freijó, tecido Grade 1', 'Mármore branco'.",
    )
    medidas_cm: Optional[str] = Field(None, description="Medidas em cm, ex.: '180 × 95 × 80' ou 'Ø 45 × 55'.")
    preco_raw: str = Field(
        ...,
        description="Texto EXATO do preço impresso para esta variação (NÃO corrija erros aparentes), ex.: '9.870,00', '1.389,00', '2.350', '1.390,00', 'sob consulta', '—'.",
    )
    preco_riscado_raw: Optional[str] = Field(
        None,
        description="Se houver um preço tachado/riscado ao lado do preço vigente (promoção), transcreva o valor tachado exato, ex.: '1.650,00'.",
    )
    eh_promocao: bool = Field(False, description="True se o item estiver em promoção ou com preço riscado.")
    promocao_valida_ate: Optional[str] = Field(None, description="Data limite da promoção no formato YYYY-MM-DD, se informada.")
    status_extraido: StatusExtraido = Field(..., description="Classificação da célula de preço.")
    pagina_origem: int = Field(..., description="Número da página (1-based) de onde o preço foi extraído.")
    observacao_item: Optional[str] = Field(None, description="Notas específicas do produto/linha, ex.: 'Molas ensacadas; pés em madeira'.")


class RawErrata(BaseModel):
    codigo_produto: str = Field(..., description="Código afetado pela correção/aviso, ex.: 'CAM-01', 'QUA-45', 'ALE-65'.")
    produto_nome: str = Field(..., description="Nome do produto mencionado na errata.")
    variacao_alvo: str = Field(..., description="Acabamento/grade afetado, ex.: 'Couro', 'Travertino', 'Freijó'.")
    tipo_correcao: TipoCorrecao = Field(..., description="Natureza da correção ou aviso.")
    valor_corrigido_raw: Optional[str] = Field(None, description="Novo preço ou preço após fim da promoção, ex.: '7.940,00' ou '1.650,00'.")
    data_limite: Optional[str] = Field(None, description="Data limite de validade ou descontinuação no formato YYYY-MM-DD.")
    descricao_original: str = Field(..., description="Texto integral da correção conforme impresso no PDF.")
    pagina_origem: int = Field(..., description="Página onde consta a errata (1-based).")


class RawExtracaoPagina(BaseModel):
    itens: list[RawItemExtraido] = Field(default_factory=list)
    erratas: list[RawErrata] = Field(default_factory=list)
    ultimo_produto_pagina: Optional[str] = Field(
        None,
        description="Nome do último produto listado no rodapé desta página (para carry-over se a tabela continuar na próxima página).",
    )
    ultima_categoria_pagina: Optional[str] = Field(
        None,
        description="Nome da última categoria/seção ativa no fim desta página.",
    )


class RawExtracaoDocumento(BaseModel):
    condicoes_gerais: RawCondicoesGerais
    itens: list[RawItemExtraido]
    erratas: list[RawErrata] = Field(default_factory=list)


# --- Camada 2: Contratos auditados e determinísticos ---


class AlertaAuditoria(BaseModel):
    regra_id: str
    severidade: NivelAlerta
    mensagem: str
    acao_sugerida: str


class ItemAuditado(BaseModel):
    chave_unica: str
    codigo: str
    produto: str
    categoria: str
    configuracao: str = ""
    acabamento_ou_grade: str
    variacao_completa: str
    medidas_cm: str = ""
    status_comercial: StatusComercial
    preco_impresso: Optional[Decimal] = None
    preco_vigente: Optional[Decimal] = None
    preco_regular: Optional[Decimal] = None
    preco_com_ipi: Optional[Decimal] = None
    vigencia_preco_ate: Optional[str] = None
    descontinuado_em: Optional[str] = None
    pagina_origem: int
    origem_scan: bool = False
    validado_no_texto_nativo: Optional[bool] = None
    semaforo: NivelAlerta = NivelAlerta.VERDE_OK
    alertas: list[AlertaAuditoria] = Field(default_factory=list)
    observacoes: str = ""


class LinhaSimuladorCOM(BaseModel):
    codigo: str
    produto: str
    categoria: str
    configuracao: str
    medidas_cm: str
    preco_grade_1: Decimal
    preco_com_calculado: Decimal
    preco_com_com_ipi: Decimal
    observacao: str = ""


class MetadadosExecucao(BaseModel):
    arquivo_pdf: str
    sha256_pdf: str
    total_paginas: int
    paginas_escaneadas: list[int]
    orientacoes_paginas: dict[str, str]
    modelo_ia: str
    usou_cache: bool
    tempo_extracao_segundos: float
    tokens_entrada: int = 0
    tokens_saida: int = 0
    custo_estimado_usd: float = 0.0
    total_celulas_extraidas: int = 0
    total_itens_vendaveis: int = 0
    total_itens_indisponiveis: int = 0
    total_verde_ok: int = 0
    total_amarelo_revisar: int = 0
    total_vermelho_bloqueado: int = 0


class RelatorioAuditoria(BaseModel):
    metadados: MetadadosExecucao
    condicoes_gerais: RawCondicoesGerais
    itens_vendaveis: list[ItemAuditado]
    itens_indisponiveis: list[ItemAuditado]
    fila_revisao: list[ItemAuditado]
    simulador_com: list[LinhaSimuladorCOM]
    erratas_processadas: list[RawErrata]
