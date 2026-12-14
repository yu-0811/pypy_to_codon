# PyPy → Codon

競技プログラミングの PyPy / Python 提出コードを、Codon（0.19.3）向けに自動変換するツールです。

生成 AI を使用しないルールベースの変換ツールで、処理はブラウザ内（ローカル版では手元の環境）で完結します。コードは外部サーバーに送信されず、また変換後のコード冒頭には事前公開されているこのリポジトリの URL と変換前のソースコード全文がコメントとして付くため、[AtCoder 生成 AI 対策ルール](https://info.atcoder.jp/entry/llm-rules-ja) に違反せずコンテスト中も使用できます（ルールは改定される場合があるため、最新の規定は公式ページをご確認ください）。

ブラウザ上でそのまま使える Web UI と、手元でコンパイル確認や出力比較まで行えるローカル Web UI / CLI を用意しています。

---

## Web UI で変換する

以下のページから、インストールや環境構築なしでブラウザ上で変換できます。

- Web UI: https://yu-0811.github.io/pypy_to_codon/

生成 AI を使用しないルールベース変換で、処理はブラウザ内で完結するためコードは外部サーバーに送信されません。[AtCoder 生成 AI 対策ルール](https://info.atcoder.jp/entry/llm-rules-ja) にも違反せず、コンテスト中も使用できます。初回変換時のみ実行環境の読み込みに数秒かかることがあります。

### 使い方

1. 左側の「PyPy 入力」にコードを貼り付けるか、「ファイルを開く」で `.py` ファイルを選びます。
2. 「変換する」ボタン（`Ctrl + Enter` / Mac は `⌘ + Enter`）を押します。
3. 右側の「Codon 出力」から「コピー」または「保存」をして提出します。

### コンパイルエラーの箇所を元のコードから探す

AtCoder などでコンパイルエラーが出た場合、「Codon 出力」の下にある「出力 ○ 行目」にエラーの行番号を入力するか、出力欄の該当行をクリックしてください。「入力 ○ 行目へ」ボタンを押すと、変換前の対応する行にジャンプできます。

> 公開版 Web UI では変換と警告表示のみ行います。Codon でのコンパイル確認やサンプル比較を行いたい場合は、下のローカル版を使ってください。

---

## ローカルで変換・検証する

### 必要な環境

- 変換のみ: Python 3.10 以降（追加パッケージ不要）
- コンパイル確認: `codon` コマンド
- サンプル出力比較: `codon` および `pypy3` コマンド

### 準備

```sh
git clone https://github.com/yu-0811/pypy_to_codon.git
cd pypy_to_codon
```

### ローカル Web UI を使う

手元に `codon` が入っている場合、ローカル Web UI を使うと変換と同時に Codon のコンパイル確認まで自動で行えます。

```sh
python3 web_ui.py
```

起動後にブラウザで http://127.0.0.1:8000/ を開きます。ポートを変えたい場合は `--port` を指定してください。

```sh
python3 web_ui.py --port 8080
```

コンパイルエラーや警告が出た場合は下部の「診断」に表示され、「入力 ○ 行目」 / 「出力 ○ 行目」ボタンから該当箇所へ移動できます。

### CLI で変換する

#### 基本の変換

```sh
# ファイルに変換結果を書き出す
python3 pypy_to_codon.py main.py -o main_codon.py

# -o を省略すると標準出力に出力される
python3 pypy_to_codon.py main.py

# 標準入力から読み込む
python3 pypy_to_codon.py - < main.py > main_codon.py
```

#### コンパイル確認・サンプル入力での出力比較

```sh
# 変換後に Codon でリリースビルドを確認する
python3 pypy_to_codon.py main.py -o main_codon.py --check

# サンプル入力で PyPy と Codon の出力が一致するか比較する（複数指定可）
python3 pypy_to_codon.py main.py -o main_codon.py \
  --test-input sample1.in --test-input sample2.in
```

ビルドに失敗した場合は元のコードの対応行を、出力が一致しなかった場合は不一致箇所（バイト位置と出力の一部）を表示して終了コード `1` で終了します。

#### オプション一覧

| オプション | 説明 |
| --- | --- |
| `-o`, `--output FILE` | 変換結果の出力先ファイル（省略時は標準出力） |
| `--check` | 変換後のコードを Codon でリリースビルドして確認する |
| `--test-input FILE` | 指定した入力ファイルで PyPy と Codon の標準出力を比較する（複数指定可） |
| `--codon PATH` | 使用する `codon` コマンドのパス（既定: `codon`） |
| `--pypy PATH` | 使用する `pypy3` コマンドのパス（既定: `pypy3`） |
| `--timeout SEC` | コンパイル・実行ごとのタイムアウト秒数（既定: `30`） |

### 提出コードで変換を検証する

リポジトリのルートから実行します。ファイル名から拡張子を除いた名前を指定すると、その提出だけを検証できます。

```sh
python3 -m benchmarks.run --yuuut -j 4
python3 -m benchmarks.run --yuuut abc437_f_71854452
```

`benchmarks/yuuut/solutions/<問題ID>_<提出ID>.py` と、`benchmarks/yuuut/inputs.json` の対応する入力を使います。通常は PyPy と変換後の標準出力をバイト単位で比較します。`class SortedSet[T]` などの型パラメータ構文を含む提出は、ベンチマークを起動した Python で元コードを実行します。この構文の検証には Python 3.14 を使用しました。

ABC422 E は乱数によって複数の正答があり、直線の係数が異なる場合も過半数の点を通るかを検証します。ABC466 C は対話例の応答を順に入力します。AHC063 A は小さな自作入力で出力を比較し、スコアは評価しません。

---

## 主に自動変換される内容

- 標準入力: `sys.stdin.readline` / `sys.stdin.read` / `sys.stdin.buffer` の変換と、整数列読み込みの高速化
- 実行環境向けの設定: `sys.setrecursionlimit`、`sys.set_int_max_str_digits`、`pypyjit.set_param`、`from __future__ import annotations`、`warnings.warn` の無効化・除去
- 終了処理: `exit()` / `quit()` の変換
- 未実装の標準機能: `math.isqrt`、`math.comb`、`math.perm`、`itertools.pairwise`、`functools.cmp_to_key`、`int.bit_count()`、`int.bit_length()` の互換実装の追加
- 2 引数の `pow(10, -6)` など、指数が負の整数と変換時に判定できる場合は浮動小数点で計算します。指数の符号が実行時に決まる場合は変換しません。
- べき乗剰余: 3 引数 `pow(a, b, m)` のオーバーフロー対策および負の指数（逆元）対応
- メモ化再帰: `@functools.cache` / `@functools.lru_cache(maxsize=None)` の変換
- 構文・データ構造: `map(...)` のアンパック、`print(*values)`、整数 `array.array` / 一部 `bytearray`、クラス定義周りの調整

### 変換後の実行時間を短縮する処理

次の最適化は自動で適用されます。効果は入力サイズや処理内容によって変わります。

- `sum(map(int, input().split()))` や `set(...)` は整数を読みながら集計します。`sorted(...)` は読み込んだ整数リストをその場で並べ替えます。未使用の要素を読み飛ばせるよう、単独の `map` は遅延評価を保ちます。
- `[0] * n`、`list(range(n))`、単純な範囲の内包表記では、必要な長さの領域を先に確保します。整数リストの `sum(a[l:r:step])` や、篩で使う `flags[j::p] = bytes(k)` では一時リストの作成を省ける場合があります。
- `print(*ans)` や `"\n".join(map(str, ans))` で整数列をまとめて出力します。`ans.append(str(x))` で答えをため、最後に結合するだけのリストでは、整数を出力時にまとめて文字列に変換します。
- ローリングハッシュで使う法 `(1 << 61) - 1` の剰余にはビット演算を使います。奇数を法とする累乗では、法の大きさや入力から決まるかどうか、指数の大きさに応じてモンゴメリ乗算を使います。

---

## 手動で調整が必要になりやすい箇所

変換後のコードでコンパイルエラーや WA が出る場合は、以下を確認してください。

- 64 ビット整数の制限: Codon の `int` は符号付き 64 ビットです。多倍長整数が必要な計算やオーバーフローには注意してください。大きな定数の一部は変換時に警告が出ます。参考: [Codon の言語仕様](https://docs.exaloop.io/codon/general/differences/)
- 型推論できないコード: 空のリストやヒープ、異なる型を混在させた辞書・リスト・タプル、同じ変数の型が途中で変わる処理（例: `int` 変数への `/` 除算の再代入）などは、エラー箇所に合わせて型注釈や書き方を調整してください。
- その他: 標準入力の変換は ASCII 文字・LF 改行を想定しています。バイナリデータの処理、深い再帰、サイズ上限付きの `lru_cache`、`cache_clear()` などのキャッシュ操作、外部ライブラリを使うコードは個別に確認してください。
