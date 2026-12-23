from http.client import HTTPResponse
from io import BytesIO
import json
import shutil
import unittest
from unittest.mock import patch

from pypy_to_codon import convert_source
from web_ui import EditorHandler, MAX_SOURCE_BYTES


class QuietEditorHandler(EditorHandler):
    def log_message(self, format, *args):
        pass


class MemoryConnection:
    def __init__(self, data):
        self.incoming = data
        self.outgoing = bytearray()

    def makefile(self, *args):
        return BytesIO(self.incoming)

    def sendall(self, data):
        self.outgoing.extend(data)


class EditorHTTPTest(unittest.TestCase):
    def request(self, method, path, body=b"", *, size=None, origin=None):
        length = len(body) if size is None else size
        headers = f"{method} {path} HTTP/1.1\r\nHost: localhost\r\nContent-Length: {length}\r\n"
        if origin is not None:
            headers += f"Origin: {origin}\r\n"
        connection = MemoryConnection((headers + "\r\n").encode("ascii") + body)
        QuietEditorHandler(connection, ("local", 0), None)
        with HTTPResponse(MemoryConnection(connection.outgoing)) as response:
            response.begin()
            return response.status, response.headers, response.read()

    def test_serves_editor_and_assets(self):
        for path, media, marker in (
            ("/", "text/html", b'id="source"'),
            ("/app.css", "text/css", b".editors"),
            ("/app.js", "text/javascript", b"/api/convert"),
        ):
            with self.subTest(path=path):
                status, headers, body = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertEqual(headers.get_content_type(), media)
                self.assertIn(marker, body)

    def test_returns_shared_conversion_and_original_warning_line(self):
        source = "import sys\nprint(int(sys.stdin.buffer.readline()))\n"
        status, _, body = self.request("POST", "/api/convert", source.encode())
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(result["source"], convert_source(source)[0])
        self.assertTrue(result["source"].startswith("# Converted by https://github.com/yu-0811/pypy_to_codon\n"))
        self.assertIn("# import sys\n# print(int(sys.stdin.buffer.readline()))\n", result["source"])
        self.assertEqual(result["diagnostics"][0]["line"], 2)
        self.assertEqual(result["line_map"][-2], 2)

    def test_reports_syntax_error_with_original_line(self):
        status, _, body = self.request("POST", "/api/convert", b"# note\nif True print(3)\n")
        self.assertEqual(status, 422)
        self.assertEqual(json.loads(body)["line"], 2)

    def test_cpp_conversion_and_diagnostics(self):
        path = "/api/convert?target=cpp"
        source = 'from math import isqrt\nprint(isqrt(int(input())))\n'
        status, _, body = self.request("POST", path, source.encode())
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["source"], convert_source(source, target="cpp")[0])
        status, _, body = self.request("POST", path, b"n = 1\nclass X: pass\n")
        self.assertEqual(status, 422)
        self.assertEqual(json.loads(body)["line"], 2)

    def test_cpp_compiler_selection_and_origin(self):
        path = "/api/convert?target=cpp&check=1"
        with patch("web_ui.subprocess.run", side_effect=FileNotFoundError) as run:
            status, _, _ = self.request("POST", path, b"print(1)", origin="https://example.com")
            self.assertEqual(status, 403)
            run.assert_not_called()
            status, _, body = self.request("POST", path, b"print(1)")
            self.assertEqual(status, 200)
            command = run.call_args.args[0]
            self.assertEqual(command[0], "g++")
            self.assertIn("-std=gnu++20", command)
            self.assertTrue(command[-1].endswith(".cpp"))
            result = json.loads(body)
            self.assertEqual(result["build"]["status"], "unavailable")
            self.assertIn("g++", result["build"]["diagnostics"][0]["message"])
            self.assertIn("int main()", result["source"])

    def test_unknown_target_is_rejected(self):
        with patch("web_ui.subprocess.run") as run:
            status, _, _ = self.request("POST", "/api/convert?check=1&target=other", b"print(0)")
            self.assertNotEqual(status, 200)
            run.assert_not_called()

    @unittest.skipUnless(shutil.which("codon"), "requires Codon")
    def test_compiles_converted_source_without_running_it(self):
        source = b"from collections import defaultdict\nprev = defaultdict(list)\nprint(input())\n"
        status, _, body = self.request("POST", "/api/convert?check=1", source, origin="http://localhost")
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["build"], {"status": "passed", "diagnostics": []})
        self.assertEqual(result["diagnostics"][0]["line"], 2)

    @unittest.skipUnless(shutil.which("codon"), "requires Codon")
    def test_returns_build_error_locations_in_converted_source(self):
        source = b"import sys\nline = sys.stdin.readline()\nprint(unknown_name)\n"
        status, _, body = self.request("POST", "/api/convert?check=1", source)
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["build"]["status"], "failed")
        error = result["build"]["diagnostics"][0]
        self.assertIn("unknown_name", error["message"])
        self.assertEqual(result["source"].splitlines()[error["line"] - 1], "print(unknown_name)")
        self.assertEqual(error["source_line"], 3)
        self.assertEqual(error["source_text"], "print(unknown_name)")
        self.assertEqual(result["line_map"][error["line"] - 1], 3)

    def test_preserves_conversion_if_compiler_is_unavailable(self):
        with patch("web_ui.subprocess.run", side_effect=FileNotFoundError):
            status, _, body = self.request("POST", "/api/convert?check=1", b"print(42)\n")
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["source"], convert_source("print(42)\n")[0])
        self.assertEqual(result["build"]["status"], "unavailable")

    def test_rejects_cross_origin_build_request(self):
        status, _, _ = self.request("POST", "/api/convert?check=1", b"print(42)\n", origin="https://example.com")
        self.assertEqual(status, 403)

    def test_opens_a_file_with_a_python_encoding_cookie(self):
        original = '# coding: latin-1\r\nprint("café")\r\n'
        status, _, body = self.request("POST", "/api/open", original.encode("latin-1"))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["source"], '# coding: utf-8\nprint("café")\n')

    def test_rejects_an_oversize_request_without_reading_the_body(self):
        status, _, _ = self.request("POST", "/api/convert", size=MAX_SOURCE_BYTES + 1)
        self.assertEqual(status, 413)


if __name__ == "__main__":
    unittest.main()
