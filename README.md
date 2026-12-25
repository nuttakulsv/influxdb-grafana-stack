# InfluxDB + Grafana + Telegraf + MQTT พร้อมใช้ด้วย Docker Compose

[![ci](https://github.com/nuttakulsv/influxdb-grafana-stack/actions/workflows/ci.yml/badge.svg)](https://github.com/nuttakulsv/influxdb-grafana-stack/actions/workflows/ci.yml)
[English](README.en.md)

เก็บค่าจากเซนเซอร์ (ESP32, MQTT) และจากเซิร์ฟเวอร์ลง InfluxDB แล้วดูใน Grafana มีแดชบอร์ด แจ้งเตือนเข้า LINE เก็บข้อมูลระยะยาว และสำรองข้อมูลให้แล้ว เปิดครั้งแรกมีเซนเซอร์จำลองให้ดูทันที ไม่ต้องมีอุปกรณ์

![แดชบอร์ดเซนเซอร์ ห้องเย็นอุณหภูมิพุ่งหลังประตูถูกเปิดค้าง](docs/sensors.webp)

## เริ่มใช้

```sh
git clone https://github.com/nuttakulsv/influxdb-grafana-stack && cd influxdb-grafana-stack
./setup.sh
docker compose up -d
```

เปิด <http://localhost:3000> ล็อกอินเป็น `admin` รหัสผ่านอยู่ใน `.env` บรรทัด `ADMIN_PASSWORD` หน้าของ InfluxDB อยู่ที่ <http://localhost:8086> ใช้รหัสเดียวกัน

## ลองทำให้พัง

เปิดประตูห้องเย็นทิ้งไว้ แล้วถอดแบตเตอรี่เซนเซอร์ในโรงเรือน

```sh
docker compose exec simulator touch /tmp/door-open /tmp/no-battery
```

อุณหภูมิห้องเย็นจะไต่ขึ้น ไม่กี่นาทีต่อมาแจ้งเตือน "ห้องเย็นอุ่นเกินไป" จะดัง และเมื่อครบ 5 นาที "เซนเซอร์เงียบ" จะดังตาม ทำให้หายด้วยคำสั่งเดิมแต่เปลี่ยน `touch` เป็น `rm`

## ต่อ ESP32 ของจริง

1. ใน `.env` ตั้ง `MQTT_BIND=0.0.0.0` แล้วรัน `docker compose up -d`
2. เปิด [`esp32/esp32.ino`](esp32/esp32.ino) ใส่ชื่อ WiFi, IP ของเครื่องนี้ และรหัส `MQTT_SENSOR_PASSWORD` จาก `.env`
3. อัปโหลดลงบอร์ด ค่าจะขึ้นในแดชบอร์ดเอง ไม่ต้องตั้งอะไรเพิ่ม

อุปกรณ์อื่นก็ใช้ได้ ขอแค่ส่ง JSON มาที่หัวข้อ `sensors/<สถานที่>/<ชื่ออุปกรณ์>`

```sh
mosquitto_pub -h localhost -u sensor -P รหัส -t sensors/ออฟฟิศ/desk-1 -m '{"temperature": 26.1, "co2": 640}'
```

ค่าที่เป็นตัวเลขถูกเก็บทุกตัว แดชบอร์ดที่ให้มาวาด `temperature` กับ `humidity` ค่าอื่นเพิ่มกราฟเองได้

## มีอะไรบ้าง

| | หน้าที่ |
|---|---|
| InfluxDB 2 | เก็บค่าละเอียด 30 วัน และค่าเฉลี่ยกับค่าสูงสุดรายชั่วโมงตลอดไป |
| Telegraf | อ่าน CPU แรม ดิสก์ ของเครื่องและทุก container และรับค่าจาก MQTT |
| Mosquitto | รับข้อมูลจากเซนเซอร์ มีรหัสผ่าน |
| Grafana | แดชบอร์ดเซนเซอร์ แดชบอร์ดเครื่อง และแจ้งเตือน 5 แบบ |
| [alertmanager-line](https://github.com/nuttakulsv/alertmanager-line) | ส่งแจ้งเตือนเข้า LINE (ไม่บังคับ) |

![แดชบอร์ดเครื่องและ container](docs/machines.webp)

แจ้งเตือนที่ตั้งไว้คือ ห้องเย็นเกิน 8 °C, เซนเซอร์เงียบ, เครื่องเงียบ, ดิสก์เกิน 85% และแรมเกิน 90% แก้ได้ที่ [`grafana/provisioning/alerting/alerts.yml`](grafana/provisioning/alerting/alerts.yml)

## เปิดแจ้งเตือน LINE

ใส่ใน `.env` แล้วรัน `docker compose up -d` อีกครั้ง วิธีขอ token อยู่ใน [alertmanager-line](https://github.com/nuttakulsv/alertmanager-line)

```sh
COMPOSE_PROFILES=demo,line
LINE_CHANNEL_ACCESS_TOKEN=...
LINE_TO=C...
```

## สำรองและกู้คืน

```sh
./backup.sh                                  # ได้ไฟล์ใน backups/ ทำได้โดยไม่ต้องหยุดระบบ
./restore.sh backups/influxdb-20261226-....tar.gz
```

การกู้คืนจะแทนที่ข้อมูลเดิมทั้งหมด และใช้รหัสผ่านชุดที่อยู่ในไฟล์สำรอง จึงต้องเก็บ `.env` ไว้คู่กัน แต่เก็บให้ปลอดภัยเพราะมีรหัสผ่านทุกตัว

## ก่อนใช้งานจริง

- ลบ `demo` ออกจาก `COMPOSE_PROFILES` แล้วรัน `docker compose rm -sf simulator`
- Grafana และ InfluxDB เปิดแค่ในเครื่องตัวเอง จะเข้าจากที่อื่นให้ใช้ VPN, SSH tunnel หรือ reverse proxy ที่มี HTTPS
- MQTT ในชุดนี้ไม่เข้ารหัส ใช้ในวง LAN หรือ VPN ที่ไว้ใจได้ อย่าเปิดพอร์ต 1883 ออกอินเทอร์เน็ต
- เซนเซอร์ทุกตัวใช้รหัสเดียวกัน ส่งข้อมูลได้แต่อ่านของตัวอื่นไม่ได้ ถ้าบอร์ดหายให้เปลี่ยน `MQTT_SENSOR_PASSWORD`
- Telegraf อ่านไฟล์ของเครื่องได้ (read-only) เพื่อดูพื้นที่ดิสก์ ส่วน Docker socket ผ่านตัวกรองที่ให้อ่านอย่างเดียว
- ถ้าเครื่องนี้ดับ แจ้งเตือนก็ดับด้วย ควรมีบริการภายนอกคอยเช็กอีกชั้น

## ใช้ชุดนี้หรือ Prometheus

มีเซนเซอร์ หรืออยากเก็บค่าไว้หลายปี ใช้ชุดนี้ ถ้าดูแลเว็บหรือ API และอยากได้ log กับ trace ด้วย ใช้ [prometheus-grafana-stack](https://github.com/nuttakulsv/prometheus-grafana-stack) ส่วน [pm25-thailand](https://github.com/nuttakulsv/pm25-thailand) เป็นตัวอย่าง InfluxDB กับข้อมูลฝุ่นจริงทั้งประเทศ

## ทดสอบ

ทุกครั้งที่ push CI เปิดทั้งชุด เปิดประตูห้องเย็นและปิดเซนเซอร์ แล้วตามไปจนข้อความถึง LINE จำลอง จากนั้นสำรองข้อมูล ลบทิ้ง กู้คืน และเช็กว่าข้อมูลกลับมาครบ โค้ด ESP32 ถูกคอมไพล์ทุกครั้ง แต่ยังไม่ได้ลองกับบอร์ดจริง ดูใน [`test/e2e.py`](test/e2e.py)

MIT
