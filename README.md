# 电子科学与技术-学习网站

一个无需构建工具的静态学习网站，使用 GitHub Pages 部署。

## 功能

- **课程分类**：数学基础、物理基础、电子专业、编程基础。
- **学期分类**：大一上至大三下共六个学期，可与课程分类组合筛选。
- **笔记搜索**：搜索课程名、章节、摘要、标签和笔记结构。
- **PDF 阅读**：使用随仓库部署的 Mozilla PDF.js，支持翻页、缩放、全文搜索、打印和下载。
- **学习进度**：每门课可记录 0–100% 进度，显示总进度与最近学习。
- **独立课程页**：每门课都有 `courses/<课程 ID>/` 静态详情页，不执行 JavaScript 也能读取简介、章节和 PDF 入口。
- **搜索引擎支持**：每页具有独立标题、描述、canonical 和 LearningResource 结构化数据，并提供 `robots.txt` 与 `sitemap.xml`。

> 学习进度使用浏览器 localStorage，仅保存在当前浏览器，不上传、不跨设备同步；清除浏览器数据会删除进度。

## 内容

本仓库保存从以下个人网站仓库复制的独立内容副本，原网站不会因本仓库更新而被修改：

- 笔记来源：`Chenhongbo01/personal-site` 的 `notes/*.md`
- PDF 来源：`Chenhongbo01/study-notes`
- 同步清单：`content-manifest.json`

当前包含 10 门课程、10 份 PDF，共 498 页。

## 项目结构

```text
index.html                 网站首页、样式、交互和内嵌课程数据
courses/<课程 ID>/         各课程独立静态 HTML 详情页
notes/                     原始 Markdown 课程笔记
assets/pdfs/               本地 PDF 附件
assets/pdfjs/              PDF.js 6.5.438 legacy 阅读器及许可证
scripts/update_data.py     重建课程数据、静态首页/详情页和 SEO 文件
robots.txt                 搜索引擎抓取规则与 sitemap 地址
sitemap.xml                首页及所有课程页的规范网址
content-manifest.json      内容来源、SHA 和大小清单
```

## 本地检查

需要通过 HTTP 服务打开，不能直接双击 HTML 使用 PDF.js：

```powershell
python -m http.server 8000
```

然后访问 `http://localhost:8000/`。

## 更新课程笔记

1. 将新的 Markdown 笔记放入 `notes/`，front matter 保留 `title`、`date`、`semester`、`tags`、`attachments`；`semester` 使用“大一上”至“大三下”的六个学期名称。
2. 将对应 PDF 复制到 `assets/pdfs/`；Markdown 附件文件名必须与本地 PDF 文件名一致。
3. 运行 `python scripts/update_data.py`，同步更新首页数据、静态课程列表、独立课程页、canonical/描述和 sitemap。
4. 检查分类、搜索、独立课程链接、PDF 阅读和进度后，提交并推送到 `main`。
5. 若新课程没有匹配现有分类或 ID 规则，先补充 `scripts/update_data.py` 中的规则。

## 部署

部署源为 `main` 分支根目录，无 Node、npm、构建步骤或 Netlify 依赖。GitHub Pages 仍有官方使用限制，不应理解为绝对无限部署；普通课程笔记更新不会使用 Netlify 构建额度。

官方限制：<https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits>

## 参考与第三方项目

- **docsify**：参考其免构建文档站、课程索引和全文搜索的产品思路；本站界面与交互为独立实现，未复制 docsify 源码。项目：<https://github.com/docsifyjs/docsify>（MIT）。
- **Mozilla PDF.js**：使用官方 `v6.5.438` legacy 预构建发行版实现站内 PDF 阅读。项目：<https://github.com/mozilla/pdf.js>（Apache-2.0），许可证位于 `assets/pdfjs/LICENSE`，发行版中的第三方字体与 CMap 许可一并保留。
