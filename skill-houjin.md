# skill-houjin — NTA法人番号一括検索

## トリガー
「法人番号やって」「法人番号調べて」「法人番号取って」「法人番号一括」など

---

## 事前確認

ユーザーのメッセージにタブ区切りリスト（会社名＋URL）が含まれているか確認する。

- **含まれている** → Step 1 へ
- **含まれていない** → 「法人番号を調べたい会社リストを貼り付けてください（会社名＋タブ＋URLの形式）」と聞いて待つ

---

## Step 1: タイムスタンプ生成

PowerShell で現在時刻を取得してファイル名に使う：

```powershell
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
Write-Host $ts
```

以降の INPUT/OUTPUT は以下のパスを使う（実行環境に合わせてベースディレクトリを変更すること）：
- INPUT:  `{BASE_DIR}\houjin_input_{ts}.txt`
- OUTPUT: `{BASE_DIR}\houjin_output_{ts}.txt`
- STDOUT: `{BASE_DIR}\houjin_stdout_{ts}.txt`
- STDERR: `{BASE_DIR}\houjin_stderr_{ts}.txt`

---

## Step 2: 入力ファイル保存

ユーザーが貼り付けたリストをそのまま Write ツールで INPUT に書き込む。
（タブ区切りをそのまま保存。加工不要）

---

## Step 3: 行数確認

```powershell
(Get-Content "INPUT" -Encoding UTF8 | Measure-Object -Line).Lines
```

行数をユーザーに伝える（「〇〇件のリストを受け取りました」）。

---

## Step 4: スクリプト実行（バックグラウンド）

コアスクリプトのパスを確認：
```powershell
Test-Path "{BASE_DIR}\nta_lookup_core.py"
```

事前に環境変数 `NTA_API_KEY` にNTA法人番号APIのキーを設定しておくこと（未設定だとスクリプトがエラー終了する）。

バックグラウンド実行：
```powershell
$proc = Start-Process python -ArgumentList "-u", "{BASE_DIR}\nta_lookup_core.py", "--input", "INPUT", "--output", "OUTPUT" -RedirectStandardOutput "STDOUT" -RedirectStandardError "STDERR" -NoNewWindow -PassThru
Write-Host "PID: $($proc.Id)"
```

処理時間の目安：約1.2秒×件数（1000件なら約20分）。
ユーザーに「バックグラウンドで実行中。〇〇件なら約〇分かかります」と伝える。

---

## Step 5: 完了待機・確認

完了を確認するには STDOUT の末尾を確認する：
```powershell
Get-Content "STDOUT" -Encoding UTF8 -Tail 5
```

「=== 完了 ===」が出ていれば完了。出ていなければ「まだ実行中」と伝え、後で再確認。

---

## Step 6: 結果確認・アライメントチェック

```python
inp = open("INPUT",  encoding='utf-8').read().splitlines()
out = open("OUTPUT", encoding='utf-8').read().split('\n')
print(f'入力:{len(inp)} 出力:{len(out)} 一致:{len(inp)==len(out)}')
# 先頭・中間・末尾をスポットチェック
for i in [0,1,2,len(inp)//2,len(inp)-2,len(inp)-1]:
    nm = inp[i].split('\t')[0][:25] if i < len(inp) else '-'
    print(f'{i+1:5d} | {nm:<25} | {out[i] if i < len(out) else "?"}')
```

行数が一致し、アライメントが正しければ Step 7 へ。
ズレていれば原因を調べて修正する（前回セッションの修正履歴を参照）。

---

## Step 7: メモ帳を開いてユーザーに渡す

```powershell
Start-Process notepad "OUTPUT"
```

ユーザーへの報告：
- 総件数・取得件数・未取得件数
- 「メモ帳が開きました。Ctrl+A → Ctrl+C でコピーできます」
- 取得率が低い場合（50%未満）は「英語社名・施設名・個人は法人番号DBにヒットしにくいです」と補足

---

## 注意事項

- APIキー: 環境変数 `NTA_API_KEY` から読み込む（`.env.example` 参照。コードには埋め込まない）
- APIレート: 1.2秒/リクエスト（変更不可）
- 同一クリーン名が複数行に出た場合はキャッシュ再利用（API節約）
- URLから都道府県を推定して同名他社を弾く（例：osaka-city-hotel.com → 大阪）
- 会社名の末尾アノテーション（`＿高橋様`、`（築地本願寺）`、`様` など）は自動除去

---

## セットアップ

1. `python -m venv venv` などで環境を用意し、標準ライブラリのみ使用（追加パッケージ不要）
2. 環境変数 `NTA_API_KEY` にNTA法人番号APIのキーを設定
   - PowerShell: `$env:NTA_API_KEY = "取得したキー"`
3. このスキルを呼び出すエージェント（Claude Code等）にこの `.md` を読み込ませて実行する
