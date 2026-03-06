import os
import json
from datetime import datetime
from genie.testbed import load

# ── Config ──────────────────────────────────────────────────────
config_path = os.getenv("NET_PUSH_CONFIG_PATH", "naf.txt")
DEVICE_NAME  = "R1"
REPORT_FILE  = os.path.join(os.getcwd(), "reports", "health_report.json")
MARKMAP_FILE = os.path.join(os.getcwd(), "reports", "health_markmap.md")

# ── Health Check ─────────────────────────────────────────────────
def get_health(device):
    snapshot = {}

    try:
        snapshot["cpu"] = device.parse("show processes cpu")
    except Exception as e:
        snapshot["cpu"] = {"error": str(e)}

    try:
        snapshot["memory"] = device.parse("show processes memory")
    except Exception as e:
        snapshot["memory"] = {"error": str(e)}

    try:
        snapshot["interfaces"] = device.parse("show ip interface brief")
    except Exception as e:
        snapshot["interfaces"] = {"error": str(e)}

    try:
        snapshot["routes"] = device.parse("show ip route")
    except Exception as e:
        snapshot["routes"] = {"error": str(e)}

    return snapshot

# ── Markmap Generator ────────────────────────────────────────────
def generate_markmap(before, after):

    def cpu_summary(data):
        if "error" in data:
            return f"❌ {data['error']}"
        return f"{data.get('five_sec_cpu_total', data.get('five_sec_cpu', 'N/A'))}%"

    def mem_summary(data):
        if "error" in data:
            return f"❌ {data['error']}"
        try:
            total = data["processor_pool"]["total"]
            used  = data["processor_pool"]["used"]
            pct   = round((used / total) * 100, 1)
            return f"{pct}% used ({used}/{total} bytes)"
        except Exception:
            return "N/A"

    def intf_lines(data):
        if "error" in data:
            return f"      - ❌ {data['error']}"
        lines = []
        interfaces = data.get("interface", data)
        for intf, info in list(interfaces.items())[:8]:
            status   = info.get("status", "unknown")
            protocol = info.get("protocol", "unknown")
            ip       = info.get("ip_address", "no ip")
            icon     = "🟢" if status == "up" else "🔴"
            lines.append(f"      - {icon} {intf}: {status}/{protocol} | {ip}")
        return "\n".join(lines) if lines else "      - No interfaces found"

    def route_lines(data):
        if "error" in data:
            return f"      - ❌ {data['error']}"
        lines = []
        try:
            for proto, info in data.get("total_route_source", {}).items():
                networks = info.get("networks", 0)
                subnets  = info.get("subnets", 0)
                lines.append(f"      - {proto}: {networks} networks, {subnets} subnets")
        except Exception:
            return "      - Could not parse routes"
        return "\n".join(lines) if lines else "      - No routes found"

    markmap = f"""---
markmap:
  colorFreezeLevel: 2
---

# 🌐 Network Health Report
## 📅 Timestamp
- {datetime.now().isoformat()}

## 💻 CPU Usage
### 🔵 Before
- {cpu_summary(before.get("cpu", {}))}
### 🟠 After
- {cpu_summary(after.get("cpu", {}))}

## 🧠 Memory
### 🔵 Before
- {mem_summary(before.get("memory", {}))}
### 🟠 After
- {mem_summary(after.get("memory", {}))}

## 🔌 Interfaces
### 🔵 Before
{intf_lines(before.get("interfaces", {}))}
### 🟠 After
{intf_lines(after.get("interfaces", {}))}

## 🗺️ IP Routes
### 🔵 Before
{route_lines(before.get("routes", {}))}
### 🟠 After
{route_lines(after.get("routes", {}))}
"""

    os.makedirs(os.path.dirname(MARKMAP_FILE), exist_ok=True)
    with open(MARKMAP_FILE, "w") as f:
        f.write(markmap)

    print(f"🗺️  Markmap saved to:  {MARKMAP_FILE}")
    print(f"👉 Paste into https://markmap.js.org/repl to visualise")

# ── Compare & Save ───────────────────────────────────────────────
def save_report(before, after):
    report = {
        "timestamp": datetime.now().isoformat(),
        "before": before,
        "after":  after,
        "diff":   {}
    }

    before_intfs = before.get("interfaces", {})
    after_intfs  = after.get("interfaces", {})
    changes = {}
    for intf in set(list(before_intfs.keys()) + list(after_intfs.keys())):
        b, a = before_intfs.get(intf), after_intfs.get(intf)
        if b != a:
            changes[intf] = {"before": b, "after": a}
    report["diff"]["interface_changes"] = changes or "No changes detected"

    try:
        report["diff"]["cpu_five_sec"] = {
            "before": before["cpu"].get("five_sec_cpu", "N/A"),
            "after":  after["cpu"].get("five_sec_cpu",  "N/A")
        }
    except Exception:
        report["diff"]["cpu_five_sec"] = "Could not compare"

    try:
        report["diff"]["route_summary"] = {
            "before": before.get("routes", {}),
            "after":  after.get("routes",  {})
        }
    except Exception:
        report["diff"]["route_summary"] = "Could not compare"

    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    with open(REPORT_FILE, "w") as f:
        json.dump(report, f, indent=2)

    print(f"📄 JSON report saved to: {REPORT_FILE}")

# ── Main ─────────────────────────────────────────────────────────
def main():
    testbed = load("config/testbed.yaml")
    device  = testbed.devices[DEVICE_NAME]

    try:
        device.connect(
            learn_hostname=True,
            log_stdout=True,
            connection_timeout=60
        )

        print("🔍 Running PRE health check...")
        before = get_health(device)

        print("⚙️  Pushing config...")
        with open(config_path, "r") as f:
            config = f.read()
        device.configure(config)
        print("✅ Config pushed.")

        print("🔍 Running POST health check...")
        after = get_health(device)

        save_report(before, after)
        generate_markmap(before, after)

    except Exception as e:
        print(f"❌ Failed: {e}")

    finally:
        device.disconnect()

if __name__ == "__main__":
    main()
