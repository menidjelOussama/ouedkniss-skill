#!/usr/bin/env python3
"""Turn raw Ouedkniss listing lines into a filterable, trackable HTML page.

Input: a UTF-8 text file, one listing per line, fields separated by "~":
    id~price~surface~commune~seller~image
  - price: as shown on the card, compacted by extract.js
           ("55M" = 55 millions centimes, "200 000" = DA, "2 500/m2" = DA per m²,
            "1.20 مليار" = milliards centimes). Empty if no price.
  - surface: integer m² or empty
  - image: "<cdnN>|<path>" (e.g. "8|400/medias/...jpg", "|medias/...jpg") or empty
Lines may start with "TYPE=<label>" to set the type for the lines that follow
(e.g. "TYPE=Local", "TYPE=Appartement").

Usage:
  python3 build.py data.txt out.html --title "Locaux à louer – Alger" \
      --key locaux-alger --min-price 100000 --min-surface 150 \
      --criteria "Wilaya : Alger" --criteria "Loyer ≥ 100 000 DA/mois" ...
Prints a one-line summary and writes data.json next to data.txt.
"""
import argparse, datetime, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "template.html")

# Arabic → French commune names (Alger + frequent ones). Unknown names stay in Arabic.
FR = {
 "بئر خادم":"Bir Khadem","السحاولة":"Saoula","حيدرة":"Hydra","درارية":"Draria","الجزائر وسط":"Alger Centre",
 "القبة":"Kouba","بابا حسن":"Baba Hassen","أولاد فايت":"Ouled Fayet","براقي":"Baraki","تسالة المرجة":"Tessala El Merdja",
 "سعيد حمدين":"Said Hamdine","دالي ابراهيم":"Dely Ibrahim","الأبيار":"El Biar","شراقة":"Cheraga","حسين داي":"Hussein Dey",
 "جسر قسنطينة":"Djasr Kasentina","الحراش":"El Harrach","رايس حميدو":"Rais Hamidou","عين بنيان":"Ain Benian",
 "برج الكيفان":"Bordj El Kiffan","دار البيضاء":"Dar El Beida","المرادية":"El Mouradia","باب الزوار":"Bab Ezzouar",
 "بئر مراد رايس":"Bir Mourad Rais","بئر توتة":"Birtouta","العاشور":"El Achour","بلوزداد":"Belouizdad","المحمدية":"Mohammadia",
 "الدويرة":"Douera","الرويبة":"Rouiba","الكاليتوس":"Les Eucalyptus","الخرايسية":"Khraicia","سطاوالي":"Staoueli",
 "زرالدة":"Zeralda","بوزريعة":"Bouzareah","عين النعجة":"Ain Naadja","باش جراح":"Bachdjerrah","المعالمة":"Mahelma",
 "شوفالي":"Chevalley","وادي السمار":"Oued Smar","أولاد الشبل":"Ouled Chebel","بن عكنون":"Ben Aknoun","برج البحري":"Bordj El Bahri",
 "بولوغين":"Bologhine","الرغاية":"Reghaia","الشراقة":"Cheraga","باب الوادي":"Bab El Oued","القصبة":"Casbah","سيدي امحمد":"Sidi M'Hamed",
 "المدنية":"El Madania","المقرية":"El Magharia","بني مسوس":"Beni Messous","الحمامات":"Bains Romains","الدار البيضاء":"Dar El Beida",
 "عين طاية":"Ain Taya","هراوة":"Heraoua","الرحمانية":"Rahmania","سويدانية":"Souidania","اسطاوالي":"Staoueli","الأربعاء":"Larbaa",
 "وهران":"Oran","بئر الجير":"Bir El Djir","السانية":"Es Senia","البليدة":"Blida","بوفاريك":"Boufarik","قسنطينة":"Constantine",
 "تيبازة":"Tipaza","بومرداس":"Boumerdes","سطيف":"Setif","عنابة":"Annaba","تيزي وزو":"Tizi Ouzou","بجاية":"Bejaia",
}

def parse_price(s, surface):
    """Return (price_DA_or_None, display_text, flags)."""
    s = (s or "").strip()
    flags = []
    if not s:
        return None, "Prix non indiqué", ["Prix non indiqué"]
    m = re.fullmatch(r"([\d .,]+)M", s)
    if m:
        v = float(m.group(1).replace(" ", "").replace(",", "."))
        disp = m.group(1).strip() + " millions"
        if v >= 10000:  # seller typed DA into the "millions" field
            return int(v), disp, ["Prix saisi de façon incohérente"]
        return int(round(v * 10000)), disp, flags
    if s.endswith("/m2"):
        per = int(re.sub(r"\D", "", s[:-3]) or 0)
        disp = f"{per:,} DA/m²".replace(",", " ")
        return (per * surface if surface else None), disp, ["Prix au m² converti"]
    if "مليار" in s:
        v = float(re.sub(r"[^\d.,]", "", s).replace(",", "."))
        return int(v * 10_000_000), f"{v:g} milliard(s)", ["Prix en milliards"]
    digits = s.replace(" ", "")
    if digits.isdigit():
        return int(digits), s + " DA", flags
    return None, s, ["Prix illisible"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data"); ap.add_argument("out")
    ap.add_argument("--title", required=True)
    ap.add_argument("--key", default="ouedkniss", help="short id, used for saved statuses and CSV name")
    ap.add_argument("--type", default="Local", help="default type label")
    ap.add_argument("--min-price", type=int); ap.add_argument("--max-price", type=int)
    ap.add_argument("--min-surface", type=int); ap.add_argument("--max-surface", type=int)
    ap.add_argument("--high-price", type=int, default=5_000_000, help="flag prices above this as suspicious")
    ap.add_argument("--criteria", action="append", default=[])
    ap.add_argument("--note", default="")
    a = ap.parse_args()

    rows, seen, typ = [], set(), a.type
    for line in open(a.data, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.strip():
            continue
        if line.startswith("TYPE="):
            typ = line[5:].strip(); continue
        id_, praw, sup, loc, seller, img = (line.split("~") + [""] * 6)[:6]
        id_ = id_.strip()
        if not id_ or id_ in seen:
            continue
        seen.add(id_)
        sup_n = int(sup) if sup.strip().isdigit() else None
        price, disp, flags = parse_price(praw, sup_n)
        if price and price >= a.high_price and "Prix en milliards" not in flags:
            flags.append("Prix très élevé")
        if sup_n is None:
            flags.append("Surface non indiquée")
        if img:
            n, _, path = img.partition("|")
            img = f"https://cdn{n}.ouedkniss.com/{path}" if path else ""
        loc = re.sub(r",\s*\d+$", "", loc.strip())
        rows.append({"id": id_, "type": typ, "priceRaw": disp, "price": price, "surface": sup_n,
                     "pm2": round(price / sup_n) if price and sup_n else None,
                     "communeAr": loc, "commune": FR.get(loc, loc), "seller": seller.strip(),
                     "img": img, "url": f"https://www.ouedkniss.com/annonce-d{id_}", "flags": flags})

    def keep(r):  # unknown values are kept (and flagged) rather than dropped
        p, s = r["price"], r["surface"]
        if p is not None and ((a.min_price and p < a.min_price) or (a.max_price and p > a.max_price)): return False
        if s is not None and ((a.min_surface and s < a.min_surface) or (a.max_surface and s > a.max_surface)): return False
        return True
    items = [r for r in rows if keep(r)]
    for r in items:
        r["verify"] = bool(r["flags"])

    data = {"title": a.title, "key": a.key, "criteria": a.criteria, "note": a.note,
            "generated": datetime.date.today().isoformat(), "count": len(items), "items": items}
    html = open(TEMPLATE, encoding="utf-8").read().replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False))
    open(a.out, "w", encoding="utf-8").write(html)
    json.dump(data, open(os.path.splitext(a.data)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(rows)} lues, {len(items)} gardées, {sum(r['verify'] for r in items)} à vérifier, "
          f"{len(rows) - len(items)} hors critères -> {a.out}")

if __name__ == "__main__":
    main()
