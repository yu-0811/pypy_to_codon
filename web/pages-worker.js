const pyodideURL = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
const converterURL = new URL("./pypy_to_codon.py", import.meta.url);

let runtime;

async function loadConverter() {
  const [module, response, ir, libraries, catalog] = await Promise.all([
    import(`${pyodideURL}pyodide.mjs`),
    fetch(converterURL),
    fetch(new URL("./pypy_ir.py", import.meta.url)),
    fetch(new URL("./pypy_libraries.py", import.meta.url)),
    fetch(new URL("./libraries.json", import.meta.url)),
  ]);
  if (!response.ok || !ir.ok || !libraries.ok || !catalog.ok) throw new Error("変換プログラムを読み込めませんでした。");
  const pyodide = await module.loadPyodide({ indexURL: pyodideURL });
  pyodide.FS.mkdir("/converter");
  pyodide.FS.writeFile("/converter/pypy_ir.py", await ir.text());
  pyodide.FS.writeFile("/converter/pypy_libraries.py", await libraries.text());
  pyodide.FS.writeFile("/converter/libraries.json", await catalog.text());
  pyodide.FS.writeFile("/converter/pypy_to_codon.py", await response.text());
  pyodide.runPython(`
from dataclasses import asdict
import json
import sys
import tokenize

sys.path.insert(0, "/converter")
from pypy_to_codon import convert_with_locations, decode_source

def convert_request(action, text, target="codon"):
    try:
        if action == "open":
            with open("/input.py", "rb") as stream:
                source = decode_source(stream.read())
            source = source.replace("\\r\\n", "\\n").replace("\\r", "\\n")
            return json.dumps({"result": {"source": source}})
        conversion = convert_with_locations(text, target=target)
        return json.dumps({"result": {"source": conversion.source, "line_map": conversion.line_map,
                                      "diagnostics": [asdict(item) for item in conversion.diagnostics]}})
    except SyntaxError as error:
        return json.dumps({"error": {"message": error.msg, "line": error.lineno}})
    except tokenize.TokenError as error:
        message, (line, _) = error.args
        return json.dumps({"error": {"message": message, "line": line}})
    except (UnicodeError, LookupError):
        return json.dumps({"error": {"message": "ファイルの文字コードを読み取れませんでした。"}})
    except (ValueError, RecursionError) as error:
        return json.dumps({"error": {"message": str(error)}})
`);
  let cppLoaded = false;
  async function loadCpp() {
    if (cppLoaded) return;
    const response = await fetch(new URL("./pypy_to_cpp.py", import.meta.url));
    if (!response.ok) throw new Error("C++ 変換プログラムを読み込めませんでした。");
    pyodide.FS.writeFile("/converter/pypy_to_cpp.py", await response.text());
    cppLoaded = true;
  }
  return { pyodide, loadCpp, convertRequest: pyodide.globals.get("convert_request") };
}

self.addEventListener("message", async ({ data: { id, action, payload, target } }) => {
  try {
    runtime ??= loadConverter().catch(() => {
      runtime = undefined;
      throw new Error("ブラウザ内の変換処理を読み込めませんでした。");
    });
    const { pyodide, loadCpp, convertRequest } = await runtime;
    if (action === "open") {
      pyodide.FS.writeFile("/input.py", new Uint8Array(payload));
      try {
        self.postMessage({ id, ...JSON.parse(convertRequest(action, "")) });
      } finally {
        pyodide.FS.unlink("/input.py");
      }
    } else {
      if (target === "cpp") await loadCpp();
      self.postMessage({ id, ...JSON.parse(convertRequest(action, payload, target)) });
    }
  } catch (error) {
    self.postMessage({ id, error: { message: error.message } });
  }
});
