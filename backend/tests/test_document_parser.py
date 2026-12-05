"""Unit tests for the modular DocumentProcessor."""

import json
import pytest

from app.services.document_parser import DocumentParseError, DocumentProcessor


def test_parse_markdown_and_txt() -> None:
    processor = DocumentProcessor()
    doc = processor.process_bytes(
        "brief.md",
        b"# Client Portal\nUsers must log in with OAuth and export CSV reports.",
    )
    assert doc.file_format == ".md"
    assert "Client Portal" in doc.extracted_text
    assert "OAuth" in doc.extracted_text


def test_parse_json_document() -> None:
    processor = DocumentProcessor()
    payload = json.dumps(
        {
            "project": "Inventory Sync",
            "features": ["Barcode scan", "CSV export to PostgreSQL"],
            "timeline": "4 weeks",
        }
    ).encode("utf-8")
    doc = processor.process_bytes("requirements.json", payload)
    assert doc.file_format == ".json"
    assert "project: Inventory Sync" in doc.extracted_text
    assert "Barcode scan" in doc.extracted_text


def test_parse_csv_document() -> None:
    processor = DocumentProcessor()
    csv_bytes = b"Feature,Priority,Notes\nOAuth Login,High,Support Google SSO\nPDF Export,Medium,Weekly summary\n"
    doc = processor.process_bytes("scope.csv", csv_bytes)
    assert doc.file_format == ".csv"
    assert "Feature: OAuth Login" in doc.extracted_text
    assert "Priority: High" in doc.extracted_text


def test_rejects_unsupported_empty_and_oversized_files() -> None:
    processor = DocumentProcessor(max_bytes=128)

    with pytest.raises(DocumentParseError) as empty_exc:
        processor.process_bytes("empty.txt", b"")
    assert empty_exc.value.code == "EMPTY_FILE"

    with pytest.raises(DocumentParseError) as type_exc:
        processor.process_bytes("spec.exe", b"binary content 1234567890")
    assert type_exc.value.code == "UNSUPPORTED_FILE_TYPE"
    assert type_exc.value.status_code == 415

    with pytest.raises(DocumentParseError) as size_exc:
        processor.process_bytes("huge.txt", b"a" * 200)
    assert size_exc.value.code == "FILE_TOO_LARGE"
    assert size_exc.value.status_code == 413


def test_rejects_malformed_json() -> None:
    processor = DocumentProcessor()
    with pytest.raises(DocumentParseError) as exc:
        processor.process_bytes("broken.json", b"{invalid json")
    assert exc.value.code == "INVALID_JSON_DOCUMENT"


def test_rejects_binary_disguised_as_txt_and_deep_json_and_sanitizes_filename() -> None:
    processor = DocumentProcessor()

    with pytest.raises(DocumentParseError) as bin_exc:
        processor.process_bytes("disguised.txt", b"MZ\x00\x00binary_data_123456789")
    assert bin_exc.value.code == "BINARY_CONTENT_NOT_ALLOWED"
    assert bin_exc.value.status_code == 415

    deep_json = ("[" * 40 + '"value"' + "]" * 40).encode("utf-8")
    with pytest.raises(DocumentParseError) as depth_exc:
        processor.process_bytes("deep.json", deep_json)
    assert depth_exc.value.code == "JSON_TOO_DEEP"

    doc = processor.process_bytes(
        "../../folder/client_spec.txt",
        b"Build a React portal with FastAPI and PostgreSQL storage for 100 users.",
    )
    assert doc.filename == "client_spec.txt"
