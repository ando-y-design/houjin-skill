# 業務棚卸しシート生成スクリプト  使い方: python make_sheet.py 出力先.xlsx  （要 openpyxl）
import sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

out = sys.argv[1]
wb = Workbook()
HDR = PatternFill("solid", fgColor="1F4E78"); HF = Font(bold=True, color="FFFFFF")
INP = PatternFill("solid", fgColor="FFF2CC"); CALC = PatternFill("solid", fgColor="E2EFDA")
thin = Side(style="thin", color="BFBFBF"); B = Border(left=thin, right=thin, top=thin, bottom=thin)

def header(ws, cols, widths):
    for i, (c, w) in enumerate(zip(cols, widths), 1):
        cell = ws.cell(row=1, column=i, value=c)
        cell.fill = HDR; cell.font = HF; cell.border = B
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[1].height = 36
    ws.freeze_panes = "A2"

# ---- 0. 使い方
ws = wb.active; ws.title = "使い方"
ws.column_dimensions["A"].width = 100
lines = [
 ("業務棚卸しシート（MOps構築 フェーズ0：見える化）", True),
 ("", False),
 ("■ 目的", True),
 ("何に時間を使っているかを数字で把握し、自動化・定型化する業務トップ3を決める。", False),
 ("体感（AIとのやり取りが一番重い）と実測のズレも確認する。", False),
 ("", False),
 ("■ 進め方（2週間）", True),
 ("1日目：「業務一覧」の黄色セルを埋める（頻度・1回の時間は体感でOK）。足りない業務は行を追加。", False),
 ("毎日：「時間ログ」に作業の切り替えごとに1行。5分未満の作業はまとめてよい。", False),
 ("毎日：AIを使った作業は「AI利用ログ」にも1行（修正回数が重要）。", False),
 ("2週間後：「集計」タブで体感と実測を比較 → 優先度スコア上位から定型化・自動化に着手。", False),
 ("", False),
 ("■ 色のルール", True),
 ("黄色＝手入力するセル ／ 緑＝計算式（触らない）", False),
 ("", False),
 ("■ 記録を続けるコツ", True),
 ("完璧に記録しようとしない。7割記録できれば判断材料として十分。", False),
 ("記録自体に1日10分以上かかるなら粒度を粗くする。", False),
 ("", False),
 ("■ 前提・制約（2026-12-07時点の確認内容）", True),
 ("自社開発CRM：画面閲覧のみ（書き出し不可）→ 転記作業は「手作業・転記あり」に必ず印をつける。", False),
 ("Sansan：閲覧のみ自由。一括抽出は規約・社内ルール未確認のため対象外。", False),
 ("広告運用は現状なし。", False),
]
for r, (t, b) in enumerate(lines, 1):
    c = ws.cell(row=r, column=1, value=t); c.font = Font(bold=b, size=14 if r == 1 else 11)

# ---- 1. 業務一覧
ws = wb.create_sheet("業務一覧")
cols = ["業務ID","領域","業務名","具体的な中身（自由記入）","頻度","1回あたり\n所要時間(分)","月間回数\n(自動)","月間時間\n(h・自動)",
        "使用ツール","AI使用","手作業・\n転記あり","ミスの影響\n(1-3)","定型度\n(1-3)","優先度\nスコア(自動)","実測 月換算\n(h・自動)","備考"]
header(ws, cols, [8,12,22,36,10,12,10,11,20,8,10,10,10,11,12,30])
tasks = [
 ("T01","データ","営業リスト作成"),
 ("T02","施策","メール・DM配信"),
 ("T03","施策","架電・アポ関連"),
 ("T04","施策","Web施策（広告以外）"),
 ("T05","施策","資料・コンテンツ制作"),
 ("T06","集計・報告","定例レポート（週次・月次）"),
 ("T07","集計・報告","施策ごとの効果測定"),
 ("T08","集計・報告","会議資料・議事録"),
 ("T09","管理","社内調整・問い合わせ対応"),
 ("T10","管理","タスク管理・段取り"),
]
FREQ = {"毎日":20,"週3":12,"週1":4,"隔週":2,"月1":1,"四半期":0.33,"不定期":0}
N = 30  # 入力可能行
for i in range(N):
    r = i + 2
    if i < len(tasks):
        for j, v in enumerate(tasks[i], 1): ws.cell(row=r, column=j, value=v)
    else:
        ws.cell(row=r, column=1, value=f"T{i+1:02d}")
    ws[f"G{r}"] = (f'=IF(E{r}="","",IFERROR(VLOOKUP(E{r},頻度マスタ!$A$2:$B$8,2,FALSE),""))')
    ws[f"H{r}"] = f'=IF(OR(F{r}="",G{r}=""),"",ROUND(F{r}*G{r}/60,1))'
    ws[f"N{r}"] = f'=IF(OR(H{r}="",L{r}="",M{r}=""),"",ROUND(H{r}*L{r}*M{r},1))'
    ws[f"O{r}"] = f'=IF(A{r}="","",ROUND(SUMIF(時間ログ!$E:$E,A{r},時間ログ!$D:$D)/60/MAX(1,集計!$B$2)*20,1))'
    for c in range(1, 17):
        cell = ws.cell(row=r, column=c); cell.border = B
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        cell.fill = CALC if c in (7,8,14,15) else INP
dv = DataValidation(type="list", formula1='"毎日,週3,週1,隔週,月1,四半期,不定期"', allow_blank=True); ws.add_data_validation(dv); dv.add(f"E2:E{N+1}")
dv2 = DataValidation(type="list", formula1='"あり,なし"', allow_blank=True); ws.add_data_validation(dv2); dv2.add(f"J2:K{N+1}")
dv3 = DataValidation(type="list", formula1='"1,2,3"', allow_blank=True); ws.add_data_validation(dv3); dv3.add(f"L2:M{N+1}")
dv4 = DataValidation(type="list", formula1='"データ,施策,集計・報告,管理,その他"', allow_blank=True); ws.add_data_validation(dv4); dv4.add(f"B2:B{N+1}")
ws.cell(row=N+3, column=1, value="ミスの影響：1=自分で直せる 2=手戻りが他人に及ぶ 3=顧客・上層部に影響").font = Font(italic=True)
ws.cell(row=N+4, column=1, value="定型度：1=毎回判断が違う 2=半分は同じ手順 3=毎回ほぼ同じ手順（自動化しやすい）").font = Font(italic=True)
ws.cell(row=N+5, column=1, value="優先度スコア＝月間時間×ミスの影響×定型度（大きいほど先に手を付ける）").font = Font(italic=True)

# ---- 頻度マスタ
wm = wb.create_sheet("頻度マスタ")
header(wm, ["頻度","月間回数(換算)"], [12,16])
for i, (k, v) in enumerate(FREQ.items(), 2):
    wm.cell(row=i, column=1, value=k); wm.cell(row=i, column=2, value=v)

# ---- 2. 時間ログ
ws = wb.create_sheet("時間ログ")
cols = ["日付","開始","終了","所要(分・自動)","業務ID","作業内容","AI使用","割り込み・\n中断あり","メモ"]
header(ws, cols, [12,8,8,12,9,40,8,10,30])
L = 500
for r in range(2, L+2):
    ws[f"D{r}"] = f'=IF(OR(B{r}="",C{r}=""),"",ROUND((C{r}-B{r})*1440,0))'
    ws[f"A{r}"].number_format = "yyyy/mm/dd"
    ws[f"B{r}"].number_format = "hh:mm"; ws[f"C{r}"].number_format = "hh:mm"
    for c in range(1, 10):
        ws.cell(row=r, column=c).fill = CALC if c == 4 else INP
dv = DataValidation(type="list", formula1=f"=業務一覧!$A$2:$A${N+1}", allow_blank=True); ws.add_data_validation(dv); dv.add(f"E2:E{L+1}")
dv2 = DataValidation(type="list", formula1='"あり,なし"', allow_blank=True); ws.add_data_validation(dv2); dv2.add(f"G2:H{L+1}")

# ---- 3. AI利用ログ
ws = wb.create_sheet("AI利用ログ")
cols = ["日付","業務ID","やりたかったこと","使ったAI","所要(分)","指示の\n修正回数","結果","毎回同じ指示か\n(定型化候補)","メモ（何で手戻りしたか）"]
header(ws, cols, [12,9,36,14,9,10,12,14,36])
for r in range(2, L+2):
    ws[f"A{r}"].number_format = "yyyy/mm/dd"
    for c in range(1, 10): ws.cell(row=r, column=c).fill = INP
dv = DataValidation(type="list", formula1=f"=業務一覧!$A$2:$A${N+1}", allow_blank=True); ws.add_data_validation(dv); dv.add(f"B2:B{L+1}")
dv2 = DataValidation(type="list", formula1='"そのまま使えた,手直しして使えた,使えず自分でやった"', allow_blank=True); ws.add_data_validation(dv2); dv2.add(f"G2:G{L+1}")
dv3 = DataValidation(type="list", formula1='"はい,いいえ"', allow_blank=True); ws.add_data_validation(dv3); dv3.add(f"H2:H{L+1}")

# ---- 4. 集計
ws = wb.create_sheet("集計")
ws.column_dimensions["A"].width = 34; ws.column_dimensions["B"].width = 16
rows = [
 ("記録した日数","=SUMPRODUCT((時間ログ!A2:A501<>\"\")/COUNTIF(時間ログ!A2:A501,時間ログ!A2:A501&\"\"))"),
 ("記録した総時間(h)","=ROUND(SUM(時間ログ!D2:D501)/60,1)"),
 ("1日平均の記録時間(h)","=IFERROR(ROUND(B3/B2,1),\"\")"),
 ("AI使用ありの時間(h)","=ROUND(SUMIF(時間ログ!G2:G501,\"あり\",時間ログ!D2:D501)/60,1)"),
 ("AI使用の時間比率","=IFERROR(B5/B3,\"\")"),
 ("割り込み・中断ありの件数","=COUNTIF(時間ログ!H2:H501,\"あり\")"),
 ("AI利用回数","=COUNTA(AI利用ログ!C2:C501)"),
 ("AI平均修正回数","=IFERROR(ROUND(AVERAGE(AI利用ログ!F2:F501),1),\"\")"),
 ("AI「使えず自分でやった」率","=IFERROR(COUNTIF(AI利用ログ!G2:G501,\"使えず自分でやった\")/B8,\"\")"),
 ("AI定型化候補（毎回同じ指示）件数","=COUNTIF(AI利用ログ!H2:H501,\"はい\")"),
]
ws.cell(row=1, column=1, value="指標").font = Font(bold=True); ws.cell(row=1, column=2, value="値").font = Font(bold=True)
for i, (k, f) in enumerate(rows, 2):
    ws.cell(row=i, column=1, value=k); c = ws.cell(row=i, column=2, value=f); c.fill = CALC
ws["B6"].number_format = "0%"; ws["B10"].number_format = "0%"
ws.cell(row=13, column=1, value="業務別：体感 vs 実測（月換算h）").font = Font(bold=True)
for j, h in enumerate(["業務ID","業務名","体感(h)","実測(h)","差(実測-体感)"], 1):
    c = ws.cell(row=14, column=j, value=h); c.fill = HDR; c.font = HF
for k, w in zip("CDE", (12,12,14)): ws.column_dimensions[k].width = w
for i in range(N):
    r = 15 + i; s = i + 2
    ws[f"A{r}"] = f"=業務一覧!A{s}"; ws[f"B{r}"] = f'=IF(業務一覧!C{s}="","",業務一覧!C{s})'
    ws[f"C{r}"] = f"=業務一覧!H{s}"; ws[f"D{r}"] = f"=業務一覧!O{s}"
    ws[f"E{r}"] = f'=IF(OR(C{r}="",D{r}=""),"",D{r}-C{r})'
ws.cell(row=46, column=1, value="※実測(h)は「記録日数」を月20営業日に換算した値。記録日数が少ないうちは参考値。").font = Font(italic=True)

wb.save(out)
print("saved", out)
