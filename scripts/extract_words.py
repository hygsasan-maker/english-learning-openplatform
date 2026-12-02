#!/usr/bin/env python3
"""从英文文本中筛选候选生词与长难句，输出 JSON 供精读玩法使用。

用法：
    python scripts/extract_words.py --text "..." --known <progress.json> --max 20
    python scripts/extract_words.py --file article.txt --known <progress.json>
    type article.txt | python scripts/extract_words.py --max 20
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

COMMON = set("""
a about above after again against all almost also although always am among an and another any
are as at be because been before being below between both but by can cannot could did do does
doing done down during each either else enough even ever every few first five for four from
further get give go had has have having he her here hers herself him himself his how however
i if in into is it its itself just keep last least less let like likely made make many may
me might more most much must my myself neither never new next no nor not now of off often on
once one only or other our ours ourselves out over own part per perhaps place put rather same
say see seem set several shall she should show since so some such take ten than that the their
theirs them themselves then there therefore these they thing think this those though three
through throughout thus time to together too toward two under until up upon us use used very
via was way we well were what when where whether which while who whom whose why will with
within without would yes yet you your yours yourself yourselves
able according across actually add allow alone along already among amount another anyone
anything around arrive ask away back become begin behind best better big bring call case
certain change come consider contain continue course day decide different early end especially
example expect experience fact far feel follow found free full general good great group hand
help high hold however idea important increase interest know large learn leave left little
long look main major mean meet might move need number old open order particular past people
point possible present problem provide question quite read real reason remain report require
research result return right run second short side simple small special start state still
stop story study subject sure system tell tend term thing third though turn understand until
usually value various view want watch water whole word work world write young
""".split())

BASIC = set("""
government reduce design measure series impact production industrial expert argue policy
policies local pressure maintain economic growth willing development investment suggest
finding findings effect effects reason result study student problem question answer change
family school company market price level quality number people world country social
important different possible difficult easy clear common similar special general
increase decrease improve provide consider include create build make take give
""".split())

# 与 references/vocab-policy.md「熟词僻义清单」保持一致：考研最易失分，优先浮现。
POLYSEMOUS = set("""
address appreciate bear book champion check company economy even exploit fine game minute
observe odd pool sound spell stamp state stomach subject temper tide
""".split())

ACADEMIC_SUFFIXES = (
    "tion", "sion", "ment", "ness", "ity", "ance", "ence", "ive", "ous",
    "ate", "ize", "ise", "ify", "ial", "ual", "ent", "ant", "ism", "istic",
)

CLAUSE_MARKERS = [
    "which", "that", "who", "whom", "whose", "where", "when", "why",
    "although", "though", "while", "whereas", "because", "since", "if",
    "unless", "whether", "as", "than", "what", "how", "and", "but", "or",
    "having", "being", "given", "provided", "despite", "rather than",
]

WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
SENT_RE = re.compile(r"(?<=[.!?])\s+")

# 真题文本里常见缩写（U.S. / Dr. / e.g.）与小数点，切句前先保护其中的句点，
# 避免 "2,500 U.S. families" 被误切成两句。占位符用私用区字符，不会被 WORD_RE 命中。
_DOT_HOLD = "\ue000"
_ABBREV_WORDS = [
    "Mr.", "Mrs.", "Ms.", "Dr.", "Prof.", "Sr.", "Jr.", "St.", "Mt.", "No.",
    "vs.", "etc.", "e.g.", "i.e.", "Fig.", "Inc.", "Ltd.", "Co.",
    "U.S.", "U.K.", "U.N.", "a.m.", "p.m.",
]
_DECIMAL_RE = re.compile(r"(?<=\d)\.(?=\d)")


def _utf8_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except OSError:
            pass


def read_text(args: argparse.Namespace) -> str:
    if args.text:
        return args.text
    if args.file:
        return Path(args.file).expanduser().read_text(encoding="utf-8", errors="replace")
    return sys.stdin.read()


def resolve_known(path: str | None) -> Path | None:
    """--known auto / 省略时，复用 progress.py 的定位逻辑找到真实进度文件。"""
    if not path or path == "auto":
        try:
            from progress import migrate_legacy, resolve_path
            return migrate_legacy(resolve_path())
        except Exception:
            return Path(__file__).resolve().parent.parent / "data" / "progress.json"
    return Path(path).expanduser()


def load_known(path: str | None) -> set[str]:
    target = resolve_known(path)
    if target is None:
        return set()
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    return set(data.get("words", {}).keys())


def normalize(token: str) -> str:
    return token.lower().replace("'s", "")


def difficulty(word: str) -> int:
    """给候选词打分，让考研级词汇排在基础词前面（仅用于排序）。"""
    score = 0
    if len(word) >= 9:
        score += 2
    elif len(word) >= 7:
        score += 1
    if word.endswith(ACADEMIC_SUFFIXES):
        score += 2
    if word in BASIC:
        score -= 3
    if word in POLYSEMOUS:
        score += 3
    return score


def is_candidate(word: str) -> bool:
    return (
        len(word) >= 4
        and word not in COMMON
        and not word.endswith("'s")
        and word.isalpha()
    )


def split_sentences(text: str) -> list[str]:
    flat = re.sub(r"\s+", " ", text).strip()
    if not flat:
        return []
    for word in sorted(_ABBREV_WORDS, key=len, reverse=True):
        flat = flat.replace(word, word.replace(".", _DOT_HOLD))
    flat = _DECIMAL_RE.sub(_DOT_HOLD, flat)
    return [
        s.strip().replace(_DOT_HOLD, ".")
        for s in SENT_RE.split(flat)
        if s.strip()
    ]


def main() -> None:
    _utf8_stdout()
    parser = argparse.ArgumentParser(description="英文精读辅助：候选生词与长难句")
    parser.add_argument("--file", help="英文文本文件路径")
    parser.add_argument("--text", help="直接传入英文文本")
    parser.add_argument("--known", default="auto",
                        help="progress.json 路径，或 auto（默认）自动定位真实进度文件")
    parser.add_argument("--max", type=int, default=25, help="候选生词上限，0 表示不限制")
    parser.add_argument("--long-threshold", type=int, default=20, help="长难句词数阈值")
    args = parser.parse_args()

    text = read_text(args)
    tokens = [normalize(t) for t in WORD_RE.findall(text)]
    counts = Counter(t for t in tokens if is_candidate(t))
    known = load_known(args.known)

    sentences = split_sentences(text)
    contexts: dict[str, list[str]] = {}
    for sentence in sentences:
        ws = {normalize(t) for t in WORD_RE.findall(sentence)}
        for word in ws:
            if word in counts:
                contexts.setdefault(word, []).append(sentence[:180])

    ranked = sorted(
        counts.items(),
        key=lambda item: (-difficulty(item[0]), -item[1], item[0]),
    )
    candidates = []
    for word, count in ranked:
        if word in known:
            continue
        candidates.append({
            "word": word,
            "count": count,
            "difficulty": difficulty(word),
            "poly": word in POLYSEMOUS,
            "context": contexts.get(word, [""])[0],
        })
        if args.max > 0 and len(candidates) >= args.max:
            break

    long_sentences = []
    for index, sentence in enumerate(sentences, start=1):
        words = WORD_RE.findall(sentence)
        if len(words) < args.long_threshold:
            continue
        lower = sentence.lower()
        markers = [m for m in CLAUSE_MARKERS if re.search(r"\b" + re.escape(m) + r"\b", lower)]
        long_sentences.append({
            "index": index,
            "word_count": len(words),
            "text": sentence,
            "markers": markers,
        })

    print(json.dumps({
        "ok": True,
        "total_words": len(tokens),
        "unique_words": len(set(tokens)),
        "known_excluded": len(known & set(counts)),
        "candidates": candidates,
        "polysemous_candidates": [c["word"] for c in candidates if c["poly"]],
        "long_sentences": long_sentences,
        "note": "候选词为机器筛选结果，须由用户确认后才加入生词本；poly=true 为熟词僻义，优先讲解",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
