#!/usr/bin/env python3
"""英语学习进度管理：SM-2 间隔重复调度、生词本、错题本、打卡与复盘统计。

所有状态读写都通过本脚本完成，避免手工编辑 JSON。
完整命令说明见 references/scripts.md。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
# Skill 目录内的 data/progress.json 只是初始模板，真实学习数据不写这里，
# 否则升级 / 重装 Skill 会覆盖用户积累的生词本与错题本。
LEGACY_PROGRESS = SKILL_DIR / "data" / "progress.json"
PROGRESS_ENV = "ENGLISH_LEARNING_PROGRESS"
FALLBACK_PROGRESS = Path.home() / ".workbuddy" / "english-learning" / "progress.json"


def _utf8_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except OSError:
            pass


def resolve_path(explicit: str | None = None) -> Path:
    """真实进度与 Skill 目录解耦。

    优先级：--progress > 环境变量 ENGLISH_LEARNING_PROGRESS
    > ~/.workbuddy > Skill 目录（最后兜底）。
    """
    if explicit:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get(PROGRESS_ENV)
    if env:
        return Path(env).expanduser().resolve()
    try:
        FALLBACK_PROGRESS.parent.mkdir(parents=True, exist_ok=True)
        return FALLBACK_PROGRESS
    except OSError:
        return LEGACY_PROGRESS


def migrate_legacy(path: Path) -> Path:
    """旧版把学习数据存在 Skill 目录内；发现非空旧数据时自动迁到新位置。

    只复制、不删除旧文件，避免任何数据丢失。空模板不触发迁移。
    """
    if path == LEGACY_PROGRESS or path.exists() or not LEGACY_PROGRESS.exists():
        return path
    try:
        old = json.loads(LEGACY_PROGRESS.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return path
    if not any(old.get(k) for k in ("words", "mistakes", "sessions")):
        return path
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(old, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"已将旧版进度迁移到 {path}（旧文件保留，可手动清理）", file=sys.stderr)
    except OSError as exc:
        print(f"旧版进度迁移失败：{exc}", file=sys.stderr)
    return path


def new_state() -> dict:
    return {
        "version": 2,
        "created_at": date.today().isoformat(),
        "profile": {
            "level": "CET4/CET6/考研",
            "daily_new_words": 10,
            "daily_review_cap": 30,
        },
        "stats": {
            "streak": 0,
            "last_practice_date": None,
            "total_reviews": 0,
            "total_sessions": 0,
            "reviews_by_date": {},
        },
        "words": {},
        "mistakes": [],
        "sessions": [],
    }


def load(path: Path) -> dict:
    if not path.exists():
        return new_state()
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        print(f"进度文件损坏，已备份并重建：{exc}", file=sys.stderr)
        try:
            path.with_suffix(".json.bak").write_text(
                path.read_text(encoding="utf-8"), encoding="utf-8"
            )
        except OSError:
            pass
        return new_state()


def save(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def emit(data: dict) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def fail(message: str) -> None:
    emit({"ok": False, "error": message})
    sys.exit(1)


def word_key(word: str) -> str:
    return word.strip().lower()


def clean_msys(value: str) -> str:
    """还原 Git Bash 对以 / 开头的音标参数所做的路径转换。

    在 Windows 的 Git Bash 中，/əˈbændən/ 会被改写为
    D:/.../PortableGit/əˈbændən/。仅当值像音标（含 IPA 字符且以 / 结尾）时还原。
    """
    if not value:
        return value
    ipa = "ˈˌəɪæɒɔʊθðʃʒŋːʧʤɛæɑɜʌ"
    if (
        re.match(r"^[A-Za-z]:[\\/]", value)
        and value.endswith("/")
        and any(ch in value for ch in ipa)
    ):
        tail = value.rstrip("/").rsplit("/", 1)[-1]
        return "/" + tail + "/"
    return value


def brief_word(w: dict) -> dict:
    return {
        "word": w.get("word", ""),
        "meaning": w.get("meaning", ""),
        "phonetic": w.get("phonetic", ""),
        "tags": w.get("tags", []),
        "due": w.get("due"),
        "interval": w.get("interval", 0),
        "repetitions": w.get("repetitions", 0),
        "review_count": w.get("review_count", 0),
        "lapses": w.get("lapses", 0),
        "added_at": w.get("added_at"),
    }


def due_words(state: dict, today: date, limit: int) -> list[dict]:
    items = [
        w for w in state["words"].values()
        if w.get("due", today.isoformat()) <= today.isoformat()
    ]
    items.sort(key=lambda w: (w.get("due", ""), w.get("added_at", "")))
    return items[:limit] if limit > 0 else items


def sm2(entry: dict, grade: int, today: date) -> dict:
    ef = float(entry.get("ef", 2.5))
    interval = int(entry.get("interval", 0))
    reps = int(entry.get("repetitions", 0))
    if grade >= 3:
        if reps == 0:
            interval = 1
        elif reps == 1:
            interval = 6
        else:
            interval = max(1, round(interval * ef))
        reps += 1
    else:
        reps = 0
        interval = 1
        entry["lapses"] = int(entry.get("lapses", 0)) + 1
    delta = 0.1 - (5 - grade) * (0.08 + (5 - grade) * 0.02)
    entry["ef"] = round(max(1.3, ef + delta), 3)
    entry["interval"] = interval
    entry["repetitions"] = reps
    entry["due"] = (today + timedelta(days=interval)).isoformat()
    entry["last_reviewed"] = today.isoformat()
    entry["review_count"] = int(entry.get("review_count", 0)) + 1
    return entry


def cmd_show(args: argparse.Namespace, path: Path, state: dict) -> None:
    today = date.today()
    words = state["words"]
    due = [w for w in words.values() if w.get("due", today.isoformat()) <= today.isoformat()]
    mistakes = state["mistakes"]
    cap = int(state["profile"].get("daily_review_cap", 30) or 30)
    emit({
        "ok": True,
        "progress_file": str(path),
        "level": state["profile"].get("level"),
        "daily_new_words": state["profile"].get("daily_new_words"),
        "daily_review_cap": cap,
        "total_words": len(words),
        "due_today": len(due),
        "cap_exceeded": len(due) > cap,
        "backlog": max(0, len(due) - cap),
        "total_mistakes": len(mistakes),
        "unreviewed_mistakes": sum(1 for m in mistakes if not m.get("reviewed")),
        "mastered_words": sum(1 for w in words.values() if int(w.get("repetitions", 0)) >= 3),
        "weak_words": sum(1 for w in words.values() if int(w.get("lapses", 0)) >= 2),
        "streak": state["stats"].get("streak", 0),
        "last_practice_date": state["stats"].get("last_practice_date"),
        "total_reviews": state["stats"].get("total_reviews", 0),
        "total_sessions": state["stats"].get("total_sessions", 0),
        "summary": f"共 {len(words)} 词，今日待复习 {len(due)} 词，错题 {len(mistakes)} 条，连续打卡 {state['stats'].get('streak', 0)} 天",
    })


def cmd_due(args: argparse.Namespace, path: Path, state: dict) -> None:
    today = date.today()
    cap = int(state["profile"].get("daily_review_cap", 30) or 30)
    limit = args.limit if args.limit is not None else cap
    all_due = [
        w for w in state["words"].values()
        if w.get("due", today.isoformat()) <= today.isoformat()
    ]
    effective = limit if limit > 0 else (len(all_due) or 1)
    items = due_words(state, today, effective)
    backlog = max(0, len(all_due) - cap)
    emit({
        "ok": True,
        "date": today.isoformat(),
        "count": len(items),
        "total_due": len(all_due),
        "daily_review_cap": cap,
        "backlog": backlog,
        "notice": f"待复习 {len(all_due)} 词，超出每日上限 {backlog} 词，建议先清最早的到期词" if backlog else "",
        "words": [
            {
                "word": w["word"],
                "meaning": w.get("meaning", ""),
                "phonetic": w.get("phonetic", ""),
                "example": w.get("example", ""),
                "due": w.get("due"),
                "interval": w.get("interval"),
                "repetitions": w.get("repetitions"),
                "lapses": w.get("lapses", 0),
            }
            for w in items
        ],
    })


def cmd_add(args: argparse.Namespace, path: Path, state: dict) -> None:
    key = word_key(args.word)
    if not key:
        fail("word 不能为空")
    if args.due:
        try:
            date.fromisoformat(args.due)
        except ValueError:
            fail("--due 须为 YYYY-MM-DD 格式")
    today = date.today().isoformat()
    entry = state["words"].get(key)
    created = entry is None
    if created:
        entry = {
            "word": args.word.strip(),
            "meaning": "",
            "phonetic": "",
            "example": "",
            "tags": [],
            "added_at": today,
            "ef": 2.5,
            "interval": 0,
            "repetitions": 0,
            "due": today,
            "last_reviewed": None,
            "review_count": 0,
            "lapses": 0,
        }
    for field, value in (
        ("meaning", args.meaning),
        ("phonetic", clean_msys(args.phonetic)),
        ("example", args.example),
    ):
        if value:
            entry[field] = value
    for tag in args.tag or []:
        if tag and tag not in entry["tags"]:
            entry["tags"].append(tag)
    if args.due:
        entry["due"] = args.due
    state["words"][key] = entry
    save(path, state)
    emit({
        "ok": True,
        "action": "created" if created else "updated",
        "word": entry["word"],
        "due": entry["due"],
        "total_words": len(state["words"]),
    })


def cmd_remove(args: argparse.Namespace, path: Path, state: dict) -> None:
    key = word_key(args.word)
    if key not in state["words"]:
        fail(f"生词本中没有 '{args.word}'")
    removed = state["words"].pop(key)
    save(path, state)
    emit({
        "ok": True,
        "removed": removed.get("word", key),
        "total_words": len(state["words"]),
    })


def cmd_list(args: argparse.Namespace, path: Path, state: dict) -> None:
    items = list(state["words"].values())
    if args.tag:
        items = [w for w in items if args.tag in w.get("tags", [])]
    sorters = {
        "due": lambda w: (w.get("due") or "9999", w.get("word", "")),
        "added": lambda w: (w.get("added_at") or "", w.get("word", "")),
        "lapses": lambda w: -int(w.get("lapses", 0)),
        "alpha": lambda w: w.get("word", "").lower(),
    }
    items.sort(key=sorters[args.sort])
    if args.limit > 0:
        items = items[:args.limit]
    emit({
        "ok": True,
        "total_words": len(state["words"]),
        "returned": len(items),
        "words": [brief_word(w) for w in items],
    })


def cmd_review(args: argparse.Namespace, path: Path, state: dict) -> None:
    if not 0 <= args.grade <= 5:
        fail("grade 必须在 0 到 5 之间")
    key = word_key(args.word)
    entry = state["words"].get(key)
    if entry is None:
        fail(f"生词本中没有 '{args.word}'，先用 add 加入")
    today = date.today()
    sm2(entry, args.grade, today)
    stats = state["stats"]
    stats["total_reviews"] = int(stats.get("total_reviews", 0)) + 1
    by_date = stats.setdefault("reviews_by_date", {})
    day = today.isoformat()
    by_date[day] = int(by_date.get(day, 0)) + 1
    save(path, state)
    emit({
        "ok": True,
        "word": entry["word"],
        "grade": args.grade,
        "ef": entry["ef"],
        "interval": entry["interval"],
        "repetitions": entry["repetitions"],
        "next_due": entry["due"],
    })


def cmd_mistake(args: argparse.Namespace, path: Path, state: dict) -> None:
    today = date.today().isoformat()
    next_id = max((m.get("id", 0) for m in state["mistakes"]), default=0) + 1
    record = {
        "id": next_id,
        "date": today,
        "original": args.original,
        "corrected": args.corrected,
        "reason": args.reason,
        "tags": args.tag or [],
        "mode": args.mode or "写作",
        "reviewed": False,
        "review_count": 0,
        "last_reviewed": None,
    }
    state["mistakes"].append(record)
    save(path, state)
    emit({"ok": True, "id": next_id, "total_mistakes": len(state["mistakes"])})


def cmd_mistakes(args: argparse.Namespace, path: Path, state: dict) -> None:
    items = list(state["mistakes"])
    if args.unreviewed_only:
        items = [m for m in items if not m.get("reviewed")]
    if args.tag:
        items = [m for m in items if args.tag in m.get("tags", [])]
    items = items[-args.limit:] if args.limit > 0 else items
    emit({"ok": True, "count": len(items), "mistakes": items})


def cmd_mistake_done(args: argparse.Namespace, path: Path, state: dict) -> None:
    for record in state["mistakes"]:
        if record.get("id") == args.id:
            record["review_count"] = int(record.get("review_count", 0)) + 1
            record["last_reviewed"] = date.today().isoformat()
            if args.reviewed:
                record["reviewed"] = True
            save(path, state)
            emit({"ok": True, "id": args.id, "review_count": record["review_count"]})
            return
    fail(f"找不到 id={args.id} 的错题")


def cmd_error_stats(args: argparse.Namespace, path: Path, state: dict) -> None:
    cutoff = (date.today() - timedelta(days=args.days)).isoformat() if args.days > 0 else ""
    items = [
        m for m in state["mistakes"]
        if not cutoff or (m.get("date") or "") >= cutoff
    ]
    counts = Counter(
        tag for m in items for tag in (m.get("tags") or ["未分类"])
    )
    tags = []
    for tag, count in counts.most_common():
        group = [m for m in items if tag in (m.get("tags") or ["未分类"])]
        tags.append({
            "tag": tag,
            "count": count,
            "unreviewed": sum(1 for m in group if not m.get("reviewed")),
            "example": group[0].get("original", ""),
        })
    emit({
        "ok": True,
        "window_days": args.days,
        "total_mistakes": len(items),
        "unreviewed": sum(1 for m in items if not m.get("reviewed")),
        "tags": tags,
    })


def cmd_report(args: argparse.Namespace, path: Path, state: dict) -> None:
    days = max(1, args.days)
    today = date.today()
    start = (today - timedelta(days=days - 1)).isoformat()
    end = today.isoformat()
    words = state["words"]
    mistakes = state["mistakes"]
    sessions = state["sessions"]
    stats = state["stats"]

    def in_range(value: str | None) -> bool:
        return bool(value) and start <= value <= end

    new_words = [w for w in words.values() if in_range(w.get("added_at"))]
    period_mistakes = [m for m in mistakes if in_range(m.get("date"))]
    period_sessions = [s for s in sessions if in_range(s.get("date"))]
    by_date = stats.get("reviews_by_date", {})
    reviews = sum(count for d, count in by_date.items() if in_range(d))
    due = [w for w in words.values() if (w.get("due") or end) <= end]
    tag_counts = Counter(
        tag for m in period_mistakes for tag in (m.get("tags") or ["未分类"])
    )
    emit({
        "ok": True,
        "period": {"from": start, "to": end, "days": days},
        "new_words": len(new_words),
        "reviews": reviews,
        "new_mistakes": len(period_mistakes),
        "sessions": len(period_sessions),
        "practice_modes": dict(Counter(s.get("mode", "") for s in period_sessions)),
        "top_error_tags": [
            {"tag": t, "count": c} for t, c in tag_counts.most_common(5)
        ],
        "mastered_words": [
            w.get("word", "") for w in words.values()
            if int(w.get("repetitions", 0)) >= 3
        ],
        "weak_words": [
            w.get("word", "") for w in words.values()
            if int(w.get("lapses", 0)) >= 2
        ],
        "due_backlog": len(due),
        "earliest_due": min((w.get("due") for w in due), default=None),
        "total_words": len(words),
        "streak": stats.get("streak", 0),
    })


def cmd_export(args: argparse.Namespace, path: Path, state: dict) -> None:
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["word", "phonetic", "meaning", "example", "tags", "due"])
        for entry in state["words"].values():
            writer.writerow([
                entry.get("word", ""),
                entry.get("phonetic", ""),
                entry.get("meaning", ""),
                entry.get("example", ""),
                " ".join(entry.get("tags", [])),
                entry.get("due", ""),
            ])
    emit({"ok": True, "out": str(out), "rows": len(state["words"])})


def cmd_session(args: argparse.Namespace, path: Path, state: dict) -> None:
    today = date.today()
    last = state["stats"].get("last_practice_date")
    if last == today.isoformat():
        streak = int(state["stats"].get("streak", 0))
    elif last == (today - timedelta(days=1)).isoformat():
        streak = int(state["stats"].get("streak", 0)) + 1
    else:
        streak = 1
    state["stats"]["streak"] = streak
    state["stats"]["last_practice_date"] = today.isoformat()
    state["stats"]["total_sessions"] = int(state["stats"].get("total_sessions", 0)) + 1
    state["sessions"].append({
        "date": today.isoformat(),
        "mode": args.mode,
        "summary": args.summary or "",
    })
    save(path, state)
    emit({"ok": True, "date": today.isoformat(), "streak": streak, "mode": args.mode})


def cmd_config(args: argparse.Namespace, path: Path, state: dict) -> None:
    if args.level:
        state["profile"]["level"] = args.level
    if args.daily_new_words is not None:
        if args.daily_new_words < 1 or args.daily_new_words > 15:
            fail("daily-new-words 须在 1 到 15 之间")
        state["profile"]["daily_new_words"] = args.daily_new_words
    if args.daily_review_cap is not None:
        if args.daily_review_cap < 1:
            fail("daily-review-cap 须为正整数")
        state["profile"]["daily_review_cap"] = args.daily_review_cap
    save(path, state)
    emit({"ok": True, "profile": state["profile"]})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="英语学习进度管理")
    parser.add_argument("--progress", help="显式指定进度文件路径")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("show", help="查看概览").set_defaults(func=cmd_show)

    p = sub.add_parser("due", help="列出今日到期词")
    p.add_argument("--limit", type=int, default=None,
                   help="返回上限；默认读取 profile.daily_review_cap，0 表示全部")
    p.set_defaults(func=cmd_due)

    p = sub.add_parser("add", help="加入生词")
    p.add_argument("word")
    p.add_argument("--meaning", default="")
    p.add_argument("--phonetic", default="")
    p.add_argument("--example", default="")
    p.add_argument("--tag", action="append", default=[])
    p.add_argument("--due", default="")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("remove", help="从生词本删除一个词")
    p.add_argument("word")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("list", help="列出生词本")
    p.add_argument("--tag", default="")
    p.add_argument("--sort", choices=["due", "added", "lapses", "alpha"], default="due")
    p.add_argument("--limit", type=int, default=0, help="0 表示全部")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("review", help="记录一次复习评分")
    p.add_argument("word")
    p.add_argument("--grade", type=int, required=True)
    p.set_defaults(func=cmd_review)

    p = sub.add_parser("mistake", help="记录一条写作错误")
    p.add_argument("--original", required=True)
    p.add_argument("--corrected", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--tag", action="append", default=[])
    p.add_argument("--mode", default="写作")
    p.set_defaults(func=cmd_mistake)

    p = sub.add_parser("mistakes", help="查看错题")
    p.add_argument("--limit", type=int, default=10, help="0 表示全部")
    p.add_argument("--unreviewed-only", action="store_true")
    p.add_argument("--tag", default="")
    p.set_defaults(func=cmd_mistakes)

    p = sub.add_parser("mistake-done", help="标记错题已复习")
    p.add_argument("--id", type=int, required=True)
    p.add_argument("--reviewed", action="store_true")
    p.set_defaults(func=cmd_mistake_done)

    p = sub.add_parser("error-stats", help="按类别聚合错题")
    p.add_argument("--days", type=int, default=0, help="只统计最近 N 天；0 表示全部")
    p.set_defaults(func=cmd_error_stats)

    p = sub.add_parser("report", help="生成周复盘统计")
    p.add_argument("--days", type=int, default=7)
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("export", help="导出 Anki 词卡 CSV")
    p.add_argument("--out", default="word-cards.csv")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("session", help="打卡")
    p.add_argument("--mode", required=True)
    p.add_argument("--summary", default="")
    p.set_defaults(func=cmd_session)

    p = sub.add_parser("config", help="调整配置")
    p.add_argument("--level", default="")
    p.add_argument("--daily-new-words", type=int)
    p.add_argument("--daily-review-cap", type=int)
    p.set_defaults(func=cmd_config)

    return parser


def main() -> None:
    _utf8_stdout()
    args = build_parser().parse_args()
    path = migrate_legacy(resolve_path(args.progress))
    state = load(path)
    state.setdefault("words", {})
    state.setdefault("mistakes", [])
    state.setdefault("sessions", [])
    state.setdefault("stats", {})
    state.setdefault("profile", {})
    state["stats"].setdefault("reviews_by_date", {})
    args.func(args, path, state)


if __name__ == "__main__":
    main()
