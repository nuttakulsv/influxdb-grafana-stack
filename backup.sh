#!/bin/sh
# Copies the whole database to backups/. Safe while everything is running.
set -eu
cd "$(dirname "$0")"
umask 077
mkdir -p backups
file=backups/influxdb-$(date +%Y%m%d-%H%M%S).tar.gz
trap 'rm -f "$file.part"' EXIT
docker compose exec -T influxdb bash -euo pipefail -c '
  dir=$(mktemp -d); trap "rm -rf $dir" EXIT
  influx backup "$dir" --host http://localhost:8086 --token "$DOCKER_INFLUXDB_INIT_ADMIN_TOKEN" >&2
  tar -C "$dir" -cz .' > "$file.part"
mv "$file.part" "$file"
echo "$file"
echo "เก็บ .env ไว้คู่กันด้วย ข้อมูลที่กู้คืนจะใช้รหัสผ่านชุดเดิม" >&2
