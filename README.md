# 🧾 AL-FATURAMENTO-SYNC

Pipeline automatizado para organizar os **faturamentos** no Monday.com em uma estrutura de **Access Level**, garantindo que cada liderança visualize apenas os itens dos seus respectivos centros de custo.

---

## 🚀 O que ele faz

- Lê faturamentos da origem (`DDA_Ativo`) e itens dos destinos
- Filtra apenas contratos mapeados para destinos válidos (`dest_key`)
- Compara origem x destino por `id_origem_norm`
- Identifica itens novos para criação
- Enriquece itens novos com campos operacionais e cálculos financeiros
- Monta payload de criação para o board/grupo correto
- Cria itens faltantes nos destinos
- Detecta e remove duplicados (com critério de completude)
- Atualiza `Outras Deducoes` quando houver divergência
- Detecta e remove itens em board errado e itens sem origem
- Gera resumo operacional por ação (`planned/success/error`)
- Gera reconciliação final por destino (`EXPECTED_ROWS`, `ACTUAL_ROWS`, `DELTA`)
- Envia o resumo final para um webhook n8n para fins de observabilidade

---

## 🧩 Access Level (4 de 4 pipelines)

Este pipeline é o **4/4** do projeto de níveis de acesso no Monday.com.

- Prefixo `AL` = **Access Level**
- O projeto completo é composto por 4 pipelines integrados:
  - **AFs Geradas**
  - **Base RH**
  - **Pagamentos Realizados**
  - **Faturamento** ← este repositório

---

## 🧩 Estrutura (resumida)

```bash
al_faturamento/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md
└── src/
    ├── main.py
    ├── config/
    │   └── settings.py
    └── core/
        ├── utils.py
        ├── webhook/
        │   ├── __init__.py
        │   └── send_to_n8n.py
        └── monday/
            ├── execute_monday_query.py
            ├── origin/
            │   ├── fetch_origin_items.py
            │   └── enrich_origin_items.py
            └── destination/
                ├── fetch/
                │   └── fetch_destination_items.py
                ├── payload/
                │   ├── build_missing_ids.py
                │   └── build_create_payload.py
                ├── actions/
                │   ├── create_monday_items.py
                │   ├── update_outras_deducoes.py
                │   ├── duplicates/
                │   │   ├── find_duplicate_items.py
                │   │   └── delete_duplicate_items.py
                │   └── orphans/
                │       ├── find_orphan_items.py
                │       ├── delete_wrong_board_items.py
                │       └── delete_no_origin_items.py
                └── summary/
                    └── build_execution_summary.py
```

---

## ⚙️ Configuração

Crie o arquivo `.env` com as variáveis mínimas:

```env
MONDAY_API_TOKEN=seu_token
MONDAY_BASE_URL=https://api.monday.com/v2
PIPELINE_SHOW_PROGRESS=true
N8N_SUMMARY_WEBHOOK_URL=https://seu-webhook-n8n
```

Variáveis úteis de operação (opcionais):

```env
PIPELINE_LOG_PREFIX=[FATURAMENTO]
MONDAY_MAX_RETRIES=5
MONDAY_REQUEST_TIMEOUT=60
MONDAY_BACKOFF_BASE=1.0
MONDAY_BACKOFF_FACTOR=2.0
MONDAY_BACKOFF_CAP=30.0
MONDAY_JITTER_MIN=0.0
MONDAY_JITTER_MAX=0.5
MONDAY_PAGE_LIMIT=500
MONDAY_ACTION_SLEEP_SECONDS=0.15
MONDAY_CREATE_SLEEP_SECONDS=0.15
N8N_REQUEST_TIMEOUT=60
```

Dry-runs por ação (default: `false`):

```env
PIPELINE_CREATE_DRY_RUN=false
PIPELINE_DELETE_DUPLICATE_DRY_RUN=false
PIPELINE_DELETE_WRONG_BOARD_DRY_RUN=false
PIPELINE_DELETE_NO_ORIGIN_DRY_RUN=false
PIPELINE_UPDATE_DRY_RUN=false
```

> Use sempre `CHAVE=valor` sem aspas e sem espaço após `=`.

---

## 🧪 Execução

### Local
```bash
python -u -m src.main
```

### Docker
```bash
docker compose up --build
```

---

## 🌬️ Airflow (produção)

No código deste módulo, **não há `dag_id` e cron definidos** (isso fica no repositório/ambiente de orquestração).

Template de execução da task:

```bash
docker run --rm \
  --env-file /opt/automations/al_faturamento/.env \
  <imagem-do-pipeline-al-faturamento>:latest
```

> O `.env` utilizado pela task no Airflow precisa conter `N8N_SUMMARY_WEBHOOK_URL`, pois o pipeline valida essa variável no início da execução.

---

## 📊 Saída operacional

O pipeline imprime:

- etapas com `CKPT START` e `CKPT END` (com duração e volume)
- DataFrames de controle por etapa
- auditoria de inconsistências:
  - duplicados
  - board errado
  - sem origem
- resumo final de execução (`df_summary`)
- reconciliação final por destino (`df_reconcile_by_dest`):
  - `DEST_KEY`
  - `EXPECTED_ROWS`
  - `ACTUAL_ROWS`
  - `DELTA`

---

## 📡 Observabilidade

Ao final da execução, o pipeline envia para o webhook n8n o mesmo resumo operacional exibido no Airflow.

O payload enviado contém:

- `pipeline`
- `execution_summary`
- `reconciliation_summary`

Exemplo de estrutura enviada:

```json
{
  "pipeline": "faturamento",
  "execution_summary": [
    {
      "ACTION": "CREATE DESTINATION ITEMS",
      "PLANNED": 8,
      "SUCCESS": 0,
      "ERROR": 8
    }
  ],
  "reconciliation_summary": [
    {
      "DEST_KEY": "ENEVA",
      "EXPECTED_ROWS": 49,
      "ACTUAL_ROWS": 41,
      "DELTA": -8
    }
  ]
}
```

O pipeline não interpreta status, severidade, alerta ou regra de negócio no envio para o n8n.  
Ele apenas transmite os dados finais gerados pelo próprio summary para que o tratamento, roteamento e notificação sejam feitos no fluxo do n8n.

---

## 🧮 Regras de negócio relevantes

- Origem: board `DDA_Ativo` (`BOARD_ORIGEM_ID=1234567890`)
- Destinos mapeados por contrato (`ctt_keywords`):
  - `ENEVA`
  - `FS_BIO_CPT01`
  - `SPTS`
  - `ATP`
  - `FLUIDOS_MAR`
- Enriquecimento calcula campos como:
  - `Pis Valor`, `Cofins Valor`, `Csll Valor`, `Pcc Valor`
  - `Iss Valor`, `Irrf Valor`
  - `Inss Retido`
  - `Valor Material E Equipamento`
  - `Medicao A Emissao`

---

## 🔒 Segurança

- Segredos via `.env` (não versionar)
- A URL do webhook n8n deve ser tratada como segredo e não deve ser versionada
- Execução conteinerizada
- Retry/backoff com jitter para chamadas à API do Monday
- Dry-run por tipo de ação para operações seguras
- Recomenda-se rotação periódica do token da API

---

## 🤝 Autor

**João Carser**  
[github.com/JoaoCarser](https://github.com/JoaoCarser)