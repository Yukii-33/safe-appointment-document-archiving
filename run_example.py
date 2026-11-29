from __future__ import annotations

import argparse
import os

from src.redact_service import demo_request, redact_for_archive


def main() -> None:
    parser = argparse.ArgumentParser(description="Redact an appointment document before archive")
    parser.add_argument("--send", action="store_true", help="send the example document to Infrai")
    args = parser.parse_args()
    request = demo_request()
    if not args.send:
        print("decision=redaction_required")
        print(f"appointment={request.appointment_id} document_kind={request.document_kind}")
        return
    result = redact_for_archive(request, os.environ.get("INFRAI_API_KEY"))
    print(f"state={result.state}")
    print(result.notification)


if __name__ == "__main__":
    main()

