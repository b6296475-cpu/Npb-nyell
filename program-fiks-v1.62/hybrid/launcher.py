#!/usr/bin/env python3
"""Start the hybrid worker, then open the existing NPB NYELL desktop app."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
HYBRID_ROOT = Path(__file__).resolve().parent
RUST_ROOT = HYBRID_ROOT / "rust_engine"
PORT = 18761
SERVER_URL = "http://127.0.0.1:%d/health" % PORT
LOG_PATH = HYBRID_ROOT / "hybrid_runtime.log"


def log(message: str) -> None:
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with LOG_PATH.open("a", encoding="utf-8") as stream:
        stream.write("[%s] %s\n" % (stamp, message))


def rust_binary() -> Path:
    return RUST_ROOT / "target" / "release" / (
        "npb_file_engine.exe" if os.name == "nt" else "npb_file_engine"
    )


def build_rust_if_possible() -> bool:
    binary = rust_binary()
    source = RUST_ROOT / "src" / "main.rs"
    manifest = RUST_ROOT / "Cargo.toml"
    if binary.is_file():
        newest_source = max(source.stat().st_mtime, manifest.stat().st_mtime)
        if binary.stat().st_mtime >= newest_source:
            log("Rust engine sudah tersedia.")
            return True

    cargo = shutil.which("cargo")
    if not cargo:
        log("Cargo/Rust tidak ditemukan. File kecil tetap diproses Python; file besar memakai fallback Python.")
        return False

    log("Membangun Rust engine (build pertama dapat memerlukan akses internet untuk dependency Cargo).")
    try:
        result = subprocess.run(
            [cargo, "build", "--release"],
            cwd=str(RUST_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=600,
            check=False,
        )
        with LOG_PATH.open("a", encoding="utf-8") as stream:
            stream.write(result.stdout or "")
        ready = result.returncode == 0 and binary.is_file()
        log("Build Rust berhasil." if ready else "Build Rust gagal; Python fallback akan digunakan.")
        return ready
    except (OSError, subprocess.SubprocessError) as exc:
        log("Build Rust tidak dapat dijalankan: %s" % exc)
        return False


def service_ready() -> bool:
    try:
        with urllib.request.urlopen(SERVER_URL, timeout=1.0) as response:
            if response.status != 200:
                return False
            import json
            payload = json.loads(response.read().decode("utf-8"))
            return payload.get("status") == "ok" and "csv" in payload.get("supported", [])
    except (OSError, urllib.error.URLError):
        return False


def stop_process(process: subprocess.Popen[bytes] | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=4)
    except subprocess.TimeoutExpired:
        process.kill()


def main() -> int:
    if sys.version_info < (3, 8):
        print("NPB NYELL Hybrid memerlukan Python 3.8 atau lebih baru.")
        return 2

    app_exe = APP_ROOT / "NPB_NYELL.exe"
    if not app_exe.is_file():
        print("NPB_NYELL.exe tidak ditemukan. Letakkan RUN_HYBRID.bat di folder yang sama dengan EXE.")
        return 2

    build_rust_if_possible()

    server_process = None
    log_handle = LOG_PATH.open("ab")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        if not service_ready():
            server_process = subprocess.Popen(
                [sys.executable, str(HYBRID_ROOT / "server.py"), "--port", str(PORT)],
                cwd=str(APP_ROOT),
                stdin=subprocess.DEVNULL,
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                creationflags=flags,
            )

            for _ in range(40):
                if service_ready():
                    break
                if server_process.poll() is not None:
                    log("Python service berhenti saat startup.")
                    break
                time.sleep(0.25)

        if service_ready():
            log("Python coordinator siap. Port %s." % PORT)
        else:
            log("Python coordinator tidak siap. Aplikasi tetap dibuka dengan parser lama sebagai fallback.")

        print("Membuka NPB NYELL. Tutup aplikasi untuk mengakhiri layanan hybrid.")
        app = subprocess.Popen([str(app_exe)], cwd=str(APP_ROOT))
        return app.wait()
    except OSError as exc:
        print("Gagal menjalankan NPB NYELL: %s" % exc)
        log("Gagal menjalankan aplikasi: %s" % exc)
        return 1
    finally:
        stop_process(server_process)
        log_handle.close()


if __name__ == "__main__":
    raise SystemExit(main())
