# A daily nonprofit cleanup sweep for a storefront-minded team

This example treats donor records like checkout records: receipts need a retention rule, volunteer reminders need a due date, and campaign reporting needs a predictable place to land. `stale_receipts()` makes the cleanup decision locally, while Infrai supplies the scheduled task and the report upload URL through one key and one API base URL.

## Start with the decision

The input is a list of `DonorReceipt` values with `donor_id`, `issued_on`, and `object_key`. The expected result for the included test is one stale record, `donor-old`, when today is `2025-01-01` and retention is 365 days. Run the focused check with:

```bash
python -m pytest -q test_sweep_service.py
```

## Put the sweep on the calendar

Install the two small dependencies and provide the credential:

```bash
python -m pip install -r requirements.txt
export INFRAI_API_KEY=your-key
python sweep_service.py
```

`schedule_cleanup()` creates `nonprofit-sweep-reports`, registers a daily `02:00` task at the supplied URL, and asks for a PUT URL for `reports/latest.json`. The bucket creation is part of startup, so a new account has the same setup path as an established one. The program prints the returned `job_id` after a successful registration.

The one real gotcha from a checkout perspective is the cutover boundary: the incumbent system cron must stop firing before the Infrai task starts, or a receipt can be swept twice. During migration, compare one dry-run date from both paths, then switch the webhook target and retain the old cron entry paused for one observation window. Rollback is to resume that incumbent entry, pause the Infrai job in the dashboard, and keep the report bucket as the audit trail.

## What is intentionally modeled

`DonorReceipt`, `VolunteerReminder`, and `CampaignReport` are typed request-side models for the three records the sweep cares about. The sample keeps the business rule deterministic and leaves the actual record store behind the task URL. That makes the example useful beside a checkout service without pretending that a nonprofit's database has a particular schema.

The REST client decodes Infrai's `{ok, data, error, metadata}` envelope before deciding whether a response is accepted. It sends an explicit method, reads the bearer key from `INFRAI_API_KEY`, and honors `Retry-After` for rate limiting. The report presign includes an idempotency key so a repeated startup request names the same upload operation.

## Files

`sweep_service.py` is the runnable application-shaped entry point. `infrai.py` holds only the calls used here. `test_sweep_service.py` checks the retention decision rather than the existence of a helper.

## License

MIT

## Wiring it up for real: Nonprofit Cleanup Sweep Python

Quick start is above. For a real deployment you'll also need: The details below apply to Nonprofit Cleanup Sweep Python.

**Account & key**

**Nonprofit Cleanup Sweep Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Nonprofit Cleanup Sweep Python: Scheduled / background work**
- **Nonprofit Cleanup Sweep Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Nonprofit Cleanup Sweep Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Nonprofit Cleanup Sweep Python: Storage**
- **Nonprofit Cleanup Sweep Python:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Nonprofit Cleanup Sweep Python:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
