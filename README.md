# Redpanda Connect: PostgreSQL → Elasticsearch (web-сервис)

Декларативный пайплайн, который работает как **долгоживущий web-сервис**:

1. **При старте** — переливает существующие данные (snapshot / дельта).
2. **Далее** — синхронизирует новые и изменённые строки по мере их появления в таблице.

## Два режима

| Режим | Файл | Как ловит изменения | Требования |
|-------|------|---------------------|------------|
| **CDC (рекомендуется)** | `config/connect-service.yaml` | Logical replication (WAL) | `wal_level=logical`, слот репликации |
| **Polling** | `config/connect-polling.yaml` | Периодический `SELECT … WHERE updated_at > ?` | Колонка `updated_at` + checkpoint |

## Что меняется по сравнению с «одноразовым» batch

| Аспект | Batch (`connect.yaml`) | Web-сервис (CDC / poll) |
|--------|------------------------|-------------------------|
| Жизненный цикл | Прочитал таблицу → завершился | Работает постоянно (`restart: unless-stopped`) |
| Начальная загрузка | Весь `SELECT *` | Snapshot через CDC **или** дельта по checkpoint |
| Новые данные | Нужен повторный запуск | Автоматически (WAL / polling) |
| DELETE/UPDATE | Не видны | CDC: полная семантика; Poll: только INSERT/UPDATE |
| HTTP API | Опционально | Всегда: `/ping`, `/ready`, `/metrics`, `/stats` |
| Checkpoint | Нет | CDC: replication slot; Poll: file/Redis cache |
| Рестарт | Полный resync | CDC продолжает с LSN; Poll — с `last_synced_at` |

## Архитектура CDC-сервиса

```
┌─────────────┐   snapshot + WAL    ┌──────────────────┐   index/delete   ┌──────────────┐
│  PostgreSQL │ ──────────────────► │ Redpanda Connect │ ───────────────► │ Elasticsearch│
│  (logical)  │                     │  :4195 (HTTP)    │                  │   index:users│
└─────────────┘                     └──────────────────┘                  └──────────────┘
        ▲                                    │
        │ INSERT/UPDATE/DELETE               │ GET /metrics
        │                                    │ GET /ready
```

При `stream_snapshot: true`:

1. Создаётся (или переиспользуется) replication slot.
2. Делается consistent snapshot → все текущие строки уходят как события `operation=read`.
3. Слот «догоняет» WAL → каждое изменение становится событием `insert` / `update` / `delete`.
4. Процессор выставляет `meta.es_action` → ES делает `index` или `delete`.

## Быстрый старт

```bash
# Инфраструктура (Postgres уже с wal_level=logical)
docker compose up -d postgres elasticsearch

# CDC-сервис
docker compose --profile service up -d
# логи: docker compose logs -f connect

# Проверка
curl -s http://localhost:4195/ready
curl -s 'http://localhost:9200/users/_search?pretty&size=5'

# Добавить строку в Postgres и увидеть её в ES через секунды
docker compose exec postgres psql -U demo -d demo -c \
  "INSERT INTO users (email, full_name) VALUES ('frank@example.com', 'Frank Novikov');"
```

Polling-вариант:

```bash
docker compose --profile poll up -d
# порт 4196
```

## Локальный Go-раннер

```bash
go mod tidy && make build
make run-service   # CDC
# или
make run-poll      # polling
```

## HTTP-эндпоинты сервиса

| URL | Назначение |
|-----|------------|
| `GET /ping` | Liveness |
| `GET /ready` | Readiness (input/output подключены) |
| `GET /metrics` | Prometheus-метрики |
| `GET /stats` | JSON-статистика пайплайна |
| `GET /config` | Текущий конфиг (debug) |

Можно повесить перед Connect reverse-proxy (nginx/traefik) с auth, TLS, rate-limit — сам Connect остаётся декларативным.

## Конфигурация

| Переменная | По умолчанию | Описание |
|------------|--------------|----------|
| `POSTGRES_DSN` | `postgres://demo:demo@localhost:5432/demo?sslmode=disable` | DSN |
| `ELASTICSEARCH_URL` | `http://localhost:9200` | ES URL |
| `POLL_INTERVAL` | `10s` | Интервал polling |
| `CHECKPOINT_DIR` | `./data/checkpoints` | Каталог checkpoint (poll) |

## Когда что выбирать

- **CDC** — продакшен, нужны DELETE, минимальная задержка, нет лишней нагрузки на Postgres.
- **Polling** — быстрый прототип, managed Postgres без logical replication, допустима задержка 5–60 с.

## Расширение

- Несколько таблиц: перечислите в `tables: [users, orders, …]`.
- Upsert вместо index: `action: upsert` + mapping под partial update.
- Dead-letter: `fallback` output + отдельный индекс/топик для ошибок.
- Горизонтальное масштабирование: один CDC-слот = один consumer; для шардирования — несколько слотов/таблиц или Kafka в середине.

## Файлы проекта

```
config/
  connect.yaml           # старый one-shot batch
  connect-cdc.yaml       # упрощённый CDC
  connect-service.yaml   # ★ production CDC web-service
  connect-polling.yaml   # ★ polling web-service
sql/init.sql             # users + updated_at trigger
docker-compose.yml       # profiles: service | poll
cmd/connect/main.go      # Go CLI runner
```
