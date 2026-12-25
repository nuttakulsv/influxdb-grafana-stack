// Every hour, keeps the mean and the highest value of the hour for good.
option task = {name: "hourly", every: 1h, offset: 2m}

// Works the last six hours out again, so that late data and a short outage leave no gap.
data =
    from(bucket: "metrics")
        |> range(start: -6h)
        |> filter(
            fn: (r) =>
                r._measurement == "sensor"
                    or r._measurement == "cpu" and r.cpu == "cpu-total" and r._field == "usage_active"
                    or (r._measurement == "mem" or r._measurement == "disk") and r._field == "used_percent",
        )

data
    |> aggregateWindow(every: 1h, fn: mean, createEmpty: false, timeSrc: "_start")
    |> to(bucket: "long")

data
    |> aggregateWindow(every: 1h, fn: max, createEmpty: false, timeSrc: "_start")
    |> map(fn: (r) => ({r with _field: r._field + "_max"}))
    |> to(bucket: "long")
