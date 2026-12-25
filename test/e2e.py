"""Opens the cold room door, kills a sensor, and follows both to LINE. Then checks what is kept, who may do what, and backups.

Needs the stack running with test/compose.yml, see .github/workflows/ci.yml
"""
import base64
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ENV = dict(line.split("=", 1) for line in Path(".env").read_text().splitlines() if "=" in line and not line.startswith("#"))
LOGIN = "Basic " + base64.b64encode(f"admin:{ENV['ADMIN_PASSWORD']}".encode()).decode()


def call(url, auth, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json", "Authorization": auth})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or "null")


def grafana(path, body=None):
    return call("http://localhost:3000" + path, LOGIN, body)


def influx(path, body=None):
    return call("http://localhost:8086" + path, "Token " + ENV["INFLUX_TOKEN"], body)


def sql(query, db="metrics"):
    answer = influx("/query?" + urllib.parse.urlencode({"db": db, "q": query, "epoch": "s"}))["results"][0]
    assert "error" not in answer, answer
    return answer.get("series", [])


def compose(*args, **more):
    return subprocess.run(["docker", "compose", *args], check=True, capture_output=True, text=True, **more).stdout


def until(what, seconds, check):
    end, last = time.time() + seconds, None
    while time.time() < end:
        try:
            if result := check():
                print(f"ok {what}", flush=True)
                return result
        except (OSError, KeyError, IndexError, AssertionError) as e:
            last = e
        time.sleep(3)
    sys.exit(f"FAILED {what}: {last!r}")


def panels_have_data():
    now = int(time.time() * 1000)
    for uid in ("sensors", "machines"):
        for panel in grafana(f"/api/dashboards/uid/{uid}")["dashboard"]["panels"]:
            queries = [json.loads(json.dumps(t).replace("$place", ".*").replace("$host", ".*")) | {"intervalMs": 10000, "maxDataPoints": 200} for t in panel["targets"]]
            answer = grafana("/api/ds/query", {"from": str(now - 900_000), "to": str(now), "queries": queries})["results"]
            for result in answer.values():
                assert not result.get("error"), f"{panel['title']}: {result}"
                assert any(f["data"]["values"] and any(v is not None for v in f["data"]["values"][-1]) for f in result["frames"]), f"no data: {panel['title']}"
    return True


def hourly_task():
    """Writes readings for the last whole hours, and runs the real task on them."""
    hour = int(time.time()) // 3600 * 3600
    lines = "\n".join(f"sensor,place=test,device=t temperature={v} {hour - ago}" for v, ago in ((10, 5400), (20, 4500), (99, 1200), (1, 60)))
    compose("exec", "-T", "influxdb", "sh", "-c", 'influx write --org main --bucket metrics --precision s --token "$DOCKER_INFLUXDB_INIT_ADMIN_TOKEN"', input=lines)
    task = influx("/api/v2/tasks?name=hourly")["tasks"][0]["id"]
    run = influx(f"/api/v2/tasks/{task}/runs", {"scheduledFor": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(hour))})["id"]

    def done():
        status = influx(f"/api/v2/tasks/{task}/runs/{run}")["status"]
        assert status != "failed", influx(f"/api/v2/tasks/{task}/runs/{run}/logs")
        return status == "success"

    until("the hourly task runs", 60, done)
    rows = sql("SELECT temperature, temperature_max FROM sensor WHERE device = 't'", "long")[0]["values"]
    assert rows == [[hour - 7200, 15, 20], [hour - 3600, 50, 99]], rows


def refuses(what, user, password, path, body):
    req = urllib.request.Request("http://localhost:8086" + path, body.encode(), {"Authorization": "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            answer = r.read().decode()
        assert "insufficient permissions" in answer or "unauthorized" in answer or "error" in answer, f"allowed: {what}: {answer}"
    except urllib.error.HTTPError as e:
        assert e.code in (401, 403), f"{what}: {e.code} {e.read()}"
    print(f"ok {what} is refused", flush=True)


def mqtt(tool, user, password, *more):
    return subprocess.run(["docker", "compose", "exec", "-T", "mosquitto", tool, "-h", "localhost", "-u", user, "-P", password, *more], capture_output=True, text=True)


def rooms():
    return {s["tags"]["device"] for s in sql("SELECT last(temperature) FROM sensor WHERE time > now() - 1m GROUP BY device")}


def line(text):
    return any(text in m for m in compose("logs", "--no-log-prefix", "fake-line").splitlines() if m.startswith("accepted"))


until("three sensors report", 120, lambda: rooms() >= {"cold-1", "rack-1", "farm-1"})
compose("exec", "-T", "simulator", "touch", "/tmp/door-open", "/tmp/no-battery")
silent_since = time.time()
hourly_task()
until("every panel has data", 120, panels_have_data)

rules = until("alert rules evaluate", 90, lambda: (r := [r for g in grafana("/api/prometheus/grafana/api/v1/rules")["data"]["groups"] for r in g["rules"]]) and all(x["health"] == "ok" for x in r) and r)
assert len(rules) == 5, [r["name"] for r in rules]

refuses("writing as grafana", "grafana", ENV["READER_PASSWORD"], "/write?db=metrics", "sensor temperature=1")
refuses("deleting as grafana", "grafana", ENV["READER_PASSWORD"], "/query?" + urllib.parse.urlencode({"db": "metrics", "q": 'DROP MEASUREMENT "not_there"'}), "")
refuses("reading as writer", "writer", ENV["WRITER_PASSWORD"], "/query?" + urllib.parse.urlencode({"db": "metrics", "q": "SELECT * FROM cpu LIMIT 1"}), "")
assert mqtt("mosquitto_pub", "sensor", "wrong", "-t", "sensors/a/b", "-m", "{}").returncode != 0, "a wrong MQTT password works"
mqtt("mosquitto_pub", "telegraf", ENV["MQTT_READER_PASSWORD"], "-t", "sensors/test/intruder", "-m", '{"temperature": 1}')
print("ok a wrong MQTT password is refused", flush=True)

until("LINE hears that the cold room is warm", 240, lambda: line("ห้องเย็นอุ่นเกินไป"))

# A backup must bring back what was deleted after it.
backup = subprocess.run(["./backup.sh"], check=True, capture_output=True, text=True).stdout.strip()
compose("exec", "-T", "influxdb", "sh", "-c", 'influx delete --org main --bucket long --start 1970-01-01T00:00:00Z --stop 2100-01-01T00:00:00Z --token "$DOCKER_INFLUXDB_INIT_ADMIN_TOKEN"')
assert not sql("SELECT temperature FROM sensor", "long")
subprocess.run(["./restore.sh", backup, "--yes"], check=True)
until("the backup brings the data back", 90, lambda: len(sql("SELECT temperature FROM sensor WHERE device = 't'", "long")[0]["values"]) == 2)
until("data flows again after the restore", 120, lambda: rooms() >= {"cold-1", "rack-1"} and panels_have_data())
assert not sql("SELECT * FROM sensor WHERE device = 'intruder'"), "the reader account can publish"
print("ok the MQTT reader cannot publish", flush=True)

until("LINE hears that the greenhouse is silent", 600 - (time.time() - silent_since), lambda: line("farm-1") and line("เซนเซอร์เงียบ"))
