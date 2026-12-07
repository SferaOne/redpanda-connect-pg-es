# Batch Snapshot

Пайплайн читает все строки из таблицы PostgreSQL один раз при старте и загружает их в Elasticsearch.

## Когда использовать

- Первоначальная загрузка данных
- Периодическое полное обновление
- Таблицы без поля `updated_at`
- Нет возможности включить логическую репликацию

## Запуск

```bash
rpk connect run config/connect.yaml
```

## Схема пайплайна

```
PostgreSQL ──sql_select──> [normalize] ──index──> Elasticsearch
                              │
                              └── log_row (DEBUG)
```

## Настройки

### Input (`sql_select`)

| Параметр | Значение | Описание |
|----------|----------|----------|
| `driver` | `postgres` | Драйвер СУБД |
| `table` | `users` | Имя таблицы |
| `columns` | `id, email, full_name, created_at, status` | Читаемые колонки |
| `auto_replay_nacks` | `true` | Автоматический повтор при ошибках |

### Pipeline

- **`enrich`** — добавляет метаданные `id`, `synced_at`, `source`
- **`log_row`** — логирование каждой строки

### Output (`elasticsearch_v8`)

| Параметр | Значение | Описание |
|----------|----------|----------|
| `index` | `users` | Имя индекса ES |
| `action` | `index` | Всегда создаёт/обновляет документ |
| `id` | `${! meta("id") }` | ID документа берётся из поля `id` |
| `max_in_flight` | `16` | Макс. параллельных запросов |
| `batching.count` | `50` | Размер батча |
| `batching.period` | `1s` | Период отправки батча |

## Фильтрация строк

Раскомментируйте параметры в конфиге для фильтрации:

```yaml
columns:
  - id
  - email
  - full_name
  - created_at
  - status
where: status = ?
args_mapping: '["active"]'
```

## Переменные окружения

| Переменная | По умолчанию |
|-----------|-------------|
| `POSTGRES_DSN` | `postgres://postgres:postgres@172.18.0.1:7678/policy_v3?sslmode=disable` |
| `ELASTICSEARCH_URL` | `http://172.17.0.1:9200` |

## Известные ограничения

- **Elasticsearch v8**: используется клиент `elasticsearch_v8`. Клиент `v9` несовместим с ES 8.x (отклоняет заголовок `compatible-with=9`).
