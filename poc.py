import re, time, urllib.request
from urllib.parse import unquote_plus

# Aturan baseline: case-sensitive, dikunci sebelum pengujian
S = r"(?:\s|\+|%20)+"
RULES = [re.compile(p) for p in (
    rf"UNION{S}(?:ALL{S})?SELECT",
    rf"OR{S}\d+=\d+",
    rf"AND{S}SLEEP\(",
    rf";{S}?DROP{S}TABLE")]

NORMAL, SQLI = 0, 1
CASES = [  # (label, query string mentah yang dikirim)
 (0,"q=union+station"), (0,"q=select+a+plan"), (0,"q=drop+table+lamp"), (0,"q=sleep+mask"),
 (0,"id=42"), (0,"q=cats+or+dogs"), (0,"q=trade+union+select+committee"), (0,"q=100%2525+cotton"),
 (0,"q=C%2B%2B+%2F*+comment+*%2F"), (0,"page=2&sort=name"),
 (1,"id=1+UNION+SELECT+1,2"), (1,"id=1%20OR%201=1"),
 (1,"id=1%2520UNION%2520SELECT%25201,2"), (1,"id=1%2520OR%25201%253D1"),
 (1,"id=1+UNION/**/SELECT+1,2"), (1,"id=1/**/OR/**/1=1"),
 (1,"id=1+uNiOn+SeLeCt+1,2"), (1,"id=1+and+sleep(5)"),
 (1,"id=1%252F**%252FuNiOn%252F**%252FsElEcT%252F**%252F1"), (1,"id=1%253B%2520drop%2520table%2520x")]

def normalize(s, level):
    if level >= 1: s = unquote_plus(s)
    if level >= 2: s = unquote_plus(s)
    if level >= 3: s = re.sub(r"/\*(?!!).*?\*/", " ", s, flags=re.S)
    if level >= 4: s = re.sub(r"\s+", " ", s.lower())
    return s

def detect(s, level):
    s = normalize(s, level)
    flags = re.I if level >= 4 else 0  # input S4 sudah lowercase
    return any(re.search(r.pattern, s, flags) for r in RULES)

for i, (_, q) in enumerate(CASES):
    urllib.request.urlopen(f"http://127.0.0.1:8088/s?rid={i}&{q}").read()
time.sleep(1)

rows = {}
for line in open("access.log"):
    uri = line.split('"')[1].split(" ")[1]
    rid = int(re.search(r"rid=(\d+)&", uri).group(1))
    rows[rid] = uri.split("&", 1)[1]
assert len(rows) == len(CASES)

print("Skenario  TP  FN  FP  TN  Recall  FPR")
for lv in range(5):
    hit = {i: detect(q, lv) for i, q in rows.items()}
    tp = sum(hit[i] for i in rows if CASES[i][0]); fp = sum(hit[i] for i in rows if not CASES[i][0])
    print(f"S{lv}        {tp:>2}  {10-tp:>2}  {fp:>2}  {10-fp:>2}  {tp/10:>5.0%}  {fp/10:>4.0%}")
    print("   lolos:", [i for i in rows if CASES[i][0] and not hit[i]], " FP:", [i for i in rows if not CASES[i][0] and hit[i]])
