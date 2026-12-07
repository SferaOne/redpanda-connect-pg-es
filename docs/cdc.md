# CDC (Change Data Capture)

Непрерывная синхронизация изменений из PostgreSQL в Elasticsearch через логическую репликацию.

## Когда использовать

- Нужна синхронизация в реальном времени
- Поддержка DELETE, UPDATE, INSERT
- Можно включить `wal_level=logical` в PostgreSQL
- Нужна поддержка нескольких таблиц

## Запуск

```bash
rpk connect run config/connect-cdc.yaml
```

## Требования PostgreSQL

```sql
-- В postgresql.conf:
ALTER SYSTEM SET wal_level = logical;
ALTER SYSTEM SET max_replication_slots = 4;
ALTER SYSTEM SET max_wal_senders = 4;

-- Перезапустите PostgreSQL:
SELECT pg_reload_conf();
```

Права для пользователя:

```sql
GRANT CONNECT ON DATABASE demo TO demo;
GRANT USAGE ON SCHEMA public TO demo;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO demo;
```

## Схема пайплайна

```
PostgreSQL ──postgres_cdc──> [normalize] ──[index|delete]──> Elasticsearch
                              │
                              └── log_event (INFO)
```

## Настройки

### Input (`postgres_cdc`)

| Параметр | Значение | Описание |
|----------|----------|----------|
| `schema` | `public` | Схема для мониторинга |
| `tables` | `[users]` | Таблицы для CDC |
| `stream_snapshot` | `true` | Сначала полный снимок, потом CDC |
| `snapshot_batch_size` | `1000` | Размер батча при снимке |
| `temporary_slot` | `true` | Временный слот (для демо) |
| `slot_name` | `redpanda_connect_users` | Имя слота репликации |
| `include_transaction_markers` | `false` | Не включать маркеры транзакций |
| `auto_replay_nacks` | `true` | Автоповтор при ошибках |
| `checkpoint_limit` | `1024` | Макс. неотчеканпенных записей |

### Pipeline

1. **`normalize`** — извлекает `id`, определяет операцию:
   - `insert`, `update`, `read` → `action: index`
   - `delete` → `action: delete`
   - Добавляет `synced_at`, `source`, `cdc_operation`
2. **`log_event`** — логирование: `op`, `id`

### Output (`elasticsearch_v9`)

| Параметр | Значение | Описание |
|----------|----------|----------|
| `index` | `users` | Имя индекса ES |
| `action` | `${! meta("es_action") }` | `index` или `delete` |
| `id` | `${! meta("id") }` | ID документа |
| `max_in_flight` | `32` | Макс. параллельных запросов |
| `batching.count` | `100` | Размер батча |
| `batching.period` | `500ms` | Период отправки батча |

## Переменные окружения

| Переменная | По умолчанию |
|-----------|-------------|
| `POSTGRES_DSN` | `postgres://demo:demo@localhost:5432/demo?sslmode=disable` |
| `ELASTICSEARCH_URL` | `http://localhost:9200` |

## Production-конфигурация

Файл [`config/connect-service.yaml`](../config/connect-service.yaml) — production-версия CDC:

- **Постоянный слот**: `temporary_slot: false`, `slot_name: redpanda_connect_users`
- **HTTP API**: порт `4195` с debug-эндпоинтами
- **Метрики**: Prometheus на `/metrics`
- **Logger**: формат `logfmt` с таймстампами
- **Больший batch**: 100 записей, 500ms период

```bash
# Production запуск
rpk connect run config/connect-service.yaml
```

## Известные ограничения

- **Требует `wal_level=logical`**: нельзя использовать без настройки PostgreSQL.
- **Не поддерживает DROP/ALTER TABLE**: структура таблицы должна быть стабильной.
- **Только DDL в DML**: изменения схемы требуют остановки пайплайна.
- **Temporary slot**: в демо-режиме слот удаляется при остановке. Для продакшена используйте постоянный слот.
