# 脚本参考

四个脚本均只依赖 Python 标准库，可用绝对路径调用（脚本自行定位 Skill 目录与数据文件）。所有命令向 stdout 输出 JSON，便于解析。

| 脚本 | 作用 |
| --- | --- |
| `scripts/progress.py` | 进度、间隔重复、错题、周复盘 |
| `scripts/extract_words.py` | 候选生词与长难句 |
| `scripts/past_papers.py` | 内置真题基线 + 用户增量语料、词频、例句、主动 lookup |
| `scripts/build_builtin.py` | 重建内置真题基线 `data/corpus.json`（改 `PAPERS` 后重跑，含逐篇来源 URL） |

## scripts/progress.py

### 进度文件位置（重要）

真实学习数据与 Skill 目录解耦，避免升级 / 重装覆盖生词本。定位优先级：

| 优先级 | 位置 | 说明 |
| --- | --- | --- |
| 1 | `--progress <path>` | 须放在子命令之前 |
| 2 | 环境变量 `ENGLISH_LEARNING_PROGRESS` | 便于把数据放到任意目录 |
| 3 | `~/.workbuddy/english-learning/progress.json` | 通用默认，跨会话持久化 |
| 4 | `~/.workbuddy/english-learning/progress.json` | 通用回退 |
| 5 | `<skill-dir>/data/progress.json` | 最后兜底；包内该文件只是空模板 |

- `show` 输出的 `progress_file` 就是当前真实路径，需要传给其他工具时以它为准，不要手工拼路径。
- 旧版写在 Skill 目录里的**非空**数据会自动迁移到新位置：只复制、不删除旧文件；空模板不触发迁移。
- 文件不存在时自动创建；JSON 损坏时备份为 `.json.bak` 后重建；写入采用临时文件原子替换。

### 命令参数

| 命令 | 参数 | 输出要点 |
| --- | --- | --- |
| `show` | — | 词汇总量、今日待复习、`daily_review_cap` / `backlog` / `cap_exceeded`、错题数、掌握与易忘词数、连续天数、`progress_file`、概览文本 |
| `due` | `--limit N`（默认读 `profile.daily_review_cap`，`0` 表示全部） | 到期词；`total_due` / `backlog` / `notice` 积压提示 |
| `list` | `--tag X`、`--sort due / added / lapses / alpha`、`--limit N`（`0` 表示全部） | 生词本条目摘要，用于查错与复盘 |
| `add` | `word`（必填）、`--meaning` `--phonetic` `--example` `--tag`（可重复） `--due YYYY-MM-DD` | 已存在则合并字段、保留复习状态；返回 created/updated；`--due` 会校验日期格式 |
| `remove` | `word`（必填） | 删除词条，返回剩余总数；加错词时用它，不要手工改 JSON |
| `review` | `word`（必填）、`--grade 0-5`（必填） | 返回新的 EF、间隔、下次到期日；同时累加 `reviews_by_date` |
| `mistake` | `--original` `--corrected` `--reason`（均必填）、`--tag`（可重复）、`--mode` | 返回自增 id |
| `mistakes` | `--limit N`（默认 10，`0` 表示全部）、`--unreviewed-only`、`--tag X` | 返回最近 N 条错题 |
| `mistake-done` | `--id N`（必填）、`--reviewed` | 累加复习次数；加 `--reviewed` 标记已掌握 |
| `error-stats` | `--days N`（`0` 表示全部） | 按 tag 聚合：`count` / `unreviewed` / `example`，按次数降序 |
| `report` | `--days N`（默认 7） | 周复盘：新增词、复习数、新错题、练习次数、模式分布、掌握/易忘词、积压与最早到期日 |
| `export` | `--out PATH`（默认 `word-cards.csv`） | 导出 UTF-8 BOM 的 CSV，可直接导入 Anki |
| `session` | `--mode`（必填）、`--summary` | 更新连续打卡天数并追加会话记录 |
| `config` | `--level` `--daily-new-words`（1–15） `--daily-review-cap`（>=1） | 更新 profile，带范围校验 |

注意：`mistake` 的 `--tag` 可重复传多个类别；`mistakes` / `list` 的 `--tag` 是单个过滤值。

### SM-2 实现说明

- 新词：`ef=2.5`、`interval=0`、`repetitions=0`、`due=当天`。
- `grade >= 3`：第 1 次间隔 1 天，第 2 次 6 天，之后 `round(interval × ef)`。
- `grade < 3`：重置 `repetitions=0`、`interval=1`，`lapses` 加 1，下次仍为次日。
- EF 更新：`ef = max(1.3, ef + 0.1 - (5-grade) × (0.08 + (5-grade) × 0.02))`。
- 到期判定统一为 `due <= 今天`，按 due 升序排列。
- 每次 `review` 额外写入 `stats.reviews_by_date[YYYY-MM-DD]`，供 `report` 精确统计周期内的复习次数（累计值仍看 `total_reviews`）。

### grade 量表

| grade | 含义 |
| --- | --- |
| 5 | 秒答，完全掌握 |
| 4 | 犹豫但答对 |
| 3 | 勉强答对 |
| 2 | 答错，看到答案能想起 |
| 1 | 看到答案仍不认识 |
| 0 | 完全没印象 |

### 数据结构

```json
{
  "version": 2,
  "created_at": "YYYY-MM-DD",
  "profile": {"level": "CET4/CET6/考研", "daily_new_words": 10, "daily_review_cap": 30},
  "stats": {
    "streak": 0, "last_practice_date": null, "total_reviews": 0,
    "total_sessions": 0, "reviews_by_date": {"YYYY-MM-DD": 3}
  },
  "words": {
    "abandon": {
      "word": "abandon", "meaning": "", "phonetic": "", "example": "",
      "tags": [], "added_at": "YYYY-MM-DD", "ef": 2.5, "interval": 0,
      "repetitions": 0, "due": "YYYY-MM-DD", "last_reviewed": null,
      "review_count": 0, "lapses": 0
    }
  },
  "mistakes": [
    {"id": 1, "date": "YYYY-MM-DD", "original": "", "corrected": "",
     "reason": "", "tags": [], "mode": "写作", "reviewed": false,
     "review_count": 0, "last_reviewed": null}
  ],
  "sessions": [{"date": "YYYY-MM-DD", "mode": "", "summary": ""}]
}
```

单词键统一为小写；`word` 字段保留用户原始拼写。`--tag` 值建议取自 `common-errors.md` 的类别名或词表层级（CET4 / CET6 / 考研）。旧版 v1 数据缺 `reviews_by_date` 时，脚本会自动补为空对象，不影响读写。

### 连续打卡规则

`last_practice_date` 为今天 → 天数不变；为昨天 → 加 1；其他 → 重置为 1。一天内多次 `session` 不会重复加天数。

## scripts/extract_words.py

| 参数 | 说明 |
| --- | --- |
| `--file PATH` | 读取英文文本文件 |
| `--text STRING` | 直接传入文本 |
| `--known PATH` | 默认 `auto`，复用 `progress.py` 的定位逻辑自动找到真实进度文件；也可显式给路径 |
| `--max N` | 候选生词上限，默认 25，`0` 表示不限制 |
| `--long-threshold N` | 长难句词数阈值，默认 20 |

无 `--file` / `--text` 时从 stdin 读取。

输出字段：`total_words`、`unique_words`、`known_excluded`、`candidates`（`word` / `count` / `difficulty` / `poly` / `context`）、`polysemous_candidates`、`long_sentences`（`index` / `word_count` / `text` / `markers`）、`note`。

内置高频功能词停用表，只保留长度 >= 4 且不在停用表中的字母词。候选词按难度分排序：长词、带学术后缀（-tion/-ment/-ity/-ive 等）加分，常见 CET4 基础词减分，**熟词僻义再加 3 分**让它优先浮现；`POLYSEMOUS` 集合与 `references/vocab-policy.md` 的僻义清单一致，`poly=true`。结果为**候选**，必须由用户确认后才用 `progress.py add` 入库，禁止自动批量加入。

`split_sentences` 复用同一套切句口径（内置真题生成与用户导入都用）：按 `[.!?]` 后空白切句，切句前先把 `U.S.` / `Dr.` / `e.g.` / 数字小数点里的句点替换成私用区占位符，切完还原，避免 `2,500 U.S. families` 被误切成两句。

## scripts/past_papers.py

真题语料库与词频分析（v3：**内置基线 + 用户增量 + 主动提供**）。Skill 自带近年公开可核查的真题语料，`lookup` 开箱即用，用户不需要先导入真题。完整规范见 `references/past-papers.md`。

### 语料库位置（双源，重要）

| 来源 | 位置 | 说明 |
| --- | --- | --- |
| **内置只读基线** | `<skill-dir>/data/corpus.json` | 随包分发，逐篇带 `source` URL；只读，不可删改 |
| 用户增量语料 1 | `--corpus <path>` | 须放在子命令之前 |
| 用户增量语料 2 | 环境变量 `ENGLISH_LEARNING_CORPUS` | 便于把语料放到任意目录 |
| 用户增量语料 3 | `~/.workbuddy/english-learning/corpus.json` | 通用默认，可删可覆盖 |
| 用户增量语料 4 | `~/.workbuddy/english-learning/corpus.json` | 通用回退 |

- 全局开关（放在子命令之前）：`--builtin <path>` / `ENGLISH_LEARNING_BUILTIN` 指定别的内置基线；`--no-builtin` 关闭内置基线、只统计用户导入语料。
- 所有**查询命令**自动合并「内置 + 增量」并按 id 去重（内置优先）；**写命令**（`import` / `import-dir` / `remove-paper`）只作用于用户增量语料，绝不修改内置文件。
- `papers` 输出 `user_corpus_file`、`builtin_papers`、`imported_papers`；`sources` 输出内置来源清单与 `coverage`。
- 内置文件只读：读取失败只报警并忽略，不会改写；用户增量文件不存在时自动创建，JSON 损坏时备份 `.json.bak` 后重建，写入原子替换。

### 命令参数

| 命令 | 参数 | 输出要点 |
| --- | --- | --- |
| `sources` | — | **内置真题来源清单**：逐篇 `id` / `year` / `level` / `section` / `title` / `source` URL / `kind` / 句数，及 `coverage`（份数 / 句数 / 年份 / 级别 / 题型） |
| `lookup` | `word`（必填）、`--examples N`、过滤项 | **【主动提供首选】** 一次给全：`occurrences` / `papers` / `matched_forms` / `distribution` / `examples` / `cross_paper_groups` / `collocations` / `in_progress` / `sample` / `headline` |
| `import` | `--file PATH` / `--text STRING` / stdin、`--year` `--level` `--section` `--title` `--id` `--replace` | 清洗后写入用户增量；`action`、`paper`、`dropped_lines`、`corpus` 规模 |
| `import-dir` | `--dir`（必填）、`--recursive` `--id-prefix` `--year` `--level` `--section` `--replace` | **一次性批量灌入整套试卷**：`files_found` / `imported` / `skipped` / 每篇结果（含从文件名推断的元数据） |
| `papers` | `--level` `--year` `--section` | 内置 + 已导入真题清单 + `sample`（含 `builtin_papers` / `imported_papers`） |
| `remove-paper` | `--id`（必填） | 只删用户导入的真题；内置 id 会报错拒绝 |
| `analyze` | `--file` / `--text` / stdin、`--max` `--long-threshold` `--exclude-known`、过滤项 | **单次分析、不入库**：`size` / `candidates`（含 `corpus_occurrences`、`corpus_papers`）/ `long_sentences` / `top_words_in_this_paper` / `corpus_sample` |
| `freq` | `word`（必填）、`--examples N`、过滤项 | `occurrences` / `papers` / `matched_forms` / `distribution` / `sample` / `in_progress` / `note` |
| `examples` | `word`（必填）、`--limit N`、过滤项 | 真题原句：`source` / `source_url` / `origin` / `text` / `highlighted` / `kwic` / `matched_forms` |
| `compare` | `--word X` 或 `--words X,Y`、`--limit N`、过滤项 | `mode` / `items` / `groups`（同词按年份·级别·题型分组）/ `senses_hint` |
| `top` | `--limit` `--min-count` `--exclude-known`、过滤项 | 高频词榜：`word` / `occurrences` / `papers` / `forms` / `poly` / `difficulty` |

过滤项 `--level`（`CET4` / `CET6` / `考研` / `其他` / `未标注`）、`--year`、`--section`（`阅读` / `听力` / `翻译` / `写作` / `完形` / `词汇` / `综合` / `未标注`）对 `papers` / `lookup` / `freq` / `examples` / `compare` / `top` / `analyze` 生效。`analyze` 不过滤本篇文本，只限定对照的语料库范围。

`--limit 0` / `--max 0` / `--examples 0` 都表示不限制。大段真题用 `--file`（`-` 表示 stdin），避免 shell 参数长度与转义问题。`import-dir` 从文件名推断元数据，如 `2023-06_CET4_阅读_住房危机.txt`。

### 词频口径

采用「**完整词族精确匹配**」，不做不可靠的词干还原：

- `word_forms(词)` 生成规则变体（复数 / 三单 / 过去式 / 过去分词 / 进行时）与内置不规则变形表（`go/went/gone`、`make/made` 等）。
- `family_forms(词)` 再反推可能的基础形并反向验证，因此查 `abandoned` 也能覆盖 `abandon` / `abandons` / `abandoning`。
- 输出 `matched_forms`（实际命中的词形及次数）与 `forms`，口径完全可见，可人工核对。
- `top` 的代表词取「词族中在语料里真实出现过的最短形式」；只出现过 `measures` 而没出现 `measure` 时显示 `measures`，是如实反映语料，不是错误。
- `occurrences` 按 token 计，`papers` 是覆盖的真题份数（比次数更能说明复现度），`distribution` 是级别 / 年份 / 题型三维分布。

**所有统计只覆盖内置基线 + 用户导入语料的实际文本**；每个输出都带 `sample`（份数 / `builtin_papers` / `imported_papers` / 句数 / 词数 / 年份 / 级别 / 题型 / `scope`）与 `note`，写报告时必须一并给出样本量。禁止编造「近十年出现 N 次」这类全库数字。

### 数据结构

用户增量语料（内置基线结构相同，但顶层含 `coverage`、每篇带 `origin: "builtin"` / `source` / `kind`）：

```json
{
  "version": 1,
  "created_at": "YYYY-MM-DD",
  "papers": [
    {
      "id": "2023-06-CET4-阅读-01",
      "year": "2023-06",
      "level": "CET4",
      "section": "阅读",
      "title": "四级阅读样篇",
      "origin": "imported",
      "kind": "用户导入真题",
      "imported_at": "YYYY-MM-DD",
      "sentences": ["Although the government ...", "The findings ..."]
    }
  ]
}
```

导入时自动跳过中文说明行与答案行、去掉行首题号和选项标号、剥离中文字符与全角标点后切句；`split_sentences` 会保护 `U.S.` / `Dr.` / 小数点等缩写不被误切；`dropped_lines` 报告丢弃行数。同 id 重复导入会报错，需 `--replace` 才覆盖；`--replace` 未显式给出的元数据沿用旧值。内置基线由 `scripts/build_builtin.py` 生成，切句口径与导入完全一致。

## 常见故障

- 音标变成 `D:/.../PortableGit/əˈbændən/` → Windows Git Bash 会把以 `/` 开头的参数当路径改写；`add` 已内置 `clean_msys()` 自动还原。若仍异常，在命令前加 `MSYS_NO_PATHCONV=1`，或把音标写成不带首尾斜杠的形式后手工补上。
- 报错 `生词本中没有 ...` → 先 `add` 再 `review`。
- 中文输出乱码 → 用 `python -X utf8 scripts/progress.py ...`，脚本已尝试重配置 stdout 为 UTF-8。
- 进度「丢失」→ 先看 `show` 的 `progress_file`，确认读的是同一个文件；升级 Skill 不会覆盖数据，因为真实进度已不在包内。旧数据仍在 Skill 目录时，脚本会自动迁移一次。
- `--known auto` 排除了不该排除的词 → 用 `show` 拿到 `progress_file` 后显式传 `--known <path>`；或检查 `words` 里是否误收了该词，用 `remove` 删掉。
- 周复盘里「完成复习」是 0 → 旧版 v1 数据没有 `reviews_by_date`，只有升级后发生的复习才计入周期统计；累计次数看 `show` 的 `total_reviews`。
- CSV 在 Excel 中中文乱码 → `export` 已写入 UTF-8 BOM，用「数据 → 自文本」导入并选 UTF-8。
- 报「语料库为空」→ 通常是因为加了 `--no-builtin` 且未导入任何真题；去掉该开关即可用内置基线。`analyze` 只做单次分析、不会入库。
- 查词返回 0 次 → 该词确实不在当前内置样本里，**如实说明「目前样本未见真题例句」**，不要编例句；可用 `import-dir` 补充更多年份真题。
- 词频比预期低 → 检查 `--level` / `--year` / `--section` 是否过滤掉了语料，用 `papers` / `sources` 看 `sample` 的份数与覆盖范围。
- 例句出处显示「未知 / 未标注」→ 导入时没给元数据；用 `import --replace --year ... --level ... --section ...` 重导一次，或改用规范的 `import-dir` 文件名。
- `top` 里出现 `abandoned`、`measures` 这类变形 → 说明语料里只出现过该变形；用 `lookup abandon` 查完整词族，或看 `forms` 核对归并结果。
- 同一份真题被导入两次导致词频翻倍 → `papers` 查 id，`remove-paper --id ...` 删掉重复的那份（内置只读，删不了也不用删）。
- `remove-paper` 报「属于内置只读基线」→ 正常保护行为；内置真题不可删除，只能整体替换内置文件。
- 升级 / 重装后真题还在 → 内置基线随包分发、用户增量在独立数据目录，两者都不会被覆盖。
