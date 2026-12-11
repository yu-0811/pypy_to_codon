# PyPy → Codon

競技プログラミングの Python 提出コードを Codon 0.19.3 向けに変換するツールです。CLI と Web UI は Python 3.10 以降の標準ライブラリで動きます。

変換結果の冒頭には、このツールの URL と変換前のコード全文がコメントとして付きます。

## Web UI

```sh
python3 web_ui.py
```

ブラウザで [http://127.0.0.1:8000/](http://127.0.0.1:8000/) を開きます。コードを貼り付けるか、ファイルを開いて「変換する」を押すと、変換後のコードを Codon でリリースビルドします。診断の行番号を選ぶと、変換時の警告や Python の構文エラーなら入力側、Codon のコンパイルエラーなら出力側の該当行に移動します。変換結果はクリップボードにコピーするか `.py` ファイルとして保存できます。

コンパイル確認には `PATH` 上の `codon` が必要です。ポートは `--port 8080` のように変更できます。サンプル入力での実行と出力比較には CLI の `--test-input` を使えます。

## GitHub Pages

公開版は Pyodide を使い、変換・診断・コピー・保存をブラウザ内で行います。Codon のコンパイル確認にはローカルの Web UI または CLI を使えます。

リポジトリの **Settings → Pages → Source** で **GitHub Actions** を選ぶと、`main` に Web UI や変換処理の変更をプッシュしたときに `Deploy GitHub Pages` が公開します。[GitHub Pages の公開設定](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

## CLI

コンパイル確認には `codon`、サンプル比較には `codon` と `pypy3` が必要です。

```sh
python3 pypy_to_codon.py main.py -o main_codon.py
python3 pypy_to_codon.py main.py -o main_codon.py --check
python3 pypy_to_codon.py main.py -o main_codon.py \
  --test-input sample1.in --test-input sample2.in
```

`-o` を省略すると変換結果が標準出力に出ます。入力ファイルに `-` を指定するとソースを標準入力から読みます。`--test-input` は変換後のソースを一度リリースビルドし、各入力で PyPy と Codon の標準出力をバイト単位で比較します。警告や検証結果は標準エラー出力に出ます。ビルド失敗や出力の不一致時は終了コード `1` を返します。`-o` に出力したソースは検証が失敗した場合も編集できます。

## 自動変換する箇所

- `sys.stdin.readline` と `sys.stdin.read` を、パイプ入力にも対応する処理に置き換えます。`input = sys.stdin.readline`、トップレベルの `import sys as s` や `from sys import stdin` も扱います。
- `sys.stdin.buffer` を Codon の文字列ストリームに変換します。`map(int, sys.stdin.buffer.read().split())` のような ASCII 数値入力を想定しています。変換対象の読み込み直後にある `.decode()` と `.decode("utf-8")` は取り除きます。
- `sys.setrecursionlimit`、`sys.set_int_max_str_digits`、`pypyjit.set_param` を無効化し、`from __future__ import annotations` を取り除きます。
- `warnings.warn()` を無効化します。引数に関数呼び出しなどがある場合は、その評価を残します。
- 組み込みの `exit()` と `quit()` を変換します。`exit(print("Yes"))` では引数を先に評価し、終了コード 0 で停止します。
- `math.isqrt`、`math.comb`、`math.perm`、`itertools.pairwise`、整数の `bit_count()` と `bit_length()` に互換実装を追加します。
- `a, b = map(int, input().split())` のようにイテレータを固定個数の変数へ展開する代入を変換します。単純な入力ヘルパーがイテレータを返す場合の `a, b = ms()` も扱います。`print(*values)` はリストやイテレータを出力できる形に変換します。
- インスタンス属性を初期化する `__init__(s, ...)` などの第1引数を、Codon が型を推論できる `self` に変更します。動的な名前参照や引数名の衝突がある場合は手動で確認してください。
- 固定個数の引数を取り、値を返すトップレベルの関数で使う `@functools.cache` と `@functools.lru_cache(maxsize=None)` を、辞書でメモ化する形に変換します。
- 参照されないトップレベルの `defaultdict(list)` 初期化を取り除きます。使用しているものは、Codon がキーやリスト要素の型を推論できるように使い方や型注釈を確認してください。
- トップレベルの関数の `str` 引数にリストを渡す呼び出しがあり、リストであることを代入や単純な入力関数の戻り値から確認できる場合は、その注釈を取り除きます。

## 手動で確認する箇所

- 型ヒントは原則として維持します。Codon が型を推論できない箇所は、コンパイル診断に沿って型注釈やデータ構造を調整してください。
- Codon の `int` は符号付き 64 ビットです。一部の大きな定数は行番号付きで警告します。入力値や途中計算の範囲は、問題の制約から確認してください。[Codon の言語仕様](https://docs.exaloop.io/codon/general/differences/)
- 標準入力の変換は ASCII と LF 改行を想定しています。`bytes` の添字アクセスやバイナリ処理、深い再帰、サイズ上限付きの `lru_cache`、`cache_clear()` などのキャッシュ操作、負指数の整数 `pow` は個別に確認してください。
- モジュールの別名はトップレベルの `import` を基に解決します。再代入や同名のローカル変数で参照先が曖昧な箇所は手動変換の対象です。外部ライブラリや別ファイルのコードは依存先ごとに対応してください。

## AtCoder ベンチマーク

```sh
python3 -m benchmarks.run
python3 -m benchmarks.run abc275_d abc305_e
```

独立に作成した21問の Python 解答を変換し、Codon 0.19.3 のリリースビルドで実行します。AtCoder の公式サンプル56件と、各問題の制約や境界を確認する追加ケース21件があります。まず PyPy の出力を期待値と照合し、次に Codon の標準出力を PyPy の標準出力とバイト単位で比較します。[ABC275 D](https://atcoder.jp/contests/abc275/tasks/abc275_d)、[ABC305 E](https://atcoder.jp/contests/abc305/tasks/abc305_e)、[ABC370 D](https://atcoder.jp/contests/abc370/tasks/abc370_d)
