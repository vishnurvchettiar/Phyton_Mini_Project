"""Tests for core domain models and inventory data structures (Member 1)."""

import pytest

from models import CropInventoryManager, CultivationRecord


def test_cultivation_yield_per_hectare():
    rec = CultivationRecord(
        record_id="CUL-3099",
        farmer_id="FRM-1001",
        land_id="LND-2001",
        crop_code="RIC-101",
        season="Kharif",
        year=2025,
        sowing_date="2025-06-20",
        harvest_date="2025-10-25",
        area_planted_ha=2.5,
        yield_kg=12500.0,
    )
    assert rec.yield_per_hectare_kg == 5000.0


def test_inventory_stack_and_queue_operations():
    inv = CropInventoryManager()
    inv.add_stock("RIC-101", 1000.0, note="Harvest 1")
    inv.add_stock("RIC-101", 500.0, note="Harvest 2")
    assert inv.stock_by_crop["RIC-101"] == 1500.0
    assert "RIC-101" in inv.available_crop_codes

    # LIFO stack undo
    undone = inv.undo_last_transaction()
    assert undone["quantity_kg"] == 500.0
    assert inv.stock_by_crop["RIC-101"] == 1000.0

    # FIFO dispatch queue
    inv.enqueue_dispatch("DSP-001", "RIC-101", "Karnal Mandi", 300.0)
    inv.enqueue_dispatch("DSP-002", "RIC-101", "Thanjavur Mandi", 200.0)
    first = inv.process_next_dispatch()
    assert first.order_id == "DSP-001"
    assert inv.stock_by_crop["RIC-101"] == 700.0

    with pytest.raises(ValueError):
        inv.enqueue_dispatch("DSP-003", "RIC-101", "Karnal Mandi", 9999.0)
