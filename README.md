# PyPy → Codon

競技プログラミングの Python 提出コードを Codon 0.19.3 向けに変換するツールです。CLI と Web UI は Python 3.10 以降の標準ライブラリで動きます。

変換結果の冒頭には、このツールの URL と変換前のコード全文がコメントとして付きます。

## Web UI

```sh
python3 web_ui.py
```

ブラウザで [http://127.0.0.1:8000/](http://127.0.0.1:8000/) を開きます。コードを貼り付けるか、ファイルを開いて「変換する」を押すと、変換後のコードを Codon でリリースビルドします。変換結果はクリップボードにコピーするか `.py` ファイルとして保存できます。

Codon のコンパイルエラーには、出力行に対応する元の Python の行番号とコードも表示します。診断の「入力」「出力」ボタンでそれぞれの該当行に移動できます。複数行をまとめて書き換えた場合は書き換え開始行が目安です。変換時に追加した補助関数や外部ライブラリなど、対応する入力行がない場合は元の行番号を表示しません。

コンパイル確認には `PATH` 上の `codon` が必要です。ポートは `--port 8080` のように変更できます。サンプル入力での実行と出力比較には CLI の `--test-input` を使えます。

## GitHub Pages

公開版は Pyodide を使い、変換・診断・コピー・保存をブラウザ内で行います。Codon のコンパイル確認にはローカルの Web UI または CLI を使えます。AtCoder などでコンパイルエラーが出た場合は、変換結果の下に出力行番号を入力するか、出力欄の該当行をクリックすると、対応する入力行に移動するボタンが表示されます。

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

`--check`、`--test-input`、ベンチマークでは、Codon のコンパイルエラーの下に、対応する入力位置とコードを `入力 main.py:24: tmp /= 2` の形式で表示します。

## 自動変換する箇所

- `sys.stdin.readline` と `sys.stdin.read` を、パイプ入力にも対応する処理に置き換えます。`input = sys.stdin.readline`、トップレベルの `import sys as s` や `from sys import stdin` も扱います。
- `sys.stdin.buffer` を Codon の文字列ストリームに変換します。`map(int, sys.stdin.buffer.read().split())` のような ASCII 数値入力を想定しています。変換対象の読み込み直後にある `.decode()` と `.decode("utf-8")` は取り除きます。
- `a, b = map(int, input().split())` や `list(map(int, readline().split()))` のように整数列をすぐに展開する場合は、入力文字列から整数を直接読み取ります。標準入力の `readline()` だと判定できる場合は、Codon の行バッファをその場で読み取ってコピーを省きます。
- `sys.setrecursionlimit`、`sys.set_int_max_str_digits`、`pypyjit.set_param` を無効化し、`from __future__ import annotations` を取り除きます。
- `warnings.warn()` を無効化します。引数に関数呼び出しなどがある場合は、その評価を残します。
- 組み込みの `exit()` と `quit()` を変換します。`exit(print("Yes"))` では引数を先に評価し、終了コード 0 で停止します。
- `math.isqrt`、`math.comb`、`math.perm`、`itertools.pairwise`、整数の `bit_count()` と `bit_length()` に互換実装を追加します。`isqrt` は平方根の近似値を整数演算で補正し、ビット数の計算には Codon の組み込み命令を使います。
- `a, b = map(int, input().split())`、`t, *rest = ms()` のような代入を変換します。`tuple(map(...))` などの要素数をループの展開先や利用箇所から推定できる場合は、長さを実行時に検査して固定長タプルを作ります。`print(*values)` はリストやイテレータを出力できる形に変換します。
- 整数の `array.array` と一部の `bytearray` を整数リストに置き換えます。バイナリ標準入力を添字やループで読む場合は、ASCII 文字を整数に変換します。リストへの置き換えでメモリ使用量が増える場合があります。
- 3 引数の整数 `pow(a, b, m)` では、指数が非負で `1 <= m <= 3037000500` なら Codon の 64 ビット版を使い、それ以外では 128 ビットの中間値を使います。負の指数には拡張ユークリッドの互除法で求めた逆元を使います。大きな法を使うローリングハッシュなど、一部の積の剰余にも 128 ビットの中間値を使います。
- インスタンス属性を初期化する `__init__(s, ...)` などの第1引数を、Codon が型を推論できる `self` に変更します。動的な名前参照や引数名の衝突がある場合は手動で確認してください。
- クラスの `__slots__`、クラス定数、空リストの初期化、再定義前のクラスを別名で保存する処理などを、利用箇所に応じて変換します。引数や戻り値の型注釈は、イテレータを渡す場合や `None` を返す場合に調整します。
- 固定個数の引数を取り、値を返すトップレベルの関数で使う `@functools.cache` と `@functools.lru_cache(maxsize=None)` を、辞書でメモ化する形に変換します。
- 参照されないトップレベルの `defaultdict(list)` 初期化を取り除きます。使用しているものは、Codon がキーやリスト要素の型を推論できるように使い方や型注釈を確認してください。
- トップレベルの関数の `str` 引数にリストを渡す呼び出しがあり、リストであることを代入や単純な入力関数の戻り値から確認できる場合は、その注釈を取り除きます。
- 単一の `TypeVar` が直後のクラスの `Generic[T]` とメソッドの型注釈にだけ使われる場合、該当する注釈を外して Codon の型推論を使います。
- `list[list[int]]` などの引数を `list(zip(*rows))` で転置する場合、各列をリストで返します。`tuple(dict.fromkeys(...))` もリストに変換するため、辞書のキーにするなどタプルが必要な場合は調整してください。
- コンストラクタの `mod` の既定値と、それを保存した属性も積の剰余の変換に使います。積を 1 で初期化し、ループ先頭で乗算して上限を超えたらすぐ定数を返す形では、整数の積を 128 ビットで比較します。上限以下の積は 64 ビットに収まる必要があります。

## 手動で確認する箇所

- 型ヒントは原則として維持します。Codon が型を推論できない箇所は、コンパイル診断に沿って型注釈やデータ構造を調整してください。
- Codon の `int` は符号付き 64 ビットです。一部の大きな定数は行番号付きで警告します。入力値や途中計算の範囲は、問題の制約から確認してください。[Codon の言語仕様](https://docs.exaloop.io/codon/general/differences/)
- 標準入力の変換は ASCII と LF 改行を想定しています。バイナリ処理、深い再帰、サイズ上限付きの `lru_cache`、`cache_clear()` などのキャッシュ操作、負指数の 2 引数の整数 `pow` は個別に確認してください。
- モジュールの別名はトップレベルの `import` を基に解決します。再代入や同名のローカル変数で参照先が曖昧な箇所は手動変換の対象です。外部ライブラリや別ファイルのコードは依存先ごとに対応してください。

## Library Checker ベンチマーク

隣にある `competitive-programming-library` の生成済み提出コードを直接読み込みます。個別に実行する場合は、ファイル名から `.test.py` を除いた名前を指定します。

```sh
python3 -m benchmarks.run --library-checker ../competitive-programming-library/library-checker-submitcode -j 4
python3 -m benchmarks.run --library-checker ../competitive-programming-library/library-checker-submitcode suffixarray jump_on_tree
```

各提出の先頭にある問題 URL から、[Library Checker の公式入力例](https://github.com/yosupo06/library-checker-problems/tree/6a94d97d96c5857de0c4b2a96ff85b49062ce9d3) を収録した [library_checker_inputs.json](benchmarks/library_checker_inputs.json) の入力を選びます。複数の正解がある問題も含め、各入力で変換前の PyPy と変換後の Codon の標準出力をバイト単位で比較します。

[検証した提出コード](https://github.com/yu-0811/competitive-programming-library/tree/74601ead16fa9c8982561089286cab8462919875/library-checker-submitcode) は38問53本です。公式入力例65件を各実装に適用すると計87ケースになります。ビルド失敗や出力の不一致は `FAIL` と表示し、終了コード 1 を返します。

Codon 0.19.3 でビルドに手動対応が必要な提出も集計に含めています。

- `double_ended_priority_queue_tuple_heap` は値の型が混在する辞書と、要素数が異なるタプルを使うヒープを扱います。
- `bipartitematching` は空の隣接リストに後から辺オブジェクトを追加するため、要素型の指定が必要です。
- `lca_euler_tour` と `vertex_add_path_sum_euler_tour` は、複数のメソッドで初期化する属性の型を指定する必要があります。

## AtCoder ベンチマーク

```sh
python3 -m benchmarks.run
python3 -m benchmarks.run abc275_d abc305_e
```

独立に作成した21問の Python 解答を変換し、Codon 0.19.3 のリリースビルドで実行します。AtCoder の公式サンプル56件と、各問題の制約や境界を確認する追加ケース21件があります。まず PyPy の出力を期待値と照合し、次に Codon の標準出力を PyPy の標準出力とバイト単位で比較します。[ABC275 D](https://atcoder.jp/contests/abc275/tasks/abc275_d)、[ABC305 E](https://atcoder.jp/contests/abc305/tasks/abc305_e)、[ABC370 D](https://atcoder.jp/contests/abc370/tasks/abc370_d)

### YuuuT の AC 提出100件

```sh
python3 -m benchmarks.run --yuuut -j 4
python3 -m benchmarks.run --yuuut abc484_d_81392732
```

2026年12月12日に [AtCoder Problems API](https://kenkoooo.com/atcoder/atcoder-api/v3/user/submissions?user=YuuuT&from_second=1782864000) から取得した [提出一覧](benchmarks/yuuut/submissions.json) の先頭100件は、全言語の直近の AC です。Python 70件、C++ 30件だったため、さらに Python の AC を30件さかのぼって収録しました。変換対象は Python の直近100件（PyPy 99件、CPython 1件）です。同じ問題への別提出も提出 ID ごとに検証します。

[提出コード](benchmarks/yuuut/solutions) は本人がブラウザで取得した本文です。API の `length` は提出時の値で、保存した本文のバイト数と異なる場合があります。33コンテストの問題一覧から取得した [公式入力例](benchmarks/yuuut/inputs.json) は92問209件で、各提出に適用すると計228ケースです。実行時の通信はありません。各入力で元のコードを PyPy で実行し、変換後の Codon の標準出力とバイト単位で比較します。

Codon 0.19.3 では自動変換で96件・219ケースの出力が一致しました。以下の4件はビルドに失敗します。これらも集計に含めるため、全件実行では `FAIL` が表示され終了コードは 1 になります。

| 提出 | ビルドに失敗する原因 |
| --- | --- |
| [ABC487 B](https://atcoder.jp/contests/abc487/submissions/81271380) | 除算で変数の型が整数から浮動小数点数に変わる |
| [ABC483 C](https://atcoder.jp/contests/abc483/submissions/80725586) | 同じ辞書に異なるクラスを格納している |
| [ABC481 F](https://atcoder.jp/contests/abc481/submissions/80390605)・[別実装](https://atcoder.jp/contests/abc481/submissions/80390616) | 空の初期値からヒープの要素型やタプルの長さを推論できない |
