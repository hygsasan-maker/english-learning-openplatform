#!/usr/bin/env python3
"""四六级 / 考研真题语料库：内置基线 + 用户增量，主动提供词频、真题例句与用法对照。

架构（v3：内置 + 主动）：
- **内置只读基线**：`<skill-dir>/data/corpus.json` 随 Skill 包分发，收录近年公开可核查的
  真题原文 / 参考译文，逐篇带来源 URL 与年份 / 级别 / 题型。开箱即用，不需要用户先导入。
- **用户增量语料**：默认落在 ~/.workbuddy/english-learning/corpus.json，
  `import` / `import-dir` 写入这里；升级、重装不影响。
- 所有查询命令自动合并「内置 + 增量」，按 id 去重；写命令只作用于增量，绝不修改内置文件。

诚实性约定：
- 内置的是「近年真题样本基线」，不是全部历年真题；每个输出都带样本量与覆盖范围。
- 词频只统计内置 + 用户导入的实际文本，禁止编造「近十年出现 N 次」这类全库数字。
- 真题例句必须来自语料原句并保留 source 出处，不得改写、拼接或杜撰。

所有命令向 stdout 输出 JSON；完整说明见 references/past-papers.md 与 references/scripts.md。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
import extract_words as ew  # noqa: E402  复用切句、停用表、难度评分

CORPUS_ENV = "ENGLISH_LEARNING_CORPUS"
BUILTIN_ENV = "ENGLISH_LEARNING_BUILTIN"
BUILTIN_CORPUS = SKILL_DIR / "data" / "corpus.json"
FALLBACK_CORPUS = Path.home() / ".workbuddy" / "english-learning" / "corpus.json"

LEVELS = ["CET4", "CET6", "考研", "其他", "未标注"]
SECTIONS = ["阅读", "听力", "翻译", "写作", "完形", "词汇", "综合", "未标注"]

# 常见不规则变形：基础形 -> 变体。用于生成词形变体集合，避免对语料做不可靠的词干还原。
IRREGULAR_FORMS = {
    "be": ["am", "is", "are", "was", "were", "been", "being"],
    "have": ["has", "had", "having"],
    "do": ["does", "did", "done", "doing"],
    "go": ["goes", "went", "gone", "going"],
    "make": ["made", "making"],
    "take": ["took", "taken", "taking"],
    "give": ["gave", "given", "giving"],
    "find": ["found"], "say": ["said"], "see": ["saw", "seen"],
    "build": ["built"], "hold": ["held"], "keep": ["kept"], "leave": ["left"],
    "lose": ["lost"], "pay": ["paid"], "send": ["sent"], "spend": ["spent"],
    "show": ["shown", "showed"], "tell": ["told"], "think": ["thought"],
    "understand": ["understood"], "bring": ["brought"], "buy": ["bought"],
    "catch": ["caught"], "teach": ["taught"], "write": ["wrote", "written"],
    "lead": ["led"], "meet": ["met"], "run": ["ran"], "begin": ["began", "begun"],
    "break": ["broke", "broken"], "choose": ["chose", "chosen"],
    "drive": ["drove", "driven"], "eat": ["ate", "eaten"], "fall": ["fell", "fallen"],
    "feel": ["felt"], "grow": ["grew", "grown"], "know": ["knew", "known"],
    "mean": ["meant"], "speak": ["spoke", "spoken"], "stand": ["stood"],
    "win": ["won"], "read": ["read"], "put": ["put"], "set": ["set"],
    "cost": ["cost"], "cut": ["cut"],
    "child": ["children"], "man": ["men"], "woman": ["women"],
    "foot": ["feet"], "tooth": ["teeth"],
    "good": ["better", "best"], "bad": ["worse", "worst"],
}

CJK_RE = re.compile(r"[\u3400-\u9fff\u3000-\u303f\uff00-\uffef]")
CJK_COUNT_RE = re.compile(r"[\u3400-\u9fff]")
NUMBERING_RE = re.compile(
    r"^\s*(?:\(?\d{1,3}\)?[\.、)\s]+|[A-Da-d][\.\)]\s+|\(\d{1,3}\)\s*)"
)


def _utf8_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except OSError:
            pass


def emit(data: dict) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def fail(message: str) -> None:
    emit({"ok": False, "error": message})
    sys.exit(1)


def resolve_corpus(explicit: str | None = None) -> Path:
    """用户增量语料库位置，优先级与 progress.py 保持一致。"""
    if explicit:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get(CORPUS_ENV)
    if env:
        return Path(env).expanduser().resolve()
    try:
        FALLBACK_CORPUS.parent.mkdir(parents=True, exist_ok=True)
        return FALLBACK_CORPUS
    except OSError:
        return SKILL_DIR / "data" / "user-corpus.json"


def resolve_builtin(args: argparse.Namespace) -> Path | None:
    """内置只读基线；--no-builtin 可关闭（用于隔离测试 / 只看自己导入的语料）。"""
    if args.no_builtin:
        return None
    if args.builtin:
        return Path(args.builtin).expanduser().resolve()
    env = os.environ.get(BUILTIN_ENV)
    if env:
        return Path(env).expanduser().resolve()
    return BUILTIN_CORPUS


def new_corpus() -> dict:
    return {"version": 1, "created_at": date.today().isoformat(), "papers": []}


def load(path: Path) -> dict:
    if not path.exists():
        return new_corpus()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        data.setdefault("papers", [])
        return data
    except (json.JSONDecodeError, OSError) as exc:
        print(f"语料库损坏，已备份并重建：{exc}", file=sys.stderr)
        try:
            path.with_suffix(".json.bak").write_text(
                path.read_text(encoding="utf-8"), encoding="utf-8"
            )
        except OSError:
            pass
        return new_corpus()


def load_builtin(path: Path | None) -> dict:
    """只读加载内置基线；读取失败时忽略并报警，绝不改写随包文件。"""
    if path is None:
        return {"papers": [], "coverage": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {
            "papers": data.get("papers", []),
            "coverage": data.get("coverage", {}),
        }
    except (json.JSONDecodeError, OSError) as exc:
        print(f"内置真题基线读取失败，已忽略：{exc}", file=sys.stderr)
        return {"papers": [], "coverage": {}}


def save(path: Path, corpus: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(corpus, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


class CorpusState:
    """一次调用的数据视图：内置只读 + 用户增量可写 + 合并只读视图。"""

    def __init__(self, args: argparse.Namespace):
        self.user_path = resolve_corpus(args.corpus)
        self.user_corpus = load(self.user_path)
        self.builtin_path = resolve_builtin(args)
        self.builtin = load_builtin(self.builtin_path)
        self.builtin_papers: list[dict] = list(self.builtin["papers"])
        self.builtin_ids = {p.get("id", "") for p in self.builtin_papers}
        # 用户增量里若有与内置同 id 的条目，跳过以避免词频重复计入。
        self.user_papers = [
            p for p in self.user_corpus["papers"]
            if p.get("id", "") not in self.builtin_ids
        ]
        self.merged = {"papers": self.builtin_papers + self.user_papers}


def word_forms(word: str) -> set[str]:
    """生成查询词的常见屈折变体，用于精确匹配语料 token。

    不做词干还原，避免 called -> calle 这类误判；匹配口径完全可见（matched_forms）。
    """
    w = word.strip().lower()
    if not w:
        return set()
    forms = {w}
    forms.update(IRREGULAR_FORMS.get(w, []))
    for base, variants in IRREGULAR_FORMS.items():
        if w in variants:
            forms.add(base)
            forms.update(variants)
    if len(w) >= 3:
        if w.endswith("y") and w[-2] not in "aeiou":
            forms.add(w[:-1] + "ies")
            forms.add(w[:-1] + "ied")
            forms.add(w + "ing")
        elif w.endswith(("s", "x", "ch", "sh", "o")):
            forms.add(w + "es")
        else:
            forms.add(w + "s")
        if w.endswith("e"):
            forms.add(w + "d")
            forms.add(w[:-1] + "ing")
        elif not (w.endswith("y") and w[-2] not in "aeiou"):
            forms.add(w + "ed")
            forms.add(w + "ing")
            if (
                len(w) >= 3
                and w[-1] not in "aeiou"
                and w[-2] in "aeiou"
                and w[-3] not in "aeiou"
            ):
                forms.add(w + w[-1] + "ed")
                forms.add(w + w[-1] + "ing")
    return forms


def reverse_bases(token: str) -> list[str]:
    """反推可能的基础形。只生成候选，是否采纳由 word_forms 反向验证。"""
    t = token.lower()
    for base, variants in IRREGULAR_FORMS.items():
        if t in variants:
            return [base]
    bases: list[str] = []
    if len(t) > 4:
        if t.endswith("ies"):
            bases.append(t[:-3] + "y")
        if t.endswith("ied"):
            bases.append(t[:-3] + "y")
        if t.endswith("es"):
            bases += [t[:-2], t[:-1]]
        if t.endswith("s") and not t.endswith(("ss", "us", "is")):
            bases.append(t[:-1])
        if t.endswith("ed"):
            bases += [t[:-2], t[:-1]]
        if t.endswith("ing"):
            bases += [t[:-3], t[:-3] + "e"]
        if t.endswith("d"):
            bases.append(t[:-1])
    return [b for b in dict.fromkeys(bases) if b and b != t and len(b) >= 3]


def family_forms(token: str) -> set[str]:
    """完整词族 = 自身变体 ∪ 可反向生成该词的基础形的所有变体。

    反向验证（token in word_forms(base)）保证不随意合并：
    abandoned -> {abandon, abandons, abandoned, abandoning}，但不会把两个无关词并到一起。
    """
    forms = word_forms(token)
    for base in reverse_bases(token):
        if token in word_forms(base):
            forms |= word_forms(base)
            forms.add(base)
    return forms


def representative(forms: set[str], counts: Counter) -> str:
    """词族代表词：优先取语料中真实出现过的最短形式，否则取词族中最短形式。"""
    present = [f for f in forms if counts.get(f)]
    pool = present or list(forms)
    return sorted(pool, key=lambda f: (len(f), f))[0]


def clean_paper_text(raw: str) -> tuple[str, int]:
    """清洗真题文本：跳过中文说明行、去掉题号与选项标号、剥离中文字符。"""
    kept, dropped = [], 0
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        letters = len(re.findall(r"[A-Za-z]", line))
        cjk = len(CJK_COUNT_RE.findall(line))
        if not letters or (letters < 8 and cjk > letters):
            dropped += 1
            continue
        line = NUMBERING_RE.sub("", line)
        line = CJK_RE.sub("", line)
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            kept.append(line)
    return " ".join(kept), dropped


def read_input(args: argparse.Namespace) -> str:
    if args.text:
        return args.text
    if args.file:
        if args.file == "-":
            return sys.stdin.read()
        return Path(args.file).expanduser().read_text(encoding="utf-8", errors="replace")
    return sys.stdin.read()


def tokens_of(sentence: str) -> list[str]:
    return [ew.normalize(t) for t in ew.WORD_RE.findall(sentence)]


def paper_matches(paper: dict, level: str, year: str, section: str) -> bool:
    return (
        (not level or paper.get("level") == level)
        and (not year or paper.get("year") == year)
        and (not section or paper.get("section") == section)
    )


def selected_papers(corpus: dict, level: str, year: str, section: str) -> list[dict]:
    return [p for p in corpus["papers"] if paper_matches(p, level, year, section)]


def corpus_sample(papers: list[dict]) -> dict:
    sentences = sum(len(p.get("sentences", [])) for p in papers)
    tokens = sum(
        sum(len(tokens_of(s)) for s in p.get("sentences", [])) for p in papers
    )
    builtin = sum(1 for p in papers if p.get("origin") == "builtin")
    return {
        "papers": len(papers),
        "builtin_papers": builtin,
        "imported_papers": len(papers) - builtin,
        "sentences": sentences,
        "tokens": tokens,
        "years": sorted({p.get("year", "未知") for p in papers}),
        "levels": dict(Counter(p.get("level", "未标注") for p in papers)),
        "sections": dict(Counter(p.get("section", "未标注") for p in papers)),
        "scope": (
            "内置近年真题样本基线 + 用户导入语料；这是有限样本，不代表全部历年真题。"
            "词频只反映这些实际文本，禁止据此推断「近十年考过 N 次」。"
        ),
    }


def make_example(paper: dict, index: int, sentence: str, hits: list[str]) -> dict:
    hit_set = set(hits)
    pattern = re.compile(
        r"\b(" + "|".join(re.escape(h) for h in sorted(hit_set, key=len, reverse=True)) + r")\b",
        re.I,
    )
    highlighted = pattern.sub(lambda m: f"*{m.group(0)}*", sentence)
    toks = ew.WORD_RE.findall(sentence)
    lower = [t.lower() for t in toks]
    pos = next((i for i, t in enumerate(lower) if t in hit_set), None)
    kwic = ""
    if pos is not None:
        left = " ".join(toks[max(0, pos - 8):pos])
        right = " ".join(toks[pos + 1:pos + 9])
        kwic = f"{left}  |  *{toks[pos]}*  |  {right}"
    return {
        "source": (
            f"{paper.get('year', '未知')} · {paper.get('level', '未标注')} · "
            f"{paper.get('section', '未标注')} · 第 {index} 句"
        ),
        "paper_id": paper.get("id", ""),
        "origin": paper.get("origin", "imported"),
        "source_url": paper.get("source", ""),
        "kind": paper.get("kind", ""),
        "year": paper.get("year", "未知"),
        "level": paper.get("level", "未标注"),
        "section": paper.get("section", "未标注"),
        "title": paper.get("title", ""),
        "sentence_index": index,
        "text": sentence,
        "matched_forms": sorted(hit_set),
        "highlighted": highlighted,
        "kwic": kwic,
    }


def collocations(examples: list[dict], forms: set[str], window: int = 2) -> dict:
    left, right = Counter(), Counter()

    def is_content(token: str) -> bool:
        return len(token) >= 3 and token not in ew.COMMON and token not in ew.BASIC

    for ex in examples:
        toks = [t.lower() for t in ew.WORD_RE.findall(ex["text"])]
        for i, token in enumerate(toks):
            if token not in forms:
                continue
            for j in range(max(0, i - window), i):
                if is_content(toks[j]):
                    left[toks[j]] += 1
            for j in range(i + 1, min(len(toks), i + window + 1)):
                if is_content(toks[j]):
                    right[toks[j]] += 1
    return {"left": left.most_common(8), "right": right.most_common(8)}


def collect(
    corpus: dict, word: str, level: str = "", year: str = "", section: str = ""
) -> dict:
    """统计某词在语料中的出现次数、分布、真题例句与搭配。"""
    query = word.strip().lower()
    # 用完整词族匹配：用户传 abandoned 也能统计到 abandon / abandons / abandoning。
    forms = family_forms(query)
    form_counts: Counter = Counter()
    papers_hit: set[str] = set()
    by_level, by_year, by_section = Counter(), Counter(), Counter()
    examples: list[dict] = []
    for paper in selected_papers(corpus, level, year, section):
        for index, sentence in enumerate(paper.get("sentences", []), start=1):
            hits = [t for t in tokens_of(sentence) if t in forms]
            if not hits:
                continue
            form_counts.update(hits)
            papers_hit.add(paper.get("id", ""))
            by_level[paper.get("level", "未标注")] += len(hits)
            by_year[paper.get("year", "未知")] += len(hits)
            by_section[paper.get("section", "未标注")] += len(hits)
            examples.append(make_example(paper, index, sentence, hits))
    forms_seen = {f: c for f, c in form_counts.most_common() if c}
    return {
        "word": query,
        "matched_forms": forms_seen,
        "occurrences": sum(form_counts.values()),
        "papers": len(papers_hit),
        "distribution": {
            "by_level": dict(by_level),
            "by_year": dict(by_year),
            "by_section": dict(by_section),
        },
        "examples": examples,
        "collocations": collocations(examples, forms),
    }


def corpus_index(corpus: dict, level: str, year: str, section: str) -> tuple[Counter, dict]:
    """一次性建立 token 计数与 token -> 真题 id 集合的倒排，供 top / analyze 使用。"""
    counts: Counter = Counter()
    token_papers: dict[str, set[str]] = defaultdict(set)
    for paper in selected_papers(corpus, level, year, section):
        for sentence in paper.get("sentences", []):
            for token in tokens_of(sentence):
                counts[token] += 1
                token_papers[token].add(paper.get("id", ""))
    return counts, token_papers


def family_stat(
    base: str,
    counts: Counter,
    token_papers: dict[str, set[str]],
    forms: set[str] | None = None,
) -> dict:
    fs = forms if forms is not None else word_forms(base)
    matched = {
        f: counts[f]
        for f in sorted(fs, key=lambda f: (-counts.get(f, 0), f))
        if counts.get(f)
    }
    papers: set[str] = set()
    for f in fs:
        papers.update(token_papers.get(f, set()))
    return {
        "word": base,
        "occurrences": sum(matched.values()),
        "papers": len(papers),
        "forms": matched,
        "poly": base in ew.POLYSEMOUS,
        "difficulty": ew.difficulty(base),
    }


def known_words() -> set[str]:
    return ew.load_known("auto")


def brief_paper(paper: dict) -> dict:
    return {
        "id": paper.get("id", ""),
        "year": paper.get("year", "未知"),
        "level": paper.get("level", "未标注"),
        "section": paper.get("section", "未标注"),
        "title": paper.get("title", ""),
        "origin": paper.get("origin", "imported"),
        "source": paper.get("source", ""),
        "kind": paper.get("kind", ""),
        "sentences": len(paper.get("sentences", [])),
        "tokens": sum(len(tokens_of(s)) for s in paper.get("sentences", [])),
        "imported_at": paper.get("imported_at", ""),
    }


def group_examples(examples: list[dict]) -> list[dict]:
    """按 年份 · 级别 · 题型 分组，用于同词跨卷对照。"""
    buckets: dict[str, list[dict]] = defaultdict(list)
    for ex in examples:
        key = f"{ex['year']} · {ex['level']} · {ex['section']}"
        buckets[key].append(ex)
    return [
        {"context": key, "count": len(exs), "examples": exs}
        for key, exs in sorted(buckets.items())
    ]


def make_paper(
    paper_id: str, year: str, level: str, section: str, title: str,
    sentences: list[str], origin: str = "imported",
) -> dict:
    return {
        "id": paper_id,
        "year": year,
        "level": level,
        "section": section,
        "title": title,
        "origin": origin,
        "kind": "用户导入真题",
        "imported_at": date.today().isoformat(),
        "sentences": sentences,
    }


# ---------------------------------------------------------------- 命令实现


def cmd_import(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    """写命令：corpus 为「用户增量语料」，绝不改内置文件。"""
    raw = read_input(args)
    if not raw or not raw.strip():
        fail("真题文本为空；用 --text / --file 传入，或从 stdin 读入")
    text, dropped = clean_paper_text(raw)
    sentences = ew.split_sentences(text)
    if not sentences:
        fail("清洗后没有可用的英文句子，请检查文本内容")

    state: CorpusState = args.state
    if args.id in state.builtin_ids:
        fail(f"id '{args.id}' 属于内置只读基线，不可覆盖；请换一个 --id")
    if args.id and args.id.startswith("builtin-"):
        fail("'builtin-' 是内置基线保留前缀，请用其他 --id")

    existing = next(
        (i for i, p in enumerate(corpus["papers"]) if p.get("id") == args.id), None
    ) if args.id else None
    old = corpus["papers"][existing] if existing is not None else None
    if old is not None and not args.replace:
        fail(f"真题 id '{args.id}' 已导入；确认要覆盖请加 --replace，或换一个 --id")

    # --replace 时未显式提供的元数据沿用旧值，避免一次覆盖把年份/级别/题型冲成「未标注」。
    year = args.year if args.year is not None else (old.get("year", "未知") if old else "未知")
    level = args.level if args.level is not None else (old.get("level", "未标注") if old else "未标注")
    section = args.section if args.section is not None else (old.get("section", "未标注") if old else "未标注")

    paper_id = args.id or ""
    if not paper_id:
        base = re.sub(r"\s+", "", f"{year}-{level}-{section}")
        taken = {p.get("id") for p in corpus["papers"]} | state.builtin_ids
        n = 1
        while f"{base}-{n:02d}" in taken:
            n += 1
        paper_id = f"{base}-{n:02d}"

    title = args.title or (old.get("title", "") if old else "") or (
        Path(args.file).stem if args.file and args.file != "-" else sentences[0][:40]
    )
    paper = make_paper(paper_id, year, level, section, title, sentences)
    if existing is not None:
        corpus["papers"][existing] = paper
        action = "replaced"
    else:
        corpus["papers"].append(paper)
        action = "imported"
    save(path, corpus)
    merged_sample = corpus_sample(corpus["papers"] + state.builtin_papers)
    emit({
        "ok": True,
        "action": action,
        "paper": brief_paper(paper),
        "dropped_lines": dropped,
        "corpus": merged_sample,
        "note": "已写入用户增量语料；此后 freq / examples / compare / top / lookup 会自动计入（连同内置基线一起统计）",
    })


def cmd_import_dir(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    """一次性把整个目录的试卷全部灌入用户增量语料——用于「把整套真题都给你」。"""
    state: CorpusState = args.state
    root = Path(args.dir).expanduser()
    if not root.is_dir():
        fail(f"目录不存在或不是目录：{root}")
    exts = {".txt", ".md", ".text"}
    files = sorted(
        f for f in (root.rglob("*") if args.recursive else root.iterdir())
        if f.is_file() and f.suffix.lower() in exts
    )
    if not files:
        fail(f"目录里没有 .txt / .md 试卷文件：{root}")

    imported, skipped, results = 0, 0, []
    taken = {p.get("id") for p in corpus["papers"]} | state.builtin_ids
    for f in files:
        raw = f.read_text(encoding="utf-8", errors="replace")
        text, dropped = clean_paper_text(raw)
        sentences = ew.split_sentences(text)
        if not sentences:
            skipped += 1
            results.append({"file": f.name, "status": "skipped", "reason": "清洗后无英文句子"})
            continue
        stem = f.stem
        year, level, section, title = parse_filename_meta(stem, args)
        paper_id = args.id_prefix + re.sub(r"\s+", "-", stem)
        if paper_id in taken and not args.replace:
            skipped += 1
            results.append({"file": f.name, "status": "skipped", "reason": "同 id 已存在"})
            continue
        paper = make_paper(paper_id, year, level, section, title, sentences)
        idx = next((i for i, p in enumerate(corpus["papers"]) if p.get("id") == paper_id), None)
        if idx is not None:
            corpus["papers"][idx] = paper
            status = "replaced"
        else:
            corpus["papers"].append(paper)
            taken.add(paper_id)
            status = "imported"
        imported += 1
        results.append({"file": f.name, "status": status, "id": paper_id,
                        "year": year, "level": level, "section": section,
                        "sentences": len(sentences), "dropped_lines": dropped})
    save(path, corpus)
    emit({
        "ok": True,
        "dir": str(root),
        "files_found": len(files),
        "imported": imported,
        "skipped": skipped,
        "results": results,
        "corpus": corpus_sample(corpus["papers"] + state.builtin_papers),
        "note": (
            "文件名建议形如 2023-06_CET4_阅读_标题.txt，脚本会自动推断年份 / 级别 / 题型；"
            "也可用 --year / --level / --section 统一兜底。内置基线不受影响。"
        ),
    })


def parse_filename_meta(stem: str, args: argparse.Namespace) -> tuple[str, str, str, str]:
    """从文件名推断元数据；命令行显式给的值优先。"""
    m = re.search(r"(20\d{2})(?:[-_]?(\d{2}))?", stem)
    year = args.year or (f"{m.group(1)}-{m.group(2)}" if m and m.group(2) else (m.group(1) if m else "未知"))
    upper = stem.upper()
    hit_level = next((lv for lv in ("CET4", "CET6") if lv in upper), "")
    if "考研" in stem:
        hit_level = "考研"
    level = args.level or hit_level or "未标注"
    hit_section = next((s for s in SECTIONS if s != "未标注" and s in stem), "")
    section = args.section or hit_section or "未标注"
    title = re.sub(r"20\d{2}[-_]?\d{0,2}", "", stem)
    title = re.sub(r"CET[46]|考研|阅读|听力|翻译|写作|完形|词汇|综合", "", title, flags=re.I)
    title = re.sub(r"^[\s_\-]+|[\s_\-]+$", "", title).strip() or stem
    return year, level, section, title


def cmd_papers(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    papers = selected_papers(corpus, args.level, args.year, args.section)
    emit({
        "ok": True,
        "user_corpus_file": str(path),
        "total_papers": len(corpus["papers"]),
        "builtin_papers": len(args.state.builtin_papers),
        "imported_papers": len(args.state.user_papers),
        "returned": len(papers),
        "papers": [brief_paper(p) for p in papers],
        "sample": corpus_sample(corpus["papers"]),
        "note": "内置基线只读、随包分发；用户导入的真题可用 remove-paper 删除。来源清单见 sources 命令。",
    })


def cmd_sources(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    """列出内置真题的可核查来源与覆盖范围——回答「这些数据从哪来」。"""
    state: CorpusState = args.state
    items = [brief_paper(p) for p in state.builtin_papers]
    emit({
        "ok": True,
        "builtin_file": str(state.builtin_path) if state.builtin_path else None,
        "builtin_enabled": not args.no_builtin,
        "coverage": state.builtin.get("coverage", {}),
        "user_imported_papers": len(state.user_papers),
        "items": items,
        "note": (
            "内置语料均为公开可核查的近年真题原文 / 参考译文，逐篇带 source URL；"
            "翻译题的英文是中文题面的参考译文（见 kind）。这是有限样本基线，不是全部历年真题。"
        ),
    })


def cmd_remove_paper(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    """写命令：只删用户增量，内置基线不可删。"""
    state: CorpusState = args.state
    if args.id in state.builtin_ids:
        fail(f"id '{args.id}' 属于内置只读基线，不可删除；内置语料随包分发、只能整体替换")
    index = next((i for i, p in enumerate(corpus["papers"]) if p.get("id") == args.id), None)
    if index is None:
        fail(f"用户增量语料里没有 id='{args.id}' 的真题；先用 papers 查看")
    removed = corpus["papers"].pop(index)
    save(path, corpus)
    emit({
        "ok": True,
        "removed": removed.get("id"),
        "user_total_papers": len(corpus["papers"]),
        "note": "仅删除用户导入的这份；内置基线不受影响。该操作不可撤销（需重新导入）",
    })


def cmd_analyze(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    """单次分析一份真题：不入库，候选生词附带内置基线 + 已导入语料的累计词频。"""
    raw = read_input(args)
    if not raw or not raw.strip():
        fail("真题文本为空；用 --text / --file 传入，或从 stdin 读入")
    text, dropped = clean_paper_text(raw)
    sentences = ew.split_sentences(text)
    tokens = [ew.normalize(t) for t in ew.WORD_RE.findall(text)]
    if not tokens:
        fail("清洗后没有可用的英文单词，请检查文本内容")
    raw_counts = Counter(t for t in tokens if ew.is_candidate(t))
    # 按词族归一：abandon / abandoned 合并成 abandon，避免候选里出现一堆变形。
    counts: Counter = Counter()
    for token, c in raw_counts.items():
        counts[representative(family_forms(token), raw_counts)] += c
    known = known_words() if args.exclude_known else set()

    ranked = sorted(counts.items(), key=lambda kv: (-ew.difficulty(kv[0]), -kv[1], kv[0]))
    paper_scope = selected_papers(corpus, args.level, args.year, args.section)
    global_counts, token_papers = corpus_index(corpus, args.level, args.year, args.section)

    contexts: dict[str, str] = {}
    for sentence in sentences:
        for token in set(tokens_of(sentence)):
            if token in raw_counts:
                rep = representative(family_forms(token), raw_counts)
                contexts.setdefault(rep, sentence[:180])

    candidates = []
    for word, count in ranked:
        if args.exclude_known and word in known:
            continue
        stat = family_stat(word, global_counts, token_papers, family_forms(word))
        candidates.append({
            "word": word,
            "count_in_this_paper": count,
            "difficulty": ew.difficulty(word),
            "poly": word in ew.POLYSEMOUS,
            "context": contexts.get(word, ""),
            "corpus_occurrences": stat["occurrences"],
            "corpus_papers": stat["papers"],
            "corpus_forms": stat["forms"],
            "in_progress": word in known,
        })
        if args.max > 0 and len(candidates) >= args.max:
            break

    long_sentences = []
    for index, sentence in enumerate(sentences, start=1):
        words = ew.WORD_RE.findall(sentence)
        if len(words) < args.long_threshold:
            continue
        lower = sentence.lower()
        markers = [
            m for m in ew.CLAUSE_MARKERS
            if re.search(r"\b" + re.escape(m) + r"\b", lower)
        ]
        long_sentences.append({
            "index": index,
            "word_count": len(words),
            "text": sentence,
            "markers": markers,
        })

    local_top = [
        {"word": w, "count": c}
        for w, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    ]
    emit({
        "ok": True,
        "stored": False,
        "size": {
            "characters": len(text),
            "sentences": len(sentences),
            "tokens": len(tokens),
            "unique_tokens": len(set(tokens)),
            "dropped_lines": dropped,
        },
        "candidates": candidates,
        "polysemous_candidates": [c["word"] for c in candidates if c["poly"]],
        "long_sentences": long_sentences,
        "top_words_in_this_paper": local_top,
        "corpus_sample": corpus_sample(paper_scope),
        "note": (
            "本篇仅做分析、未入库；corpus_occurrences 来自内置基线 + 已导入语料，"
            "不含本篇。内置真题开箱即用，无需先导入。"
        ),
    })


def cmd_freq(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    if not args.word.strip():
        fail("word 不能为空")
    result = collect(corpus, args.word, args.level, args.year, args.section)
    total_examples = len(result["examples"])
    examples = result["examples"][: args.examples] if args.examples > 0 else result["examples"]
    paper_scope = selected_papers(corpus, args.level, args.year, args.section)
    sample = corpus_sample(paper_scope)
    emit({
        "ok": True,
        **result,
        "examples": examples,
        "examples_total": total_examples,
        "sample": sample,
        "in_progress": result["word"] in known_words(),
        "matching": "查询词 + 完整词族（屈折变体与可反推的基础形）精确匹配，见 matched_forms；未做词干还原",
        "note": (
            f"该词在内置基线 + 已导入的 {len(paper_scope)} 份真题中出现 {result['occurrences']} 次、"
            f"覆盖 {result['papers']} 份（其中内置 {sample['builtin_papers']} 份）；"
            "这是有限样本，不是全部历年真题"
        ),
    })


def cmd_examples(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    if not args.word.strip():
        fail("word 不能为空")
    result = collect(corpus, args.word, args.level, args.year, args.section)
    items = result["examples"]
    total = len(items)
    if args.limit > 0:
        items = items[: args.limit]
    emit({
        "ok": True,
        "word": result["word"],
        "matched_forms": result["matched_forms"],
        "occurrences": result["occurrences"],
        "returned": len(items),
        "total": total,
        "examples": items,
        "sample": corpus_sample(selected_papers(corpus, args.level, args.year, args.section)),
        "note": (
            "例句均为内置基线 / 用户导入语料中的原句，highlighted 可直接用于单词卡；"
            "引用时保留 source 出处。origin=builtin 的还带 source_url 可核查链接。"
        ),
    })


def cmd_compare(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    if args.words:
        words = [w.strip() for w in args.words.split(",") if w.strip()]
        if len(words) < 2:
            fail("--words 需要至少两个词，用逗号分隔，如 --words affect,effect")
        mode = "two-words"
    elif args.word:
        words = [args.word.strip()]
        mode = "same-word"
    else:
        fail("请提供 --word X（同词跨语境对照）或 --words X,Y（两词对照）")

    items, groups = [], []
    for word in words:
        result = collect(corpus, word, args.level, args.year, args.section)
        items.append({
            "word": result["word"],
            "occurrences": result["occurrences"],
            "papers": result["papers"],
            "matched_forms": result["matched_forms"],
            "distribution": result["distribution"],
            "examples": result["examples"][: args.limit] if args.limit > 0 else result["examples"],
            "examples_total": len(result["examples"]),
            "collocations": result["collocations"],
        })
        if mode == "same-word":
            groups = group_examples(result["examples"])

    emit({
        "ok": True,
        "mode": mode,
        "words": [w.lower() for w in words],
        "items": items,
        "groups": groups,
        "sample": corpus_sample(selected_papers(corpus, args.level, args.year, args.section)),
        "senses_hint": (
            "脚本只提供真题原句、出处与左右搭配；义项判断、用法异同与考点归纳"
            "由模型结合原句分析，不得脱离原句臆测"
        ),
        "note": "两词对照时请分别核对 occurrences 与 collocations，不要只看次数高低",
    })


def cmd_top(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    counts, token_papers = corpus_index(corpus, args.level, args.year, args.section)
    if not counts:
        fail("语料库为空（内置基线被关闭且未导入真题）；用 papers / sources 查看状态")
    known = known_words() if args.exclude_known else set()
    covered: set[str] = set()
    items = []
    for token, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if not ew.is_candidate(token) or token in covered:
            continue
        forms = family_forms(token)
        rep = representative(forms, counts)
        if not ew.is_candidate(rep) or rep in covered:
            covered.update(forms)
            continue
        if args.exclude_known and (forms & known):
            covered.update(forms)
            continue
        stat = family_stat(rep, counts, token_papers, forms)
        if stat["occurrences"] < args.min_count:
            covered.update(forms)
            continue
        covered.update(forms)
        items.append(stat)
        if args.limit > 0 and len(items) >= args.limit:
            break
    emit({
        "ok": True,
        "sample": corpus_sample(selected_papers(corpus, args.level, args.year, args.section)),
        "returned": len(items),
        "exclude_known": args.exclude_known,
        "items": items,
        "note": (
            "按完整词族归并统计（见 forms），代表词取词族中真实出现过的最短形式；"
            "仅覆盖内置基线 + 已导入语料，不能当作完整考纲词频"
        ),
    })


def cmd_lookup(args: argparse.Namespace, path: Path, corpus: dict) -> None:
    """主动提供入口：一次给全词频 + 分布 + 真题例句 + 跨卷对照 + 生词本状态 + 样本量。

    用户提到任何具体单词时，模型默认调用本命令，把真题数据主动附上，无需用户开口要。
    """
    if not args.word.strip():
        fail("word 不能为空")
    result = collect(corpus, args.word, args.level, args.year, args.section)
    scope = selected_papers(corpus, args.level, args.year, args.section)
    sample = corpus_sample(scope)
    examples = result["examples"][: args.examples] if args.examples > 0 else result["examples"]
    in_progress = result["word"] in known_words()
    years = ", ".join(sample["years"]) if sample["years"] else "无"
    headline = (
        f"{result['word']} 在内置基线 + 已导入的 {sample['papers']} 份真题"
        f"（覆盖年份：{years}；内置 {sample['builtin_papers']} 份）中出现 "
        f"{result['occurrences']} 次、覆盖 {result['papers']} 份"
    )
    if result["occurrences"] == 0:
        headline += "；目前样本中没有真题例句，只能给通用讲解，不要声称「真题考过」"
    else:
        headline += f"；命中词形 {result['matched_forms']}；已附 {len(examples)} 条真题原句"
    emit({
        "ok": True,
        "word": result["word"],
        "occurrences": result["occurrences"],
        "papers": result["papers"],
        "matched_forms": result["matched_forms"],
        "distribution": result["distribution"],
        "examples": examples,
        "examples_total": len(result["examples"]),
        "cross_paper_groups": group_examples(result["examples"]),
        "collocations": result["collocations"],
        "in_progress": in_progress,
        "sample": sample,
        "headline": headline,
        "matching": "查询词 + 完整词族精确匹配，见 matched_forms；未做词干还原",
        "note": (
            "内置近年真题样本基线开箱即用；词频只反映这些实际文本，"
            "禁止推断「近十年考过 N 次」。例句为语料原句，引用保留 source；"
            "origin=builtin 的可附 source_url 供核查。"
        ),
    })


# ---------------------------------------------------------------- CLI


def add_filters(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--level", choices=LEVELS, default="", help="只统计该级别")
    parser.add_argument("--year", default="", help="只统计该年份/批次，如 2023-06")
    parser.add_argument("--section", choices=SECTIONS, default="", help="只统计该题型")


WRITE_COMMANDS = {"import", "import-dir", "remove-paper"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="四六级/考研真题语料库（内置基线 + 用户增量）与词频分析")
    parser.add_argument("--corpus", help="用户增量语料库 JSON 路径（放在子命令之前）")
    parser.add_argument("--builtin", help="内置只读基线 JSON 路径（默认随包 data/corpus.json）")
    parser.add_argument("--no-builtin", action="store_true", help="不加载内置基线，只统计用户导入语料")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("sources", help="列出内置真题的可核查来源与覆盖范围")
    p.set_defaults(func=cmd_sources)

    p = sub.add_parser("lookup", help="【主动提供】一次给全某词的真题词频、例句、跨卷对照与样本量")
    p.add_argument("word")
    p.add_argument("--examples", type=int, default=3, help="附带几条真题例句，0 表示全部")
    add_filters(p)
    p.set_defaults(func=cmd_lookup)

    p = sub.add_parser("import", help="导入一份真题到用户增量语料")
    p.add_argument("--file", help="真题文本文件路径；- 表示从 stdin 读")
    p.add_argument("--text", help="直接传入真题文本")
    p.add_argument("--year", default=None, help="年份或批次，如 2023-06；不填为未知")
    p.add_argument("--level", choices=LEVELS, default=None, help="级别；不填为未标注")
    p.add_argument("--section", choices=SECTIONS, default=None, help="题型；不填为未标注")
    p.add_argument("--title", default=None, help="标题，默认取文件名或首句")
    p.add_argument("--id", default="", help="自定义真题 id，重复导入会报错")
    p.add_argument("--replace", action="store_true", help="同 id 时覆盖已有真题")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("import-dir", help="【批量灌入】把整个目录的试卷一次性全部导入")
    p.add_argument("--dir", required=True, help="试卷目录")
    p.add_argument("--recursive", action="store_true", help="递归包含子目录")
    p.add_argument("--id-prefix", default="", help="给所有 id 加前缀，避免与已有冲突")
    p.add_argument("--year", default=None, help="统一兜底年份（文件名未推断出时使用）")
    p.add_argument("--level", choices=LEVELS, default=None, help="统一兜底级别")
    p.add_argument("--section", choices=SECTIONS, default=None, help="统一兜底题型")
    p.add_argument("--replace", action="store_true", help="同 id 时覆盖")
    p.set_defaults(func=cmd_import_dir)

    p = sub.add_parser("papers", help="列出内置 + 已导入真题与语料库规模")
    add_filters(p)
    p.set_defaults(func=cmd_papers)

    p = sub.add_parser("remove-paper", help="删除一份用户导入的真题（内置只读不可删）")
    p.add_argument("--id", required=True)
    p.set_defaults(func=cmd_remove_paper)

    p = sub.add_parser("analyze", help="单次分析一份真题（不入库）")
    p.add_argument("--file", help="真题文本文件路径；- 表示从 stdin 读")
    p.add_argument("--text", help="直接传入真题文本")
    p.add_argument("--max", type=int, default=20, help="候选生词上限，0 表示不限制")
    p.add_argument("--long-threshold", type=int, default=20)
    p.add_argument("--exclude-known", action="store_true", help="排除生词本已收录的词")
    add_filters(p)
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("freq", help="统计某词在内置基线 + 已导入真题中的出现次数")
    p.add_argument("word")
    p.add_argument("--examples", type=int, default=3, help="附带几条真题例句，0 表示全部")
    add_filters(p)
    p.set_defaults(func=cmd_freq)

    p = sub.add_parser("examples", help="抽取某词的真题原句（含出处与 KWIC）")
    p.add_argument("word")
    p.add_argument("--limit", type=int, default=5, help="例句上限，0 表示全部")
    add_filters(p)
    p.set_defaults(func=cmd_examples)

    p = sub.add_parser("compare", help="真题语境对照：同词跨卷 或 两词辨析")
    p.add_argument("--word", default="", help="单个词：按年份/级别/题型分组对照")
    p.add_argument("--words", default="", help="两个词，逗号分隔：并排对照")
    p.add_argument("--limit", type=int, default=6, help="每个词最多几条例句，0 表示全部")
    add_filters(p)
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("top", help="从内置基线 + 已导入真题中列出高频词")
    p.add_argument("--limit", type=int, default=20, help="返回上限，0 表示不限制")
    p.add_argument("--min-count", type=int, default=2, help="最低出现次数")
    p.add_argument("--exclude-known", action="store_true", help="排除生词本已收录的词")
    add_filters(p)
    p.set_defaults(func=cmd_top)

    return parser


def main() -> None:
    _utf8_stdout()
    args = build_parser().parse_args()
    state = CorpusState(args)
    args.state = state
    # 写命令只拿「用户增量语料」；查询命令拿「内置 + 增量」合并视图。
    target = state.user_corpus if args.command in WRITE_COMMANDS else state.merged
    args.func(args, state.user_path, target)


if __name__ == "__main__":
    main()
