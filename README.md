# 赵新佳个人学术网站

[访问网站](https://zhaoxinjia.github.io/) · [中文版](https://zhaoxinjia.github.io/zh/)

Hugo 0.166.0 extended + PaperMod，默认英文，中文位于 /zh/。定制均在项目级目录，不修改主题源码。

## 本地构建与检查

```powershell
npm run build
npm run check
npm run dev -- --host 127.0.0.1
```

构建使用 tools/hugo.exe，输出 public/，不提交构建目录。可直接执行 tools/hugo.exe --gc --minify --cleanDestinationDir。
scripts/check-browser.cjs 为可选浏览器检查，需要环境中的 Playwright 与 Edge，不属于站点运行依赖。

## 页面与维护

| 页面 | 英文 | 中文 |
|---|---|---|
| 首页 | / | /zh/ |
| 关于 | /about/ | /zh/about/ |
| 研究 | /research/ | /zh/research/ |
| 论文 | /publications/ | /zh/publications/ |
| 联系 | /contact/ | /zh/contact/ |

- 双语正文：content/en/ 与 content/zh/，必须同步维护。
- 首页文案与研究入口：data/home.json。
- 论文：data/publications.json，使用稳定 ID；状态为 published、in_press（已接收待刊）、preprint、under_review。citation.en/zh 保留原始完整引文，结构化 title/authors/year/journal/doi 用于列表展示，更新时同步维护。
- self_role 为 first、cofirst、corresponding 或空字符串；当前已发表 25 篇，其中 7 篇第一/共同第一、1 篇共同通讯。另有 1 篇已接收待刊，不计入 25 篇已发表数字。
- short_authors 控制简短作者显示，必须保留本人姓名；完整作者可在页面展开。
- 代表作：data/selected_publications.json 的 confirmed_ids，顺序即首页展示顺序；summary.en/zh 在论文记录中维护。
- 动态：data/news.json，日期使用真实上线日期，附对应 publication ID，最多展示 5 条。
- CV：static/cv/Xinjia_Zhao_CV_EN.pdf 与 Xinjia_Zhao_CV_ZH.pdf；data/cv.json 控制双语主页、导航的对应下载入口，联系页提供两版。旧 Xinjia_Zhao_CV.pdf 为中文版兼容地址，与中文版同步。PDF 由 scripts/build-cv.py 依据 data/publications.json 与 data/patents.json 生成（英文版 in_press 论文排第一，中文版代表性论文顺序见脚本内 REPRESENTATIVE），部署时自动重建。
- 专利：data/patents.json，granted 与 application 分开维护，保留各语言标题、发明人顺序、专利号/申请号及来源。
- 头像：static/img/portrait-cutout.webp，PNG 兜底；原始 photo.jpg 保留。logo 使用 64/128 px 版本。
- 科研示意图：中英文研究页共用 static/img/research-{recognition,manipulation,mechanism}.svg。使用确认过的 SVG 替换这三个文件，图片替代文本和相关论文在 layouts/shortcodes/research-figure.html 维护。
- 分享图：static/img/og-cover.png（1200×630）。
- 深浅色与移动端样式：assets/css/extended/custom.css；默认深色，可切换浅色。
- schema、OpenGraph、Twitter 与首页标题：layouts/_partials/ 内项目级覆盖。
- 主题升级后复核项目级覆盖。版权年份已由原主题 now.Year 自动生成。
- 详细变更和限制见 docs/PHASE2-REPORT.md。历史记录见 docs/PHASE1-REPORT.md。

## 部署

GitHub Pages 发布源使用 gh-pages，main 保存源码。推送 main 后，.github/workflows/deploy.yml 自动重建 CV PDF、构建 Hugo 站点、运行 scripts/check-site.cjs，并以普通快进方式更新 gh-pages（保留 .nojekyll），无需本地部署。

**不要直接运行旧 npm run deploy。** scripts/deploy.js 的 public/ Git 隔离检测可能向上匹配源码仓库，且会强推发布分支。
当前使用独立发布目录；qa/ 下的截图、工具与发布目录均被 Git 忽略，不进入源码或网站。
