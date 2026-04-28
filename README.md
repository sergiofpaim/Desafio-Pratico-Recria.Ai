# Mini-API Resiliente de Eventos

API em FastAPI para recebimento de eventos com idempotência, processamento assíncrono e retry com backoff.

## Stack

- Python 3.11+
- FastAPI
- Pydantic
- SQLAlchemy ORM
- PostgreSQL (docker-compose)
- Pytest

## Como rodar **com** Docker Compose

1. Suba API + PostgreSQL:

```bash
docker compose up --build -d
```

2. Acesse:

- Swagger: `http://localhost:8000/docs`

## Como rodar testes

```bash
pytest -q
```

## Verificação de tipos (mypy)

```bash
mypy app
```

## Endpoints

### POST `/events`

Payload:

```json
{
  "event_id": "string",
  "payload": { "any": "json" }
}
```

Comportamento:

- Persiste evento com status inicial `pending`.
- Garante idempotência por `event_id` único.
- Se duplicado, retorna o evento já existente sem novo processamento.
- Dispara processamento assíncrono com retry.

### GET `/events/status?limit=10&offset=0`

Retorna lista paginada de eventos com:

- `event_id`
- `status` (`pending`, `processed`, `failed`)
- `retries`
- `created_at`

## Decisões de arquitetura

- **Idempotência em duas camadas**: validação de existência + constraint `UNIQUE` no banco para segurança concorrente.
- **Separação por responsabilidade (arquitetura em camadas)**:
  - `controller/routes.py`: transporte HTTP
  - `dtos/event_dto.py`: contratos de entrada/saída (DTOs)
  - `services/event_service.py`: regras de negócio
  - `models/event.py`: persistência
  - `infra/database.py`: conexão e sessão de banco
- **Dependency injection**: sessão de banco injetada via `Depends(get_db)`.
- **Logs estruturados**: logs em JSON com campos padronizados (`timestamp`, `level`, `logger`, `message`) e metadados de evento.
- **Processamento resiliente**:
  - Simulação de falha
  - Delay de processamento
  - Até 3 tentativas com backoff incremental
  - Estado final `processed` ou `failed`

## O que foi simplificado

- **Sem migrations (Alembic):** o schema é criado no startup via `Base.metadata.create_all` para simplificar setup e reduzir complexidade operacional nesta entrega.
- **Retry local por processo:** a estratégia atual atende ao requisito funcional, mas em produção real poderia evoluir para fila persistente e workers dedicados.
- **Sem itens fora de escopo do desafio:** autenticação, deploy em cloud, CI/CD e frontend não foram implementados por decisão explícita de escopo.

---

# OPCIONAL

### Rodando sem Docker para a API

1. Mantenha o PostgreSQL ativo no compose:

```bash
docker compose up -d postgres
```

2. Crie e ative um ambiente virtual:

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows PowerShell
```

3. Instale as dependências:

```bash
pip install -r requirements.txt
```

4. Configure variáveis de ambiente:

```bash
cp .env.example .env  # Linux/macOS
# copy .env.example .env  # Windows PowerShell
```

5. Rode a API localmente:

```bash
uvicorn app.main:app --reload
```
