"""Recognize numeric measurement fields without assuming a fixed response layout."""
import math
import re

_SKIP = {
    "limit", "limits", "minimum", "maximum", "min", "max", "target", "targets",
    "setpoint", "setpoints", "nominal", "desired", "threshold", "thresholds",
    "config", "configuration", "metadata", "calibration", "offset", "error",
    "warning", "status", "id", "serial", "password", "token", "key", "secret",
    "mac", "address", "host", "ip",
}


def words(value):
    """Split snake_case, hyphenated and camelCase field names."""
    value = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", str(value))
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", value)
    return re.findall(r"[a-z][a-z0-9]*|[0-9]+", value.lower())


def numeric(value):
    """Return a finite number, or None for non-measurement values."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        result = float(value)
    except (ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def leaves(value, path=()):
    """Yield scalar paths, excluding identifiers and configuration fields."""
    if isinstance(value, dict):
        for key, child in value.items():
            if not _SKIP.intersection(words(key)):
                yield from leaves(child, (*path, str(key)))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from leaves(child, (*path, str(index)))
    else:
        yield path, value


def measurement_kind(path):
    """Classify only fields with explicit measurement names."""
    tokens = set(word for part in path for word in words(part))
    if tokens & _SKIP or (path and words(path[-1]) == ["level"]):
        return None
    if "rpm" in tokens or any("rpm" in part.lower() for part in path):
        return "rpm"
    if tokens & {"temperature", "temperatures", "temp", "temps", "temperatuur"}:
        return "temperature"
    if "percent" not in tokens and (tokens & {"flow", "airflow", "debiet", "flowrate"} or any(
        part.lower() in {"supplyflow", "extractflow", "exhaustflow", "airflowrate"}
        for part in path
    )):
        return "flow"
    if "co2" in tokens or "carbon dioxide" in " ".join(path).lower():
        return "co2"
    if tokens & {"voc", "avoc"}:
        return "voc"
    if (tokens & {"humidity", "vochtigheid", "rh"}) and "absolute" not in tokens:
        return "humidity"
    return None


_PRIVATE = {
    "id", "serial", "number", "warranty", "password", "token", "key", "secret",
    "mac", "address", "host", "ip", "auth", "credential", "credentials",
    "email", "ssid",
}


def schema_fields(value, path=(), depth=0):
    """Describe response fields without including their contents."""
    if depth > 8:
        return
    if isinstance(value, dict):
        for key, child in value.items():
            if not _PRIVATE.intersection(words(key)):
                yield from schema_fields(child, (*path, str(key)), depth + 1)
    elif isinstance(value, list):
        if not value:
            yield path, "array"
        for index, child in enumerate(value[:5]):
            yield from schema_fields(child, (*path, str(index)), depth + 1)
    elif path:
        kind = ("boolean" if isinstance(value, bool) else
                "number" if isinstance(value, (int, float)) else
                "string" if isinstance(value, str) else "null")
        yield path, kind
