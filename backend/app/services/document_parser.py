"""Modular document-processing pipeline for extracting text from uploaded client files."""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Callable


class DocumentParseError(Exception):
    """Raised when an uploaded document cannot be parsed or fails validation."""

    def __init__(self, message: str, code: str = "DOCUMENT_PARSE_ERROR", status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


@dataclass(frozen=True)
class ParsedDocument:
    """Normalized text extracted from an uploaded document."""

    filename: str
    file_format: str
    extracted_text: str
    byte_size: int


ParserFunc = Callable[[bytes, str], str]


def _sanitize_filename(filename: str | None) -> str:
    raw_name = (filename or "uploaded_brief.txt").strip()
    # Strip both POSIX and Windows directory prefixes safely
    base = PureWindowsPath(PurePosixPath(raw_name).name).name
    cleaned = re.sub(r"[\x00-\x1f\x7f<>:\"/\\|?*]+", "_", base).strip()
    return cleaned or "uploaded_brief.txt"


def _decode_text_bytes(raw: bytes) -> str:
    if b"\x00" in raw:
        raise DocumentParseError(
            "Binary content detected. Please upload a plain text, Markdown, CSV, or JSON document.",
            code="BINARY_CONTENT_NOT_ALLOWED",
            status_code=415,
        )

    decoded: str | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            decoded = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if decoded is None:
        raise DocumentParseError(
            "Unable to decode file as readable UTF-8 or Latin-1 text.",
            code="UNREADABLE_ENCODING",
        )

    sample = decoded[:4096]
    if sample:
        control_chars = sum(1 for ch in sample if ord(ch) < 32 and ch not in ("\t", "\n", "\r"))
        if control_chars / len(sample) > 0.05:
            raise DocumentParseError(
                "File appears to contain binary or non-text control characters.",
                code="BINARY_CONTENT_NOT_ALLOWED",
                status_code=415,
            )
    return decoded


def _parse_plain_text(raw: bytes, filename: str) -> str:
    return _decode_text_bytes(raw).strip()


def _parse_json(raw: bytes, filename: str) -> str:
    text = _decode_text_bytes(raw)
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise DocumentParseError(
            f"Invalid JSON in '{filename}': {exc.msg} (line {exc.lineno}).",
            code="INVALID_JSON_DOCUMENT",
        ) from exc

    lines: list[str] = []
    max_depth = 32
    max_lines = 2000

    def flatten(node: object, prefix: str = "", depth: int = 0) -> None:
        if len(lines) >= max_lines:
            return
        if depth > max_depth:
            raise DocumentParseError(
                f"JSON document '{filename}' exceeds maximum nesting depth ({max_depth}).",
                code="JSON_TOO_DEEP",
            )
        if isinstance(node, dict):
            for key, value in node.items():
                label = f"{prefix}.{key}" if prefix else str(key)
                flatten(value, label, depth + 1)
        elif isinstance(node, list):
            for idx, item in enumerate(node, start=1):
                if isinstance(item, (dict, list)):
                    flatten(item, f"{prefix}[{idx}]", depth + 1)
                elif item is not None and str(item).strip():
                    lines.append(f"- {prefix}: {str(item).strip()}" if prefix else f"- {str(item).strip()}")
        elif node is not None and str(node).strip():
            lines.append(f"{prefix}: {str(node).strip()}" if prefix else str(node).strip())

    flatten(payload)
    return "\n".join(lines).strip()


def _parse_csv(raw: bytes, filename: str) -> str:
    text = _decode_text_bytes(raw)
    reader = csv.reader(io.StringIO(text))
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        return ""

    headers = [cell.strip() for cell in rows[0]]
    lines: list[str] = []
    if len(rows) == 1:
        return ", ".join(headers)

    for row_idx, row in enumerate(rows[1:], start=1):
        pairs = []
        for idx, cell in enumerate(row):
            value = cell.strip()
            if not value:
                continue
            header = headers[idx] if idx < len(headers) and headers[idx] else f"Column {idx + 1}"
            pairs.append(f"{header}: {value}")
        if pairs:
            lines.append(f"- Row {row_idx} | " + "; ".join(pairs))
    return "\n".join(lines).strip()


class DocumentProcessor:
    """Extensible registry-based document parser for uploaded briefs."""

    def __init__(self, max_bytes: int = 2 * 1024 * 1024, min_chars: int = 15) -> None:
        self.max_bytes = max_bytes
        self.min_chars = min_chars
        self._parsers: dict[str, ParserFunc] = {
            ".txt": _parse_plain_text,
            ".md": _parse_plain_text,
            ".markdown": _parse_plain_text,
            ".json": _parse_json,
            ".csv": _parse_csv,
        }

    @property
    def supported_formats(self) -> list[str]:
        return sorted(self._parsers.keys())

    def register_parser(self, extension: str, parser: ParserFunc) -> None:
        ext = extension.lower() if extension.startswith(".") else f".{extension.lower()}"
        self._parsers[ext] = parser

    def process_bytes(self, filename: str | None, raw: bytes) -> ParsedDocument:
        clean_name = _sanitize_filename(filename)
        ext = Path(clean_name).suffix.lower()

        if not raw:
            raise DocumentParseError("Uploaded file is empty.", code="EMPTY_FILE")

        if len(raw) > self.max_bytes:
            max_mb = round(self.max_bytes / (1024 * 1024), 2)
            raise DocumentParseError(
                f"Uploaded file '{clean_name}' exceeds the {max_mb} MB limit.",
                code="FILE_TOO_LARGE",
                status_code=413,
            )

        if ext not in self._parsers:
            supported = ", ".join(self.supported_formats)
            raise DocumentParseError(
                f"Unsupported file format '{ext or 'unknown'}'. Supported formats in the free MVP: {supported}.",
                code="UNSUPPORTED_FILE_TYPE",
                status_code=415,
            )

        extracted = self._parsers[ext](raw, clean_name)
        meaningful_words = re.findall(r"[A-Za-z0-9]{2,}", extracted)
        if len(extracted.strip()) < self.min_chars or len(meaningful_words) < 3:
            raise DocumentParseError(
                f"Document '{clean_name}' did not contain enough readable requirement text (minimum {self.min_chars} characters and 3 words).",
                code="INSUFFICIENT_DOCUMENT_TEXT",
                status_code=422,
            )

        return ParsedDocument(
            filename=clean_name,
            file_format=ext,
            extracted_text=extracted,
            byte_size=len(raw),
        )
