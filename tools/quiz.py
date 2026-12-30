#!/usr/bin/env python3
"""오늘의 퀴즈 문제(data/quiz.json)를 검사하고, 직접 쓴 새 문제를 붙인다.

usage:
  python3 tools/quiz.py check          # 질문 · 보기 · 답 · 근거 글 검사 (tools/check.py도 부른다)
  python3 tools/quiz.py add new.json   # 직접 쓴 새 문제를 맨 뒤 번호로 붙인다
  python3 tools/quiz.py sync           # 노트 글이 바뀐 문제의 근거 글을 맞추고, 다시 읽어 볼 문제를 보여 준다
  python3 tools/quiz.py show N [M]     # N번(부터 M번까지)을 사람이 읽기 좋게
  python3 tools/quiz.py todo           # 아직 문제가 하나도 없는 노트

문제는 사람이 묻듯이 직접 쓴다. 노트 문장을 잘라 빈칸을 만들거나 설명을 그대로 보여 주고 이름을 고르게 하지 않는다
(2026-12-30, 사용자: "문제가 문제가 아니고 뭘 요구하는지조차 알 수가 없어").

new.json은 아래 모양의 목록이다.
  {"note": "basics:서빙 온도", "item": "정보",        근거가 되는 노트와 항목
   "text": "샴페인은 몇 도쯤으로 차게 하면 좋을까요?",   물음표로 끝나는 질문 한 문장. 무엇을 고르는지 드러난다
   "answer": "6~8도",
   "wrong": {"16~18도": "묵직한 레드에 맞는 온도다."},  틀린 보기 셋: 까닭을 적은 모음, 또는 이름만 적은 목록(노트 이름이면 그 노트의 한 줄 설명이 풀이에 나온다)
   "why": "…다.",                                  쉬운 말로 쓴 풀이 한두 문장
   "level": 1,                                     1 생각해서 풀 수 있거나 널리 알려진 것 · 2 보통(안 적으면 2) · 3 드문 이름. 쉬운 것부터 나온다
   "order": ["0도 아래", "6~8도", …]}               보기 차례(숫자처럼 차례가 있을 때만. 없으면 섞는다)

번호(id)는 한 번 정하면 바꾸거나 다시 쓰지 않는다. 문제를 빼려면 "closed": true로 남긴다(지난 기록에는 계속 나온다).
"""
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUIZ = ROOT / "data" / "quiz.json"
NOTES = ROOT / "data" / "notes.json"
KIND_LABEL = {"varieties": "품종", "regions": "산지", "basics": "개념"}
FIELDS = ["id", "type", "level", "note", "item", "text", "options", "answer", "why", "quote", "more", "explain"]


def load_notes():
    """노트 이름표(kind:title) -> {kind, title, group, items: [(항목, 글)]}. 한 줄 설명은 특징(개념은 뜻)"""
    src = json.loads(NOTES.read_text(encoding="utf-8"))
    notes = {}
    rows = [("varieties", r[0], r[4], r[2]) for r in src["varietyRows"]]
    rows += [("regions", r[1], r[5], r[3]) for r in src["regionRows"]]
    rows += [("basics", r[2], r[1], r[3]) for r in src["basicRows"]]
    for kind, title, group, summary in rows:
        items = [("뜻" if kind == "basics" else "특징", summary)] if summary else []
        items += [(d[0], d[1]) for d in src.get("details", {}).get(kind, {}).get(title, [])]
        notes[kind + ":" + title] = dict(kind=kind, title=title, group=group, items=items)
    return notes


def item_text(notes, key, item):
    note = notes.get(key)
    return next((text for label, text in note["items"] if label == item), None) if note else None


def load_quiz():
    return json.loads(QUIZ.read_text(encoding="utf-8")) if QUIZ.exists() else {"questions": []}


def save_quiz(data):
    QUIZ.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def closed(q):
    return bool(q.get("closed") or q.get("retired"))


def bare(text):
    return re.sub(r"[\s·.,?!'\"()~]", "", str(text).lower())


def check_one(q, notes):
    """지금 내는 문제 하나의 문제점 목록"""
    bad = []
    if q.get("type") != "ask":
        return ["종류(type)는 ask뿐이다. 노트 문장을 잘라 만든 옛 문제는 closed로 둔다"]
    if sorted(q) != sorted(FIELDS):
        bad.append("칸이 다르다: %s" % sorted(set(q) ^ set(FIELDS)))
    text, opts, answer = q.get("text", ""), q.get("options", []), q.get("answer", "")
    if not text.endswith("?") or text.count("?") != 1:
        bad.append("질문은 물음표 하나로 끝나야 한다")
    if not re.search(r"(까요|나요|가요)\?$", text):
        bad.append("질문은 '~일까요?'처럼 묻는 말로 끝나야 한다")
    if not 10 <= len(text) <= 70:
        bad.append("질문은 10~70자 (%d자)" % len(text))
    if q.get("level") not in (1, 2, 3):
        bad.append("난이도(level)는 1, 2, 3 가운데 하나다")
    if "____" in text:
        bad.append("빈칸 문제는 내지 않는다")
    if len(opts) != 4 or len({bare(o) for o in opts}) != 4:
        bad.append("보기는 서로 다른 4개여야 한다")
    if answer not in opts:
        bad.append("답이 보기 안에 없다")
    for o in opts:
        if len(o) > 26:
            bad.append("보기가 길다(26자까지): %s" % o)
        if bare(o) in bare(text):
            bad.append("질문에 보기가 그대로 들어 있다: %s" % o)
    if not re.search(r"다\.$", q.get("why", "")) or not 12 <= len(q.get("why", "")) <= 150:
        bad.append("풀이는 '~다.'로 끝나는 12~150자 글이어야 한다")
    for o, t in q.get("more", {}).items():
        if o not in opts or o == answer:
            bad.append("까닭을 단 보기가 틀린 보기가 아니다: %s" % o)
        if not t.endswith("다."):
            bad.append("보기의 까닭은 '~다.'로 끝나야 한다: %s" % t)
    now = item_text(notes, q.get("note"), q.get("item"))
    if now is None:
        bad.append("근거 노트가 없다 (%s · %s)" % (q.get("note"), q.get("item")))
    elif now != q.get("quote"):
        bad.append("근거 노트의 글이 바뀌었다. 문제가 아직 맞는지 읽고 'python3 tools/quiz.py sync'를 돌린다 (%s · %s)" % (q["note"], q["item"]))
    return bad


def check(verbose=True):
    notes, data = load_notes(), load_quiz()
    problems, ids, texts = [], set(), {}
    for q in data.get("questions", []):
        tag = "퀴즈 %s번" % q.get("id")
        if not isinstance(q.get("id"), int) or q["id"] < 1:
            problems.append("%s: 번호는 1 이상의 정수여야 한다" % tag)
        elif q["id"] in ids:
            problems.append("%s: 번호가 겹친다" % tag)
        ids.add(q.get("id"))
        if closed(q):
            continue
        problems += ["%s: %s" % (tag, p) for p in check_one(q, notes)]
        key = bare(q.get("text"))
        if key in texts:
            problems.append("%s: %s번과 질문이 같다" % (tag, texts[key]))
        texts[key] = q.get("id")
    if verbose:
        live = [q for q in data["questions"] if not closed(q)]
        print("\n".join(problems) if problems else "quiz ok: 내는 문제 %d개(더 내지 않는 문제 %d개), 다음 번호 %d" % (len(live), len(data["questions"]) - len(live), max(ids, default=0) + 1))
    return problems


def add(path):
    notes, data = load_notes(), load_quiz()
    next_id = max([q["id"] for q in data["questions"]], default=0) + 1
    new, bad = [], []
    for n, x in enumerate(json.loads(Path(path).read_text(encoding="utf-8")), 1):
        wrong = x["wrong"]
        options = x.get("order") or [x["answer"], *wrong]
        if not x.get("order"):
            random.Random("ask:%d" % (next_id + len(new))).shuffle(options)
        q = dict(id=next_id + len(new), type="ask", level=x.get("level", 2), note=x["note"], item=x["item"], text=x["text"], options=options, answer=x["answer"],
                 why=x["why"], quote=item_text(notes, x["note"], x["item"]) or "", more=dict(wrong) if isinstance(wrong, dict) else {}, explain=[])
        q["more"] = {k: v for k, v in q["more"].items() if v}
        if sorted(options) != sorted([x["answer"], *wrong]):
            bad.append("%d번째: 보기 차례(order)가 답과 틀린 보기와 다르다" % n)
        bad += ["%d번째 '%s': %s" % (n, x["text"], p) for p in check_one(q, notes)]
        new.append(q)
    if bad:
        print("\n".join(bad))
        sys.exit("넣지 않았다: 문제점 %d개" % len(bad))
    data["questions"] += new
    save_quiz(data)
    print("새 문제 %d개 (%d~%d번)" % (len(new), next_id, next_id + len(new) - 1))


def sync():
    notes, data, changed = load_notes(), load_quiz(), []
    for q in data["questions"]:
        now = None if closed(q) else item_text(notes, q["note"], q["item"])
        if now is not None and now != q["quote"]:
            q["quote"] = now
            changed.append(q)
    save_quiz(data)
    print("근거 글이 바뀐 문제 %d개. 아래 문제가 아직 맞는지 읽는다." % len(changed))
    for q in changed:
        show(q, notes)


def show(q, notes):
    print("퀴즈 %d번%s · %s · %s" % (q["id"], " (더 내지 않음)" if closed(q) else " · 난이도 %d" % q["level"], q["note"], q["item"]))
    print("  " + q["text"])
    for o in q["options"]:
        print("   %s %s%s" % ("✓" if o == q["answer"] else "·", o, " — " + q["more"][o] if o in q.get("more", {}) else ""))
    if q.get("why"):
        print("  풀이: " + q["why"])
        print("  근거: " + q["quote"])


def main():
    args = sys.argv[1:]
    what = args[0] if args else "check"
    if what == "add" and len(args) == 2:
        add(args[1])
    elif what == "sync":
        sync()
    elif what == "show" and len(args) in (2, 3):
        notes, first, last = load_notes(), int(args[1]), int(args[-1])
        for q in load_quiz()["questions"]:
            if first <= q["id"] <= last:
                show(q, notes)
    elif what == "todo":
        used = {q["note"] for q in load_quiz()["questions"] if not closed(q)}
        print("\n".join(k for k in load_notes() if k not in used) or "모든 노트에 문제가 있다")
    elif what != "check":
        sys.exit(__doc__)
    if check():
        sys.exit(1)


if __name__ == "__main__":
    main()
