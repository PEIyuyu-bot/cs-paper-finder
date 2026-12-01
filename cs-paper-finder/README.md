# 论文收集配置说明

[查看最新论文](papers/latest.md) · [配置文件](config.json) · [仓库首页](../README.md)

## 当前六个主题

| 主题 | 筛选方式 |
|---|---|
| 人工智能与机器学习 | cs.AI 或 cs.LG 分类 |
| 大模型与网络安全 | 相关分类 + 大模型词组 AND 安全词组 |
| 持续学习 | 相关分类 + continual/lifelong/incremental learning 等 |
| 强化学习 | 相关分类 + reinforcement learning、RLHF、RLVR 等 |
| 深度学习 | 相关分类 + deep learning、神经网络、Transformer、扩散模型等 |
| 代码安全与漏洞检测 | 相关分类 + 代码/软件词组 AND 安全/漏洞/模糊测试等词组 |

主题名称和分类在 topics 中；关键词规则在 topic_keyword_groups 中。分类之间是 OR，不要求同时属于所有分类。

## 如何修改关键词

每个主题的规则是一个或多个关键词组。组内 OR，组间 AND。例如：

~~~json
"大模型与网络安全": [
  ["large language model", "LLM", "LLMs"],
  ["cybersecurity", "network security", "prompt injection", "jailbreak"]
]
~~~

这表示标题或摘要至少出现第一组的一个词，同时至少出现第二组的一个词。两组可以分别命中标题和摘要。不要把它们合成一组，否则就会变成“大模型或网络安全”。

检索后会按完整词/短语再复核，忽略大小写，统一连字符和空白。它是基于词的筛选，并非对论文内容的语义判断，可能误收或漏收。例如“大模型与网络安全”也包括模型自身安全研究。深度学习是跨方向的主题，与人工智能与机器学习会有重叠。

全局 keywords 默认为 []。如填入内容，将对每个主题的检索额外施加全局条件，通常无需修改。

## 数量和时间

- lookback_days：每个主题检索最近 7 天首次提交的论文。
- max_results：每个主题最多读取 100 篇，按首次提交时间倒序。各主题分别查询，之后合并去重。
- retention_days：保存最近 90 天，按首次提交时间计算。
- max_saved_papers：全部主题合计最多保存 2000 篇。
- display_per_topic：每个主题页面展示最新 20 篇，完整记录在 papers/papers.json。

同一篇论文可以属于多个主题，但 JSON 只保存一次。改配置后旧记录也会重新分类；不再匹配任何当前主题的记录会从存档移除，可在 Git 历史查看旧版本。达到每主题上限时会提示，不能保证全量收集。中断超过回看窗口的论文不会自动补齐，较老论文的修订版本也不保证捕获。

## 自动/手动运行

工作流位于仓库根目录 .github/workflows/update.yml，并配置在 cs-paper-finder/ 子目录运行。北京时间每天 07:20 左右执行；GitHub 可能延迟。手动运行：Actions → Collect computer science papers → Run workflow。

本地使用 Python 3.11 或更高版本，在本说明所在目录运行：

~~~bash
python -m unittest discover -s tests -v
python scripts/search_papers.py
~~~

无第三方 Python 依赖，无需 API Key。需要访问 export.arxiv.org。请求之间至少间隔约 3 秒，网络失败会重试；最终失败则工作流报错，保留上次结果。可在 Actions 查看日志后重试。

公开仓库长时间无活动时，GitHub 可能暂停定时运行；可在 Actions 中重新启用。私有仓库 Actions 用量以账号套餐为准。若提交失败，检查工作流内容写入权限、组织策略或分支保护。

来源是 arXiv 的公开元数据；仅保存原文摘要和链接，不下载 PDF，不做 AI 摘要或质量评分。arXiv 包含预印本，收录不代表已通过同行评审。
