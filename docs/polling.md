# Polling по `updated_at`

Периодическое чтение дельты (строк, изменившихся после последнего запуска) через поле `updated_at`.

## Когда использовать

- Таблица имеет колонку `updated_at`
- Нельзя включить логическую репликацию
- Допустима задержка в несколько секунд
- Не нужна поддержка DELETE (только INSERT/UPDATE)

## Запуск

```bash
rpk connect run config/connect-polling.yaml
```

## Схема пайплайна

```
Generate (timer) ──load_checkpoint──> [fetch_delta] ──unarchive──> [enrich] ──index──> Elasticsearch
                                                    │
                                                    └── save_checkpoint
```

## Настройки

### Cache (`sync_checkpoint`)

Checkpoint хранится в файловой системе:

```yaml
cache_resources:
  - label: sync_checkpoint
    file:
      directory: ${CHECKPOINT_DIR:./data/checkpoints}
```

Ключ: `last_synced_at`

### Input (`generate`)

Генерирует пустые сообщения каждые `POLL_INTERVAL` секунд:

| Параметр | Значение | Описание |
|----------|----------|----------|
| `interval` | `${POLL_INTERVAL:10s}` | Период опроса |
| `count` | `0` | `0` = бесконечно |

### Pipeline

1. **`load_checkpoint`** — загружает последний `last_synced_at` из кэша. По умолчанию — `1970-01-01T00:00:00Z`.
2. **`first_run_default`** — если checkpoint не найден, устанавливает начальную дату.
3. **`fetch_delta`** — читает строки с `updated_at > last_synced_at`.
4. **`unarchive_rows`** — разворачивает JSON-массив строк в отдельные сообщения.
5. **`enrich`** — добавляет метаданные `id`, `synced_at`, `source`.
6. **`log_row`** — логирование каждой строки (уровень DEBUG).
7. **`save_checkpoint`** — обновляет `last_synced_at` на основе `updated_at` последней прочитанной строки.

### Output (`elasticsearch_v8`)

| Параметр | Значение | Описание |
|----------|----------|----------|
| `index` | `users` | Имя индекса ES |
| `action` | `index` | Всегда создаёт/обновляет документ |
| `id` | `${! meta("id") }` | ID документа |
| `max_in_flight` | `16` | Макс. параллельных запросов |
| `batching.count` | `50` | Размер батча |
| `batching.period` | `1s` | Период отправки батча |

## Переменные окружения

| Переменная | По умолчанию |
|-----------|-------------|
| `POSTGRES_DSN` | `postgres://postgres:postgres@172.18.0.1:7678/policy_v3?sslmode=disable` |
| `ELASTICSEARCH_URL` | `http://172.17.0.1:9200` |
| `POLL_INTERVAL` | `10s` |
| `CHECKPOINT_DIR` | `./data/checkpoints` |

## Известные ограничения

- **Не поддерживает DELETE**: при удалении строки её изменения не попадут в `updated_at`.
- **Требует `updated_at`**: таблица должна иметь колонку `updated_at` с корректными значениями.
- **Single checkpoint**: один ключ `last_synced_at` для всей таблицы. Для нескольких таблиц нужен отдельный кэш или ключ.
