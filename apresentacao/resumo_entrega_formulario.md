# Resumo para Preenchimento do Formulário de Entrega

> Copie e cole os blocos abaixo diretamente no formulário do teste, ajustando apenas o link final do seu repositório GitHub.

---

## 1. Resumo da Solução (Discovery + Arquitetura + Protótipo)

A solução parte de um **discovery estruturado com 5 stakeholders** (Operador de Cadastro, Compras/Comercial, Vendas/Orçamentistas, TI/ERP e Fiscal/Financeiro) e **6 métricas de linha de base** (tempo por tabela, lead time até publicação, taxa de erro de preço, *Straight-Through Processing*, complexidade da carteira e custo por tabela), priorizando a implantação pela Curva ABC de fornecedores (80/20).

No desenho técnico, separamos estritamente três papéis para eliminar alucinação financeira:
1. **IA Multimodal (Visão + Texto Nativo com Schema Estrito):** absorve a variabilidade de layout — tabelas matriciais em paisagem, cards em 2 colunas, páginas escaneadas sem camada de texto (pág. 5), preços tachados/promocionais (pág. 4), herança entre páginas (`IPE-03/04`) e captura de condições gerais/erratas.
2. **Motor Determinístico em Python (`Decimal` + Regras R0–R7):** valida e calcula tudo o que envolve dinheiro sem depender de LLM — parsing monetário brasileiro (inclusive preços sem centavos como `R$ 2.350`), regra de monotonicidade entre grades (bloqueando `JAT-02 Grade 2 = R$ 1.389,00` sem inventar correção), aplicação auditada da errata cross-page (`CAM-01 Couro: R$ 7.490,00 -> R$ 7.940,00`), registro de reversão de promoção (`ALE-65` após `31/01/2027`) e descontinuação (`QUA-45` em `31/03/2027`), *cross-check* reverso de cada preço no texto nativo do PDF e cálculo exato de COM (+8%) e IPI (+5%).
3. **Conferência Humana por Exceção (Human-in-the-Loop):** em vez de digitar e conferir 104 células manualmente, o operador recebe uma fila priorizada por semáforo (Vermelho = bloqueado; Amarelo = revisão rápida; Verde = liberado automaticamente).

---

## 2. Resumo das Ferramentas Utilizadas

- **Python 3**: linguagem principal pela maturidade em automação de dados, tipagem e testabilidade.
- **PyMuPDF (`pymupdf`)**: diagnóstico binário do PDF (hash SHA-256 para idempotência/cache, detecção de orientação mista Retrato/Paisagem, identificação automática de páginas escaneadas com zero texto nativo e renderização PNG em alta resolução).
- **Google Gemini Multimodal (`google-genai`)**: modelo de visão + texto com *Structured Outputs* (`temperature=0`), dispensando a manutenção de múltiplos OCRs/templates por fornecedor e permitindo enxergar elementos visuais como preços riscados e páginas escaneadas.
- **Pydantic v2**: contratos estritos de entrada/saída entre a camada de IA e o motor determinístico de auditoria.
- **`decimal.Decimal` (stdlib Python)**: cálculos monetários e percentuais sem erro de ponto flutuante.
- **`openpyxl` e `csv`**: geração da planilha Excel executiva com 4 abas (`Catalogo_Normalizado`, `Fila_Revisao_Humana`, `Simulador_COM_e_IPI` com fórmulas nativas e `Condicoes_e_Auditoria`), além de CSV UTF-8 pronto para ERP.
- **`pytest`**: suíte de testes automatizados garantindo cobertura das 104 células e validação das 11 armadilhas mapeadas no PDF de exemplo.
- **HTML/CSS Editorial (exportável em PDF)**: apresentação executiva limpa de 10 slides.

---

## 3. Checklist dos Arquivos para Anexar / Enviar no Link

- [ ] **Planilha gerada pelo protótipo:** `outputs/tabela_precos_oficina_modelo_v27.xlsx`
- [ ] **Apresentação em Vídeo (comercial / executiva):** `apresentacao/Apresentacao_Video_Novo_Ambiente.mp4` (acompanha legendas em `apresentacao/Apresentacao_Video_Novo_Ambiente.srt` e roteiro em `apresentacao/roteiro_video_comercial.md`).
- [ ] **Apresentação em Slides (PDF opcional/complementar):** abra `apresentacao/apresentacao_case_novo_ambiente.html` no navegador → clique em **"Exportar PDF (Ctrl+P)"** (Paisagem, sem margens, gráficos de fundo ativados) e salve como `Apresentacao_Case_Novo_Ambiente.pdf`.
- [ ] **Link do código / repositório:** suba a pasta `case-novo-ambiente/` para um repositório público/compartilhado no GitHub (o `.gitignore` já protege `.env`, caches e temporários de build).
- [ ] **Resumo das ferramentas:** cole a Seção 2 acima no campo do formulário.
