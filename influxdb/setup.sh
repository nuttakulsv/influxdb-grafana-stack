#!/bin/bash
# Runs once, when the database is created. Only this container ever holds the admin token.
set -euo pipefail
influx bucket create --org main --name long --retention 0 >/dev/null
long=$(influx bucket list --org main --name long --hide-headers | cut -f1)
influx v1 auth create --org main --username grafana --password "$READER_PASSWORD" --read-bucket "$DOCKER_INFLUXDB_INIT_BUCKET_ID" --read-bucket "$long" >/dev/null
influx v1 auth create --org main --username writer --password "$WRITER_PASSWORD" --write-bucket "$DOCKER_INFLUXDB_INIT_BUCKET_ID" >/dev/null
influx task create --org main --file /docker-entrypoint-initdb.d/hourly.flux >/dev/null
echo "created the bucket long, the accounts grafana (read) and writer (write), and the hourly task"
