#!/bin/sh
# Creates .env with random passwords. Run once.
set -eu
cd "$(dirname "$0")"
[ ! -e .env ] || { echo ".env มีอยู่แล้ว ไม่แก้ไข"; exit 0; }
umask 077
random() { od -An -N24 -tx1 /dev/urandom | tr -d ' \n'; }
cat > .env <<EOF
ADMIN_PASSWORD=$(random)
INFLUX_TOKEN=$(random)
READER_PASSWORD=$(random)
WRITER_PASSWORD=$(random)
MACHINE_NAME=$(hostname | tr -cd 'A-Za-z0-9._-')

# เซนเซอร์ใช้ชื่อผู้ใช้ sensor กับรหัสนี้
MQTT_SENSOR_PASSWORD=$(random)
MQTT_READER_PASSWORD=$(random)
# เปลี่ยนเป็น 0.0.0.0 เมื่อจะให้อุปกรณ์ในวง LAN ส่งข้อมูลเข้ามา
MQTT_BIND=127.0.0.1

# demo คือเซนเซอร์จำลอง ลบออกเมื่อใช้ของจริง  เติม line เมื่อจะแจ้งเตือนเข้า LINE เช่น demo,line
COMPOSE_PROFILES=demo
AUTH_TOKEN=$(random)
LINE_CHANNEL_ACCESS_TOKEN=
LINE_TO=
EOF
echo "สร้าง .env แล้ว รหัสผ่านของผู้ใช้ admin อยู่บรรทัด ADMIN_PASSWORD"
