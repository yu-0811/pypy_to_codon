"use strict";

const SAMPLE = `import sys
from math import isqrt

sys.setrecursionlimit(10**6)
input = sys.stdin.buffer.readline

n = int(input())
print(isqrt(n))
`;

const byId = (id) => document.getElementById(id);
const browserOnly = document.documentElement.dataset.mode === "pages";
const source = byId("source");
const output = byId("output");
const filePicker = byId("file-picker");
const convertButton = byId("convert");
const copyButton = byId("copy");
const saveButton = byId("save");
const diagnosticsList = byId("diagnostics-list");
const outputLine = byId("output-line");
const jumpSource = byId("jump-source");

let target = "codon";
let language = "Codon";
let revision = 0;
let lineMap = [];
let sourceName = "main.py";
let worker;
let workerRequestId = 0;
const pendingRequests = new Map();

if (navigator.platform.startsWith("Mac")) {
  byId("shortcut").textContent = "⌘ ↵";
}

function editorView(field, lines, count) {
  function syncScroll() {
    lines.style.transform = `translateY(${-field.scrollTop}px)`;
  }

  function update(errorLines = new Set()) {
    const number = field.value ? field.value.split("\n").length : 0;
    const numbers = Array.from({ length: Math.max(1, number) }, (_, i) => i + 1);
    lines.replaceChildren();
    let start = 0;
    for (const line of [...errorLines].sort((a, b) => a - b)) {
      if (line > number) break;
      const mark = document.createElement("span");
      mark.className = "error-line";
      mark.textContent = line;
      if (line > start + 1) lines.append(numbers.slice(start, line - 1).join("\n") + "\n");
      lines.append(mark);
      if (line < number) lines.append("\n");
      start = line;
    }
    lines.append(numbers.slice(start).join("\n"));
    count.textContent = `${number} 行`;
    syncScroll();
  }

  field.addEventListener("scroll", syncScroll);
  return update;
}

const updateSource = editorView(source, byId("source-lines"), byId("source-count"));
const updateOutput = editorView(output, byId("output-lines"), byId("output-count"));

function showOutput(text, locations = []) {
  lineMap = locations;
  byId("line-lookup").hidden = !locations.length;
  outputLine.value = "";
  outputLine.max = String(locations.length);
  updateLocation();
  output.value = text;
  output.scrollTop = 0;
  output.scrollLeft = 0;
  copyButton.disabled = !text;
  saveButton.disabled = !text;
  byId("output-notice").textContent = "";
}

function updateLocation() {
  const line = lineMap[outputLine.valueAsNumber - 1];
  jumpSource.disabled = !line;
  jumpSource.textContent = line ? `入力 ${line} 行目へ` : outputLine.value ? "対応する入力行なし" : "入力行へ";
}

outputLine.addEventListener("input", updateLocation);
jumpSource.addEventListener("click", () => selectLine(source, lineMap[outputLine.valueAsNumber - 1]));
outputLine.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.ctrlKey && !event.metaKey) jumpSource.click();
});
function syncOutputLine() {
  outputLine.value = output.value.slice(0, output.selectionStart).split("\n").length;
  updateLocation();
}
output.addEventListener("click", syncOutputLine);
output.addEventListener("keyup", syncOutputLine);

function selectLine(field, number) {
  const lines = field.value.split("\n");
  const index = Math.min(number - 1, lines.length - 1);
  const start = lines.slice(0, index).reduce((offset, line) => offset + line.length + 1, 0);
  field.focus();
  field.setSelectionRange(start, start + lines[index].length);
  if (field === output) syncOutputLine();
  const lineHeight = Number.parseFloat(getComputedStyle(field).lineHeight);
  field.scrollTop = Math.max(0, index * lineHeight - field.clientHeight / 3);
}

function showDiagnostics(state, status, items = []) {
  byId("diagnostics-heading").closest(".diagnostics").dataset.state = state;
  byId("diagnostics-status").textContent = status;
  const count = byId("diagnostics-count");
  const labels = { error: "エラー", unavailable: "未確認" };
  count.textContent = labels[state] ?? `警告 ${items.length} 件`;
  count.hidden = items.length === 0;
  diagnosticsList.hidden = items.length === 0;
  const inputErrors = new Set();
  const outputErrors = new Set();
  diagnosticsList.replaceChildren(...items.map(({ line, message, generated, source_line, source_text, warning }) => {
    const row = document.createElement("li");
    const isError = state === "error" && !warning;
    if (isError) row.className = "diagnostic-error";
    const locations = document.createElement("div");
    locations.className = "diagnostic-locations";
    function addLocation(field, number) {
      if (!Number.isInteger(number) || number <= 0) return;
      if (isError) (field === output ? outputErrors : inputErrors).add(number);
      const location = document.createElement("button");
      location.type = "button";
      location.className = "diagnostic-location";
      location.textContent = `${field === output ? "出力 " : "入力 "}${number} 行目`;
      location.addEventListener("click", () => selectLine(field, number));
      locations.append(location);
    }
    addLocation(source, generated ? source_line : line);
    if (generated) addLocation(output, line);
    if (locations.childElementCount) row.append(locations);
    const content = document.createElement("span");
    content.textContent = message;
    if (source_text) {
      const snippet = document.createElement("code");
      snippet.textContent = source_text.trim();
      content.append(snippet);
    }
    row.append(content);
    return row;
  }));
  updateSource(inputErrors);
  updateOutput(outputErrors);
}

function setBusy(state) {
  convertButton.disabled = state === "converting" || state === "opening" || !source.value.trim();
  byId("convert-label").textContent = state === "converting" ? "確認中…" : "変換する";
}

function sourceChanged() {
  revision += 1;
  showOutput("");
  showDiagnostics("idle", browserOnly
    ? "変換をブラウザ内で行い、変換時の警告を表示します。"
    : `変換時の警告と ${language} のコンパイル結果を表示します。`);
  setBusy("idle");
}

function loadSource(text, name) {
  sourceName = name;
  byId("source-file").textContent = name;
  byId("source-file").title = name;
  source.value = text;
  source.scrollTop = 0;
  source.scrollLeft = 0;
  sourceChanged();
}

async function request(path, body) {
  let response;
  try {
    response = await fetch(path, { method: "POST", body });
  } catch {
    throw new Error("ローカルサーバーへ接続できませんでした。");
  }
  const result = await response.json();
  if (!response.ok) {
    const error = new Error(result.message);
    error.line = result.line;
    throw error;
  }
  return result;
}

function workerForConversion() {
  if (worker) return worker;
  const current = new Worker(new URL("./pages-worker.js", document.baseURI), { type: "module" });
  current.addEventListener("message", ({ data }) => {
    const request = pendingRequests.get(data.id);
    if (!request) return;
    pendingRequests.delete(data.id);
    if (data.error) {
      const error = new Error(data.error.message);
      error.line = data.error.line;
      request.reject(error);
    } else {
      request.resolve(data.result);
    }
  });
  current.addEventListener("error", () => {
    const error = new Error("ブラウザ内の変換処理を起動できませんでした。");
    for (const request of pendingRequests.values()) request.reject(error);
    pendingRequests.clear();
    current.terminate();
    worker = undefined;
  });
  worker = current;
  return worker;
}

async function requestInBrowser(action, data) {
  const size = typeof data === "string" ? new TextEncoder().encode(data).byteLength : data.size;
  if (size > 1024 * 1024) throw new Error("入力は 1 MiB 以下にしてください。");
  const payload = action === "open" ? await data.arrayBuffer() : data;
  const current = workerForConversion();
  const id = ++workerRequestId;
  const transfer = action === "open" ? [payload] : [];
  return new Promise((resolve, reject) => {
    pendingRequests.set(id, { resolve, reject });
    try {
      current.postMessage({ id, action, payload, target }, transfer);
    } catch (error) {
      pendingRequests.delete(id);
      reject(error);
    }
  });
}

async function convert() {
  if (convertButton.disabled) return;

  const current = ++revision;
  setBusy("converting");
  showOutput("");
  showDiagnostics("busy", browserOnly ? "ブラウザ内で変換しています…" : `変換したコードを ${language} でコンパイルしています…`);
  try {
    const result = browserOnly
      ? await requestInBrowser("convert", source.value)
      : await request(`/api/convert?check=1&target=${target}`, source.value);
    if (current !== revision) return;
    showOutput(result.source, result.line_map);
    if (browserOnly) {
      showDiagnostics(result.diagnostics.length ? "warning" : "success", "変換しました。", result.diagnostics);
      return;
    }
    const items = [
      ...result.diagnostics.map((item) => ({ ...item, warning: true })),
      ...result.build.diagnostics.map((item) => ({
        ...item, generated: true, warning: /^(warning|note):/i.test(item.message),
      })),
    ];
    const buildStates = {
      passed: [items.length ? "warning" : "success", `${language} のコンパイルに成功しました。`],
      failed: ["error", `${language} のコンパイルに失敗しました。`],
      unavailable: ["unavailable", `変換しました。${language} のコンパイルは未確認です。`],
    };
    showDiagnostics(...buildStates[result.build.status], items);
  } catch (error) {
    if (current === revision) showDiagnostics("error", "変換に失敗しました。", [error]);
  } finally {
    if (current === revision) setBusy("idle");
  }
}

function selectTarget() {
  target = document.querySelector('input[name="target"]:checked').value;
  language = target === "cpp" ? "C++20" : "Codon";
  document.title = `PyPy → ${language}`;
  byId("title-language").textContent = language;
  byId("output-language").textContent = `${language} 出力`;
  byId("beta-note").hidden = target !== "cpp";
  sourceChanged();
}

for (const button of document.querySelectorAll('input[name="target"]')) {
  button.addEventListener("change", selectTarget);
}
source.addEventListener("input", sourceChanged);
convertButton.addEventListener("click", convert);
document.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey) && !event.isComposing) {
    event.preventDefault();
    convert();
  }
});

byId("load-sample").addEventListener("click", () => {
  loadSource(SAMPLE, "sample.py");
  source.focus();
  source.select();
});

byId("open-file").addEventListener("click", () => filePicker.click());
filePicker.addEventListener("change", async () => {
  const file = filePicker.files[0];
  filePicker.value = "";
  if (!file) return;

  const current = ++revision;
  setBusy("opening");
  showDiagnostics("busy", "ファイルを読み込んでいます…");
  try {
    const result = browserOnly ? await requestInBrowser("open", file) : await request("/api/open", file);
    if (current === revision) {
      loadSource(result.source, file.name);
      source.focus();
    }
  } catch (error) {
    if (current === revision) {
      showDiagnostics("error", "ファイルを開けませんでした。", [{ message: error.message }]);
      setBusy("idle");
    }
  }
});

copyButton.addEventListener("click", async () => {
  const current = revision;
  try {
    await navigator.clipboard.writeText(output.value);
    if (current === revision) byId("output-notice").textContent = "コピーしました";
  } catch {
    if (current === revision) {
      output.focus();
      output.select();
      byId("output-notice").textContent = "選択したコードをコピーしてください";
    }
  }
});

saveButton.addEventListener("click", () => {
  const type = target === "cpp" ? "text/x-c++src" : "text/x-python";
  const url = URL.createObjectURL(new Blob([output.value], { type: `${type};charset=utf-8` }));
  const link = document.createElement("a");
  link.href = url;
  const base = sourceName.replace(/\.(py|txt)$/i, "");
  link.download = target === "cpp" ? `${base}.cpp` : `${base}_codon.py`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

selectTarget();
loadSource(SAMPLE, "main.py");
