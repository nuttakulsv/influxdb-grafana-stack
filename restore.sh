#!/bin/sh
# Replaces the whole database with a backup: ./restore.sh backups/influxdb-....tar.gz
set -eu
file=$(cd "$(dirname "${1:?ใส่ชื่อไฟล์สำรอง}")" && pwd)/$(basename "$1")
cd "$(dirname "$0")"
tar -tzf "$file" >/dev/null
if [ "${2:-}" != --yes ]; then
  printf 'ข้อมูลใน InfluxDB ตอนนี้จะถูกแทนที่ทั้งหมดด้วย %s พิมพ์ yes เพื่อทำต่อ: ' "$file"
  read -r answer
  [ "$answer" = yes ] || exit 1
fi
docker compose exec -T influxdb bash -euo pipefail -c '
  dir=$(mktemp -d); trap "rm -rf $dir" EXIT
  tar -C "$dir" -xz
  influx restore "$dir" --full --host http://localhost:8086 --token "$DOCKER_INFLUXDB_INIT_ADMIN_TOKEN" >&2' < "$file"
docker compose restart influxdb telegraf grafana
echo "กู้คืนแล้ว"
