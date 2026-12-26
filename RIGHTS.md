# 18772 · Harborlight Studio Desk — 来源与授权（RIGHTS）

## 1. 原创内容

**Harborlight Studio Desk** 是订单18772（B5 缺陷修复·Vue + Spring Boot·专家）原创脱敏题包：虚构工作室/街道/品牌/文案/人物种子、Java domain `StudioService`及控制器/DTO、Vue3 options-API页面/表单/day-ledger/响应式CSS、种子5条reservation与3房产品、缺陷注入（初始workspace的4类后端缺陷+Vue stale ledger）、参考解、独立verifier、3种变体、报告、截图，均由本次任务（2026-12-26，本地+VM）从零编写。**不是任何真实客户源码或生产数据**；不含真实人名/邮箱/电话/地址/账号/支付信息（种子Noor Vale/Mira Sol等为虚构人名，Bay City/14 Quay Street为虚构）。属于B5允许的“资深工程师构建”的脱敏练习题。无外部GPT服务；无外购素材/模板。

| 资产 | 位置 | 性质/许可 |
|---|---|---|
| 初始/参考后端代码、pom、数据类 | `initial/src/main/java/**`, `solution/workspace/src/main/java/**` | 原创；授予买家/AI训练/评测/改写 |
| 初始/参考 Vue 前端 | `src/main/resources/static/{index.html,app.js,styles.css}` | 原创；产品文案/图形均为CSS/HTML文本自带，无第三方素材 |
| 初始/参考种子/业务数据 | `StudioService`种子、测试输入 | 原创虚构；不含真实个人/公司数据 |
| 参考解patch/替代实现/不完整变体 | `solution/reference.patch`, `solution/workspace`, `verifier/variants/**` | 原创；用于评阅/AI评测/改写 |
| verifier及报告/截图 | `verifier/**`, `reports/**`, `renders/**` | 原创；截图为本包参考真实Vue运行页`page.screenshot` |
| 文档 | `*.md`, `initial/README.md`, `solution/README.md`, `verifier/**/*.md` | 原创 |

## 2. 第三方（仅运行/测试依赖）

- **Vue 3.5.48**：官方 `vue.global.prod.js`，npm `vue@3.5.48`中的`package/dist/vue.global.prod.js`（从 `https://registry.npmmirror.com` tarball取得；未修改）**174,474 bytes**，SHA-256 `9cbaaaee9dbf12051365b6564302bf263ba9bb1779a00ec4947e70e4521fde8e`。Vue.js MIT，Copyright (c) 2018-present Yuxi (Evan) You；MIT原文随包 `initial/.../vendor/VUE_LICENSE.md`及solution同路径。允许商用/修改/分发，保留版权许可。Vue是Evan You/社区商标，本包非官方产品。
- **Spring Boot 3.3.5**（Apache-2.0，Spring团队/Broadcom）及Maven解析的传递依赖：Spring Framework、Spring Web/MVC、Jackson、Tomcat embed、Logback/SLF4J、JUnit/AssertJ/Mockito（test starter保留但verifier不用）等，各自许可兼容（Apache-2.0/EPL-2.0/MIT/BSD）。**这些依赖不随本repo复制**，由Maven构建时从`~/.m2`/Aliyun镜像下载；使用者需遵守各自许可。没有修改Spring/Vue源码。
- **Maven3.9.9**（Apache-2.0）、OpenJDK17（GPLv2+CE）、Node22/Python/Playwright(Apache-2.0)/Chromium开源许可等只是环境/工具，不随包重分发引擎/浏览器二进制。字体仅用系统字体名（Georgia/Trebuchet MS/Segoe UI/Times New Roman/DejaVu等），不打包字体文件。无CDN/远程脚本/图片字体/外链。 
- 没有npm `node_modules`、没有Java依赖jar提交；唯一随仓库的第三方源码是Vue global prod min + MIT LICENSE文本。Maven POM声明Spring Boot starter是原始开源依赖坐标而非复制代码。

## 3. 授权

本包原创题面、初始/参考源码、种子数据、verifier、文档、报告、截图，授予买家/委托方**永久、全球、免费、不可撤销**：评阅/验收/复现/内部使用/二次分发；**AI模型训练、微调、评测、基准、合成数据**；翻译/改写加工/合并/再创作；公开GitHub托管、ClawHunt取回。无需额外署名，无“禁止AI/禁止竞品”限制。第三方Vue按MIT、Spring等按各自许可以及商标规范使用；不冒充官方。

## 4. 合规

无真实生产数据、有效凭证、个人隐私、未授权第三方代码/商业素材；无网络运行/遥测/后门；无规避DRM或安全漏洞利用；测试里的账号/端口全是本地。报告真实反映自动验证结果，不声称真实客户/真人评分；“缺陷”为故意注入的原创练习bug，不是对任何真实产品/个人的指控。
