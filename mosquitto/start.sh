#!/bin/sh
set -eu
umask 077
: > /tmp/passwd
mosquitto_passwd -b /tmp/passwd sensor "$MQTT_SENSOR_PASSWORD"
mosquitto_passwd -b /tmp/passwd telegraf "$MQTT_READER_PASSWORD"
cp /etc/mosquitto/acl /tmp/acl
chown mosquitto /tmp/passwd /tmp/acl
exec mosquitto -c /etc/mosquitto/mosquitto.conf
