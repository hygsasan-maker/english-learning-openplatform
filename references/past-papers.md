# 真题分析规范（四六级 / 考研）

配合 `scripts/past_papers.py` 使用。本文件规定「真题从哪来、词频怎么算、例句怎么引、对比怎么做」。

**这一版的核心变化**：Skill 内置近年真题语料基线，开箱即用、主动提供；用户不需要先导入真题就能查「某词在真题里出现几次、给真题例句、做跨卷对比」。

## 一、语料来源与诚实性铁律（不可违反）

### 双源架构

| 来源 | 位置 | 性质 |
| --- | --- | --- |
| **内置只读基线** | `<skill-dir>/data/corpus.json`（随包分发） | 近年公开可核查的真题原文 / 参考译文，逐篇带 `source` URL、`year` / `level` / `section` / `kind`。只读，不可删、不可改 |
| **用户增量语料** | `~/.workbuddy/english-learning/corpus.json`（默认） | `import` / `import-dir` 写入；可删可覆盖 |

所有查询命令自动合并两者（按 id 去重，内置优先）。`--no-builtin` 可临时关闭内置基线；`--builtin <path>` / `ENGLISH_LEARNING_BUILTIN` 可换内置文件；`--corpus` / `ENGLISH_LEARNING_CORPUS` 指定用户增量文件。

### 诚实性铁律

1. **内置的是「样本基线」，不是全部历年真题**。用 `sources` 查看确切份数、年份、级别、题型与来源 URL。禁止把内置样本说成「所有近几年试卷全集」，禁止编造「近十年出现 N 次」这类全库词频。
2. **每个数字都带样本量**：只能说「在内置基线 + 已导入的 N 份真题中出现 X 次、覆盖 M 份（其中内置 B 份）」，并附 `sample`（份数 / 词数 / 年份 / 级别 / 题型 / 内置份数）。
3. **例句必须是语料原句**：保留 `source`（`年份 · 级别 · 题型 · 第几句`），内置例句还带 `source_url` 可回溯网页。不得改写、拼接或杜撰「真题例句」。
4. **样本查不到就如实说**：某词在当前样本里 0 次时，`lookup` 的 `headline` 会明确写「目前样本中没有真题例句，只能给通用讲解，不要声称『真题考过』」。**绝对不要为了输出好看而补一句假真题例句或假词频。**
5. **翻译题的英文是参考译文**：内置翻译语料的 `kind` 标注为「中文题面的机构参考英译，非英文原题」，引用时不要说成「真题英文原文」。
6. **义项与考点由模型判断，脚本只给数据**：`collocations` / `cross_paper_groups` / `kwic` 是证据不是结论。讲解必须结合原句，不得脱离语境臆测词义。
7. **样本不足要限定结论**：只覆盖少数几份真题时，结论用「在目前内置样本中」限定，不能推断整体命题规律或押题。

### 内置基线的维护

- 生成器是 `scripts/build_builtin.py`：`PAPERS` 列表里每篇带 `id` / `year` / `level` / `section` / `title` / `source`（可核查 URL）/ `kind` / `paragraphs`（逐字英文原文）。修改后运行 `python scripts/build_builtin.py` 重建 `data/corpus.json`。
- 切句复用 `extract_words.split_sentences`，与用户导入口径完全一致；`U.S.` / `Dr.` / 小数点等缩写不会被误切。
- 新增真题优先补进 `PAPERS` 并**注明来源 URL**；来路不明、年份存疑（如网站把旧题误标为近年真题）的文本一律不收。
- 内置文件随包分发且只读，不要手工编辑，也不要用 `remove-paper` 去删内置 id（会报错）。

## 二、主动提供（本技能的核心行为）

用户提到任何**具体英文单词**——问用法、词义、辨析、怎么记、背单词、精读、批改作文、做单词卡、真题分析——默认**先运行 `lookup <word>`**，把真题词频、真题原句（含出处）、跨卷对比主动附上，再讲语言知识。

- `lookup` 一次给全：`occurrences` / `papers` / `matched_forms` / `distribution` / `examples`（含 `source` 与 `source_url`）/ `cross_paper_groups` / `collocations` / `in_progress` / `sample` / `headline`。`headline` 是可直接引用的中文一句话结论。
- 不要等用户专门说「查真题」「分析真题」；**开箱即用、无需先导入**。
- 用户明确表示「不看真题」时才跳过。
- 需要更细的对照再补 `freq` / `examples` / `compare`。

## 三、元数据与导入

每份真题有四项元数据，缺的写「未知 / 未标注」，不要瞎猜：

| 字段 | 取值 | 说明 |
| --- | --- | --- |
| `year` | 如 `2023-06`、`2023` | 年份或批次，用于按年分布统计 |
| `level` | `CET4` / `CET6` / `考研` / `其他` / `未标注` | 影响 `--level` 过滤 |
| `section` | `阅读` / `听力` / `翻译` / `写作` / `完形` / `词汇` / `综合` / `未标注` | 影响 `--section` 过滤 |
| `title` | 自由文本 | 默认取文件名或首句前 40 字 |

- `id` 不传时自动生成（`年份-级别-题型-序号`）。**同 id 重复导入会报错**，确认覆盖才加 `--replace`；`--replace` 时未重新填写的元数据沿用原值。
- `builtin-` 是保留前缀；`import` 不允许用内置 id，`remove-paper` 不能删内置 id。**写命令只作用于用户增量语料，绝不修改内置文件。**
- 导入前自动清洗：跳过中文说明行与答案行、去掉行首题号和选项标号、剥离中文字符与全角标点、合并空白后切句。`dropped_lines` 报告丢弃行数。
- 听力原文、翻译题干、阅读文章、写作范文都可直接导入；同一份真题的不同部分建议分开导入并标注 section。
- 大段文本优先写入临时文件用 `--file` 传入，或 `--file -` 从 stdin 读入。临时文件用完即删。

### 一次性批量灌入整套试卷 —— `import-dir`

用户说「把这些真题都收进去」「把整套试卷都给你」时：

1. 把试卷文本文件放进一个目录，文件名建议 `2023-06_CET4_阅读_住房危机.txt`（脚本从文件名自动推断年份 / 级别 / 题型，剩下作标题）。
2. 运行 `python scripts/past_papers.py import-dir --dir <目录> --recursive`。
3. 输出 `files_found` / `imported` / `skipped` / 每篇结果，以及合并后的语料规模。
4. 无法从文件名推断的，用 `--year` / `--level` / `--section` 统一兜底；`--id-prefix` 避免与已有 id 冲突；`--replace` 覆盖同名。

`import-dir` 只写用户增量语料，内置基线不受影响。支持 `.txt` / `.md`，`--recursive` 含子目录。

## 四、词频口径

### 匹配方式

采用「**完整词族精确匹配**」，不做不可靠的词干还原：

- `word_forms(词)` 生成规则变体（复数 / 三单 / 过去式 / 过去分词 / 进行时）与内置不规则变形表（如 `go/went/gone`、`make/made`）。
- `family_forms(词)` 再反推可能的基础形并反向验证：查 `abandoned` 也能覆盖 `abandon` / `abandons` / `abandoning`。
- 输出 `matched_forms`（实际命中的词形及次数）与 `forms`，口径完全可见，可人工核对。
- 代表词取「词族中在语料里真实出现过的最短形式」。

### 统计字段

| 字段 | 含义 |
| --- | --- |
| `occurrences` | 该词族在语料中的总出现次数（按 token 计） |
| `papers` | 出现在几份真题里（比次数更能说明复现度） |
| `distribution` | 按 `by_level` / `by_year` / `by_section` 三维分布 |
| `sample` | 内置 + 已导入真题的份数、句数、词数、年份与级别分布，以及 `builtin_papers` / `imported_papers` |
| `in_progress` | 是否已在生词本中（`lookup` / `freq` 输出） |

所有命令共用同一口径；`analyze` 里候选生词的 `corpus_occurrences` 是**内置基线 + 已导入语料**的累计值，不含本次分析的那篇（`analyze` 不入库）。

## 五、真题例句与出处

`examples` / `lookup` 返回的原句字段：

| 字段 | 用途 |
| --- | --- |
| `source` | 引用时必须保留的出处：`2023-06 · CET4 · 阅读 · 第 12 句` |
| `text` | 语料原句，不加改动 |
| `highlighted` | 目标词用 `*...*` 包裹，可直接填进单词卡例句栏 |
| `kwic` | 左右各 8 词的上下文对照，用于观察搭配 |
| `matched_forms` | 该句里命中了哪些词形 |
| `origin` | `builtin`（内置基线）或 `imported`（用户导入） |
| `source_url` | 内置论文的公开来源 URL，可回溯核查 |
| `year` / `level` / `section` / `paper_id` / `sentence_index` | 结构化出处，便于排序与筛选 |

引用格式示例：

> The Chinese government has been emphasizing compulsory *education* all the time.（2023-06 · CET4 · 翻译 · 第 1 句）

## 六、对比的两种模式

### 同词跨语境对照 —— `compare --word X` / `lookup` 的 `cross_paper_groups`

按 `年份 · 级别 · 题型` 分组，看同一个词在不同真题里：

- 义项是否变化（尤其 `references/vocab-policy.md` 里的熟词僻义，如 `address`「处理」vs「地址」）
- 左右搭配是否稳定（`collocations.left` / `right`）
- 出现在什么题型（阅读高频 vs 翻译高频，备考动作不同）

`poly: true` 的词优先做这个对照。

### 两词辨析 —— `compare --words X,Y`

并排给出两词的 `occurrences` / `papers` / `examples` / `collocations`，用于近义词、形近词辨析（如 `affect,effect`、`adapt,adopt`）。

注意：**不要只比次数高低**。次数少不代表不重要，要看搭配与语境差异；结论必须能指回具体原句。

## 七、单次分析 vs 入库

| 场景 | 命令 | 是否计入后续词频 |
| --- | --- | --- |
| 用户贴一份真题，只想当场看分析 | `analyze --text/--file` | 否 |
| 用户说「收进真题本」「以后统计它」 | `import --text/--file --year --level --section` | 是 |
| 用户给整套试卷 | `import-dir --dir <目录> --recursive` | 是（全部） |

`analyze` 输出：文本规模、候选生词（含 `corpus_occurrences`）、熟词僻义标记、长难句、本篇高频词、语料库样本量。题材、主旨、结构、考点由模型结合原文分析，脚本不判断。

## 八、与生词本联动

真题例句是单词卡例句的最佳来源（见 `references/vocab-policy.md` 五字段规范第 3 条）：

1. `lookup <word>` / `examples <word>` 取原句与 `highlighted`。
2. 用户确认后，用 `progress.py add <word> --example "<真题原句>" --tag CET4 --tag 真题` 回填；不要直接改 JSON。
3. 想优先背真题高频词：先 `top --exclude-known --min-count 3`，再让用户从榜单里挑，确认后 `add`。
4. 例句栏保留出处缩写（如句末括注 `2023-06 CET4 阅读`），方便日后回查。

## 九、题型与考点提示（模型讲解用）

| 题型 | 分析重点 |
| --- | --- |
| 阅读 | 态度词、逻辑连接词、熟词僻义、长难句主干、同义替换（题干 ↔ 原文） |
| 听力 | 场景词、数字与转折、连读弱读提示、选项同义改写 |
| 翻译 | 中文流水句拆分、定语从句 / 分词结构、中国特色词汇的惯用译法 |
| 写作 | 可迁移句式、段落连接、论点展开方式；对照 `writing-rubric.md` 评分维度 |
| 完形 / 词汇 | 固定搭配、介词、近义词辨析（用 `compare --words`） |

这些是讲解方向，不是统计结论；不要写成「命题规律」或预测押题。

## 十、常见误用

- ❌ 「这个词四级考过 12 次」→ ✅ 「在内置基线 + 已导入的 13 份真题中出现 X 次、覆盖 M 份（内置 13 份），这是有限样本」
- ❌ 用户问 abandon，看到 0 次就编一句「四级真题例句：They abandoned the plan」→ ✅ 如实说「目前内置样本未见真题例句」，只给通用讲解
- ❌ 「内置了所有近几年试卷」→ ✅ 「内置近年真题样本基线（用 sources 看份数与年份），可用 import-dir 补充」
- ❌ 把 `analyze` 的结果当成已入库统计 → `analyze` 不入库，需再 `import` / `import-dir`
- ❌ 例句自行改写得更「通顺」 → 必须保留原句，讲解另起一段
- ❌ 把 `top` 榜单当考纲词频表 → 它只是内置样本 + 已导入语料的频次排序
- ❌ 用 `remove-paper` 删内置真题 → 内置只读，只能删用户导入的
