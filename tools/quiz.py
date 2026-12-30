#!/usr/bin/env python3
"""오늘의 퀴즈 문제(data/quiz.json)를 검사하고, 새 노트에서 문제 후보를 만든다.

usage:
  python3 tools/quiz.py check      # 문제 글이 노트 글과 똑같은지, 답이 보기 안에 있는지, 번호가 겹치지 않는지
  python3 tools/quiz.py add        # 아직 문제로 쓰지 않은 노트 글에서 새 문제를 만들어 맨 뒤 번호로 붙인다
  python3 tools/quiz.py show N     # N번 문제를 사람이 읽기 좋게 보여 준다

문제 종류
- which(어느 노트): 노트의 한 줄 설명(특징/뜻)을 그대로 보여 주고, 어느 품종·산지·개념인지 4개 중에서 고른다.
- blank(빈칸): 노트 항목 글에서 다른 노트의 이름 하나를 ____로 비우고 4개 중에서 고른다.
  틀린 보기는 같은 갈래(같은 색 품종, 같은 나라 산지, 같은 묶음 개념)의 노트이고(문제를 낸 노트 자신은 뺀다),
  문제를 낸 노트의 글에 한 번도 나오지 않는 이름만 쓴다(그래서 노트를 읽으면 답이 하나로 정해진다).
번호(id)는 한 번 정하면 바꾸거나 다시 쓰지 않는다. 문제를 빼야 하면 "retired": true로 남긴다.
"""
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUIZ = ROOT / "data" / "quiz.json"
NOTES = ROOT / "data" / "notes.json"
BLANK = "____"
KIND_LABEL = {"varieties": "품종", "regions": "산지", "basics": "개념"}
# 같은 포도를 부르는 다른 이름: 서로 틀린 보기가 되면 답이 둘이 된다
SAME = [{"쉬라", "쉬라즈"}, {"진판델", "프리미티보"}]
PARTICLE_START = set("이가을를은는와과으로의도")


def load_notes():
    src = json.loads(NOTES.read_text(encoding="utf-8"))
    notes = {}
    for r in src["varietyRows"]:
        notes["varieties:" + r[0]] = dict(kind="varieties", title=r[0], english=r[1], summary=r[2], aliases=list(r[3]), group=r[4] if len(r) > 4 else "")
    for r in src["regionRows"]:
        notes["regions:" + r[1]] = dict(kind="regions", title=r[1], english=r[2], summary=r[3], aliases=list(r[4]), group=r[5] if len(r) > 5 else "")
    for r in src["basicRows"]:
        notes["basics:" + r[2]] = dict(kind="basics", title=r[2], english="", summary=r[3], aliases=list(r[4]) if len(r) > 4 else [], group=r[1])
    for key, note in notes.items():
        note["key"] = key
        items = [("뜻" if note["kind"] == "basics" else "특징", note["summary"])] if note["summary"] else []
        items += [(d[0], d[1]) for d in src.get("details", {}).get(note["kind"], {}).get(note["title"], [])]
        note["items"] = items
    return notes


def item_text(notes, key, item):
    note = notes.get(key)
    if not note:
        return None
    for label, text in note["items"]:
        if label == item:
            return text
    return None


def names(note):
    out = [note["title"]] + note["aliases"]
    if note["english"]:
        out.append(note["english"])
    return [n for n in out if len(n) >= 2]


def full_text(note):
    return " ".join(t for _, t in note["items"])


def same_grape(a, b):
    return any(a in s and b in s for s in SAME)


def has_jong(ch):
    code = ord(ch) - 0xAC00
    return None if code < 0 or code > 11171 else code % 28 != 0


def label_of(note):
    return KIND_LABEL[note["kind"]] + " · " + note["title"]


def load_quiz():
    if not QUIZ.exists():
        return {"questions": []}
    return json.loads(QUIZ.read_text(encoding="utf-8"))


def save_quiz(data):
    QUIZ.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- check
def check(verbose=True):
    notes = load_notes()
    data = load_quiz()
    problems = []
    seen = set()
    for q in data.get("questions", []):
        qid = q.get("id")
        tag = "퀴즈 %s번" % qid
        if not isinstance(qid, int) or qid < 1:
            problems.append("%s: 번호는 1 이상의 정수여야 한다" % tag)
        elif qid in seen:
            problems.append("%s: 번호가 겹친다" % tag)
        seen.add(qid)
        if q.get("retired"):
            continue
        opts = q.get("options", [])
        if len(opts) != 4 or len(set(opts)) != 4:
            problems.append("%s: 보기는 서로 다른 4개여야 한다" % tag)
        if q.get("answer") not in opts:
            problems.append("%s: 답이 보기 안에 없다" % tag)
        src = q.get("note", "")
        text = item_text(notes, src, q.get("item"))
        if text is None:
            problems.append("%s: 문제를 낸 노트 항목이 없다 (%s · %s)" % (tag, src, q.get("item")))
            continue
        kind = notes[src]["kind"]
        if q.get("type") == "which":
            if q.get("text") != text:
                problems.append("%s: 문제 글이 노트 글과 다르다 (%s · %s)" % (tag, src, q.get("item")))
            if src.split(":", 1)[1] != q.get("answer"):
                problems.append("%s: 답이 문제를 낸 노트 이름과 다르다" % tag)
            for o in opts:
                if (kind + ":" + o) not in notes:
                    problems.append("%s: 보기 '%s'의 노트가 없다" % (tag, o))
                elif any(n in q.get("text", "") for n in names(notes[kind + ":" + o])):
                    problems.append("%s: 문제 글에 보기 '%s'의 이름이 들어 있다" % (tag, o))
        elif q.get("type") == "blank":
            t = q.get("text", "")
            if t.count(BLANK) != 1:
                problems.append("%s: 빈칸(____)이 한 개여야 한다" % tag)
            elif t.replace(BLANK, q.get("answer", "")) != text:
                problems.append("%s: 빈칸에 답을 넣은 글이 노트 글과 다르다 (%s · %s)" % (tag, src, q.get("item")))
            akind = q.get("answerKind", "")
            if akind + ":" + src.split(":", 1)[1] in [akind + ":" + o for o in opts] and akind == kind:
                problems.append("%s: 문제를 낸 노트가 보기에 들어 있다" % tag)
            for o in opts:
                if (akind + ":" + o) not in notes:
                    problems.append("%s: 보기 '%s'의 노트가 없다" % (tag, o))
                elif o != q.get("answer") and any(n in full_text(notes[src]) for n in names(notes[akind + ":" + o])):
                    problems.append("%s: 틀린 보기 '%s'가 문제를 낸 노트 글에 나온다(답이 둘이 될 수 있다)" % (tag, o))
        else:
            problems.append("%s: 종류(type)는 which 또는 blank" % tag)
        exp = q.get("explain", [])
        if len(exp) != len(opts):
            problems.append("%s: 풀이는 보기마다 하나씩" % tag)
        for e in exp:
            et = item_text(notes, e.get("note", ""), e.get("item"))
            if et is None or et != e.get("quote"):
                problems.append("%s: 풀이 인용이 노트 글과 다르다 (%s · %s)" % (tag, e.get("note"), e.get("item")))
    if verbose:
        if problems:
            print("\n".join(problems))
        else:
            live = sum(1 for q in data.get("questions", []) if not q.get("retired"))
            print("quiz ok: %d문제, 다음 번호 %d" % (live, max(seen | {0}) + 1))
    return problems


# ---------------------------------------------------------------- make
def pick_distractors(notes, answer, kind, group, exclude_text, rng, jong=None, fallback=False):
    pool = [n for n in notes.values() if n["kind"] == kind and n["title"] != answer["title"]
            and not same_grape(n["title"], answer["title"])
            and not any(x in exclude_text for x in names(n))
            and not (n["title"] in answer["title"] or answer["title"] in n["title"])]
    if jong is not None:
        pool = [n for n in pool if has_jong(n["title"][-1]) == jong]
    same = [n for n in pool if n["group"] == group]
    rng.shuffle(same)
    rest = [n for n in pool if n["group"] != group]
    rng.shuffle(rest)
    picked = (same + (rest if fallback else []))[:3]
    return picked if len(picked) == 3 else None


def explain_for(notes, opt_note, answer_line=None):
    if answer_line:
        return answer_line
    label = "뜻" if opt_note["kind"] == "basics" else "특징"
    return {"note": opt_note["key"], "item": label, "quote": opt_note["summary"]}


def make_which(notes, note, rng):
    if not note["summary"]:
        return None
    # 같은 갈래(같은 색 품종·같은 나라 산지·같은 묶음 개념)에서 고르고, 나라가 작아 모자라면 산지만 다른 나라에서 채운다
    others = pick_distractors(notes, note, note["kind"], note["group"], note["summary"], rng, fallback=note["kind"] == "regions")
    if not others:
        return None
    opts = [note] + others
    if any(x in note["summary"] for o in opts for x in names(o)):
        return None
    if len({o["summary"] for o in opts}) < 4:
        return None
    rng.shuffle(opts)
    return {"type": "which", "note": note["key"], "item": "뜻" if note["kind"] == "basics" else "특징",
            "text": note["summary"], "answer": note["title"], "options": [o["title"] for o in opts],
            "explain": [explain_for(notes, o) for o in opts]}


def name_spans(notes, text):
    """글 안의 노트 이름 자리(긴 이름 우선, 겹치지 않게)."""
    found = []
    for n in notes.values():
        for nm in names(n):
            for m in re.finditer(re.escape(nm), text):
                found.append((m.start(), m.end(), n, nm))
    found.sort(key=lambda f: (-(f[1] - f[0]), f[0]))
    taken, out = [], []
    for s, e, n, nm in found:
        if any(s < te and ts < e for ts, te in taken):
            continue
        taken.append((s, e))
        out.append((s, e, n, nm))
    return sorted(out, key=lambda f: f[0])


GLOBAL_USE = {}  # 같은 낱말이 너무 자주 답이 되지 않게(한 낱말은 빈칸 답으로 3번까지)


def make_blank(notes, src, label, text, rng, used_answers):
    ftext = full_text(src) + " " + " ".join(names(src))  # 문제를 낸 노트 자신도 보기로 쓰지 않는다
    for s, e, ans, nm in name_spans(notes, text):
        if nm != ans["title"] or ans["key"] == src["key"] or ans["title"] in used_answers or GLOBAL_USE.get(ans["title"], 0) >= 3:
            continue
        if text.count(ans["title"]) != 1 or any(a in text for a in ans["aliases"] if len(a) >= 2):
            continue
        after = text[e:e + 1]
        jong = has_jong(ans["title"][-1]) if after and after in PARTICLE_START else None
        others = pick_distractors(notes, ans, ans["kind"], ans["group"], ftext, rng, jong)
        if not others:
            continue
        opts = [ans] + others
        rng.shuffle(opts)
        exp = []
        for o in opts:
            if o is ans:
                exp.append({"note": src["key"], "item": label, "quote": text})
            else:
                exp.append(explain_for(notes, o))
        GLOBAL_USE[ans["title"]] = GLOBAL_USE.get(ans["title"], 0) + 1
        return {"type": "blank", "note": src["key"], "item": label, "text": text[:s] + BLANK + text[e:],
                "answer": ans["title"], "answerKind": ans["kind"], "options": [o["title"] for o in opts],
                "explain": exp}
    return None


def add():
    notes = load_notes()
    data = load_quiz()
    qs = data.setdefault("questions", [])
    used_which = {q["note"] for q in qs if q["type"] == "which"}
    used_items = {(q["note"], q["item"]) for q in qs if q["type"] == "blank"}
    for q in qs:
        if q["type"] == "blank":
            GLOBAL_USE[q["answer"]] = GLOBAL_USE.get(q["answer"], 0) + 1
    next_id = max([q["id"] for q in qs] + [0]) + 1
    which, blank = [], []
    for key, note in notes.items():
        rng = random.Random("which:" + key)
        if key not in used_which:
            q = make_which(notes, note, rng)
            if q:
                which.append(q)
        # 같은 노트에서 같은 답은 한 번만(전에 만든 문제까지 센다)
        used_answers = {q["answer"] for q in qs if q["type"] == "blank" and q["note"] == key}
        for label, text in note["items"]:
            if (key, label) in used_items:
                continue
            q = make_blank(notes, note, label, text, random.Random("blank:" + key + ":" + label), used_answers)
            if q:
                used_answers.add(q["answer"])
                blank.append(q)
    # 종류와 갈래가 고루 섞이게 번갈아 붙인다
    rng = random.Random("order")
    rng.shuffle(which)
    rng.shuffle(blank)
    merged = []
    while which or blank:
        if which:
            merged.append(which.pop())
        if blank:
            merged.append(blank.pop())
    for q in merged:
        q["id"] = next_id
        next_id += 1
        qs.append({"id": q.pop("id"), **q})
    save_quiz(data)
    print("새 문제 %d개 (어느 노트 %d · 빈칸 %d)" % (len(merged), sum(q["type"] == "which" for q in merged), sum(q["type"] == "blank" for q in merged)))


def show(qid):
    for q in load_quiz()["questions"]:
        if q["id"] == qid:
            print("퀴즈 %d번 (%s) %s · %s" % (q["id"], q["type"], q["note"], q["item"]))
            print("  " + q["text"])
            for o, e in zip(q["options"], q["explain"]):
                print("  %s %s — %s · %s: %s" % ("✓" if o == q["answer"] else "✗", o, e["note"], e["item"], e["quote"]))
            return


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        sys.exit(1 if check() else 0)
    elif cmd == "add":
        add()
        sys.exit(1 if check() else 0)
    elif cmd == "show":
        show(int(sys.argv[2]))
    else:
        sys.exit(__doc__.strip())
