#!/usr/bin/env python3
"""イベント来店.csv（MUSEが店ごとに書く）から、管理ページのイベントカレンダー用 kanri/event.csv を作る。

使い方: python3 kanri/make_event.py <入力フォルダ> [出力先]
入力フォルダには、店の短い名前のファイルを置く:
  会館.csv レクサス.csv グランキ.csv シャトー.csv 高殿.csv エムズ.csv 一番.csv スロラボ.csv
（どれかが無くてもよい）。出力先の既定は kanri/event.csv。
出力の列: 日付(YYYY-MM-DD),店,種類,内容   種類 = 特日 / 新台 / 取材 / 来店 / 店イベ / 周年 / 休み
"""
import csv, datetime as dt, os, re, sys, unicodedata

SHOPS = ["会館", "レクサス", "グランキ", "シャトー", "高殿", "エムズ", "一番", "スロラボ"]

# 毎月決まっている特日（さくから聞いたもの。2026-12-29）
def _d(*days):
    return lambda d: d.day in days

def _first_weekend(d):
    # 月の最初の土曜と、その翌日の日曜
    return (d.weekday() == 5 and d.day <= 7) or (d.weekday() == 6 and 2 <= d.day <= 8)

RULES = [
    ("グランキ", _d(1), "1日（全台系メイン）"),
    ("グランキ", _d(6), "6日（旧イベ・ジャグラー）"),
    ("グランキ", _d(3, 13, 23), "3のつく日"),
    ("グランキ", _d(9, 19, 29), "9のつく日"),
    ("グランキ", _d(11, 22), "ゾロ目？"),
    ("グランキ", _d(27), "27日（周年にあやかって強め）"),
    ("シャトー", _d(6, 26), "6のつく日"),
    ("シャトー", _d(16), "6のつく日・月一イベ"),
    ("シャトー", _d(7, 17, 27), "残り福（7のつく日）"),
    ("エムズ", _d(5, 15, 25), "悪魔のリアル＋狼トリプル"),
    ("一番", _d(1), "スマスロの日"),
    ("一番", _d(18), "18日（メイン）"),
    ("一番", _d(8, 28), "8のつく日"),
    ("高殿", _d(22, 23), "特日（22・23）"),
    ("高殿", _d(7, 17, 27, 8, 18, 28), "7・8のつく日（何かしら）"),
    ("会館", _d(2, 12, 23, 6, 16, 26), "特日？（強さ不明）"),
    ("レクサス", _d(9, 19, 29), "9のつく日（最近弱め）"),
    ("レクサス", lambda d: d.weekday() == 6, "日曜の並びイベ"),
    ("スロラボ", _first_weekend, "第1土日"),
    ("スロラボ", _d(25), "25日"),
]
# 毎年の周年日
YEARLY = {("グランキ", 12, 27): "周年", ("一番", 12, 18): "周年"}

MEDIA = ["アツ姫", "乱撃のリアル", "超乱舞のリアル", "スロパチステーション", "伝説の刻", "推し事タイム", "ジャンバリ", "JANBARI",
         "シン・アルティメット", "SloISM", "すろ姫", "道化師", "エムズフォーカス", "M's FOCUS", "スロQ", "でちゃう", "関西KO",
         "ONE SPARK", "フェスメディア", "プレオン分析", "ライン分析", "レクアチェック"]
SHOPEV = ["感謝", "超回胴", "TRANSFORM", "IMPACT", "第一週末", "一斉OPEN", "一斉オープン", "集大成", "老舗魂",
          "悪魔", "狼トリプル", "共闘", "超変身"]
NEW = re.compile(r"新台|入替|最新台|増台|リニューアル|稼働開始|解禁|最新\d*機種")
DROP = re.compile(r"販売|交換会|賞品|景品|野菜市|投票|入場方法|整理券配布時間|営業時間|駐車")


def fix_text(s):
    # 文字化け（UTF-8をLatin-1として読んだもの）を戻し、絵文字と記号を消す
    try:
        s2 = s.encode("latin-1", "ignore").decode("utf-8", "ignore") if re.search(r"[\u0080-\u00ff]{2}", s) else s
        if len(s2) >= len(s) * 0.3:
            s = s2 if re.search(r"[\u0080-\u00ff]", s) else s
    except Exception:
        pass
    s = "".join(ch for ch in s if not (unicodedata.category(ch) in ("So", "Cs", "Co", "Cc") or 0x80 <= ord(ch) <= 0xff or 0x1F000 <= ord(ch)))
    s = s.replace("\\!", "!").replace("\\_", "_")
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s)).strip()


def classify(name, who, anniv):
    out = []
    if "店休" in name or "店休" in anniv:
        return [("休み", "店休日")]
    if "周年" in anniv or "周年" in name:
        m = re.search(r"(\d+)\s*(?:周年|th)", anniv + " " + name)
        out.append(("周年", (m.group(1) + "周年") if m else "周年"))
    if NEW.search(name) and not re.search(r"新台入替後|導入済|好評稼働", name):
        out.append(("新台", "新台"))
    media = [m for m in MEDIA if m.lower() in name.lower()]
    media = [m for m in media if not any(m != o and m in o for o in media)]
    if media or "取材" in name:
        out.append(("取材", "・".join(dict.fromkeys(media)) or "取材"))
    names = [w.strip() for w in re.split(r"[/・、]", who) if w.strip()]
    if not names and "来店" in name and "取材" not in name and "来店ポイント" not in name and "ご来店" not in name:
        names = re.findall(r"([^\s【】()（）!！＆&×]+?)さん", name)
    if names:
        out.append(("来店", "・".join(dict.fromkeys(names))))
    ev = [k for k in SHOPEV if k in name]
    if ev:
        out.append(("店イベ", "・".join(dict.fromkeys(ev))))
    if not out:
        return []
    if DROP.search(name) and all(t in ("新台",) for t, _ in out) is False and not any(t in ("取材", "来店", "周年", "休み") for t, _ in out):
        return []
    return out


def main():
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "event.csv")
    rows = {}
    alldates = []
    for shop in SHOPS:
        p = os.path.join(src, shop + ".csv")
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                d = (r.get("開催日") or "").strip()
                if not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
                    continue
                name = fix_text(r.get("名称") or "")
                who = fix_text(r.get("来店演者") or "")
                anniv = fix_text(r.get("周年等の告知") or "")
                for kind, label in classify(name, who, anniv):
                    key = (d, shop, kind)
                    s = rows.setdefault(key, [])
                    for part in label.split("・"):
                        if part and part not in s:
                            s.append(part)
                alldates.append(d)
    today = dt.date.today()
    start = (today.replace(day=1) - dt.timedelta(days=1)).replace(day=1)
    end_month = today.month + 3
    end = dt.date(today.year + (end_month - 1) // 12, (end_month - 1) % 12 + 1, 1) - dt.timedelta(days=1)
    day = start
    while day <= end:
        ds = day.isoformat()
        for shop, test, label in RULES:
            if test(day):
                s_ = rows.setdefault((ds, shop, "特日"), [])
                if label not in s_:
                    s_.append(label)
        for (shop, mo, da), label in YEARLY.items():
            if day.month == mo and day.day == da:
                s = rows.setdefault((ds, shop, "周年"), [])
                if not s:
                    s.append(label)
        day += dt.timedelta(days=1)
    # さくが貼った告知画像などから手で入れた分（kanri/event_manual.csv）
    mp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "event_manual.csv")
    if os.path.exists(mp):
        with open(mp, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                d, shop, kind, label = (r.get("日付") or "").strip(), (r.get("店") or "").strip(), (r.get("種類") or "").strip(), (r.get("内容") or "").strip()
                if not d or shop not in SHOPS or kind not in ("休み", "特日", "周年", "新台", "取材", "来店", "店イベ"):
                    continue
                s_ = rows.setdefault((d, shop, kind), [])
                for part in label.split("・"):
                    if part and part not in s_:
                        s_.append(part)
    order = {k: i for i, k in enumerate(["休み", "特日", "周年", "新台", "取材", "来店", "店イベ"])}
    out = sorted(rows.items(), key=lambda kv: (kv[0][0], SHOPS.index(kv[0][1]), order[kv[0][2]]))
    with open(dst, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["日付", "店", "種類", "内容"])
        for (d, shop, kind), labels in out:
            w.writerow([d, shop, kind, "・".join(labels)[:60]])
    print(f"{len(out)} 行 → {dst}")


if __name__ == "__main__":
    main()
