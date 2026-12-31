#!/usr/bin/env python3
"""Validate data/wines.json (and its links to data/notes.json), the quiz and the chronology before committing.

usage: python3 tools/check.py

Problems stop the commit (exit 1). Warnings are things to look at but may be fine.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TYPES = {"red", "white", "sparkling", "rose", "orange", "dessert", "fortified", "whisky"}
TASTE = ["sweetness", "acidity", "tannin", "body", "finish_intensity"]
# every record has exactly these fields, in this order (see CLAUDE.md "입력 규칙")
FIELDS = [
    "id", "name", "name_ko", "producer", "country", "region", "grapes", "vintage", "wine_type", "alcohol_percent", "volume_ml",
    "photo_url", "photo_thumbnail_url",
    "consumed_date", "place", "rating", "my_comment", "personal_notes", "price_krw", "purchase_place",
    "aroma", "taste", "finish", "food_pairing", *TASTE, "basis_note",
    "drink_window", "serve_temp", "breathing", "decanting", "serve_basis",
    "scores", "buy_verdict", "exchange_rate_date", "info_notes",
    "created_at", "updated_at",
]
# 위스키(wine_type "whisky")에만 더 있는 칸. 와인에는 넣지 않는다
WHISKY_FIELDS = ["whisky_style", "age", "cask", "smoky", "still_open"]
# consumed_date may be "" for a bottle not drunk yet (보관 중)
REQUIRED = ["id", "name", "wine_type", "created_at", "updated_at"]
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CAVEAT = re.compile(r"(빈티지\s*자료|기술\s*자료|자료(를)?\s*기준)")
# 구매 판단은 값만 다룬다. 점수 · 평점 이야기는 점수 칸에
SCORE_TALK = re.compile(r"(Vivino|비비노|점수|평점|평가|\d\s*점|파커|Parker|Suckling|Decanter|디캔터)", re.I)
VERDICT_LINE = re.compile(r"^• [^:：]{1,6}: .+")
# 맛있게 마시는 법: 와인은 네 칸을 모두 채운다(위스키는 breathing에 마시는 방법만). 연도나 온도가 글 맨 앞에 온다
SERVE = ["drink_window", "serve_temp", "breathing", "decanting"]
# 보관 목록의 마실 시기와 정렬이 이 앞부분을 읽는다(index.html drinkWhen)
WINDOW = re.compile(r"^(\d{4})(?:~(\d{4}))?년|^사고 (?:\d+~)?\d+(?:년(?: 반)?|개월) 안|^빈티지에서 \d+년 안|^(?:사면|되도록) ")
TEMP = re.compile(r"^(\d{1,2})(?:~(\d{1,2}))?도")
# 마시는 온도 · 시기 · 디캔팅은 조사 메모에 또 적지 않는다(보관 온도, 양조 온도는 괜찮다)
SERVE_TALK = re.compile(r"(디캔팅|서빙|음용|(도|°C)(로|에서)[^.]{0,8} 마시|년까지 마시|지금 마셔)")
SEPARATORS = r"[\s·.,()\-_/]"


def norm(text):
    return re.sub(SEPARATORS, "", str(text).lower())


def note_names(notes):
    """kind -> list of normalized names (title, English name, aliases)."""
    varieties = [n for r in notes["varietyRows"] for n in [r[0], r[1], *r[3]]]
    regions = [n for r in notes["regionRows"] for n in [r[1], r[2], *r[4]]]
    whisky = [n for r in notes["basicRows"] if r[1] == "위스키" for n in [r[2], *(r[4] if len(r) > 4 else [])]]
    return {"whisky": [norm(n) for n in whisky if len(norm(n)) > 1],
            "grapes": [norm(n) for n in varieties if len(norm(n)) > 1],
            "region": [norm(n) for n in regions if len(norm(n)) > 1]}


def year_number(text):
    """'기원전 600년쯤' -> -600, '1세기' -> 1, '1870년대' -> 1870; None when it is no year."""
    found = re.match(r"^(기원전 )?(\d{1,4})(년쯤|년대|년|세기)$", text)
    if not found:
        return None
    if found.group(3) == "세기":
        return (int(found.group(2)) - 1) * 100 + 1
    return int(found.group(2)) * (-1 if found.group(1) else 1)


def check_history():
    """연대기(data/history.json): 시대와 항목의 꼴, 연도 순서, 출처."""
    problems, seen, last = [], set(), None
    for era in json.loads((ROOT / "data" / "history.json").read_text(encoding="utf-8"))["eras"]:
        name = "history %s" % era.get("title")
        if list(era) != ["pill", "title", "years", "summary", "items"] or not all(era.values()):
            problems.append("%s: needs pill, title, years, summary, items" % name)
            continue
        if not era["summary"].endswith("다."):
            problems.append("%s: summary must end in '~다.'" % name)
        for item in era["items"]:
            label = "history %s %s" % (item.get("year"), item.get("title"))
            if list(item) != ["year", "title", "text", "src"] or not all(item.values()):
                problems.append("%s: needs year, title, text, src" % label)
                continue
            year = year_number(item["year"])
            if year is None:
                problems.append("%s: year must look like '1855년', '1870년대', '기원전 600년쯤' or '1세기'" % label)
            elif last is not None and year < last:
                problems.append("%s: out of order" % label)
            else:
                last = year
            if not item["text"].endswith("다."):
                problems.append("%s: text must end in '~다.'" % label)
            if len(item["src"]) != 2 or not item["src"][1].startswith("https://"):
                problems.append("%s: src must be [name, https address]" % label)
            if (item["year"], item["title"]) in seen:
                problems.append("%s: repeated" % label)
            seen.add((item["year"], item["title"]))
    return problems


def unlinked_grapes(text, names):
    parts = re.split(r"[,·:]|\s{2,}", re.sub(r"\(.*?\)|\d+(?:[.,]\d+)?\s*%", " ", text))
    out = []
    for part in parts:
        word = norm(part)
        if len(word) > 1 and not any(n in word for n in names) and not re.search(r"베이스와인|아수담금|비율|미확인|기준", word):
            out.append(part.strip())
    return out


def main():
    wines = json.loads((ROOT / "data" / "wines.json").read_text(encoding="utf-8"))
    notes = json.loads((ROOT / "data" / "notes.json").read_text(encoding="utf-8"))
    names = note_names(notes)
    problems, warnings = [], []
    seen = set()
    for wine in wines:
        label = "#%s %s" % (wine.get("id", "?"), wine.get("name", "(no name)"))
        whisky = wine.get("wine_type") == "whisky"
        fields = FIELDS + WHISKY_FIELDS if whisky else FIELDS
        missing = [k for k in fields if k not in wine]
        unknown = [k for k in wine if k not in fields]
        if missing:
            problems.append("%s: missing fields %s" % (label, missing))
        if unknown:
            problems.append("%s: unknown fields %s" % (label, unknown))
        for key in REQUIRED:
            if not wine.get(key):
                problems.append("%s: %s is required" % (label, key))
        if not wine.get("name_ko"):
            warnings.append("%s: name_ko (한글 이름) is empty" % label)
        if not isinstance(wine.get("id"), int):
            problems.append("%s: id must be an integer" % label)
        elif wine["id"] in seen:
            problems.append("%s: duplicate id" % label)
        seen.add(wine.get("id"))
        consumed = wine.get("consumed_date")
        if consumed and not DATE.match(str(consumed)):
            problems.append("%s: consumed_date must be YYYY-MM-DD, or \"\" while the bottle is stored" % label)
        if not consumed and (wine.get("place") or wine.get("rating") is not None or wine.get("my_comment")):
            warnings.append("%s: has place/rating/comment but no consumed_date (still 보관?)" % label)
        if wine.get("wine_type") not in TYPES:
            problems.append("%s: wine_type must be one of %s" % (label, sorted(TYPES)))
        if whisky:
            if not wine.get("whisky_style"):
                problems.append("%s: whisky_style (종류) is required for a whisky" % label)
            if wine.get("age") and not re.match(r"^\d+년$", str(wine["age"])):
                problems.append("%s: age is '12년', or \"\" when the label has none" % label)
            if not isinstance(wine.get("still_open"), bool):
                problems.append("%s: still_open must be true or false" % label)
            elif wine["still_open"] and not consumed:
                problems.append("%s: still_open needs consumed_date (the day it was opened)" % label)
            if wine.get("acidity") is not None or wine.get("tannin") is not None:
                problems.append("%s: a whisky has no acidity/tannin (null); use smoky" % label)
        for key in TASTE + (["smoky"] if whisky else []):
            value = wine.get(key)
            if value is not None and value not in (1, 2, 3, 4, 5):
                problems.append("%s: %s must be 1-5 or null" % (label, key))
        rating = wine.get("rating")
        if rating is not None and rating not in range(1, 11):
            problems.append("%s: rating is stars x 2 (1-10) or null" % label)
        for key in ("photo_url", "photo_thumbnail_url"):
            path = wine.get(key)
            if path and str(path).startswith("data:"):
                problems.append("%s: %s must be a file in photos/, not a data URI" % (label, key))
            elif path and not (ROOT / path).is_file():
                problems.append("%s: %s not found: %s" % (label, key, path))
            elif path and key == "photo_thumbnail_url":
                # 기록 그리드 칸과 보관 사진 칸이 5:7이라, 썸네일도 5:7(라벨 쪽으로 자른 세로 사진)이어야 가운데가 맞는다
                try:
                    from PIL import Image
                    with Image.open(ROOT / path) as im:
                        ratio = im.width / im.height
                    if not 0.65 <= ratio <= 0.78:
                        warnings.append("%s: thumb is %dx%d, not 5:7 (crop it around the label)" % (label, im.width, im.height))
                except ImportError:
                    pass
        verdict = [line for line in str(wine.get("buy_verdict") or "").split("\n") if line.strip()]
        if not verdict:
            problems.append("%s: buy_verdict needs at least the verdict line" % label)
        else:
            if any(re.match(r"^• (적정가|재구매|적정가격): ", line) for line in verdict[1:]):
                problems.append("%s: buy_verdict has at most one '• 적정가격: …' line, and it goes first" % label)
            if verdict[0].startswith("• 적정가격: ") and "원" not in verdict[0]:
                warnings.append("%s: buy_verdict 적정가격 has no KRW price" % label)
        for line in verdict:
            if not VERDICT_LINE.match(line):
                problems.append("%s: buy_verdict lines must be '• 이름: 내용' (적정가격 · 시세 · 국내 · 미국 · 예상 · 참고 …): %s" % (label, line))
        if SCORE_TALK.search("\n".join(verdict)):
            problems.append("%s: buy_verdict talks about scores; keep it to prices (scores go in scores)" % label)
        for key in ("aroma", "taste"):
            if CAVEAT.search(str(wine.get(key) or "")):
                problems.append("%s: %s mentions its source; put that in basis_note" % (label, key))
        for key in SERVE:
            text = str(wine.get(key) or "")
            if not text:
                if not whisky:
                    problems.append("%s: %s is required (맛있게 마시는 법)" % (label, key))
                continue
            if not text.endswith("다."):
                problems.append("%s: %s must be a sentence ending in '~다.'" % (label, key))
            if CAVEAT.search(text):
                problems.append("%s: %s mentions its source; put that in serve_basis" % (label, key))
        for key, pattern in (("drink_window", WINDOW), ("serve_temp", TEMP)):
            text = str(wine.get(key) or "")
            found = pattern.match(text)
            if text and not found:
                problems.append("%s: %s must start with the years / the temperature: %s" % (label, key, text))
            elif found and found.group(2) and int(found.group(1)) >= int(found.group(2)):
                problems.append("%s: %s range runs backwards: %s" % (label, key, text))
        if SERVE_TALK.search(str(wine.get("info_notes") or "")):
            warnings.append("%s: info_notes talks about serving; move it to 맛있게 마시는 법" % label)
        if whisky:
            # 위스키의 종류는 사전의 위스키 묶음 노트로 이어져야 한다. 품종 · 산지 노트는 보지 않는다
            if not any(n in norm(wine.get("whisky_style") or "") for n in names["whisky"]):
                warnings.append("%s: whisky_style has no study note: %s" % (label, wine.get("whisky_style")))
            continue
        if wine.get("region") and not any(n in norm(wine["region"]) for n in names["region"]):
            warnings.append("%s: region has no study note: %s" % (label, wine["region"]))
        for grape in unlinked_grapes(str(wine.get("grapes") or ""), names["grapes"]):
            warnings.append("%s: grape has no study note: %s" % (label, grape))
    # 오늘의 퀴즈(data/quiz.json): 질문 · 보기 · 답 · 풀이의 꼴과, 근거로 삼은 노트 글이 그대로인지
    sys.path.insert(0, str(ROOT / "tools"))
    import quiz
    problems.extend(quiz.check(verbose=False))
    problems.extend(check_history())
    for line in warnings:
        print("warning:", line)
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    stored = sum(1 for w in wines if not w.get("consumed_date"))
    whiskies = sum(1 for w in wines if w.get("wine_type") == "whisky")
    print("ok: %d wines (%d stored%s), next id %d" % (len(wines), stored, ", %d whisky" % whiskies if whiskies else "", max(seen) + 1))


if __name__ == "__main__":
    main()
