#!/usr/bin/env python3
"""Local Python coordinator for the NPB NYELL Python + Rust file pipeline.

The service binds only to 127.0.0.1 and exposes a small, fixed API. It does not
accept arbitrary paths or shell commands. Small delimited files are parsed in
Python; files at or above the configured threshold are delegated to Rust.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
RUST_EXE = ROOT / "rust_engine" / "target" / "release" / (
    "npb_file_engine.exe" if os.name == "nt" else "npb_file_engine"
)
DEFAULT_THRESHOLD = 1024 * 1024
MAX_REQUEST_BYTES = 256 * 1024 * 1024


def choose_delimiter(text: str, mode: str) -> str:
    if mode == "tab":
        return "\t"
    if mode == "semicolon":
        return ";"
    if mode == "comma":
        return ","
    first = text.split("\n", 1)[0].rstrip("\r")
    return ";" if first.count(";") > first.count(",") else ","


def parse_csv_compatible(text: str, mode: str = "auto") -> list[list[str]]:
    """Mirror the application's parseCSV() indexing and quote handling."""
    if text.startswith("\ufeff"):
        text = text[1:]
    delimiter = choose_delimiter(text, mode)

    rows: list[list[str]] = []
    row: list[str] = []
    field_start = 0
    i = 0
    size = len(text)
    quoted = False
    quote_seen = False
    buffer = ""

    def end_field(end: int) -> None:
        nonlocal buffer, quote_seen, field_start
        if quote_seen:
            value = buffer
            buffer = ""
            if end > field_start:
                value += text[field_start:end]
        else:
            value = text[field_start:end]
        row.append(value)
        quote_seen = False
        field_start = end + 1

    while i < size:
        ch = text[i]
        if quoted:
            if ch == '"':
                if i + 1 < size and text[i + 1] == '"':
                    buffer += text[field_start:i + 1]
                    field_start = i + 2
                    i += 1
                else:
                    buffer += text[field_start:i]
                    quoted = False
                    field_start = i + 1
        elif ch == '"':
            buffer += text[field_start:i]
            quoted = True
            quote_seen = True
            field_start = i + 1
        elif ch == delimiter:
            end_field(i)
        elif ch == "\n":
            line_end = i
            if line_end > field_start and ord(text[line_end - 1]) == 13:
                line_end -= 1
            end_field(line_end)
            rows.append(row)
            row = []
            field_start = i + 1
        i += 1

    final_end = size
    if final_end > field_start and ord(text[final_end - 1]) == 13:
        final_end -= 1
    end_field(final_end)
    if any(value != "" for value in row):
        rows.append(row)
    return rows


class HybridHandler(BaseHTTPRequestHandler):
    server_version = "NPB-Hybrid/1.0"

    def log_message(self, fmt: str, *args: object) -> None:
        logging.info("%s - %s", self.client_address[0], fmt % args)

    def _cors(self) -> None:
        origin = self.headers.get("Origin", "")
        if origin == "null":
            self.send_header("Access-Control-Allow-Origin", "null")
        elif origin:
            from urllib.parse import urlparse
            host = (urlparse(origin).hostname or "").lower()
            if host in {"127.0.0.1", "localhost"}:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")

    def _send(self, status: int, payload: object) -> None:
        data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self) -> None:
        route = urlsplit(self.path).path
        if route != "/health":
            self._send(404, {"error": "Endpoint tidak ditemukan."})
            return
        self._send(200, {
            "status": "ok",
            "python": sys.version.split()[0],
            "rust_ready": RUST_EXE.is_file(),
            "rust_engine": RUST_EXE.name if RUST_EXE.is_file() else None,
            "heavy_threshold_bytes": DEFAULT_THRESHOLD,
            "supported": ["csv", "tsv", "txt"],
        })

    def do_POST(self) -> None:
        route_parts = urlsplit(self.path)
        if route_parts.path != "/v1/csv/parse":
            self._send(404, {"error": "Endpoint tidak ditemukan."})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send(400, {"error": "Content-Length tidak valid."})
            return
        if length < 0 or length > MAX_REQUEST_BYTES:
            self._send(413, {"error": "Ukuran file melebihi batas layanan hybrid (256 MB)."})
            return

        body = self.rfile.read(length)
        if len(body) != length:
            self._send(400, {"error": "Data file tidak lengkap diterima."})
            return

        query = parse_qs(route_parts.query)
        mode = (query.get("delimiter") or ["auto"])[0].lower()
        if mode not in {"auto", "comma", "semicolon", "tab"}:
            self._send(400, {"error": "Delimiter tidak didukung."})
            return

        # Preserve the same UTF-8 text interpretation used by File.text().
        text = body.decode("utf-8-sig", errors="replace")
        engine = "python"
        rows: list[list[str]]

        if len(body) >= DEFAULT_THRESHOLD and RUST_EXE.is_file():
            try:
                completed = subprocess.run(
                    [str(RUST_EXE), mode],
                    input=body,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                    timeout=180,
                )
                if completed.returncode == 0:
                    rust_result = json.loads(completed.stdout.decode("utf-8"))
                    candidate = rust_result.get("rows")
                    if isinstance(candidate, list):
                        rows = candidate
                        engine = "rust"
                    else:
                        raise ValueError("Format hasil Rust tidak valid.")
                else:
                    logging.warning(
                        "Rust engine gagal (code %s): %s",
                        completed.returncode,
                        completed.stderr.decode("utf-8", errors="replace")[:1000],
                    )
                    rows = parse_csv_compatible(text, mode)
            except (OSError, subprocess.SubprocessError, ValueError, json.JSONDecodeError) as exc:
                logging.warning("Fallback parser Python digunakan: %s", exc)
                rows = parse_csv_compatible(text, mode)
        else:
            rows = parse_csv_compatible(text, mode)

        self._send(200, {
            "rows": rows,
            "engine": engine,
            "bytes": len(body),
            "threshold_bytes": DEFAULT_THRESHOLD,
        })


def main() -> int:
    parser = argparse.ArgumentParser(description="NPB NYELL hybrid file service")
    parser.add_argument("--port", type=int, default=18761)
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(ROOT / "hybrid_runtime.log", encoding="utf-8")],
    )
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), HybridHandler)
    except OSError as exc:
        logging.error("Tidak dapat membuka port %s: %s", args.port, exc)
        return 2

    server.daemon_threads = True
    logging.info("Hybrid service aktif pada 127.0.0.1:%s (Rust ready=%s)", args.port, RUST_EXE.is_file())
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
