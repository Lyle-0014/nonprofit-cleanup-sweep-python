"""Periodic nonprofit cleanup, shaped around a storefront operator's workday."""
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from infrai import surface


@dataclass(frozen=True)
class DonorReceipt:
    donor_id: str
    issued_on: date
    object_key: str


@dataclass(frozen=True)
class VolunteerReminder:
    volunteer_id: str
    due_on: date


@dataclass(frozen=True)
class CampaignReport:
    campaign_id: str
    report_key: str


def stale_receipts(receipts: list[DonorReceipt], today: date, retention_days: int = 365) -> list[DonorReceipt]:
    cutoff = today - timedelta(days=retention_days)
    return [receipt for receipt in receipts if receipt.issued_on < cutoff]


def schedule_cleanup(task_url: str, bucket: str = "nonprofit-sweep-reports") -> dict[str, Any]:
    """Prepare the report bucket and schedule the daily sweep."""
    infrai = surface()
    infrai.storage.bucket.create(name=bucket)
    job = infrai.cron.create(cron_expr="0 2 * * *", task=task_url)
    report = CampaignReport("spring-drive", "reports/latest.json")
    report_url = infrai.storage.object.presign(
        bucket, report.report_key, content_type="application/json"
    )
    return {"job_id": job.get("job_id"), "report_upload": report_url}


if __name__ == "__main__":
    result = schedule_cleanup("https://example.org/jobs/nonprofit-cleanup")
    print(f"scheduled cleanup job {result['job_id']}")

