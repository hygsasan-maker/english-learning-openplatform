#!/usr/bin/env python3
"""重建内置真题基线语料库 data/corpus.json（随 Skill 包分发、只读）。

内置语料全部来自公开可核查的近年四六级真题原文 / 参考译文，逐篇标注来源 URL。
本脚本是唯一的生成入口：修改 PAPERS 后重跑即可重建，保证切句口径与 import 一致。

诚实性约定（不可放宽）：
- 内置的是「近年真题样本基线」，不是全部历年真题；coverage 明确写出份数与年份范围。
- 翻译题的英文是「中文题面的参考译文」，不是英文原题，kind 字段如实标注。
- 词频只统计内置 + 用户导入的实际文本，禁止据此推断「近十年考过 N 次」。
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
import extract_words as ew  # noqa: E402

OUT = SKILL_DIR / "data" / "corpus.json"
BUILD_DATE = "2026-12-02"

# 每篇：id / year / level / section / title / source(可核查 URL) / kind / paragraphs[]
# paragraphs 为逐字英文原文（仅剥离网页里插入的中文括注与段落编号，词句不改）。
PAPERS = [
    {
        "id": "builtin-CET4-2023-06-阅读-01",
        "year": "2023-06", "level": "CET4", "section": "阅读",
        "title": "四级 第1套 阅读 Section C(1) Passage One：住房危机 (Housing crisis)",
        "source": "https://english-exam.lazynote.cn/cet4/sections/2023-06-1/part3-section-c-1",
        "kind": "真题原文",
        "paragraphs": [
            "The United States is facing a housing crisis: Affordable housing is inadequate, while luxury homes abound, and homelessness remains a persistent problem. Despite this, popular culture and the housing industry market happiness as living with both more space and more amenities. Big houses are advertised as a reward for hard work and diligence, turning housing from a basic necessity into a luxury.",
            "This is reflected in our homes. The average single-family home built in the United States before 1970 was less than 1,500 square feet in size. By 2016, the average size of a new, single-family home was 2,422 square feet. What's more, homes built in the 2000s were more likely than earlier models to have more of all types of spaces: bedrooms, bathrooms, living rooms, dining rooms, recreation rooms and garages.",
            "There are consequences of living big. As middle-class houses have grown larger, two things have happened. First, large houses take time to maintain, so cleaners and other low-wage service workers are required to keep these houses in order. Second, once-public spaces, where people from diverse backgrounds used to come together, have increasingly become privatized, leading to a reduction in the number of public facilities available to all, and a reduced quality of life for many. Take swimming pools. While in 1950, only 2,500 U.S. families owned pools, by 1999 this number was 4 million. At the same time, public municipal pools were often closed, leaving low-income people nowhere to swim.",
            "The trend for bigger housing thus poses ethical questions. Should Americans accept a system in which the middle and upper classes enjoy a luxurious lifestyle, using the low-wage labor of others? Are we willing to accept a system in which an increase in amenities purchased by the affluent means a reduction in amenities for the poor?",
            "I believe neither is acceptable. We must change the way we think: living well does not need to mean having more private spaces; instead, it could mean having more public spaces. A better goal than building bigger houses for some is to create more publicly accessible spaces and amenities for all.",
        ],
    },
    {
        "id": "builtin-CET4-2023-06-阅读-02",
        "year": "2023-06", "level": "CET4", "section": "阅读",
        "title": "四级 第1套 阅读 Section C(1) Passage Two：野心与创业 (Ambition)",
        "source": "https://www.qisuen.cn/app/teacher/reading/readingDetail?id=54691",
        "kind": "真题原文",
        "paragraphs": [
            "Most of us in the entrepreneurial community are blessed—or cursed—with higher-than-average ambition. Ambitious people strongly desire accomplishments and are willing to take more risks and spend more effort to get them.",
            "Overall, this is a positive quality, especially for people trying to build their own businesses. Apparently, if you're more naturally driven to set goals, you are more likely to succeed.",
            "Actually, this isn't always the case. In fact, in some cases, extreme ambition may end up doing more harm than good.",
            "One major side effect of excessive ambition is the tendency to focus too determinedly on one particular vision or end goal. This is problematic because it hinders your ability to adapt to new circumstances, which is vital if you want to be a successful entrepreneur. If a new competitor emerges to threaten your business, you may need to change direction, even if that means straying from your original vision. If you have too much ambition, you'll find this hard, if not impossible.",
            "Few people are successful when they try to build their first brand. Unfortunately, for the most ambitious entrepreneurs, a failure is seen as disastrous, and impossible to recover from.",
            "It's a clear departure from the intended plan toward the intended goal. For people with limited ambition, however, failure is viewed as something closer to reality. Remember, failure is inevitable, and every failure you survive is a learning experience.",
            "Ambitious people tend to be more materialistically successful than their non-ambitious counterparts. However, they're only slightly happier than their less-ambitious counterparts, and tend to live significantly shorter lives. This implies that even though ambitious people are more likely to achieve conventional success, such success means nothing for their health and happiness—and if you don't have health and happiness, what else could possibly matter?",
            "Clearly, some amount of ambition is good for your motivation. Without any ambition, you wouldn't start your own business, set or achieve goals and get far in life. But an excess of ambition can also be dangerous, putting you at risk of burnout, stubbornness and even a shorter life.",
        ],
    },
    {
        "id": "builtin-CET4-2023-06-阅读-03",
        "year": "2023-06", "level": "CET4", "section": "阅读",
        "title": "四级 第2套 阅读 Section C(1) Passage One：超市 (Supermarkets)",
        "source": "https://english-exam.lazynote.cn/cet4/sections/2023-06-2/part3-section-c-1",
        "kind": "真题原文",
        "paragraphs": [
            "Supermarkets have long been suffering as one of the thinnest-margined businesses in existence and one of the least-looked-forward-to places to work or visit. For more than a decade, they have been under attack from e-commerce giants, blamed for making Americans fat, and accused of contributing to climate change.",
            "Supermarkets can technically be defined as giants housing 15,000 to 60,000 different products. The revolutionary idea of a self-service grocery, where people could hunt and gather food from aisles rather than asking a clerk to fetch items from behind a counter, first came about in America. There is some debate about which was the very first, but over the years a consensus has built around King Kullen Supermarket, founded in New York in 1930.",
            "For some 300 years, Americans had fed themselves from small stores and public markets. Shopping for food involved mud, noisy chickens, clouds of flies, nasty smells, bargaining, and getting short-changed. The supermarket imitated the Fordist factory, with its emphasis on efficiency and standardization, and reimagined it as a place to buy food. Supermarkets may not feel cutting-edge now, but they were a revolution in distribution at the time. They were such strange marvels that, on her first official state visit to the United States in 1957, Queen Elizabeth II insisted on an impromptu tour of a suburban-Maryland Giant Food.",
            "The typical supermarket layout has barely changed over the past 90 years. Most stores open with flowers, fruit and vegetables at the front as a breath of freshness to arouse our appetite. Meanwhile, they keep the milk, eggs, and other daily basics all the way back so you'll travel through as much of the store as possible, and be tempted along the way.",
            "In the early days, as the supermarket multiplied, so did our suspicion of it. We have long feared that this revolution in distribution uses corporate black magic on our appetite. The book The Hidden Persuaders, published in 1957, warned that supermarkets were putting women in a hypnoidal trance, causing them to wander aisles bumping into boxes and picking things off shelves at random.",
        ],
    },
    {
        "id": "builtin-CET4-2023-06-阅读-04",
        "year": "2023-06", "level": "CET4", "section": "阅读",
        "title": "四级 第3套 阅读 Section C(1) Passage One：团队建设 (Team-building)",
        "source": "https://english-exam.lazynote.cn/cet4/sections/2023-06-3/part3-section-c-1",
        "kind": "真题原文",
        "paragraphs": [
            "Team-building exercises have become popular for managers trying to increase organisational and team harmony and productivity. Unfortunately many employees resent compulsory bonding and often regard these exercises as a nuisance.",
            "A paper published this week by University of Sydney researchers in Social Networks has reported participants' feelings about team-building interventions, revealing ethical implications in forcing employees to take part.",
            "Many people see team-building activities as a waste of time, so we decided to look in more depth at what's behind this, said the paper's lead researcher, Dr. Peter Matous.",
            "Teams are formed, combined and restructured. Staff are relocated and office spaces redesigned. All this is done with the aim of improving workplace efficiency, collaboration and cohesion. But does any of this work? said Dr. Matous.",
            "The study found that team-building exercises which focused on the sharing of and intervening into personal attitudes and relationships between team members were considered too heavy-handed and intrusive, although the researchers say some degree of openness and vulnerability is often necessary to make deep, effective connections with colleagues.",
            "Some participants were against team-building exercises because they were implicitly compulsory. They didn't welcome management's interest in their lives beyond their direct work performance, said Matous. Many people don't want to be forced into having fun or making friends, especially not on top of their busy jobs. They feel management is being too nosy or trying to control their lives too much.",
            "In this study the researchers recommended a self-disclosure approach where participants were guided through a series of questions that allowed them to increasingly disclose personal information and values. The method is well-tested and has been shown to increase interpersonal closeness. However, to be successful it must be voluntary.",
            "The researchers said there are numerous schools of thought that propose differing psychological methods for strengthening relationships. With caution, many relational methods to improve teams and organisations can be borrowed from other fields. The question is how to apply them effectively to strengthen an entire collective, which is more than just the sum of individual relationships, said Dr. Matous.",
        ],
    },
    {
        "id": "builtin-CET4-2023-06-阅读-05",
        "year": "2023-06", "level": "CET4", "section": "阅读",
        "title": "四级 第3套 阅读 Section C(2) Passage Two：洛杉矶无家可归者 (LA homelessness)",
        "source": "https://english-exam.lazynote.cn/cet4/sections/2023-06-3/part3-section-c-2",
        "kind": "真题原文",
        "paragraphs": [
            "There are close to 58,000 homeless people in Los Angeles county. That's a shocking and tragic number for a region that's home to some of the richest people in the world. At last, the problem became so acute—and so visible—that Los Angeles took extraordinary action. The citizens of this county voted in November 2016 and again in March 2017 to raise their own taxes. The purpose of such action is to fund an enormous multibillion-dollar, 10-year program of housing and social services for the homeless.",
            "As a result, Los Angeles now has its best chance in decades to combat homelessness. This is an opportunity that surely all can agree must not be wasted. It is neither desirable nor morally acceptable nor practical for this county to tolerate the signs of deprivation more commonly associated with the slums of Rio de Janiero.",
            "How did we get here? For as long as there are homeless people, there is a tendency to blame the victims themselves for their condition—to see their failure to thrive as an issue of character, of moral weakness, of laziness. But contrary to popular belief, the homeless in Los Angeles are not mostly mentally ill or drug addicted or frightening, although a sizable minority meet some of those descriptions. Today, a greater and greater proportion of people living on the streets are there because of bad luck or a series of mistakes, or because the economy forgot them—they lost a job or were evicted or fled an abusive marriage just as the housing market was growing increasingly unforgiving.",
            "The challenges are enormous, even if everyone is pulling in the same direction. That reality was driven home this month by a new Los Angeles Homeless Services Authority report showing that the county's homeless population is growing faster than the supply of new housing.",
            "In the world's richest nation, homelessness on this scale should be shameful and shocking. But most Los Angeles residents are no longer either shocked or shamed. Increasingly, we are uncomfortable, annoyed, disgusted, scared or unaware. Compassion is being replaced by resignation.",
        ],
    },
    {
        "id": "builtin-CET6-2022-12-阅读-01",
        "year": "2022-12", "level": "CET6", "section": "阅读",
        "title": "六级 第1套 仔细阅读：自我价值与工作 (Work-related self-esteem)",
        "source": "http://mp.weixin.qq.com/s?__biz=Mzg2NTg3OTU0Ng==&mid=2247485821&idx=1&sn=d2d6ac5c59df865498f68aacd171091f",
        "kind": "真题原文",
        "paragraphs": [
            "Many people associate their self-worth with their work. The more successful their career, the better they feel about themselves. Work-related self-esteem is therefore a worthy ideal to pursue with vigor, right?",
            "Well, not always. According to recent research, in which psychologists interviewed 370 full-time workers over a period of three weeks, the reality is a little more complicated. And it involves negative as well as positive consequences.",
            "It's natural to be drawn towards pleasure and to step away from pain. In the workplace, if that pleasure comes from a triumph which swells our self-respect, people will try to repeat the accomplishment. But repeating that accomplishment is often not realistic, which can lead to severe negative emotional consequences when it doesn't reoccur.",
            "This form of motivation is widely regarded as a negative type of motivation. It can hinder other more positive motivation types, such as completing a task purely because it's fulfilling or enjoyable. What consumes the employee instead is a pressing need to feel mighty and sure of themselves.",
            "They then take on only tasks and objectives which serve that ego-driven need. As a result, to avoid feelings of shame and worthlessness associated with failure, they extend themselves to such a degree that there's a subsequent adverse effect on their well-being.",
            "This internal pressure to succeed at all costs demands a lot of effort. It depletes their energy, culminating in disproportionate levels of damaging sentiment. Those negative emotions mount into heightened anxiety, impacting their ability to make the most of their personal life.",
            "Their desire to avoid feeling inferior ends up making them feel inferior when it comes to their diminished capacity for friendship and leisure. They end up dissatisfied both at work and outside of it. But thankfully, for those people compelled almost entirely by this specific form of motivation, the news isn't all bad, or bad at all.",
            "The study also discovered several positive outcomes that can actually outweigh the harmful ones. Though these types of employees are motivated by the desire to avoid negative consequences, they are also motivated by the excitement of pursuing emotional rewards. This excitement makes pursuing goals enjoyable and stimulates pleasure and pride that would result from success.",
            "An effect of the positive motivation is that it neutralizes the existence of negative motivation. Sure, it affects people's personal lives to what could be deemed an unhealthy extent, because leisure activities are often seen as a part of life that must be sacrificed to manage work and family demands. However, the way people feel about their work has less to do with whether they're motivated by the preservation of self-esteem but more with the fact that they're simply motivated.",
        ],
    },
    {
        "id": "builtin-CET6-2022-12-写作-01",
        "year": "2022-12", "level": "CET6", "section": "写作",
        "title": "六级 第3套 写作题：团队精神 (Team spirit) 题干",
        "source": "https://www.cettong.cn/library/cet6/2022_12_3/test.pdf",
        "kind": "真题题干（仅作文开头句，篇幅很短）",
        "paragraphs": [
            "Today increasing importance is being attached to cultivating college students' team spirit.",
        ],
    },
    {
        "id": "builtin-CET4-2023-06-翻译-01",
        "year": "2023-06", "level": "CET4", "section": "翻译",
        "title": "四级 翻译：义务教育 (Compulsory education)",
        "source": "https://cet4-6.xdf.cn/202306/13359966.html",
        "kind": "真题参考译文（中文题面的机构参考英译，非英文原题）",
        "paragraphs": [
            "The Chinese government has been emphasizing compulsory education all the time, making it available to each and every child. Since Law of Compulsory Education came into force in 1986, the authorities have made relentless efforts to achieve the goal of compulsory education for all. Nowadays, the Chinese children start school at 6 and receive 9-year compulsory education from the primary school to the junior middle school. In the autumn of 2008, free compulsory education took effect. With the implementation of a series of educational reforms, the quality of China's compulsory education has been considerably improved.",
        ],
    },
    {
        "id": "builtin-CET4-2023-06-翻译-02",
        "year": "2023-06", "level": "CET4", "section": "翻译",
        "title": "四级 翻译：终身教育与继续教育 (Life-long / continuing education)",
        "source": "https://cet4-6.xdf.cn/202306/13359974.html",
        "kind": "真题参考译文（中文题面的机构参考英译，非英文原题）",
        "paragraphs": [
            "The Chinese government attaches progressively more importance to life-long education. Developing continuing education is an effective way to build life-long education. With advanced ideas and abundant teaching resources, high technology as the basis of talent cultivation should be regarded as main body of adult education. In recent years, many colleges and universities have found a new developmental way of continuing education that is suitable to China's national conditions by meeting social needs and communicating with employers, so as to ensure continuing education a greater role in the national strategy.",
        ],
    },
    {
        "id": "builtin-CET4-2023-06-翻译-03",
        "year": "2023-06", "level": "CET4", "section": "翻译",
        "title": "四级 翻译：高等教育 (Higher education)",
        "source": "https://m.koolearn.com/cet4/20250422/919744.html",
        "kind": "真题参考译文（中文题面的机构参考英译，非英文原题）",
        "paragraphs": [
            "For more than 40 years since the reform and opening up policy was adopted, the Chinese government has attached more and more importance to higher education, which has entered a stage of steady development. The total number of university students has reached nearly 47 million, ranking first in the world. With the rapid development of China's economy and the continuous improvement of Chinese people's living standards, an increasing number of people are eager to receive higher education. The number of universities and disciplines in China have been on the increase, the number of enrollments is rising year by year, and the teaching quality is improving, creating opportunities for more young people to receive higher education.",
        ],
    },
    {
        "id": "builtin-CET4-2022-12-翻译-01",
        "year": "2022-12", "level": "CET4", "section": "翻译",
        "title": "四级 翻译：一年之计在于春 (A good start in spring)",
        "source": "https://www.163.com/dy/article/IM5P19GA0530SFP3.html",
        "kind": "真题参考译文（中文题面的机构参考英译，非英文原题）",
        "paragraphs": [
            "It is often said that a good start in spring determines what you achieve in the year. Farmers begin to plant seeds at this time to lay the foundation for a year of plenty.",
        ],
    },
    {
        "id": "builtin-CET4-2022-06-翻译-01",
        "year": "2022-06", "level": "CET4", "section": "翻译",
        "title": "四级 翻译：拔苗助长 (Pulling up seedlings)",
        "source": "https://www.163.com/dy/article/IM5P19GA0530SFP3.html",
        "kind": "真题参考译文（中文题面的机构参考英译，非英文原题）",
        "paragraphs": [
            "Long long ago, a farmer, who was dissatisfied with the slow growth of the seedlings he had planted, went to the field to pull them up a bit one by one. The story tells us that timely remedy of a problem can prevent further losses.",
        ],
    },
    {
        "id": "builtin-CET4-2023-03-翻译-01",
        "year": "2023-03", "level": "CET4", "section": "翻译",
        "title": "四级 翻译：自驾游 (Self-driving travel)",
        "source": "https://www.163.com/dy/article/IM5P19GA0530SFP3.html",
        "kind": "真题参考译文（中文题面的机构参考英译，非英文原题）",
        "paragraphs": [
            "With the improvement of living standards, more people begin to follow the trend of self-driving travel.",
        ],
    },
]


def build() -> dict:
    papers = []
    for p in PAPERS:
        text = " ".join(p["paragraphs"])
        sentences = [s for s in ew.split_sentences(text) if s]
        papers.append({
            "id": p["id"],
            "year": p["year"],
            "level": p["level"],
            "section": p["section"],
            "title": p["title"],
            "source": p["source"],
            "kind": p["kind"],
            "origin": "builtin",
            "imported_at": BUILD_DATE,
            "sentences": sentences,
        })
    years = sorted({p["year"] for p in papers})
    corpus = {
        "version": 1,
        "builtin": True,
        "generated_at": BUILD_DATE,
        "papers": papers,
        "coverage": {
            "papers": len(papers),
            "sentences": sum(len(p["sentences"]) for p in papers),
            "years": years,
            "levels": sorted({p["level"] for p in papers}),
            "sections": sorted({p["section"] for p in papers}),
            "note": (
                "内置近年真题样本基线：均为公开可核查的真题原文或参考译文，逐篇带 source URL。"
                "这只是有限样本，不是全部历年真题；词频只反映内置语料 + 用户导入语料的实际文本，"
                "不得据此推断『近十年考过 N 次』。翻译题为参考译文而非英文原题，已在 kind 标注。"
            ),
        },
    }
    return corpus


def main() -> None:
    corpus = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(corpus, ensure_ascii=False, indent=2), encoding="utf-8")
    c = corpus["coverage"]
    print(json.dumps({
        "ok": True,
        "output": str(OUT),
        "papers": c["papers"],
        "sentences": c["sentences"],
        "years": c["years"],
        "levels": c["levels"],
        "sections": c["sections"],
        "note": c["note"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
