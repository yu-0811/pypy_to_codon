# PyPy → Codon / C++（β版）

競技プログラミングの PyPy / Python 提出コードを、Codon（0.19.3）または C++20（β版）に変換するツールです。既定の変換先は Codon です。

生成 AI を使用しないルールベースの変換ツールで、処理はブラウザ内（ローカル版では手元の環境）で完結します。コードは外部サーバーに送信されず、また変換後のコード冒頭には事前公開されているこのリポジトリの URL と変換前のソースコード全文がコメントとして付くため、[AtCoder 生成 AI 対策ルール](https://info.atcoder.jp/entry/llm-rules-ja) に違反せずコンテスト中も使用できます（ルールは改定される場合があるため、最新の規定は公式ページをご確認ください）。

ブラウザ上でそのまま使える Web UI と、手元でコンパイル確認や出力比較まで行えるローカル Web UI / CLI を用意しています。

両方の変換先で `pypy_ir.py` の解析結果を使います。元コードの構文木と行番号を保持し、名前の参照先、入力関数、型の手がかり、メモ化や木 DP のパターンを判定します。Codon は元のソースに必要な編集を加え、C++ は同じ解析結果から直接生成します。ファイルを個別にコピーする場合は `pypy_to_codon.py`、`pypy_ir.py`、`pypy_libraries.py`、`libraries.json` を同じディレクトリに置き、C++ も使う場合は `pypy_to_cpp.py` を加えてください。

---

## Web UI で変換する

以下のページから、インストールや環境構築なしでブラウザ上で変換できます。

- Web UI: https://yu-0811.github.io/pypy_to_codon/

生成 AI を使用しないルールベース変換で、処理はブラウザ内で完結するためコードは外部サーバーに送信されません。[AtCoder 生成 AI 対策ルール](https://info.atcoder.jp/entry/llm-rules-ja) にも違反せず、コンテスト中も使用できます。初回変換時のみ実行環境の読み込みに数秒かかることがあります。

### 使い方

1. 左側の「PyPy 入力」にコードを貼り付けるか、「ファイルを開く」で `.py` ファイルを選びます。
2. 画面上部で「Codon 0.19.3」または「C++20 β版」を選びます。
3. 「変換する」ボタン（`Ctrl + Enter` / Mac は `⌘ + Enter`）を押します。
4. 右側の出力欄からコピーまたは保存します。入力が `main.py` の場合、保存名は `main_codon.py` または `main.cpp` です。

### コンパイルエラーの箇所を元のコードから探す

AtCoder などでコンパイルエラーが出た場合、出力欄の下にある「出力 ○ 行目」にエラーの行番号を入力するか、出力欄の該当行をクリックしてください。「入力 ○ 行目へ」ボタンを押すと、変換前の対応する行にジャンプできます。

> 公開版 Web UI では変換と警告表示のみ行います。コンパイル確認やサンプル比較を行いたい場合は、下のローカル版を使ってください。

---

## ローカルで変換・検証する

### 必要な環境

- 変換のみ: Python 3.10 以降（追加パッケージ不要）
- コンパイル確認には、変換先に応じて `codon` または GNU C++20 に対応した `g++` が必要です。
- サンプル出力比較には、上記に加えて `pypy3` が必要です。

### 準備

```sh
git clone https://github.com/yu-0811/pypy_to_codon.git
cd pypy_to_codon
```

### ローカル Web UI を使う

ローカル Web UI は変換後に `codon` または `g++` でコンパイルを確認します。コンパイラが見つからない場合も、変換結果はコピー・保存できます。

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

#### C++20 に変換する（β版）

```sh
python3 pypy_to_codon.py main.py --target cpp -o main.cpp
python3 pypy_to_codon.py main.py --target cpp -o main.cpp --check
python3 pypy_to_codon.py main.py --target cpp -o main.cpp --test-input sample.in
```

出力は `#include <bits/stdc++.h>` と `using namespace std;` を使う単独の C++ ファイルです。コンパイル確認には `g++ -std=gnu++20 -O2` を使います。変換先は拡張子に関係なく `--target` で指定します。

- `input()`、`sys.stdin.readline`、`map(int, input().split())` のアンパック、`print(*a)` などの入出力に対応します。
- ループ、内包表記、リスト、タプル、集合、辞書、`deque`、`heapq` のほか、`defaultdict(int)` / `defaultdict(list)`、`accumulate`、`bisect_left` / `bisect_right`、`exit(print(...))` などに対応します。
- `@cache` や上限なしの `@lru_cache` を使う再帰、親を除いて子の結果を順にマージする木 DP の一部にも対応します。木 DP の再帰をスタックに置き換えた場合は診断に表示します。
- 整数は原則として符号付き 64 ビット、文字列は ASCII を想定しています。型注釈のない引数は原則として整数とし、セグメント木の演算関数などでは呼び出し側の型を使います。未登録のクラス定義や分岐によって変数の型が変わるコードなど、未対応の構文を検出すると元の行番号を表示します。
- コンテナは値としてコピーされます。複数の変数が同じリストを更新する処理や辞書の挿入順に依存する処理、遅延評価、整数のオーバーフローなどで結果が変わる場合があります。提出前にサンプルで出力を確認してください。

##### 標準ライブラリと組み込み関数の対応範囲

- `for` や内包表記で使う `itertools.combinations(a, r)` と `itertools.product(a, repeat=r)` は1行分の作業領域を更新しながら列挙します。`product` の入力列は1つに限ります。
- リスト、文字列、`deque` の `it = iter(a)`、`next(it)`、`next(it, default)`、`for x in it` に対応します。反復中に元の変数を別のリストに再代入する処理や、イテレータを別名で共有する処理は対象外です。
- リストの `sort` と `sorted` は、`key=lambda x: -x[0]` のような単純なキーと一部の `functools.cmp_to_key` に対応します。キー付きでは同順位の順序を保ちます。キーは比較時に評価されるため、副作用のある式には使えません。
- `math.comb(n, k)` の結果は符号付き64ビットです。`math.hypot` は2・3引数、`pow(x, -1, m)` は正の法で逆元が存在する場合に対応します。
- `list.pop(i)` は負の添字にも対応します。先頭から繰り返し取り出す場合は、後続要素を移動せずに済む `deque.popleft()` を推奨します。
- `time.time()`、`random.randint(a, b)`、1・2引数の `random.randrange`、整数型の `array.array` にも対応します。乱数列は Python と異なります。`array` は `vector<long long>` に変換するので、要素幅やメモリ使用量が変わることがあります。
- `if len(sys.argv) == 2: sys.stdin = open(sys.argv[1])` は、実行時に引数が1個あればそのファイルから読み込む形に変換します。

##### C++ 出力の高速化と警告

- 整数列は `from_chars` で読みます。読み込んですぐ整数に変換する行には同じ入力バッファを使い、`a, b = map(int, input().split())` のように個数が分かる場合は固定長の配列に格納します。`sum`、`min`、`max` は読みながら集計します。
- `sum(x*x for x in a)` や `sum(a[l:r])` は一時リストを作らずに集計します。`sum(range(n))` は等差数列の公式を使います。配列の添字は有効な範囲を前提に、境界チェックを省きます。
- `print(*a)` などの整数列は `to_chars` でまとめて出力します。`ans.append(str(x))` と `print("\n".join(ans))` だけに使うリストでは、整数のまま保持して出力時に文字列に変換します。
- 3 引数の `pow(a, b, m)` は正の法 `m` が `2**32` 以下なら、符号なし 64 ビットで積と剰余を計算します。法が固定なら `MOD = 10**9 + 7` のように一度だけ代入すると、変換時に計算幅を決められます。入力で法が決まる場合は累乗ループの前に計算幅を選びます。128 ビットの剰余を使う可能性があるときは警告します。
- 通常の乗算には実行時のオーバーフロー検査を入れません。法が定数で、剰余を取る前の積や和が 64 ビットを超えうると推定できる一部の式では `__int128` を使います。警告で検出できるのは一部の式だけです。

#### ライブラリの自動差し替え

[competitive-programming-library](https://github.com/yu-0811/competitive-programming-library/tree/main/algorithm_library) の同期対象リビジョンにある Python 版だけを、クラスや関数の構文木で識別します。空白やコメントは判定に影響しません。必要な実装と依存コードを出力に展開するため、提出時に追加ファイルは不要です。変換時に GitHub へアクセスすることもありません。

`BIT`、`LCA`、`WaveletMatrix`、`scc_dag`、`Comb`、`SmallComb`、`TupleLazySegtree` などは Codon と C++ の両方で差し替えます。C++ では `Comb` と `SmallComb` が同じ実装を使い、`C`、`H`、`nCk` を呼び出せます。

- C++ では `uf.union(x, y)` を `uf.union_(x, y)` に変換します。順序付き集合には順位と添字を扱えるライブラリ実装を使います。データの整数型は原則 `long long` です。ライブラリ内の添字やサイズには `int` も使います。
- Codon 版の `RollingHash` と `changeable_RollingHash` は、法を省略した場合と、変換時に法が `(1 << 61) - 1` と分かる場合に差し替えます。他の法や実行時に決まる法には通常の変換を使います。文字の数値化は Python 版に合わせます。
- `TupleLazySegtree` は値と作用のそれぞれに整数またはタプルを使えます。`columns` と `lazy_columns` は位置引数でもキーワード引数でも指定できます。作用が整数の加算なら `ide` は `0` です。
- 対応する引数やメソッドには制限があります。
- 定義が一致しない同名クラスや、別名への代入などで互換性を確認できないクラスは差し替えません。Codon は従来の変換を試み、C++ は未対応箇所の行番号を表示します。差し替え後も元のソースは冒頭のコメントに残ります。

##### ライブラリの同期

ライブラリ側の `main` に `algorithm_library/python/`、`codon/`、`cpp-from-py/` 配下の変更を push すると、`sync-converter.yml` がこのリポジトリの `sync-libraries.yml` を起動します。`update_libraries.py` は `python/` 以下のファイルを再帰的に調べ、同じ相対パスにある `codon/*.py` と `cpp-from-py/*.cpp` を変換先ごとに照合します。ファイル内の同名の公開クラスと関数が候補になるため、新しいライブラリを登録一覧に追記する必要はありません。

テンプレートや未完成のサンプルは `SKIP`、引数や計算結果に互換性のない実装は `EXCLUDE` で除外します。別ファイルに同名の定義が複数あるなど、対応を特定できない場合も差し替えません。検出した定義は `libraries.json` の `classes` と `functions` に記録します。`module` は Codon 版、`file` は C++ 版の参照先です。C++ では呼び出しの引数や戻り値の型に応じて追加の変換処理が必要な場合があります。

初回は変換側のワークフローを先に `main` に配置します。ライブラリ側の Actions シークレット `PYPY_TO_CODON_TOKEN` には、変換リポジトリの Actions に書き込み権限を持つ fine-grained PAT を指定します。未設定時は既存の `GH_PAT` を使用します。通知に失敗した場合も変換側の Actions から「Sync competitive programming libraries」を手動実行できます。

同期時はライブラリの最新の `main` から `libraries.json` を再生成します。差分があれば単体テストとライブラリを使う提出のコンパイル・出力比較を実行します。テストした内容と一致する場合のみ、変換側の `main` に `libraries.json` を自動コミットして Pages を更新します。ブランチ保護で直接 push が禁止されている場合は反映できません。

手元では Python 3.12 以降で `python3 update_libraries.py --latest ../competitive-programming-library` を実行し、`python3 -m benchmarks.check_libraries` で検証できます。`--latest` はローカルの HEAD を使い、省略時は `libraries.json` の `revision` に固定します。同期のたびに登録内容を作り直し、過去のリビジョンや提出コードから旧定義を追加することはありません。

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
| `--target {codon,cpp}` | 変換先を選択する（既定は `codon`） |
| `--check` | 変換後のコードをコンパイルして確認する |
| `--test-input FILE` | 指定した入力ファイルで PyPy と変換後の標準出力を比較する（複数指定可） |
| `--codon PATH` | 使用する `codon` コマンドのパス（既定: `codon`） |
| `--cxx PATH` | C++ コンパイラのパス（既定は `g++`） |
| `--pypy PATH` | 使用する `pypy3` コマンドのパス（既定: `pypy3`） |
| `--timeout SEC` | コンパイル・実行ごとのタイムアウト秒数（既定: `30`） |

### 提出コードで変換を検証する

リポジトリのルートから実行します。ファイル名から拡張子を除いた名前を指定すると、その提出だけを検証できます。

```sh
python3 -m benchmarks.run --yuuut -j 4
python3 -m benchmarks.run --yuuut abc437_f_71854452
python3 -m benchmarks.run --target cpp -j 4
python3 -m benchmarks.run --target cpp --yuuut -j 4
```

`--target` を省略すると Codon を使います。`--yuuut` を省略すると `benchmarks/solutions/` の例題をサンプル入力と境界値で検証します。各提出の変換・コンパイルと全入力の出力比較に成功した場合に、その提出を 1 件の成功と数えます。未対応の提出を含む場合も最後まで集計し、失敗が 1 件以上あれば終了コードは `1` になります。

`--yuuut` と `--library-checker` では、`TupleHeap` または `PackedTupleHeap` を定義する提出を検証対象から除外します。同じ問題の別解は引き続き検証します。

`benchmarks/yuuut/solutions/<問題ID>_<提出ID>.py` と、`benchmarks/yuuut/inputs.json` の対応する入力を使います。通常は PyPy と変換後の標準出力をバイト単位で比較します。`class SortedSet[T]` などの型パラメータ構文を含む提出は、ベンチマークを起動した Python で元コードを実行します。この構文の検証には Python 3.14 を使用しました。

ABC422 E は乱数によって複数の正答があり、直線の係数が異なる場合も過半数の点を通るかを検証します。ABC466 C は対話例の応答を順に入力します。AHC063 A は小さな自作入力で出力を比較し、スコアは評価しません。

### 変換後の実行時間を測る

```sh
python3 -m benchmarks.speed
python3 -m benchmarks.speed --target cpp
python3 -m benchmarks.speed --baseline ../pypy_to_codon_previous
```

整数ペア60万行の保存・展開・最大値の集計と、ABC466 D、ABC465 E の提出を使います。全実行で PyPy と出力を比較し、最初の1回を除いた5回の実行時間の中央値を表示します。プロセスの起動と入出力を含み、変換・コンパイル時間は除きます。`--repeat` で計測回数を変更できます。`--baseline` に旧版のリポジトリのディレクトリを指定すると、新旧の実行順を交互に入れ替えて比較します。

### Codon と C++ に共通する高速化

- `rows = [list(map(int, input().split())) for _ in range(n)]` を作り、`for x, y in rows` のように全行を同じ個数の変数に展開する場合、各行を固定長のタプルとして読み込めることがあります。単純な入力関数を使う `[li() for _ in range(n)]` も対象です。適用時は診断を表示し、各行の要素数を読み込み時に検査します。行の変更や別名での参照がある場合はリストを維持します。
- 桁 DP などで使う `int(s[i])` は、文字列から取り出した ASCII 数字1文字を数値に直接変換します。

---

## Codon 向けに自動変換される内容

- 標準入力: `sys.stdin.readline` / `sys.stdin.read` / `sys.stdin.buffer` の変換と、整数列読み込みの高速化
- 実行環境向けの設定: `sys.setrecursionlimit`、`sys.set_int_max_str_digits`、`pypyjit.set_param`、`from __future__ import annotations`、`warnings.warn` の無効化・除去
- 終了処理: `exit()` / `quit()` の変換
- 未実装の標準機能: `math.isqrt`、`math.comb`、`math.perm`、`itertools.pairwise`、`functools.cmp_to_key`、`int.bit_count()`、`int.bit_length()` の互換実装の追加
- 2 引数の `pow(10, -6)` など、指数が負の整数と変換時に判定できる場合は浮動小数点で計算します。指数の符号が実行時に決まる場合は変換しません。
- べき乗剰余: 3 引数 `pow(a, b, m)` のオーバーフロー対策および負の指数（逆元）対応
- メモ化再帰: `@functools.cache` / `@functools.lru_cache(maxsize=None)` の変換
- 木 DP: 隣接リストをたどる `dfs(v, parent)` で、定数のリストを初期値とし、親を飛ばして各子の再帰結果を順にマージする形に対応します。変換時に「木 DP の再帰呼び出しを明示的なスタックに変換しました」と表示された関数は、深い木でも再帰でコールスタックを消費しません。
- 構文・データ構造: `map(...)` のアンパック、`print(*values)`、整数 `array.array` / 一部 `bytearray`、クラス定義周りの調整

### 変換後の実行時間を短縮する処理

次の最適化は自動で適用されます。効果は入力サイズや処理内容によって変わります。

- `sum(map(int, input().split()))` や `min(...)`、`max(...)`、`set(...)` は整数を読みながら集計します。`sorted(...)` は読み込んだ整数リストをその場で並べ替えます。未使用の要素を読み飛ばせるよう、単独の `map` は遅延評価を保ちます。
- `[0] * n`、`list(range(n))`、単純な範囲の内包表記では、必要な長さの領域を先に確保します。整数リストの `sum(a[l:r:step])` や、篩で使う `flags[j::p] = bytes(k)` では一時リストの作成を省ける場合があります。
- `print(*ans)` や `"\n".join(map(str, ans))` で整数列をまとめて出力します。`ans.append(str(x))` で答えをため、最後に結合するだけのリストでは、整数を出力時にまとめて文字列に変換します。
- ローリングハッシュで使う法 `(1 << 61) - 1` の剰余にはビット演算を使います。奇数を法とする累乗では、法の大きさや入力から決まるかどうか、指数の大きさに応じてモンゴメリ乗算を使います。

---

## Codon 向けの変換で手動調整が必要になりやすい箇所

変換後のコードでコンパイルエラーや WA が出る場合は、以下を確認してください。

- 64 ビット整数の制限: Codon の `int` は符号付き 64 ビットです。多倍長整数が必要な計算やオーバーフローには注意してください。大きな定数の一部は変換時に警告が出ます。参考: [Codon の言語仕様](https://docs.exaloop.io/codon/general/differences/)
- 型推論できないコード: 空のリストやヒープ、異なる型を混在させた辞書・リスト・タプル、同じ変数の型が途中で変わる処理（例: `int` 変数への `/` 除算の再代入）などは、エラー箇所に合わせて型注釈や書き方を調整してください。
- その他: 標準入力の変換は ASCII 文字・LF 改行を想定しています。バイナリデータの処理、深い再帰、サイズ上限付きの `lru_cache`、`cache_clear()` などのキャッシュ操作、外部ライブラリを使うコードは個別に確認してください。
