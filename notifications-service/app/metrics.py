from prometheus_client import Counter, Gauge, Histogram

PREFIX = "notifications"

requests_total = Counter(
    f"{PREFIX}_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)
request_duration_seconds = Histogram(
    f"{PREFIX}_request_duration_seconds",
    "Request duration in seconds",
    ["endpoint"],
)
error_rate = Gauge(
    f"{PREFIX}_error_rate",
    "Currently injected error rate (0.0-1.0)",
)
active_total = Gauge(
    f"{PREFIX}_active_total",
    "Active entities (e.g. queued sessions)",
)
db_connections = Gauge(
    f"{PREFIX}_db_connections",
    "Open DB pool connections",
)
downstream_calls_total = Counter(
    f"{PREFIX}_downstream_calls_total",
    "Downstream service calls",
    ["target", "status"],
)
