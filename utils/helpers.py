import json
import os

def load_json(filepath):
    """Load a JSON file and return its contents."""
    with open(filepath, "r") as f:
        return json.load(f)

def save_json(data, filepath):
    """Save data to a JSON file."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)

def get_interface_status(snapshot):
    """Return dict of {intf: status} from a health snapshot."""
    interfaces = snapshot.get("interfaces", {})
    if "error" in interfaces:
        return {}
    return {
        intf: info.get("status", "unknown")
        for intf, info in interfaces.get("interface", interfaces).items()
    }

def get_cpu_value(snapshot):
    """Return five_sec_cpu_total from a health snapshot."""
    cpu = snapshot.get("cpu", {})
    if "error" in cpu:
        return None
    return cpu.get("five_sec_cpu_total", cpu.get("five_sec_cpu"))

def get_memory_pct(snapshot):
    """Return memory used % from a health snapshot."""
    memory = snapshot.get("memory", {})
    if "error" in memory:
        return None
    try:
        total = memory["processor_pool"]["total"]
        used  = memory["processor_pool"]["used"]
        return round((used / total) * 100, 1)
    except Exception:
        return None
