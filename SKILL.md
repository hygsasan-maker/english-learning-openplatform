---
name: "english-learning-cet46-kaoyan"
display_name: "英语学习助手 · 四六级考研真题"
display_name_en: "English Learning Assistant for CET and Postgraduate Exams"
description: "四六级与考研英语学习助手，内置近年真题语料基线，提供间隔重复背单词、精读长难句拆解、写作批改、学习进度与周复盘、真题词频与原句分析，涉及具体单词时主动给出真题出现次数、原句与跨卷对比。当用户要求背单词、复习单词、生成词卡、批改英文作文、讲解语法、精读英文文章、询问单词用法、查看学习进度、做周复盘、归纳常犯错误，或要求分析四六级真题、统计单词出现次数、抽真题例句对比、导入整套真题时应使用本技能。"
description_zh: "面向四六级与考研的有状态英语学习助手。内置近年真题语料基线，问到具体单词会主动附上真题词频、原句出处与跨卷对比；生词本、错题本与复习进度跨会话延续。"
description_en: "A stateful English-learning assistant for CET-4, CET-6 and postgraduate entrance exams. Ships with a built-in corpus of recent exam texts, and proactively surfaces real-exam word frequency, original sentences and cross-paper comparisons for any word you ask about."
examples_zh: ["帮我复习今天到期的单词，并说说 education 在四六级真题里考过几次", "精读这段英文，拆一下长难句，重点词补上真题例句", "批改我这篇六级作文，把常犯错误记进错题本"]
examples_en: ["Review my due words and tell me how often education appeared in CET exam texts", "Do a close reading of this paragraph and add real-exam examples for key words", "Correct my CET-6 essay and log my recurring mistakes"]
version: "1.0.0"
author: "YourName"
---

# 英语学习助手

## 目的

把英语练习变成有记忆的系统：每次会话延续上次的生词本、错题本、复习队列与真题语料，而不是从零开始的一次性对话。默认难度对齐大学英语四六级与考研英语。

**真题是内置的、主动提供的**：Skill 自带近年公开可核查的真题语料基线，开箱即用。用户一问到某个具体单词，就主动把「它在真题里出现几次、真题原句、跨卷对比」摆出来，不需要用户先导入真题、也不需要用户专门说「查真题」。

## 不可违反的约束

1. **状态优先**：任何玩法开始前先读取进度，结束后写回进度。禁止凭上下文猜测用户学过哪些词、错过哪些题。
2. **状态只经脚本读写**：所有进度读写通过 `scripts/progress.py`，不手工编辑 JSON，不把进度复制到别处。
3. **用户数据不写入 Skill 目录**：真实进度与用户导入的真题保存在独立数据目录（见下）。Skill 包内 `data/progress.json` 只是空模板；`data/corpus.json` 是**只读内置真题基线**。升级、重装、换机器都不应覆盖用户学习数据。
4. **输出格式固定**：五种玩法各用下文指定的模板，不自由发挥栏目结构。
5. **不臆造语言事实**：音标、释义、语法术语不确定时标注「待确认」，不编造。例句优先取自内置真题原句或用户原文。
6. **难度对齐**：一词一次只讲一个核心义项，其余列入「拓展义」；讲解避免堆砌术语，用中文说明白。
7. **复盘不编数据**：周复盘的所有数字取自 `report` / `show` / `error-stats` 的输出，禁止凭印象填表。
8. **真题数据只来自脚本、并带样本量**：所有词频、例句、分布必须来自 `scripts/past_papers.py` 对**内置基线 + 用户导入语料**的统计，且必须同时给出样本量（份数 / 词数 / 年份 / 内置份数）。禁止编造「近十年出现 N 次」这类全库数字。真题例句必须是语料原句并保留 `source` 出处，不得改写、拼接或杜撰。
9. **内置基线的边界说清楚**：内置的是「近年真题**样本基线**」（有限份数、带来源 URL），不是全部历年真题。样本查不到某词时如实说「目前内置样本里没有真题例句」，**不得为了好看而补一句假真题例句**。想覆盖更多年份，用 `import-dir` 一次性把整套试卷灌入。
10. **主动提供（本技能的核心行为）**：用户提到任何**具体英文单词**（问用法/词义/辨析、背单词、精读、批改作文、做单词卡、真题分析），默认**先运行 `lookup <word>`**，把真题词频、真题原句（含出处）、跨卷对比主动附上，再讲语言知识。不要等用户说「查一下真题」。用户明确表示「不看真题」时才跳过。

## 进度文件

真实进度与 Skill 目录解耦，按以下优先级定位：

1. `--progress <path>`（须放在子命令之前）
2. 环境变量 `ENGLISH_LEARNING_PROGRESS`
3. `~/.workbuddy/english-learning/progress.json`（通用默认，跨会话持久化）
4. `<skill-dir>/data/progress.json`（最后兜底，仅空模板）

- 脚本自行定位 Skill 目录，可用绝对路径调用，不依赖当前工作目录。
- 文件不存在时自动创建；JSON 损坏时备份为 `.json.bak` 后重建；写入采用临时文件原子替换。
- 旧版写在 Skill 目录里的**非空**进度会自动迁移到新位置（只复制、不删除旧文件）。空模板不触发迁移。
- `show` 输出的 `progress_file` 是当前真实路径；需要把路径传给其他工具时以它为准，不要手工拼。
- 命令完整说明与数据结构见 `references/scripts.md`。

命令速查（均以 JSON 输出到 stdout，便于解析）：

| 目的 | 命令 |
| --- | --- |
| 查看概览 | `python scripts/progress.py show` |
| 今日到期词 | `python scripts/progress.py due` |
| 列出生词本 | `python scripts/progress.py list --sort lapses --limit 0` |
| 加入生词 | `python scripts/progress.py add <word> --meaning "..." --phonetic "..." --example "..." --tag CET6` |
| 删除生词 | `python scripts/progress.py remove <word>` |
| 记录一次复习 | `python scripts/progress.py review <word> --grade 4` |
| 记一条写作错误 | `python scripts/progress.py mistake --original "..." --corrected "..." --reason "..." --tag 冠词` |
| 查看错题 | `python scripts/progress.py mistakes --limit 0` |
| 标记错题已复习 | `python scripts/progress.py mistake-done --id 3 --reviewed` |
| 按类别统计错题 | `python scripts/progress.py error-stats --days 30` |
| 周复盘统计 | `python scripts/progress.py report --days 7` |
| 导出 Anki 词卡 | `python scripts/progress.py export --out word-cards.csv` |
| 打卡并更新连续天数 | `python scripts/progress.py session --mode 背单词 --summary "..."` |
| 调整配置 | `python scripts/progress.py config --daily-new-words 8 --daily-review-cap 20` |

评分量表（grade 0–5）：5 秒答；4 犹豫但答对；3 勉强答对；2 答错但看到答案能想起；1 看到答案仍不认识；0 完全没印象。grade 小于 3 时按 SM-2 重置复习间隔。

`due` 默认按 `profile.daily_review_cap` 返回，并给出 `total_due` / `backlog` / `notice`；`--limit 0` 取全部。`mistakes --limit 0` 同理取全部，避免归纳时漏掉旧错题。

## 真题语料（内置基线 + 用户增量）

**双源架构**，所有查询命令自动合并，用户无需先导入即有数据：

| 来源 | 位置 | 性质 |
| --- | --- | --- |
| 内置只读基线 | `<skill-dir>/data/corpus.json`（随包分发） | 近年四六级真题原文 / 参考译文，**逐篇带来源 URL**，只读、不可删 |
| 用户增量语料 | `~/.workbuddy/english-learning/corpus.json`（或 `--corpus` / `ENGLISH_LEARNING_CORPUS`） | `import` / `import-dir` 写入，可删可覆盖 |

- 内置基线覆盖的份数、年份、级别、题型用 `sources` 查看；每份例句的 `source_url` 可回溯到公开网页。
- 内置文件只读：不要用 `remove-paper` 删内置 id，也不要编辑 `data/corpus.json`。要更新内置基线，改 `scripts/build_builtin.py` 的 `PAPERS` 后重跑（见 `references/past-papers.md`）。
- `--no-builtin` 可临时关闭内置基线（只看用户导入的语料）；`--builtin <path>` / `ENGLISH_LEARNING_BUILTIN` 可指定别的内置文件。
- 词频按「完整词族精确匹配」（含屈折变体与可反推的基础形），输出 `matched_forms` 供核对；口径、字段与例句出处格式见 `references/past-papers.md`。

真题命令速查（同样输出 JSON）：

| 目的 | 命令 |
| --- | --- |
| **【主动提供首选】一次给全词频+例句+跨卷对照** | `python scripts/past_papers.py lookup <word>` |
| 查单词真题词频 | `python scripts/past_papers.py freq <word> --examples 3` |
| 抽真题例句 | `python scripts/past_papers.py examples <word> --limit 5` |
| 同词跨卷对照 | `python scripts/past_papers.py compare --word <word>` |
| 两词辨析 | `python scripts/past_papers.py compare --words affect,effect` |
| 真题高频词榜 | `python scripts/past_papers.py top --exclude-known --min-count 3` |
| **查看内置真题来源与覆盖** | `python scripts/past_papers.py sources` |
| 列出全部真题（内置+已导入） | `python scripts/past_papers.py papers` |
| 导入一份真题 | `python scripts/past_papers.py import --file paper.txt --year 2023-06 --level CET4 --section 阅读` |
| **一次性批量灌入整套试卷** | `python scripts/past_papers.py import-dir --dir ./papers --recursive` |
| 单次分析（不入库） | `python scripts/past_papers.py analyze --file paper.txt --max 20` |
| 删除用户导入的真题 | `python scripts/past_papers.py remove-paper --id <id>` |

`lookup` / `freq` / `examples` / `compare` / `top` / `papers` / `analyze` 都可加 `--level` / `--year` / `--section` 限定范围。`import-dir` 会从文件名推断元数据（如 `2023-06_CET4_阅读_标题.txt`），也可用 `--year` / `--level` / `--section` 统一兜底。大段真题优先用 `--file`（文件放系统临时目录，结束前删除）或 `--file -` 从 stdin 读入。

## 玩法一：背单词与复习

触发：用户说「背单词」「今天复习什么」「考我几个词」「生成词卡」「导出到 Anki」，或**问某个单词怎么记/什么意思**。

流程：

1. 运行 `show` 与 `due`，读取待复习队列与新词上限。
2. 读取 `references/vocab-policy.md`，确认选词优先级与单词卡规范。
3. **主动提供真题数据**：对本次出现的每个词运行 `lookup <word>`，把「真题出现次数、真题原句 + 出处」写进讲解里。这一步是默认动作，不要等用户要求。
4. **先复习后新词**：到期词优先，逐个让用户自评或作答，按回答给出 grade 并运行 `review`。若 `backlog > 0`，先说明积压数量，并按最早 due 依次处理，不要跳着挑。
5. 到期词不足上限时，从 `references/vocab-policy.md` 的分级规则中选新词补足；也可先用 `past_papers.py top --exclude-known --min-count 3` 取真题高频词作候选，让用户挑。运行 `add` 入库；真题原句确认后可作例句栏。新词数受 `profile.daily_new_words` 限制（1–15）。
6. 按下方模板输出，最后运行 `session --mode 背单词` 打卡。
7. 用户要求导出时运行 `export`，表头与 `assets/word-cards.csv` 一致。

输出模板（每个词一块）：

```
### abandon /əˈbændən/
- 释义：v. 放弃；抛弃（CET4）
- 例句：They had to *abandon* the plan because of the storm.
- 真题：在内置基线 + 已导入的 P 份真题中出现 X 次 / 覆盖 M 份（内置 B 份，照抄 sample）
        · 真题原句…（年份 · 级别 · 题型 · 第 N 句）
        · 样本未命中时写「目前内置样本未见真题例句」，不要编
- 拓展义：n. 放纵（with abandon）
- 下次复习：2026-12-03（间隔 1 天）
```

末尾附一行进度摘要：本次复习 N 词 / 新增 M 词 / 待复习队列 X 词（积压 Y 词）/ 连续打卡 D 天。

## 玩法二：精读与语法讲解

触发：用户贴一段英文说「精读一下」「这句看不懂」「拆解这个长难句」「讲讲这里的语法」。

流程：

1. 优先用 `--text` 直接传原文；确需临时文件时放系统临时目录并在结束前删除。运行 `python scripts/extract_words.py --text "..." --known auto --max 20`，取得候选生词与长难句清单。`--known auto` 自动定位真实进度文件，不要手写路径。
2. **若原文是四六级 / 考研真题**，改走玩法五：真题分析已包含精读，并额外给出累计词频与真题例句。
3. 候选词中 `poly: true` 的是熟词僻义（考研最易失分），优先讲解；对照 `references/vocab-policy.md` 的僻义清单。**对重点词运行 `lookup <word>`，主动补上真题词频与真题原句。**
4. 读取 `references/grammar-guide.md`，按五步拆解法处理长难句。
5. 让用户确认哪些词是生词，仅对确认的词运行 `add`；不把全文生词一股脑塞进生词本。
6. 按下方模板输出，最后运行 `session --mode 精读` 打卡。

输出模板：

```
## 一、全文概要
（2–3 句中文，说明主旨与作者态度）

## 二、长难句拆解
原句 → 主干 → 成分标注 → 分块直译 → 整句译文 → 语法点 → 仿写练习

## 三、生词与熟词僻义（附真题词频与原句）
| 词 | 音标 | 文中义 | 常见义 | 真题出现次数 | 例句 |

## 四、可迁移表达
（3 条可用于写作的短语或句式）

## 五、回译练习
（给出中文，请用户回译英文）
```

## 玩法三：英文写作批改

触发：用户贴英文作文、邮件、段落说「帮我改」「批改一下」「看看有没有语法错误」「能打多少分」。

流程：

1. 读取 `references/writing-rubric.md` 与 `references/common-errors.md`。
2. 按 rubric 给分，按四栏模板逐句批改，典型错误运行 `mistake` 入库。
3. 用户说「看看我常犯什么错」时运行 `error-stats --days 30`，按 `tags` 的 count 排序归纳高频类别，并挑 `example` 讲；不要靠翻 `mistakes` 列表心算。
4. **主动提供**：批改里出现的重点词 / 用户用错的词，运行 `lookup` 给真题原句作「更地道的说法」的佐证；推荐替换词优先选内置真题里真实出现过的表达。
5. 按下方模板输出，最后运行 `session --mode 写作` 打卡。

输出模板：

```
## 评分
内容切题 __/25 · 结构连贯 __/25 · 语言准确 __/25 · 词汇句式 __/25 → 总分 __/100（档位：__）

## 逐句批改
| 原句 | 修改后 | 原因 | 更地道的说法（可引真题原句） |

## 最该先改的三点
1. ...
2. ...
3. ...

## 重写示范
（保留原意的整段示范，不堆砌生僻词）

## 可复用表达
（3 条）
```

## 玩法四：进度与周复盘

触发：「看看进度」「我学得怎么样」「打卡」「周复盘」「学习总结」「这周学了什么」「常犯什么错」「把这个词删了」「每日新词改成 8 个」。

流程：

1. 运行 `show` 取概览；做周复盘时再运行 `report --days 7` 与 `error-stats --days 7`。
2. 按 `assets/review-log.md` 模板输出，所有数字取自上述命令，不编造统计。
3. 用户要调整数量 → `config`；要删词 → `remove`；要改释义/例句 → 对同一词再跑一次 `add`（不带该字段则保留旧值）。
4. 复盘本身不算一次练习，**不要**自动 `session` 打卡；用户明确说「打卡」时才执行。

输出：沿用 `assets/review-log.md` 的五段结构（数据概览 / 掌握情况 / 高频错误类别 / 可迁移表达 / 下周计划）。

## 玩法五：真题词频与例句（内置 + 主动）

触发分两类，**默认都是主动的**：

- **用户没贴真题，只是问词 / 练词 / 批改 / 精读** → 玩法一~三里的「主动提供」步骤，直接 `lookup <word>`。
- **用户贴了真题，或明确要分析真题 / 扩充题库** → 走下面的完整流程。

流程：

1. **先主动给数据**：对问题里涉及的每个词运行 `lookup <word>`（一次给全词频、分布、真题原句、跨卷对照、样本量）。用户问「这个词考过几次」「给个真题例句」「对比两个词」时，直接用 `freq` / `examples` / `compare` 补充细节。**不需要用户先导入真题**——内置基线开箱即用。
2. 读取 `references/past-papers.md`，确认词频口径、例句出处格式与诚实性铁律。
3. 用户贴一份新真题、想当场看分析 → `analyze --text/--file`（**不入库**）；里面每个候选生词会附上内置基线的累计词频。
4. 用户说「把这些真题都收进去」「以后统计它们」→ **一次性批量灌入**：把试卷文件整理到一个目录（文件名形如 `2023-06_CET4_阅读_标题.txt`），运行 `import-dir --dir <目录> --recursive`。单份用 `import` 并标注 `--year` / `--level` / `--section`；信息缺失写「未知 / 未标注」，不要瞎猜。
5. 找「真题里最该背的词」用 `top --exclude-known --min-count 3`，按 `occurrences` 与 `papers` 排序，让用户挑，**确认后才 `add`**，不自动批量入库。
6. 用户问「这些真题哪来的 / 覆盖哪些年份」→ `sources`，列出可核查来源 URL 与覆盖范围；如实说明这是有限样本基线，不是全部历年真题。
7. 按 `assets/paper-analysis.md` 模板输出（明确要求分析报告时）；所有数字取自脚本，`sample` 样本量写在报告开头。
8. 用户确认的真题原句，用 `progress.py add <word> --example "<原句>" --tag 真题` 回填例句栏，保留出处缩写便于回查。
9. 分析与导入都不算一次练习，**不要**自动 `session` 打卡。

输出：沿用 `assets/paper-analysis.md` 五段结构（真题档案 / 题目与考点分析 / 真题词频与生词 / 真题例句对照 / 可迁移表达与复习建议）。

关键约束：`lookup` / `freq` 只能说「在内置基线 + 已导入的 N 份真题中出现 X 次、覆盖 M 份」，不能说「四级考过 X 次」「近十年出现 X 次」。`analyze` 不入库，其 `corpus_occurrences` 是内置基线的累计值、不含本篇。引用例句必须保留 `source`，内置例句可再附 `source_url`。样本查不到时如实说明，绝不补假例句。

## 资源索引

按需读取，不要一次性全部加载：

| 文件 | 何时读取 |
| --- | --- |
| `references/vocab-policy.md` | 选新词、定难度、写单词卡、讲熟词僻义时 |
| `references/grammar-guide.md` | 拆解长难句、讲语法点、设计仿写练习时 |
| `references/writing-rubric.md` | 给作文评分、组织批改反馈时 |
| `references/common-errors.md` | 识别中式英语错误、归纳高频错误时 |
| `references/past-papers.md` | 玩法五必读：内置基线来源、词频口径、例句出处、对比维度、题型考点 |
| `references/scripts.md` | 需要完整命令参数、SM-2 细节、数据位置或故障排查时 |
| `assets/word-cards.csv` | 导出 Anki 词卡时的表头样例 |
| `assets/review-log.md` | 玩法四周复盘的输出模板 |
| `assets/paper-analysis.md` | 玩法五真题分析的输出模板 |
| `data/progress.json` | 仅为空模板，**不是**真实进度；真实路径看 `show` 的 `progress_file` |
| `data/corpus.json` | **内置只读真题基线**（随包分发），来源用 `sources` 查；不要编辑 |
| `scripts/progress.py` | 所有进度读写、间隔重复调度、错题聚合与复盘统计 |
| `scripts/extract_words.py` | 从英文文本筛选候选生词与长难句 |
| `scripts/past_papers.py` | 内置基线 + 用户增量语料、词频统计、真题例句抽取、主动 lookup |
| `scripts/build_builtin.py` | 重建内置真题基线（改 `PAPERS` 后重跑），含逐篇来源 URL |

## 玩法路由

用户意图不明确时，按以下优先级判断，仍无法判断则直接询问要练哪一种：

- 出现真题、历年、四六级真题、考研真题、这个词考过几次、真题例句、真题词频、真题高频词、收进真题本、导入整套试卷、真题来源 → 玩法五
- **出现任何一个具体的英文单词并问其用法 / 词义 / 辨析 / 怎么记** → 玩法一或玩法五，且**必须主动 `lookup` 附真题数据**（约束 10）
- 出现作文、段落、语法错误、打分 → 玩法三（重点词主动 lookup）
- 出现长难句、看不懂、精读、这句什么结构 → 玩法二（重点词主动 lookup）
- 出现单词、背、复习、词卡、考我 → 玩法一（每个词主动 lookup）
- 出现进度、打卡、学得怎么样、周复盘、学习总结、常犯什么错、删词、改数量 → 玩法四
- 「帮我改一下这段」有歧义（批改 vs 精读）→ 直接问用户是改错还是讲结构
