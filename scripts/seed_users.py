#!/usr/bin/env python3
"""Заполняет таблицу users тестовыми данными (Faker).

Пример:
    python3 scripts/seed_users.py --count 10000
    POSTGRES_DSN=postgres://... python3 scripts/seed_users.py --count 10000

Требования: pip install faker psycopg2-binary
"""
from __future__ import annotations

import argparse
import os
import uuid
from datetime import datetime, timezone

import faker
import psycopg2
from psycopg2.extras import execute_values

# DSN по умолчанию совпадает с config/connect.yaml
DEFAULT_DSN = "postgres://postgres:postgres@172.18.0.1:7678/policy_v3?sslmode=disable"

# Статусы и их веса (для реалистичного распределения)
STATUSES = ["active", "inactive", "suspended"]
STATUS_WEIGHTS = [70, 25, 5]


def make_emails(fake: faker.Faker, count: int) -> list[str]:
    """Генерирует count уникальных email через faker.unique с фолбэком."""
    emails: list[str] = []
    for _ in range(count):
        try:
            emails.append(fake.unique.email())
        except faker.exceptions.UniquenessException:
            # Пул faker.unique исчерпан — генерируем гарантированно уникальный
            emails.append(f"{fake.user_name()}.{uuid.uuid4().hex[:8]}@example.com")
    return emails


def generate_rows(fake: faker.Faker, count: int) -> list[tuple]:
    """Генерирует count строк для таблицы users."""
    emails = make_emails(fake, count)
    rows: list[tuple] = []
    for i in range(count):
        rows.append((
            emails[i],
            fake.name(),
            fake.date_time_between(start_date="-1y", end_date="now", tzinfo=timezone.utc),
            fake.random.choices(STATUSES, weights=STATUS_WEIGHTS, k=1)[0],
        ))
    return rows


def seed_users(count: int, batch_size: int, dsn: str) -> None:
    fake = faker.Faker()

    conn = psycopg2.connect(dsn)
    try:
        with conn.cursor() as cur:
            for offset in range(0, count, batch_size):
                rows = generate_rows(fake, min(batch_size, count - offset))
                execute_values(
                    cur,
                    """
                    INSERT INTO users (email, full_name, created_at, status)
                    VALUES %s
                    ON CONFLICT (email) DO NOTHING
                    """,
                    rows,
                    page_size=batch_size,
                )
                conn.commit()
                print(
                    f"inserted {offset + len(rows)}/{count} rows "
                    f"(total in table: {count_rows(cur)})",
                    flush=True,
                )

            cur.execute("SELECT count(*) FROM users")
            print(f"\nDone. Total rows in users: {cur.fetchone()[0]}")
    finally:
        conn.close()


def count_rows(cur) -> int:
    cur.execute("SELECT count(*) FROM users")
    return cur.fetchone()[0]


def main() -> None:
    parser = argparse.ArgumentParser(description="Заполняет таблицу users тестовыми данными")
    parser.add_argument("--count", type=int, default=10000, help="количество записей (default: 10000)")
    parser.add_argument("--batch-size", type=int, default=1000, help="размер батча INSERT (default: 1000)")
    parser.add_argument("--dsn", default=os.environ.get("POSTGRES_DSN", DEFAULT_DSN), help="DSN PostgreSQL")
    args = parser.parse_args()

    if args.count <= 0 or args.batch_size <= 0:
        parser.error("--count и --batch-size должны быть больше нуля")

    print(f"DSN: {args.dsn}  count: {args.count}  batch: {args.batch_size}")
    start = datetime.now()
    seed_users(args.count, args.batch_size, args.dsn)
    print(f"Elapsed: {datetime.now() - start}")


if __name__ == "__main__":
    main()