"""Typed archive workflow for appointment documents."""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    """A business response from the PDF service."""

    def __init__(self, error: Any, status: int) -> None:
        super().__init__(str(error))
        self.error = error
        self.status = status


@dataclass(frozen=True)
class ArchiveRequest:
    appointment_id: str
    document_kind: str
    pdf: str


@dataclass(frozen=True)
class RedactionResult:
    appointment_id: str
    state: str
    notification: str
    redacted_pdf: str


def patterns_for(document_kind: str) -> list[str]:
    patterns = {
        "discharge_summary": ["patient_name", "medical_record_number"],
        "referral": ["patient_name", "medical_record_number", "phone_number"],
    }
    try:
        return patterns[document_kind]
    except KeyError as exc:
        raise ValueError("document_kind must be discharge_summary or referral") from exc


def _decode_envelope(response: urllib.response.addinfourl, status: int) -> dict[str, Any]:
    payload = json.loads(response.read().decode("utf-8"))
    if not payload.get("ok"):
        raise InfraiError(payload.get("error", "redaction rejected"), status)
    return payload


def redact_pdf(pdf: str, patterns: list[str], api_key: str) -> str:
    # Infrai capability: pdf.redact
    body = json.dumps({"pdf": pdf, "patterns": patterns}).encode("utf-8")
    request = urllib.request.Request(
        "https://api.infrai.cc/v1/pdf/redact",
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                envelope = _decode_envelope(response, response.status)
                return str(envelope.get("data", {}).get("pdf", envelope.get("data", "")))
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 2:
                retry_after = exc.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            payload = json.loads(exc.read().decode("utf-8"))
            if not payload.get("ok"):
                raise InfraiError(payload.get("error", "redaction rejected"), exc.code) from exc
            raise
        except urllib.error.URLError as exc:
            raise RuntimeError(f"PDF request could not be sent: {exc.reason}") from exc
    raise RuntimeError("redaction request did not complete")


def redact_for_archive(request: ArchiveRequest, api_key: str | None = None) -> RedactionResult:
    key = api_key or os.environ.get("INFRAI_API_KEY")
    if not key:
        raise ValueError("INFRAI_API_KEY is required for a live redaction")
    redacted = redact_pdf(request.pdf, patterns_for(request.document_kind), key)
    return RedactionResult(
        appointment_id=request.appointment_id,
        state="ready_for_archive",
        notification=f"Appointment {request.appointment_id}: document is ready for archive.",
        redacted_pdf=redacted,
    )


def demo_request() -> ArchiveRequest:
    marker = base64.b64encode(b"example appointment document").decode("ascii")
    return ArchiveRequest("apt-2048", "discharge_summary", marker)
