Import("env")

from pathlib import Path


def read_env_file(path: Path) -> dict[str, str]:
    values = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            quote = value[0]
            value = value[1:-1]
            value = value.replace(f"\\{quote}", quote).replace("\\\\", "\\")
        values[key.strip()] = value
    return values


def cpp_string(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )
    return f'"{escaped}"'


if env.subst("$PIOENV") == "lab8":
    project_dir = Path(env.subst("$PROJECT_DIR"))
    env_file = project_dir / ".env"
    if not env_file.is_file():
        raise RuntimeError("Lab 8 build needs a local .env file. Copy .env.example to .env.")

    values = read_env_file(env_file)
    required = (
        "WIFI_SSID",
        "WIFI_PASSWORD",
        "MQTT_BROKER",
        "MQTT_PORT",
        "MQTT_USERNAME",
        "MQTT_PASSWORD",
    )
    missing = [key for key in required if not values.get(key)]
    if missing:
        raise RuntimeError(f"Missing required .env settings: {', '.join(missing)}")

    try:
        mqtt_port = int(values["MQTT_PORT"])
    except ValueError as error:
        raise RuntimeError("MQTT_PORT in .env must be an integer.") from error
    if not 1 <= mqtt_port <= 65535:
        raise RuntimeError("MQTT_PORT in .env must be between 1 and 65535.")

    header = "\n".join(
        (
            "#pragma once",
            f"#define LAB8_WIFI_SSID {cpp_string(values['WIFI_SSID'])}",
            f"#define LAB8_WIFI_PASSWORD {cpp_string(values['WIFI_PASSWORD'])}",
            f"#define LAB8_MQTT_BROKER {cpp_string(values['MQTT_BROKER'])}",
            f"#define LAB8_MQTT_PORT {mqtt_port}",
            f"#define LAB8_MQTT_USERNAME {cpp_string(values['MQTT_USERNAME'])}",
            f"#define LAB8_MQTT_PASSWORD {cpp_string(values['MQTT_PASSWORD'])}",
            "",
        )
    )
    include_dir = project_dir / "include"
    include_dir.mkdir(exist_ok=True)
    (include_dir / "lab8_secrets.h").write_text(header, encoding="utf-8")
