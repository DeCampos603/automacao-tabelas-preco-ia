# Automação Inteligente de Tabelas de Preço de Fornecedores

> **Copyright © 2026 Alexandre de Campos. Todos os direitos reservados.**  
> Código e arquitetura disponibilizados sob [Licença Proprietária de Avaliação Técnica](LICENSE).

Pipeline completo de ponta a ponta — da **ingestão de PDFs heterogêneos** à **auditoria financeira determinística**, **persistência relacional versionada (SQLite/PostgreSQL)**, **Cockpit Web de Conferência Humana (*Human-in-the-Loop*)** com visualização lado a lado da página original do PDF, **exportação executiva (Excel 4 abas + CSV ERP)** e **projeto de apresentação em vídeo (Remotion)**.

---

## Arquitetura Completa Implementada (6 Camadas)

> **Princípio Central:** IA lê o que varia de formato · Código determinístico valida dinheiro · Humano decide exceções de risco.

```mermaid
flowchart LR
    A["1. Ingestão PDF\n(SHA-256 + Idempotência)"] --> B["2. Diagnóstico PyMuPDF\n(Orientação + Scan vs Nativo)"]
    B --> C["3. IA Multimodal (Gemini)\n(Visão + Texto + Carry-Over)"]
    C --> D["4. Motor Determinístico\n(Decimal + Regras R0–R7 + Cross-Check)"]
    D --> E["5. Banco Versionado (SQLite)\n(Staging + De-Para SKU + Diff + Vencimentos)"]
    E --> F["5B. Cockpit Web FastAPI\n(Semáforo + Preview PDF + Trilha Aprovação)"]
    F --> G["6. Exportação Final\n(Excel 4 abas + CSV ERP + JSON)"]
```

---

## 11 Armadilhas Reais do PDF de Exemplo Cobertas pelo Sistema

Na auditoria forense de `data/Case_IA_Tabela_de_Precos_Exemplo.pdf` (*Oficina Modelo Móveis — Tabela nº 27*):

1. **Página 5 100% escaneada (`text_chars = 0`, 1241×1754 px)** com 2 layouts distintos (`JUC-01` matriz + `CAL-01` vertical) — detectada automaticamente e lida via Visão Multimodal (`R5_ORIGEM_SCAN`).
2. **Anomalia crítica não corrigida pelo fornecedor (`JAT-02` Grade 2 = `R$ 1.389,00` entre `12.950,00` e `15.210,00`, queda de `-89,3%`)** — valor preservado sem alucinação e **bloqueado** (`R1_MONOTONICIDADE`), evitando prejuízo potencial de ~R\$ 12.500/unidade.
3. **Errata cross-page (`CAM-01` Couro):** pág. 4 corrige pág. 2 (`R$ 7.490,00 → R$ 7.940,00`) — aplicada deterministicamente mantendo o preço impresso original em auditoria (`R2_ERRATA_APLICADA`).
4. **Preço riscado (strikethrough) + Promoção temporária (`ALE-65` Freijó*):** ~~`R$ 1.650,00`~~ `R$ 1.390,00` até `31/01/2027` — detectado visualmente com alerta automático de reversão (`R3_PROMOCAO_TEMPORARIA` + monitor de vencimentos).
5. **Descontinuação programada + Preço sem centavos (`QUA-45` Travertino):** `R$ 2.350` sai de linha em `31/03/2027` (`R4_FIM_DE_LINHA` + parser monetário BR flexível em `Decimal`).
6. **Quebra de produto entre páginas:** `IPE-03` e `IPE-04` (pág. 3) herdam *Sofá Ipê* da pág. 2 via *carry-over* de contexto.
7. **Orientação mista no mesmo arquivo:** Retrato (págs. 1, 4, 5) e Paisagem (págs. 2, 3).
8. **3 paradigmas de layout:** tabelas matriciais (págs. 2–3), cards em 2 colunas com *dot leaders* (pág. 4) e scan misto (pág. 5).
9. **Semântica distinta de `—` vs `sob consulta`:** 2 itens `INDISPONIVEL` (`CAM-01 G4`, `JUC-01 G4`) isolados em auditoria; 2 itens `SOB_CONSULTA` (`IPE-01 Couro`, `ARD-160 Laca colorida`) preservados sem virar zero.
10. **Código do fornecedor não é chave única:** chave composta canônica `(codigo, variacao_normalizada)` + tabela persistente de **De-Para de SKUs** (`depara_sku`).
11. **Regras globais (pág. 1):** vigência futura (`04/01/2027`), IPI 5% à parte e COM = Grade 1 + 8% calculados em `Decimal` e fórmulas Excel vivas.

### Resultado Medido ao Vivo (Tabela nº 27)
- **104 / 104 células lidas (100%)** → **102 vendáveis** + **2 indisponíveis** auditados.
- **90 Verde (`88,2%` liberados automaticamente)** · **11 Amarelo (revisão rápida)** · **1 Vermelho (`JAT-02` bloqueado)**.
- **43,25 s** de leitura ao vivo no `gemini-3.5-flash-lite` (~US\$ 0,0095 / ~R\$ 0,05 por PDF) com cache por hash SHA-256.
- **13 / 13 testes automatizados (`pytest`) passando**, validando parser BR, regras determinísticas, banco versionado, diff entre edições (`v26 vs v27`), alertas de vencimento e API do Cockpit Web.

---

## Estrutura do Repositório

```text
├── .github/workflows/ci.yml   # CI GitHub Actions rodando pytest automaticamente
├── LICENSE                    # Direito Autoral — All Rights Reserved (Licença de Avaliação)
├── data/
│   └── Case_IA_Tabela_de_Precos_Exemplo.pdf
├── src/
│   ├── schemas.py             # Contratos Pydantic (Extração Bruta + Auditoria)
│   ├── pdf_loader.py          # PyMuPDF: SHA-256, orientação, scan vs nativo, imagens
│   ├── extractor.py           # Gemini Multimodal paginado com carry-over + cache SHA-256
│   ├── auditor.py             # Motor determinístico em Decimal (Regras R0..R7 + cross-check)
│   ├── database.py            # Banco SQLite versionado (lotes, revisão, De-Para SKU, diff, vencimentos)
│   ├── app_revisao.py         # Cockpit Web FastAPI (semáforo + preview da pág. do PDF + aprovação)
│   ├── exporter.py            # Excel executivo (4 abas + fórmulas), CSV ERP e JSON auditado
│   └── main.py                # CLI ponta a ponta (--force, --serve)
├── tests/
│   └── test_pipeline.py       # 13 testes automatizados (unitários, integração e API FastAPI)
├── outputs/
│   ├── tabela_precos_oficina_modelo_v27.xlsx
│   ├── tabela_precos_oficina_modelo_v27.csv
│   ├── extracao_auditada.json
│   └── catalogo_precos.db
├── apresentacao/
│   ├── Apresentacao_Video_Novo_Ambiente_ate10MB.mp4  # Vídeo Motion Graphics Full HD (7,03 MB)
│   ├── Apresentacao_Video_Novo_Ambiente.srt          # Legendas sincronizadas
│   ├── apresentacao_case_novo_ambiente.html          # Deck executivo de 10 slides (exportável PDF)
│   ├── roteiro_video_comercial.md
│   └── resumo_entrega_formulario.md
└── video-remotion/            # Projeto Remotion (React + TypeScript + spring()) do vídeo comercial
```

---

## Como Executar

### 1. Instalar dependências e configurar credencial
```bash
pip install -r requirements.txt
cp .env.example .env
# Preencha GEMINI_API_KEY no arquivo .env
```

### 2. Executar o pipeline completo (PDF → IA → Auditoria → SQLite → Excel/CSV)
```bash
python -m src.main
# Ignorar cache SHA-256 e chamar a API novamente:
python -m src.main --force
```

### 3. Abrir o Cockpit Web de Conferência Humana (com preview do PDF lado a lado)
```bash
python -m src.app_revisao
# ou rode o pipeline e já suba o Cockpit na sequência:
python -m src.main --serve
# Acesse: http://127.0.0.1:8000
```

### 4. Executar a suíte de testes automatizados
```bash
pytest -v
```

---

## Direito Autoral e Propriedade Intelectual

Copyright © 2026 **Alexandre de Campos** (`Alexandrecbjunior@gmail.com`). Todos os direitos reservados.  
O uso, cópia, redistribuição ou utilização comercial/produtiva sem autorização prévia por escrito é expressamente proibido. Consulte o arquivo [LICENSE](LICENSE).
