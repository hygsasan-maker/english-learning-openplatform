# 选词与单词卡规范

适用水平：大学英语四六级 / 考研英语。本文件规定「推什么词、怎么讲」，不存放完整词库——完整词库由模型按规则生成，避免词表过期或体积过大。

## 分级

| 层级 | 说明 | 典型来源 |
| --- | --- | --- |
| CET4 基础 | 高频通用词，须能拼写与造句 | 四级真题阅读与听力 |
| CET6 进阶 | 抽象名词、动词搭配、议论文高频词 | 六级真题仔细阅读 |
| 考研核心 | 熟词僻义、一词多义、学术阅读词 | 考研英语一/二阅读与翻译 |
| 考研学术 | 学科类、态度类、逻辑关系词 | 外刊改写段落 |

默认从用户 `progress.json` 的 `profile.level` 读取；未设置时按 CET6 与考研核心之间取词。

## 选词优先级

1. **到期复习词**（永远优先于新词）
2. **真题高频但用户尚未收录的词**：用 `past_papers.py top --exclude-known --min-count 3` 取候选，按 `occurrences` 与 `papers`（覆盖份数）排序让用户挑；内置真题基线开箱即用，无需先导入。只有样本 >= 3 份真题时才当「高频」下结论，口径见 `references/past-papers.md`
3. 熟词僻义（考研最易失分）
4. 同一词族的派生词（一次只推一个，其余列为拓展）
5. 学术阅读态度词与逻辑连接词
6. 词根词缀可批量扩展的词

避开的词：过于生僻的 GRE 词、专有名词、缩写、只在特定行业使用的术语、用户已标 `reviewed` 且掌握良好的词。

## 数量控制

- 每次新词数读取 `profile.daily_new_words`，默认 10，上限 15。
- 到期词数超过 `profile.daily_review_cap`（默认 30）时，`due` 会返回 `total_due` / `backlog` / `notice`，只取最早到期的 cap 个并提示队列积压；不要跳过最早到期词去挑简单的。
- 一次会话只做「复习 + 补新词」，不做词汇量测试。

## 真题词频口径（内置基线 + 主动提供）

「真题高频」有确切含义，不能凭印象说：

- Skill **内置近年真题语料基线**，开箱即用。用户问到任何具体单词时，默认先运行 `past_papers.py lookup <word>`，主动附上真题词频、真题原句与跨卷对比；不需要用户先导入真题。
- 词频只来自 `scripts/past_papers.py` 对**内置基线 + 用户导入语料**的统计，输出 `occurrences`（总次数）与 `papers`（覆盖份数）。
- 统计按完整词族匹配（`abandon` + `abandoned` + `abandons`），并给出 `matched_forms` 供核对，不做词干还原。
- 引用时必须带样本量：「在内置基线 + 已导入的 N 份真题中出现 X 次、覆盖 M 份（内置 B 份）」。禁止说「四级考过 X 次」「近十年出现 X 次」，也禁止把内置样本说成「全部历年真题」。
- **样本查不到某词时如实说「目前内置样本未见真题例句」**，只给通用讲解，绝不补一句假真题例句。
- 样本只有 1–2 份时不下高频结论；不同级别 / 年份用 `--level` / `--year` 分开看，不要混算。
- 想确认某个词的历年分布，用 `lookup <word>` / `freq <word>` 看 `distribution.by_year` / `by_level` / `by_section`；想补更多年份，用 `import-dir` 一次性灌入整套试卷。

## 熟词僻义清单（考研高频，优先讲解）

| 词 | 常见义 | 僻义 |
| --- | --- | --- |
| address | 地址 | v. 处理、论述；n. 演讲 |
| appreciate | 欣赏 | v. 意识到；增值 |
| bear | 熊 | v. 承受、容忍；生育 |
| book | 书 | v. 预订 |
| champion | 冠军 | v. 捍卫、倡导 |
| check | 检查 | v. 抑制、遏制 |
| company | 公司 | n. 陪伴；v. 伴随 |
| economy | 经济 | n. 节约、节省 |
| even | 甚至 | adj. 平坦的、均等的 |
| exploit | 剥削 | v. 开发利用；n. 功绩 |
| fine | 好的 | n./v. 罚款；adj. 细微的 |
| game | 游戏 | n. 猎物；adj. 有胆量的 |
| minute | 分钟 | adj. 微小的、极详细的 |
| observe | 观察 | v. 遵守；评论、说 |
| odd | 奇怪的 | adj. 奇数的；临时的；n. 几率（odds） |
| pool | 水池 | v. 集中、共用；n. 人才库 |
| sound | 声音 | adj. 健全的、合理的 |
| spell | 拼写 | n. 一段时间；v. 意味着 |
| stamp | 邮票 | v. 跺脚；n. 印记 |
| state | 州、状态 | v. 陈述、声明 |
| stomach | 胃 | v. 忍受、容忍 |
| subject | 科目 | v. 使遭受；adj. 受制于的 |
| temper | 脾气 | v. 缓和、调和 |
| tide | 潮汐 | v. 度过（tide over） |

## 高频词根词缀

| 词根 | 含义 | 例词 |
| --- | --- | --- |
| spect / spic | 看 | inspect, perspective, conspicuous |
| dict | 说 | indicate, contradict, dictate |
| duct / duc | 引导 | conduct, deduce, induce |
| port | 搬运 | export, portable, rapport |
| ject | 投掷 | reject, inject, subjective |
| tract | 拉 | extract, contract, distract |
| vert / vers | 转 | convert, diverse, reverse |
| cred | 相信 | credible, credential, incredible |
| fer | 带 | transfer, infer, confer |
| mit / miss | 送 | submit, emit, dismiss |
| pos / pon | 放 | compose, postpone, expose |
| scrib / script | 写 | describe, prescribe, manuscript |
| struct | 建造 | construct, infrastructure, obstruct |
| tain / ten | 持有 | maintain, retain, sustain |
| ven / vent | 来 | intervene, convention, venture |

前缀：`un-` `in-/im-` `dis-` `re-` `pre-` `con-/com-` `sub-` `trans-` `inter-` `over-` `mis-` `anti-` `de-` `ex-`
后缀：`-tion/-sion` `-ment` `-ness` `-ity` `-able/-ible` `-ous` `-ive` `-ize/-ise` `-ate` `-ify`

用词根词缀扩展时，只给 3 个同根词，不铺开成整张词表。

## 单词卡五字段规范

1. **词 + 音标**：音标注英式或美式之一，保持全库一致；不确定时写「待确认」。
2. **释义**：只给一个核心义项，标注层级（CET4 / CET6 / 考研）。中文释义后附词性。
3. **例句**：不超过 18 词，目标词用 `*...*` 包裹；优先取自用户原文或内置真题语境，不自造复杂背景。真题例句用 `past_papers.py lookup <word>` / `examples <word>` 取原句（含 `highlighted`、`source`、`source_url`），确认后用 `progress.py add <word> --example "<原句>"` 回填；**原句一字不改**，出处可括注在句末（如 `2023-06 CET4 阅读`）。样本未命中时不要编真题例句。
4. **拓展义**：熟词僻义或同根词，最多 2 条，没有则省略该栏。
5. **下次复习**：由 `progress.py review` 计算后填入，不手算日期。

## 自测提问方式

- 首次见面：给例句挖空，让用户猜词义。
- 复习：给中文释义让用户说英文词，或给词让用户回忆释义。
- 不直接把答案放在提问同一行；等用户作答后再揭晓并给 grade。
