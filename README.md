# 计算机论文自动收集

每天从 arXiv 收集感兴趣的论文，按主题分类、去重，并保存标题、作者、英文摘要和原文/PDF 链接。

**[查看最新论文](cs-paper-finder/papers/latest.md)** · [修改配置](cs-paper-finder/config.json) · [运行状态/手动收集](https://github.com/PEIyuyu-bot/cs-paper-finder/actions/workflows/update.yml)

## 六个主题

1. 人工智能与机器学习
2. 大模型与网络安全
3. 持续学习
4. 强化学习
5. 深度学习
6. 代码安全与漏洞检测

人工智能与机器学习按 arXiv 分类收集，其余主题结合分类与标题/摘要关键词筛选。大模型与网络安全必须同时匹配大模型词组和安全词组；代码安全与漏洞检测必须同时匹配代码/软件词组和安全/漏洞词组。关键词是检索线索，仍可能有误收或漏收。

## 自动运行与数量

北京时间每天 **07:20** 左右运行（GitHub 排队可能延迟），电脑关机也能运行。手动更新：Actions → Collect computer science papers → Run workflow。

每个主题独立检索最近 7 天，分别最多读取最新 100 篇，再合并去重。页面显示各主题的检索数、读取数和关键词复核数，超出上限会提示。保存最近 90 天、总计最多 2000 篇；每个主题展示最新 20 篇，跨主题论文可重复展示，JSON 记录只保存一次。

## 调整关键词

编辑配置中的 topics 调整分类；topic_keyword_groups 设置每个主题的词组。**组内 OR，组间 AND**：每组至少命中一个词，每一组都必须满足。

全局 keywords 当前为 []，不再给所有主题施加大模型/安全限制。不要把所有主题的关键词混放进全局 keywords，否则会影响持续学习、强化学习等主题的检索。

配置提交后下次运行生效。已保存的论文会按新规则重新分类，不再属于任何保留主题的记录会从当前存档移除，历史版本可在 Git 提交记录中查看。

[详细配置说明](cs-paper-finder/README.md) · [完整 JSON 数据](cs-paper-finder/papers/papers.json)

## 目录与来源

根目录 .github/workflows/update.yml 是自动运行入口；程序、配置、测试和论文数据位于 cs-paper-finder/ 子目录。

仅收集公开元数据，不下载 PDF，无需 API Key。arXiv 包含预印本，收录不代表已通过同行评审；本工具不保证全量覆盖。
