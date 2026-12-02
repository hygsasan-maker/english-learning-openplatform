# 学习周复盘（模板）

生成周复盘时复制本结构。数据只取自脚本输出，不编造统计：

| 表格位置 | 数据来源命令 | 对应字段 |
| --- | --- | --- |
| 一、数据概览 | `report --days 7` + `show` | `new_words` / `reviews` / `new_mistakes` / `sessions` / `streak`；累计列用 `total_words`、`total_reviews`、`total_sessions` |
| 二、掌握情况 | `report --days 7` + `list --sort lapses --limit 0` | `mastered_words` / `weak_words` / `due_backlog` / `earliest_due` |
| 三、高频错误类别 | `error-stats --days 7` + `mistakes --limit 0` | `tags[].count` / `unreviewed` / `example` |
| 四、可迁移表达 | 从本周精读与批改记录中提炼，不从脚本取数 | — |
| 五、下周计划 | `show` 的 `backlog` / `cap_exceeded` / `daily_review_cap` | — |

复盘本身不算一次练习，不要自动 `session` 打卡；只有用户明确说「打卡」时才执行。

可在「数据概览」补一句语料库规模（取自 `past_papers.py papers` 的 `sample`：内置基线 B 份 + 已导入 I 份、覆盖年份），但不要把它写成词频结论，也不要把内置样本说成「全部历年真题」。

周期：YYYY-MM-DD ~ YYYY-MM-DD

## 一、数据概览

| 指标 | 本周 | 累计 |
| --- | --- | --- |
| 新增生词 |  |  |
| 完成复习 |  |  |
| 新增错题 |  |  |
| 练习次数 |  |  |
| 连续打卡天数 |  |  |

## 二、掌握情况

- 掌握稳定（repetitions >= 3）：列出词，说明间隔已拉长到几天
- 反复遗忘（lapses >= 2）：列出词，标注共同点（词形相近 / 熟词僻义 / 搭配不熟）
- 待复习队列积压：数量与最早到期日

## 三、高频错误类别

| 类别 | 次数 | 代表例句 | 下周针对性动作 |
| --- | --- | --- | --- |

## 四、可迁移表达

本周精读与批改中提炼、值得进写作的表达，3–5 条，附中文与例句。

## 五、下周计划

- 每日新词数（建议按队列积压调整）
- 重点突破的一个语法结构或错误类别
- 一次限时写作或回译练习
