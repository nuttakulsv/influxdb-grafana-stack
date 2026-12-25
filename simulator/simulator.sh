#!/bin/sh
# Three pretend sensors, a reading every five seconds.
#   docker compose exec simulator touch /tmp/door-open     the cold room warms up
#   docker compose exec simulator touch /tmp/no-battery    the greenhouse goes silent
send() { mosquitto_pub -h mosquitto -u sensor -P "$MQTT_SENSOR_PASSWORD" -q 1 -t "sensors/$1/$2" -m "$3" || true; }
cold=4
n=0
while true; do
  if [ -e /tmp/door-open ]; then target=16; else target=4; fi
  set -- $(awk -v n=$n -v cold=$cold -v target=$target 'BEGIN {
    srand(); srand((srand() + n) * 7919 % 1000003); for (i = 0; i < 9; i++) rand()
    cold += (target - cold) * 0.12
    printf "%.2f %.1f %.1f %.1f %.1f %.1f %.1f", cold, cold + rand() * 0.6 - 0.3, 78 + rand() * 4,
      24 + sin(n / 40) + rand() * 0.4, 48 + rand() * 2, 32 + 3 * sin(n / 90) + rand() * 0.5, 70 - 8 * sin(n / 90) + rand()
  }')
  cold=$1
  send ห้องเย็น cold-1 "{\"temperature\": $2, \"humidity\": $3}"
  send ห้องเซิร์ฟเวอร์ rack-1 "{\"temperature\": $4, \"humidity\": $5}"
  [ -e /tmp/no-battery ] || send โรงเรือน farm-1 "{\"temperature\": $6, \"humidity\": $7}"
  n=$((n + 1))
  sleep 5
done
