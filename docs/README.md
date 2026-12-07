# Redpanda Connect: PostgreSQL → Elasticsearch

> Интеграция PostgreSQL и Elasticsearch через Redpanda Connect с тремя стратегиями синхронизации: batch snapshot, polling и CDC.

## Обзор

Проект демонстрирует три подхода к переносу данных из PostgreSQL в Elasticsearch:

| Подход | Конфигурация | Задержка | Требования |
|--------|-------------|----------|------------|
| **Batch Snapshot** | `config/connect.yaml` | Пакетная, при запуске | Доступ к БД |
| **Polling** | `config/connect-polling.yaml` | Периодическая (каждые N сек) | Доступ к БД, поле `updated_at` |
| **CDC** | `config/connect-cdc.yaml` | Реальное время | `wal_level=logical`, права REPLICATION |

## Быстрый старт

```bash
# 1. Настройте переменные окружения
export POSTGRES_DSN="postgres://user:pass@host:5432/db"
export ELASTICSEARCH_URL="http://localhost:9200"

# 2. Инициализируйте схему в PostgreSQL
psql "$POSTGRES_DSN" -f sql/init.sql

# 3. Запустите одну из конфигураций
rpk connect run config/connect.yaml          # Batch Snapshot
rpk connect run config/connect-polling.yaml   # Polling
rpk connect run config/connect-cdc.yaml       # CDC
```

## Конфигурации

- [connect.yaml](connect.md) — Batch Snapshot
- [connect-polling.yaml](polling.md) — Polling по `updated_at`
- [connect-cdc.yaml](cdc.md) — CDC через логическую репликацию

## Структура проекта

```
├── cmd/connect/main.go       # Go-раннер (заготовка)
├── config/                   # Конфигурации Redpanda Connect
│   ├── connect.yaml          # Batch Snapshot
│   ├── connect-polling.yaml  # Polling
│   ├── connect-cdc.yaml      # CDC
│   └── connect-service.yaml  # Production CDC
├── sql/init.sql              # Инициализация схемы PostgreSQL
├── scripts/seed_users.py     # Генерация тестовых данных
├── docker-compose.yml        # Docker-окружение
└── Makefile                  # Команды для запуска
```

## Переменные окружения

| Переменная | По умолчанию | Описание |
|-----------|-------------|----------|
| `POSTGRES_DSN` | `postgres://postgres:postgres@172.18.0.1:7678/policy_v3?sslmode=disable` | DSN для подключения к PostgreSQL |
| `ELASTICSEARCH_URL` | `http://172.17.0.1:9200` | URL Elasticsearch |
| `POLL_INTERVAL` | `10s` | Интервал опроса (для polling) |
| `CHECKPOINT_DIR` | `./data/checkpoints` | Директория для checkpoint (для polling) |

## Использование скрипта seed

```bash
# Установка зависимостей
pip install faker psycopg2-binary

# Заполнение таблицы тестовыми данными
python3 scripts/seed_users.py --count 10000 --batch-size 1000
```

## HTTP API и мониторинг

По умолчанию Redpanda Connect запускает HTTP-сервер на порту **4195**:

- **Debug endpoints**: `http://localhost:4195/`
- **Метрики Prometheus**: `http://localhost:4195/metrics`

## Troubleshooting

| Проблема | Решение |
|----------|---------|
| `connect: connection refused` | Проверьте, запущен ли PostgreSQL и Elasticsearch |
| `wal_level=logical required` | Включите логическую репликацию в PostgreSQL |
| `index already exists` | Удалите индекс `users` в Elasticsearch |
| `uniqueness exception` | Скрипт seed автоматически обрабатывает дубликаты email |
