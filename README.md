# 计算机论文自动收集

每天从 arXiv 收集计算机论文，按方向分类、去重，并保存标题、作者、英文摘要和原文/PDF 链接。

## 常用入口

- **[查看最新论文](cs-paper-finder/papers/latest.md)**
- [修改方向和关键词](cs-paper-finder/config.json)
- [查看运行状态或手动收集](../../actions/workflows/update.yml)
- [完整 JSON 数据](cs-paper-finder/papers/papers.json)
- [配置说明](cs-paper-finder/README.md)

## 自动运行

计划于北京时间每天 **07:20** 左右执行，GitHub 排队可能延迟。首次使用可在 Actions 中打开 **Collect computer science papers**，点击 **Run workflow**。

默认覆盖 AI 与机器学习、自然语言处理、计算机视觉、系统与网络、信息安全、软件工程。每次搜索最近 7 天，最多读取最新 100 篇；匹配更多时页面会提示截断。保留最近 90 天、最多 2000 篇，每个方向展示最新 20 篇。

编辑配置中的 topics 可以调整分类；keywords 为 [] 时不限制关键词，也可设置为 ["large language model", "AI agent"]。提交配置后，下次运行会使用新设置。

## 目录说明

工作流位于仓库根目录的 .github/workflows/update.yml；程序、配置和论文数据位于 cs-paper-finder/ 子目录。工作流已适配该目录结构。本地运行时先进入 cs-paper-finder 目录。

仅收集公开元数据，不下载 PDF，无需 API Key。arXiv 包含预印本，收录不代表已通过同行评审；本工具不保证全量覆盖。
