"""NTA法人番号一括検索コア — skill-houjin.md から呼び出す汎用版
使い方: python nta_lookup_core.py --input INPUT.txt --output OUTPUT.txt [--log LOG.txt]

事前に環境変数 NTA_API_KEY を設定しておくこと。
"""
import sys, os, re, time, argparse, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from urllib.parse import urlparse
sys.stdout.reconfigure(encoding='utf-8')

parser = argparse.ArgumentParser()
parser.add_argument('--input',  required=True)
parser.add_argument('--output', required=True)
parser.add_argument('--log',    default=None)
args = parser.parse_args()

API_KEY = os.environ.get('NTA_API_KEY')
if not API_KEY:
    sys.exit('環境変数 NTA_API_KEY が設定されていません。')
API_BASE = "https://api.houjin-bangou.nta.go.jp/4"
NS       = "http://www.houjin-bangou.nta.go.jp/webapi/corporation/"

PREF_JP = ['北海道','青森','岩手','宮城','秋田','山形','福島','茨城','栃木','群馬',
           '埼玉','千葉','東京','神奈川','新潟','富山','石川','福井','山梨','長野',
           '静岡','愛知','三重','滋賀','京都','大阪','兵庫','奈良','和歌山','鳥取',
           '島根','岡山','広島','山口','徳島','香川','愛媛','高知','福岡','佐賀',
           '長崎','熊本','大分','宮崎','鹿児島','沖縄']

PREF_ROMAJI = {
    'hokkaido':'北海道','sapporo':'北海道',
    'aomori':'青森','iwate':'岩手','miyagi':'宮城','sendai':'宮城',
    'akita':'秋田','yamagata':'山形','fukushima':'福島',
    'ibaraki':'茨城','tochigi':'栃木','gunma':'群馬','saitama':'埼玉',
    'chiba':'千葉','tokyo':'東京','kanagawa':'神奈川','yokohama':'神奈川',
    'niigata':'新潟','toyama':'富山','ishikawa':'石川','fukui':'福井',
    'yamanashi':'山梨','nagano':'長野','shizuoka':'静岡',
    'aichi':'愛知','nagoya':'愛知','mie':'三重','shiga':'滋賀',
    'kyoto':'京都','osaka':'大阪','hyogo':'兵庫','kobe':'兵庫',
    'nara':'奈良','wakayama':'和歌山','tottori':'鳥取','shimane':'島根',
    'okayama':'岡山','hiroshima':'広島','yamaguchi':'山口',
    'tokushima':'徳島','kagawa':'香川','ehime':'愛媛','kochi':'高知',
    'fukuoka':'福岡','saga':'佐賀','nagasaki':'長崎','kumamoto':'熊本',
    'oita':'大分','beppu':'大分','miyazaki':'宮崎','kagoshima':'鹿児島',
    'okinawa':'沖縄','naha':'沖縄',
}

LEGAL_PAT = (
    r'株式会社|有限会社|合同会社|合資会社|医療法人社団|医療法人|社会医療法人'
    r'|社会福祉法人|一般社団法人|公益社団法人|学校法人|弁護士法人|司法書士法人'
    r'|特定非営利活動法人|認定NPO法人|NPO法人|宗教法人'
    r'|一般財団法人|公益財団法人|国立大学法人|農事組合法人'
    r'|地方独立行政法人|独立行政法人|税理士法人'
)
LEGAL_STRIP  = re.compile(LEGAL_PAT)
LEGAL_SEARCH = re.compile(LEGAL_PAT)   # 先頭・末尾問わず法人格を抽出

def extract_legal_type(name):
    """名前から法人格を抽出する（先頭優先、なければ末尾）"""
    m = LEGAL_SEARCH.search(name)
    return m.group(0) if m else None

def clean_name(raw):
    s = raw.strip().strip('　')
    s = re.sub(r'[＿_]\S+?様?$', '', s)       # ＿高橋様 など
    s = re.sub(r'[（(][^）)]{1,20}[）)]$', '', s)  # 末尾括弧コメント
    s = re.sub(r'様$', '', s)
    s = s.rstrip('_ ＿').strip()
    return s

def is_skip(raw_name, raw_url):
    s = clean_name(raw_name)
    if not s:
        return True
    if re.search(r'（個人事業主）|主査代理', s):
        return True
    u = raw_url.strip()
    if re.match(r'^\S+@\S+\.\S+$', u):  # メールアドレスのみ
        return True
    return False

def url_pref_hint(raw_url):
    u = raw_url.strip()
    if not u or u in ('なし','無し','???','-','ー','') or not u.startswith('http'):
        return None
    try:
        parsed = urlparse(u)
        text = (parsed.netloc + ' ' + parsed.path).lower()
        for pref in PREF_JP:
            if pref in u:
                return pref
        for key, pref in PREF_ROMAJI.items():
            if key in text:
                return pref
    except:
        pass
    return None

def core_name(name):
    return LEGAL_STRIP.sub('', name).strip()

def to_fullwidth(s):
    return s.translate({c: c + 0xFEE0 for c in range(0x21, 0x7F)})

def names_match(api_name, query_name):
    # 法人格チェック：両方に法人格があって種類が違えば即不一致
    q_type = extract_legal_type(query_name)
    a_type = extract_legal_type(api_name)
    if q_type and a_type and q_type != a_type:
        return False  # 例: 株式会社ノルム vs 有限会社ノルム → 絶対NG
    def norm(s):
        return re.sub(r'\s+', '', core_name(to_fullwidth(s)))
    return norm(api_name) == norm(query_name) or \
           re.sub(r'\s+','',core_name(api_name)) == re.sub(r'\s+','',core_name(query_name))

def search_nta(name):
    params = urllib.parse.urlencode({
        'id': API_KEY, 'name': name, 'type': '12',
        'target': '1', 'hit_count': '10', 'close': '0',
    })
    try:
        with urllib.request.urlopen(f"{API_BASE}/name?{params}", timeout=10) as r:
            root = ET.fromstring(r.read())
        results = []
        for corp in (root.findall(f'{{{NS}}}corporation') or root.findall('corporation')):
            def t(tag):
                el = corp.find(f'{{{NS}}}{tag}') or corp.find(tag)
                return el.text.strip() if el is not None and el.text else ''
            results.append({'number': t('corporateNumber'), 'name': t('name'),
                            'address': t('prefectureName')+t('cityName'), 'pref': t('prefectureName')})
        return results
    except Exception as e:
        return [{'error': str(e)}]

def lookup(name, raw_url):
    pref_hint = url_pref_hint(raw_url)
    cleaned = clean_name(name)
    attempts = [cleaned]
    cn = core_name(cleaned)
    if cn and cn != cleaned: attempts.append(cn)
    fw = to_fullwidth(cleaned)
    if fw != cleaned: attempts.append(fw)
    fw_cn = to_fullwidth(cn)
    if fw_cn not in attempts: attempts.append(fw_cn)

    hits = []
    for attempt in attempts:
        hits = search_nta(attempt)
        time.sleep(1.2)
        if hits and 'error' not in hits[0]:
            break

    if not hits or 'error' in hits[0]:
        return None, pref_hint, hits

    name_matches = [h for h in hits if 'number' in h and names_match(h['name'], cleaned)]
    if not name_matches:
        return None, pref_hint, hits
    if len(name_matches) == 1:
        return name_matches[0], pref_hint, hits
    if pref_hint:
        pref_filtered = [h for h in name_matches if h.get('pref','') == pref_hint]
        if pref_filtered:
            return pref_filtered[0], pref_hint, hits
    return name_matches[0], pref_hint, hits

# ---- メイン ----
with open(args.input, encoding='utf-8') as f:
    raw_lines = f.read().splitlines()

ROWS = []
for line in raw_lines:
    parts = line.split('\t', 1)
    ROWS.append((parts[0].strip() if parts else '', parts[1].strip() if len(parts) > 1 else ''))

total = len(ROWS)
print(f"全行数: {total}", flush=True)

results = []
log_lines = []
found = not_found = skipped = 0
seen = {}

for i, (raw_name, raw_url) in enumerate(ROWS, 1):
    cleaned = clean_name(raw_name)

    if is_skip(raw_name, raw_url) or not cleaned:
        results.append('')
        msg = f'[{i}/{total}] SKIP {raw_name!r}'
        print(msg, flush=True); log_lines.append(msg)
        skipped += 1
        continue

    if cleaned in seen:
        num = seen[cleaned]
        results.append(num)
        msg = f'[{i}/{total}] CACHE {cleaned} -> {num or "(not found)"}'
        print(msg, flush=True); log_lines.append(msg)
        if num: found += 1
        else: not_found += 1
        continue

    matched, pref_hint, hits = lookup(cleaned, raw_url)

    if matched:
        num = matched['number']
        seen[cleaned] = num
        results.append(num)
        found += 1
        hint_str = f' (URLヒント:{pref_hint})' if pref_hint else ''
        msg = f'[{i}/{total}] OK {cleaned} -> {num} [{matched.get("pref","")}]{hint_str} {matched.get("address","")}'
    else:
        seen[cleaned] = ''
        results.append('')
        not_found += 1
        if hits and 'number' in hits[0]:
            cands = ', '.join(f"{h['name']}({h['number']})" for h in hits[:3] if 'number' in h)
            msg = f'[{i}/{total}] ? {cleaned} -> 候補: {cands}'
        else:
            msg = f'[{i}/{total}] - {cleaned} -> not found'
    print(msg, flush=True); log_lines.append(msg)

assert len(results) == total, f"行数ミスマッチ: {len(results)} != {total}"

# 各行を\nで終わらせて書く（末尾空白行もペースト時に消えない）
with open(args.output, 'w', encoding='utf-8', newline='') as f:
    for r in results:
        f.write(r + '\n')

log_path = args.log or args.output.replace('.txt', '_log.txt')
with open(log_path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(log_lines))
    f.write(f'\n\n=== 完了 ===\n取得:{found} / 未取得:{not_found} / スキップ:{skipped} / 全行:{total}')

print(f'\n=== 完了 ===', flush=True)
print(f'取得:{found} / 未取得:{not_found} / スキップ:{skipped} / 全行:{total}', flush=True)
print(f'結果: {args.output}', flush=True)
