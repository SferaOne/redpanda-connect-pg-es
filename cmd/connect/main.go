// Минимальный Go-раннер Redpanda Connect с полным набором FOSS-плагинов.
// Позволяет собрать свой бинарь и запускать декларативные YAML-пайплайны.
//
// Сборка: go build -o bin/connect ./cmd/connect
// Запуск: ./bin/connect run config/connect.yaml
package main

import (
	"context"

	"github.com/redpanda-data/benthos/v4/public/service"

	// Полный набор бесплатных (FOSS) компонентов Redpanda Connect
	_ "github.com/redpanda-data/connect/public/bundle/free/v4"
)

func main() {
	service.RunCLI(context.Background())
}
