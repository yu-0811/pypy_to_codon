"use strict";

const SAMPLE = `import sys
from math import isqrt

sys.setrecursionlimit(10**6)
input = sys.stdin.buffer.readline

n = int(input())
print(isqrt(n))
`;

const byId = (id) => document.getElementById(id);
const source = byId("source");
const output = byId("output");
const filePicker = byId("file-picker");
const convertButton = byId("convert");
const copyButton = byId("copy");
const saveButton = byId("save");
const diagnosticsList = byId("diagnostics-list");

let revision = 0;
let sourceName = "main.py";

if (navigator.platform.startsWith("Mac")) {
  byId("shortcut").textContent = "⌘ ↵";
}

function editorView(field, lines, count) {
  function syncScroll() {
    lines.style.transform = `translateY(${-field.scrollTop}px)`;
  }

  function update() {
    const number = field.value ? field.value.split("\n").length : 0;
    lines.textContent = Array.from({ length: Math.max(1, number) }, (_, i) => i + 1).join("\n");
    count.textContent = `${number} 行`;
    syncScroll();
  }

  field.addEventListener("scroll", syncScroll);
  return update;
}

const updateSource = editorView(source, byId("source-lines"), byId("source-count"));
const updateOutput = editorView(output, byId("output-lines"), byId("output-count"));

function showOutput(text) {
  output.value = text;
  output.scrollTop = 0;
  output.scrollLeft = 0;
  updateOutput();
  copyButton.disabled = !text;
  saveButton.disabled = !text;
  byId("output-notice").textContent = "";
}

function selectLine(field, number) {
  const lines = field.value.split("\n");
  const index = Math.min(number - 1, lines.length - 1);
  const start = lines.slice(0, index).reduce((offset, line) => offset + line.length + 1, 0);
  field.focus();
  field.setSelectionRange(start, start + lines[index].length);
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
  diagnosticsList.replaceChildren(...items.map(({ line, message, generated }) => {
    const row = document.createElement("li");
    if (Number.isInteger(line) && line > 0) {
      const location = document.createElement("button");
      location.type = "button";
      location.className = "diagnostic-location";
      location.textContent = `${generated ? "出力 " : "入力 "}${line} 行目`;
      location.addEventListener("click", () => selectLine(generated ? output : source, line));
      row.append(location);
    }
    const content = document.createElement("span");
    content.textContent = message;
    row.append(content);
    return row;
  }));
}

function setBusy(state) {
  convertButton.disabled = state === "converting" || state === "opening" || !source.value.trim();
  byId("convert-label").textContent = state === "converting" ? "確認中…" : "変換する";
}

function sourceChanged() {
  revision += 1;
  updateSource();
  showOutput("");
  showDiagnostics("idle", "変換時の警告と Codon のコンパイル結果を表示します。");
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

async function convert() {
  if (convertButton.disabled) return;

  const current = ++revision;
  setBusy("converting");
  showOutput("");
  showDiagnostics("busy", "変換したコードを Codon でコンパイルしています…");
  try {
    const result = await request("/api/convert?check=1", source.value);
    if (current !== revision) return;
    showOutput(result.source);
    const items = [...result.diagnostics, ...result.build.diagnostics.map((item) => ({...item, generated: true}))];
    const buildStates = {
      passed: [items.length ? "warning" : "success", "Codon のコンパイルに成功しました。"],
      failed: ["error", "Codon のコンパイルに失敗しました。"],
      unavailable: ["unavailable", "変換しました。Codon のコンパイルは未確認です。"],
    };
    showDiagnostics(...buildStates[result.build.status], items);
  } catch (error) {
    if (current === revision) showDiagnostics("error", "変換に失敗しました。", [error]);
  } finally {
    if (current === revision) setBusy("idle");
  }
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
    const result = await request("/api/open", file);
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
  const url = URL.createObjectURL(new Blob([output.value], { type: "text/x-python;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `${sourceName.replace(/\.(py|txt)$/i, "")}_codon.py`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

loadSource(SAMPLE, "main.py");
