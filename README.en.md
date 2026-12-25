# InfluxDB + Grafana + Telegraf + MQTT with Docker Compose

[ภาษาไทย](README.md)

Collects readings from sensors (ESP32, MQTT) and from servers, with dashboards, alerts, long-term storage and tested backups. Pretend sensors are included, so there is something to see before you own any hardware. Dashboards are in Thai.

![Sensor dashboard while a cold room warms up](docs/sensors.webp)

```sh
git clone https://github.com/nuttakulsv/influxdb-grafana-stack && cd influxdb-grafana-stack
./setup.sh
docker compose up -d
```

Open <http://localhost:3000> as `admin`. The password is `ADMIN_PASSWORD` in `.env`.

**Break it.** `docker compose exec simulator touch /tmp/door-open /tmp/no-battery` leaves the cold room door open and takes the battery out of the greenhouse sensor. Two alerts follow.

**Connect a real sensor.** Set `MQTT_BIND=0.0.0.0` in `.env`, run `docker compose up -d`, and publish JSON such as `{"temperature": 28.4}` to `sensors/<place>/<device>` as the user `sensor`. An ESP32 sketch is in [`esp32/`](esp32/esp32.ino). CI compiles it, but it has not been tried on a real board.

**What is kept.** Every reading for 30 days, and the hourly mean and maximum for good.

**Backups.** `./backup.sh` works while everything runs. `./restore.sh <file>` replaces the whole database. Keep `.env` with the backup, somewhere safe.

**Before real use.** Remove `demo` from `COMPOSE_PROFILES`. MQTT here is not encrypted, so keep it on a LAN or VPN. Grafana and InfluxDB listen on localhost only.

CI starts the whole stack on every push, follows both alerts to a pretend LINE, and checks that a backup brings deleted data back.

MIT
