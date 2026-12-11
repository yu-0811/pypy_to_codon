#!/usr/bin/env python3
"""Serve the PyPy-to-Codon editor on the local machine."""

import argparse
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import tokenize

from pypy_to_codon import codon_build_command, convert_source, decode_source


WEB_DIR = Path(__file__).resolve().with_name("web")
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.css": ("app.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
}
MAX_SOURCE_BYTES = 1024 * 1024
BUILD_TIMEOUT = 30
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")
GENERATED_LOCATION = re.compile(r"(?:^|[\s/\\])converted\.py:(\d+)(?:\s+\([^)]*\)|:\d+)?\s*:\s*(.+)")


def build_source(source):
    try:
        with TemporaryDirectory(prefix="pypy-to-codon-web-") as directory:
            workspace = Path(directory)
            generated = workspace / "converted.py"
            generated.write_bytes(source.encode("utf-8"))
            executable = workspace / ("submission.exe" if os.name == "nt" else "submission")
            result = subprocess.run(
                codon_build_command("codon", generated, executable),
                cwd=workspace, input=b"", capture_output=True, timeout=BUILD_TIMEOUT,
            )
    except FileNotFoundError:
        return {"status": "unavailable", "diagnostics": [{"message": "codon が PATH に見つかりません。"}]}
    except subprocess.TimeoutExpired:
        return {"status": "unavailable", "diagnostics": [{"message": f"コンパイルが {BUILD_TIMEOUT} 秒を超えました。"}]}
    except OSError as error:
        return {"status": "unavailable", "diagnostics": [{"message": f"Codon を起動できませんでした。{error}"}]}

    diagnostics = []
    log = ANSI_ESCAPE.sub("", (result.stderr + result.stdout).decode("utf-8", errors="replace"))
    for row in log.splitlines():
        if not row.strip():
            continue
        location = GENERATED_LOCATION.search(row)
        if location:
            diagnostics.append({"line": int(location[1]), "message": location[2]})
        else:
            diagnostics.append({"message": row.strip()})
    if result.returncode and not diagnostics:
        diagnostics.append({"message": f"Codon が終了コード {result.returncode} を返しました。"})
    return {"status": "failed" if result.returncode else "passed", "diagnostics": diagnostics}


class EditorHandler(BaseHTTPRequestHandler):
    def send_bytes(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_bytes(status, body, "application/json; charset=utf-8")

    def do_GET(self):
        asset = ASSETS.get(self.path)
        if asset is None:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        filename, content_type = asset
        self.send_bytes(HTTPStatus.OK, (WEB_DIR / filename).read_bytes(), f"{content_type}; charset=utf-8")

    def do_POST(self):
        check = self.path == "/api/convert?check=1"
        if not check and self.path not in {"/api/convert", "/api/open"}:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        if check:
            host = self.headers.get("Host", "")
            origin = self.headers.get("Origin")
            if (not re.fullmatch(r"(?:127\.0\.0\.1|localhost)(?::[0-9]+)?", host, re.IGNORECASE)
                    or origin not in (None, f"http://{host}")):
                self.send_json(HTTPStatus.FORBIDDEN, {"message": "Web UI と同じローカル URL からコンパイルしてください。"})
                return
        try:
            size = int(self.headers.get("Content-Length", ""))
            if size < 0:
                raise ValueError
        except ValueError:
            self.send_json(HTTPStatus.BAD_REQUEST, {"message": "入力サイズを読み取れませんでした。"})
            return
        if size > MAX_SOURCE_BYTES:
            self.send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"message": "入力は 1 MiB 以下にしてください。"})
            return

        data = self.rfile.read(size)
        if len(data) != size:
            self.send_json(HTTPStatus.BAD_REQUEST, {"message": "入力を最後まで受信できませんでした。"})
            return
        try:
            if self.path == "/api/open":
                source = decode_source(data).replace("\r\n", "\n").replace("\r", "\n")
                self.send_json(HTTPStatus.OK, {"source": source})
                return
            source = data.decode("utf-8-sig")
            converted, diagnostics = convert_source(source)
            payload = {
                "source": converted,
                "diagnostics": [asdict(item) for item in diagnostics],
            }
            if check:
                payload["build"] = build_source(converted)
            self.send_json(HTTPStatus.OK, payload)
        except SyntaxError as error:
            self.send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {
                "message": error.msg,
                "line": error.lineno,
            })
        except tokenize.TokenError as error:
            message, (line, _) = error.args
            self.send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"message": message, "line": line})
        except (UnicodeError, LookupError):
            self.send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"message": "ファイルの文字コードを読み取れませんでした。"})
        except (ValueError, RecursionError) as error:
            self.send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"message": str(error)})


def main():
    parser = argparse.ArgumentParser(description="PyPy → Codon のローカルエディターを開きます")
    parser.add_argument("--port", type=int, default=8000, help="ポート番号。既定値は 8000")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port は 0 から 65535 までの値を指定してください")

    try:
        with ThreadingHTTPServer(("127.0.0.1", args.port), EditorHandler) as server:
            print(f"http://127.0.0.1:{server.server_port}/", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except OSError as error:
        parser.exit(1, f"Web UI を起動できませんでした。{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
