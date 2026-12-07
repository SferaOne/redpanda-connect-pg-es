.PHONY: tidy build run run-service run-poll up down service poll es-check deps

tidy:
	go mod tidy

build:
	go build -o bin/connect ./cmd/connect

# Одноразовый batch (старый пример)
run: build
	POSTGRES_DSN=postgres://demo:demo@localhost:5432/demo?sslmode=disable \
	ELASTICSEARCH_URL=http://localhost:9200 \
	./bin/connect run config/connect.yaml

# Долгоживущий CDC-сервис
run-service: build
	POSTGRES_DSN=postgres://demo:demo@localhost:5432/demo?sslmode=disable \
	ELASTICSEARCH_URL=http://localhost:9200 \
	./bin/connect run config/connect-service.yaml

# Polling-сервис
run-poll: build
	mkdir -p data/checkpoints
	POSTGRES_DSN=postgres://demo:demo@localhost:5432/demo?sslmode=disable \
	ELASTICSEARCH_URL=http://localhost:9200 \
	POLL_INTERVAL=10s \
	CHECKPOINT_DIR=./data/checkpoints \
	./bin/connect run config/connect-polling.yaml

up:
	docker compose up -d postgres elasticsearch

down:
	docker compose --profile service --profile poll down -v

# CDC-сервис в Docker
service:
	docker compose --profile service up -d

# Polling-сервис в Docker
poll:
	docker compose --profile poll up -d

es-check:
	curl -s 'http://localhost:9200/users/_search?pretty&size=20' | head -100

deps:
	@echo "Go: $$(go version 2>/dev/null || echo not installed)"
	@echo "Docker: $$(docker --version 2>/dev/null || echo not installed)"
