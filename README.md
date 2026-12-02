# 英语学习助手 · 四六级考研真题

这是一个面向 CET-4、CET-6 和考研英语学习的有状态 AI 助手技能包。它把词汇复习、精读、写作反馈和真题语料查询放在同一套流程里；不只是一次性的问答提示词。

## 功能

- **词汇与间隔复习**：管理生词、到期复习和学习打卡；按评分更新复习间隔（SM-2 风格）。
- **精读辅助**：从英文文本中提取候选生词、熟词僻义和长难句，供学习者确认后进一步学习。
- **写作与错题复盘**：按写作量表给反馈，记录常见错误并生成周期统计。
- **真题语料查询**：查询词频、原句、来源和跨卷对照；支持导入单篇或整目录的用户语料。
- **学习数据导出**：以 CSV 导出词卡，可用于 Anki 等工具。

## 项目结构

```text
.
├── SKILL.md                    # 助手的行为规则、工作流程和输出模板
├── assets/                     # 分析/复盘模板与示例词卡
├── data/
│   ├── corpus.json             # 随包提供的只读真题样本语料
│   └── progress.json           # 空白进度模板，不是实际学习记录
├── references/                 # 语法、词汇、真题、写作等参考资料
└── scripts/
    ├── progress.py             # 生词、复习、错题、报告和导出
    ├── extract_words.py        # 候选词与长难句提取
    ├── past_papers.py          # 真题语料查询、导入与分析
    └── build_builtin.py        # 重建内置语料文件
```

## 使用方式

这不是独立的 Web 应用。要使用完整的对话工作流，需要在支持 `SKILL.md` 技能说明并允许调用 Python 脚本的 AI 助手平台中加载此目录。各平台的安装/导入步骤不同，请按所用平台的技能安装方式操作。

脚本本身只依赖 Python 标准库，不需要额外安装 Python 包。也可以从仓库根目录直接运行脚本；命令以 JSON 写到标准输出：

```bash
# 查看学习进度概览
python3 scripts/progress.py show

# 查看今日到期词
python3 scripts/progress.py due

# 查询 education 在当前真题语料中的词频、例句与跨卷对照
python3 scripts/past_papers.py lookup education

# 查看内置语料的覆盖范围和逐篇来源
python3 scripts/past_papers.py sources

# 提取一段文本中的候选词和长难句
python3 scripts/extract_words.py --text "Although the results were promising, further research is needed." --known auto

# 生成近 7 天的学习统计
python3 scripts/progress.py report --days 7

# 将词卡导出到仓库之外，避免把个人导出文件加进 Git
python3 scripts/progress.py export --out "$HOME/word-cards.csv"
```

完整参数与数据字段见 [`references/scripts.md`](references/scripts.md)。技能的使用规则与安全约束见 [`SKILL.md`](SKILL.md)。

## 数据位置与边界

- `data/progress.json` 是空模板，不包含实际学习进度。运行脚本产生的真实进度与技能代码分开保存：可用 `--progress <path>` 或 `ENGLISH_LEARNING_PROGRESS` 指定位置；默认位置为 `~/.workbuddy/english-learning/progress.json`，技能目录中的模板仅作最后回退。
- 内置真题语料是只读样本；用户导入的语料单独保存，可通过 `--corpus <path>` 或 `ENGLISH_LEARNING_CORPUS` 指定。查询会合并内置样本与用户导入语料。
- 当前内置基线包含 **13 篇、140 个句子**，覆盖 2022 年 6 月、2022 年 12 月、2023 年 3 月和 2023 年 6 月，级别为 CET-4/CET-6，题型包括阅读、翻译和写作。部分翻译项是参考译文，不是英文原题；记录中带有来源 URL 和类型标记。
- 词频只代表当前实际纳入的样本及用户额外导入的文本，不代表完整历年真题统计。报告词频时应同时说明样本量；样本中查不到时不要补造例句或次数。

## 隐私与使用提示

个人进度和导入语料可能包含学习者自己的内容。运行工具时应把它们保存在本地的独立数据目录，不要把真实进度文件或私人语料提交到仓库。仓库中的 `data/progress.json` 仅为空模板。

内置语料逐篇保留来源链接，但来源标注不等于获得再分发授权。当前仓库没有附带 `LICENSE`；第三方真题文本的使用和再分发条件应以各来源要求为准。未经作者许可，也不要假定本仓库的代码、文档或资料已按某种开源许可证授权。
