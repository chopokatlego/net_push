"""
QA Tests for net_health_push
Run with: pytest tests/ -v
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils.helpers import (
    get_interface_status,
    get_cpu_value,
    get_memory_pct,
    load_json,
    save_json,
)
from health_check import get_health, generate_markmap, save_report

# ── Fixtures ─────────────────────────────────────────────────────
@pytest.fixture
def mock_snapshot():
    """A realistic mock health snapshot."""
    return {
        "cpu": {
            "five_sec_cpu_total": 5,
            "five_sec_cpu_interrupts": 1,
            "one_min_cpu": 4,
            "five_min_cpu": 3
        },
        "memory": {
            "processor_pool": {
                "total": 1000000,
                "used":  250000,
                "free":  750000
            }
        },
        "interfaces": {
            "interface": {
                "GigabitEthernet0/0": {
                    "status": "up",
                    "protocol": "up",
                    "ip_address": "10.0.0.1"
                },
                "GigabitEthernet0/1": {
                    "status": "down",
                    "protocol": "down",
                    "ip_address": "unassigned"
                }
            }
        },
        "routes": {
            "total_route_source": {
                "connected": {"networks": 2, "subnets": 2},
                "ospf":      {"networks": 5, "subnets": 5}
            }
        }
    }

@pytest.fixture
def mock_snapshot_error():
    """A snapshot where all parsers failed."""
    return {
        "cpu":        {"error": "parser not found"},
        "memory":     {"error": "parser not found"},
        "interfaces": {"error": "parser not found"},
        "routes":     {"error": "parser not found"}
    }

# ── Test 1: CPU value is parsed correctly ────────────────────────
def test_cpu_value_parsed(mock_snapshot):
    """get_cpu_value() should return the five_sec_cpu_total."""
    result = get_cpu_value(mock_snapshot)
    assert result == 5, f"Expected 5, got {result}"

# ── Test 2: CPU returns None on error snapshot ───────────────────
def test_cpu_value_on_error(mock_snapshot_error):
    """get_cpu_value() should return None if parser errored."""
    result = get_cpu_value(mock_snapshot_error)
    assert result is None, f"Expected None, got {result}"

# ── Test 3: Memory % is calculated correctly ─────────────────────
def test_memory_percentage(mock_snapshot):
    """get_memory_pct() should return 25.0% for 250k/1000k."""
    result = get_memory_pct(mock_snapshot)
    assert result == 25.0, f"Expected 25.0, got {result}"

# ── Test 4: Interface statuses are extracted correctly ───────────
def test_interface_status(mock_snapshot):
    """get_interface_status() should return up/down per interface."""
    result = get_interface_status(mock_snapshot)
    assert result["GigabitEthernet0/0"] == "up"
    assert result["GigabitEthernet0/1"] == "down"

# ── Test 5: save_report() writes valid JSON with diff keys ───────
def test_save_report_creates_json(mock_snapshot, tmp_path):
    """save_report() should write a valid JSON file with expected keys."""
    report_file = str(tmp_path / "reports" / "health_report.json")

    # Patch the REPORT_FILE path
    import health_check
    original = health_check.REPORT_FILE
    health_check.REPORT_FILE = report_file

    try:
        save_report(mock_snapshot, mock_snapshot)
        assert os.path.exists(report_file), "Report file was not created"

        with open(report_file) as f:
            data = load_json(report_file)

        assert "timestamp" in data
        assert "before"    in data
        assert "after"     in data
        assert "diff"      in data
        assert "interface_changes" in data["diff"]
        assert "cpu_five_sec"      in data["diff"]

    finally:
        health_check.REPORT_FILE = original
