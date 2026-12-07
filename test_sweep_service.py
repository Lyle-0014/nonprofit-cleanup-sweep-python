from datetime import date

from sweep_service import DonorReceipt, stale_receipts


def test_sweep_keeps_receipts_inside_the_retention_window() -> None:
    receipts = [
        DonorReceipt("donor-old", date(2024, 1, 1), "receipts/old.pdf"),
        DonorReceipt("donor-current", date(2025, 1, 2), "receipts/current.pdf"),
    ]

    found = stale_receipts(receipts, date(2025, 1, 1), retention_days=365)

    assert [receipt.donor_id for receipt in found] == ["donor-old"]

