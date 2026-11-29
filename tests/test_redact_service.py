from src.redact_service import ArchiveRequest, patterns_for, redact_for_archive


def test_discharge_summary_is_redacted_before_archive(monkeypatch):
    captured = {}

    def fake_redact(pdf, patterns, api_key):
        captured.update(pdf=pdf, patterns=patterns, api_key=api_key)
        return "redacted-pdf"

    monkeypatch.setattr("src.redact_service.redact_pdf", fake_redact)
    result = redact_for_archive(ArchiveRequest("apt-7", "discharge_summary", "pdf-marker"), "test-key")

    assert captured == {
        "pdf": "pdf-marker",
        "patterns": ["patient_name", "medical_record_number"],
        "api_key": "test-key",
    }
    assert result.state == "ready_for_archive"
    assert result.notification == "Appointment apt-7: document is ready for archive."
    assert result.redacted_pdf == "redacted-pdf"

