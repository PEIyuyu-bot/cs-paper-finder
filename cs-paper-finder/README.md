# 计算机论文自动收集

每天从 arXiv 收集计算机领域的新论文，生成标题、作者、英文摘要和原文/PDF 链接。无需 API Key，无第三方 Python 依赖。

**[查看最新论文](papers/latest.md)** · [调整收集范围](config.json)

## 5 分钟部署到 GitHub

1. 在 GitHub 右上角点击 **+ → New repository**，名称填 `cs-paper-finder`，勾选 **Add a README file**，创建仓库。
2. 解压模板，进入其中的 `cs-paper-finder` 文件夹。选择 **Add file → Upload files**，把里面的文件和文件夹上传到仓库根目录并提交。应直接看到 `config.json`、`scripts/`、`.github/`，不要多套一层 `cs-paper-finder/`。
3. 确认 `.github/workflows/update.yml` 已上传。Windows 若看不到 `.github`，请在资源管理器开启显示隐藏项目。浏览器未上传隐藏目录时，可用 **Add file → Create new file**，输入 `.github/workflows/update.yml`，粘贴模板对应文件的内容并提交。
4. 打开仓库 **Actions → Collect computer science papers → Run workflow → Run workflow**，先手动运行一次。若出现启用 Actions 的提示，先启用。
5. 看到绿色勾号后，回到首页点击 **查看最新论文**。后续计划在北京时间每天 **07:20** 左右运行，GitHub 排队可能延迟。

定时工作流只在默认分支执行，请把这些文件放到默认分支。若自动提交出现权限错误，检查 **Settings → Actions → General → Workflow permissions** 是否允许 **Read and write permissions**；组织策略或分支保护也可能限制直接推送。

公开仓库长时间无活动时，GitHub 可能暂停定时工作流；可在 Actions 中重新启用。私有仓库 Actions 用量以账号套餐为准。

## 默认范围

| 方向 | arXiv 分类 |
|---|---|
| 人工智能与机器学习 | cs.AI、cs.LG |
| 自然语言处理 | cs.CL |
| 计算机视觉 | cs.CV |
| 系统与网络 | cs.DC、cs.OS、cs.NI |
| 信息安全 | cs.CR |
| 软件工程 | cs.SE |

这是入门配置，并未覆盖全部计算机子领域。可添加 `cs.DB`（数据库）、`cs.DS`（数据结构与算法）、`cs.HC`（人机交互）、`cs.RO`（机器人）等。

## 调整收集条件

编辑 `config.json` 后提交即可，无需修改代码。JSON 不支持注释，最后一项后面不要加逗号。

- `topics`：方向名称及对应 arXiv 分类，删除不关注的方向即可。跨领域论文可以同时出现在多个方向下，JSON 存档按 arXiv ID 去重。
- `keywords`：默认 `[]` 表示不限制关键词。例如改成 `["large language model", "AI agent"]`，表示在所选分类内，标题或摘要至少匹配一个短语。使用英文，无需额外添加引号字符。
- `lookback_days`：每次搜索最近多少天首次提交的论文，默认 7 天，便于短期中断后补收。
- `max_results`：每次最多读取的论文数，默认 100，上限 2000。按首次提交时间取最新结果，不是相关性排名。
- `retention_days`：按论文首次提交时间保留最近 90 天的记录。
- `max_saved_papers`：存档最多保留 2000 篇。
- `display_per_topic`：每个方向展示最新 20 篇，完整保留记录见 `papers/papers.json`。

**宽泛分类可能每天超过 100 篇，默认配置不能保证全量收集。** 页面会提示匹配总数及截断情况。建议先删除不关注的方向，再添加关键词；需要更多结果时提高 `max_results`。中断超过回看窗口的论文不会自动补齐。修改方向或关键词后，已有存档仍保留至过期；如需立即重建，把 `papers/papers.json` 改为 `[]` 再手动运行。

## 本地运行（可选）

安装 Python 3.11 或更高版本，在仓库目录打开终端：

```bash
python -m unittest discover -s tests -v
python scripts/search_papers.py
```

运行时需要访问 `https://export.arxiv.org`。网络失败会重试；最终失败则工作流报错，保留上次结果。可到 Actions 查看日志并重新运行。

## 阅读与使用

- 数据来自 arXiv，包含预印本，收录不代表经过同行评审，也不能保证覆盖所有会议与期刊。
- 仅收集公开元数据，不下载 PDF。摘要保留原文，不进行 AI 摘要或质量评分。
- 检索以首次提交时间为准；窗口内重复出现的论文会更新记录，较老论文的修订版本不保证捕获。
- 收藏某篇论文可在仓库创建 Issue，标题用论文名，正文贴原文链接，添加 `待读`、`已读` 标签记录进度。

模板已包含离线测试；实际网络检索及 GitHub 定时运行需要部署后验证。
