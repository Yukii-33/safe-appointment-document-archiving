# Safe appointment-document archiving

The decision in this example is simple: a document entering the archive must be redacted before the appointment notification says it is ready. The service keeps that decision in a typed Python function, then sends the document to Infrai with one API key and a plain HTTP request. That leaves the policy readable even for a team migrating away from an in-house PDF worker.

## The runnable path

`src/redact_service.py` models an `ArchiveRequest` with an appointment id, document kind, and PDF payload. `redact_for_archive` accepts only `discharge_summary` and `referral`, selects the corresponding patterns, calls `pdf.redact`, and returns a `RedactionResult` that can drive a patient-safe operational notification. The API key comes from `INFRAI_API_KEY`.

The local example uses a base64 placeholder rather than a patient document, so it is safe to inspect and test:

```bash
python3 run_example.py
```

It prints the selected action and notification text. To exercise the real PDF request, provide a base64-encoded PDF and the key:

```bash
export INFRAI_API_KEY=your-key
export HEALTH_DOCUMENT_BASE64=$(base64 < appointment.pdf | tr -d '\n')
python3 run_example.py --send
```

The expected successful result is a `ready_for_archive` decision with a notification that contains the appointment id and does not repeat patient content.

## Why the boundary is explicit

The API response envelope is decoded before HTTP status handling, because a business rejection is useful information for the caller. Transport failures are raised, while a 429 response waits using `Retry-After` when supplied and otherwise uses exponential backoff. The request sends only `pdf`, `patterns`, and the explicit `POST` method defined for `pdf.redact`.

The small service is intentionally narrower than a generic PDF wrapper. A document kind is the business input, a redacted PDF is the state transition, and the notification is the observable output. A migration can therefore run the same decision function beside the incumbent worker, compare archive events during cutover, then switch traffic after the checklist below is complete.

## Cutover and rollback

1. Run the focused test and the local example in CI.
2. Send a representative, non-production document through the new worker and verify the archive result and notification wording.
3. Route one appointment-document category to this service while the incumbent remains available for the other categories.
4. Confirm that the archive event is emitted only after the redaction response is accepted.
5. Move the remaining categories, keeping the category switch in configuration.

Rollback is a configuration change: route new archive work back to the in-house worker, leave already accepted redacted documents in place, and inspect the notification log for appointments that need a follow-up. No patient data is included in the notification generated here.

## Verification

The focused test input is a `discharge_summary` request with a base64 PDF marker. It must select `patient_name` and `medical_record_number`, return `ready_for_archive`, and produce a notification without the PDF payload. Run:

```bash
python3 -m pytest -q tests/test_redact_service.py
```

The example uses only the `pdf.redact` capability, whose endpoint is `POST /v1/pdf/redact`; asynchronous PDF jobs can be checked with the documented job endpoint if a deployment returns a job id.

## Before this ships: Safe Appointment Document Archiving

The code stays simple on purpose — here's what to set up before going live: The details below apply to Safe Appointment Document Archiving.

**Account & key**

**Safe Appointment Document Archiving:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Safe Appointment Document Archiving: PDF**
- **Safe Appointment Document Archiving:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
