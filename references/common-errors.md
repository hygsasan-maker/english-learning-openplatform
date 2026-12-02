# 中式英语高频错误清单

批改时按类别检索，配合 `writing-rubric.md` 使用。`--tag` 值统一取「类别」列的名称。

| 类别 | 典型错误 | 修改后 | 原因 |
| --- | --- | --- | --- |
| 冠词 | I am student. | I am a student. | 单数可数名词前须有限定词 |
| 冠词 | The society should protect environment. | Society should protect the environment. | 泛指 society 不加 the；environment 特指须加 the |
| 名词单复数 | Many people has different opinion. | Many people have different opinions. | 主谓一致 + 可数名词复数 |
| 主谓一致 | The number of students are increasing. | The number of students is increasing. | the number of 作主语视为单数 |
| 主谓一致 | One of the reasons are... | One of the reasons is... | 主语是 one，不是 reasons |
| 时态 | Last year the government launch a policy. | ...launched a policy. | 明确过去时间用一般过去时 |
| 时态 | I have seen him yesterday. | I saw him yesterday. | 现在完成时不与明确过去时间连用 |
| 非谓语 | There are many people take part in it. | There are many people taking part in it. | 一个句子不能有两个限定谓语 |
| 非谓语 | When facing with difficulties... | When faced with difficulties... / When facing difficulties... | face 及物与被动形式混用 |
| 介词搭配 | discuss about the problem | discuss the problem | discuss 是及物动词 |
| 介词搭配 | depend on / rely on 误作 depend of | depend on | 固定搭配不可直译 |
| 介词搭配 | in the campus | on campus | 固定表达 |
| 逗号拼接 | It was late, we went home. | It was late, so we went home. / ...; we went home. | 逗号不能连接两个独立分句 |
| 连词 | Although it rained, but we went. | Although it rained, we went. | 让步状语从句不与 but 连用 |
| 连词 | Because of he was ill... | Because he was ill... | because of 后接名词性成分 |
| 代词指代 | The policy is good, it should be carried out. | The policy is good and should be carried out. | it 指代模糊，宜合并 |
| 代词指代 | Everyone should do their best. | Everyone should do his or her best. / ...their best（可接受但需一致） | 正式文体保持数的一致 |
| 比较级 | more better / more easier | better / easier | 双重比较 |
| 比较对象 | The population of China is larger than America. | ...than that of America. | 比较对象须对等 |
| 语序 | I very like it. | I like it very much. | very 不修饰动词 |
| 语序 | Only by this way we can... | Only in this way can we... | 倒装 + 固定搭配 |
| 冗余 | In my personal opinion, I think... | In my opinion, ... / I think... | 语义重复 |
| 冗余 | make a decision to do = decide to do（视文体） | decide to do | 动词名词化堆砌 |
| 中式搭配 | learn knowledge | acquire / gain knowledge | knowledge 不与 learn 搭配 |
| 中式搭配 | improve my English level | improve my English | level 冗余 |
| 中式搭配 | pay attention on | pay attention to | 搭配错误 |
| 中式搭配 | with the development of society（滥用） | 视语境替换为具体主语 | 空泛模板句，考研作文易扣分 |
| 中式搭配 | As we all know that... | As we all know, ... / It is well known that... | as 从句与 that 从句混用 |
| 可数不可数 | many informations / advices | much information / advice | 不可数名词 |
| 可数不可数 | a great number of money | a great deal of money | 修饰语与名词数不一致 |
| 被动语态 | The problem is happened. | The problem occurs / happened. | happen 无被动 |
| 被动语态 | The book is belonged to me. | The book belongs to me. | belong 无被动 |
| 虚拟语气 | If I am you, I will... | If I were you, I would... | 与现在事实相反 |
| there be | There has a problem. | There is a problem. | there be 结构固定 |
| 否定 | I don't think he is not right. | I think he is wrong. | 双重否定造成歧义 |
| 平行结构 | I like reading, to swim and music. | I like reading, swimming and music. | 并列成分形式须一致 |

## 使用方式

- 批改时先按类别扫描全文，再逐句填四栏表；同类错误合并成一条建议。
- 归纳用户高频错误时，先用 `progress.py error-stats --days 30` 按类别聚合，优先处理 `count` 最高的两类；需要看具体例句再用 `mistakes --tag <类别> --limit 0`。
- 清单未覆盖的错误，按实际语法规则说明，不要强行归入某一类。
