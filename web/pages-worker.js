const pyodideURL = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
const converterURL = new URL("./pypy_to_codon.py", import.meta.url);

let runtime;

async function loadConverter() {
  const [module, response] = await Promise.all([
    import(`${pyodideURL}pyodide.mjs`),
    fetch(converterURL),
  ]);
  if (!response.ok) throw new Error("変換プログラムを読み込めませんでした。");
  const pyodide = await module.loadPyodide({ indexURL: pyodideURL });
  pyodide.FS.mkdir("/converter");
  pyodide.FS.writeFile("/converter/pypy_to_codon.py", await response.text());
  pyodide.runPython(`
from dataclasses import asdict
import json
import sys
import tokenize

sys.path.insert(0, "/converter")
from pypy_to_codon import convert_with_locations, decode_source

def convert_request(action, text):
    try:
        if action == "open":
            with open("/input.py", "rb") as stream:
                source = decode_source(stream.read())
            source = source.replace("\\r\\n", "\\n").replace("\\r", "\\n")
            return json.dumps({"result": {"source": source}})
        conversion = convert_with_locations(text)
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
  return { pyodide, convertRequest: pyodide.globals.get("convert_request") };
}

self.addEventListener("message", async ({ data: { id, action, payload } }) => {
  try {
    runtime ??= loadConverter().catch(() => {
      runtime = undefined;
      throw new Error("ブラウザ内の変換処理を読み込めませんでした。");
    });
    const { pyodide, convertRequest } = await runtime;
    if (action === "open") {
      pyodide.FS.writeFile("/input.py", new Uint8Array(payload));
      try {
        self.postMessage({ id, ...JSON.parse(convertRequest(action, "")) });
      } finally {
        pyodide.FS.unlink("/input.py");
      }
    } else {
      self.postMessage({ id, ...JSON.parse(convertRequest(action, payload)) });
    }
  } catch (error) {
    self.postMessage({ id, error: { message: error.message } });
  }
});
