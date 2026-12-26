# HANDOFF · 18772 · Harborlight Studio Desk（B5 缺陷修复 · Vue + Spring Boot · 专家）

## 0. 状态

新中标单18772完整题包已做完并VM自测；**尚未发布/提交平台**。原创全栈缺陷修复题：可启动带bug initial workspace + 任务说明 + reference patch/完整参考解 + 独立黑盒verifier + 工程师报告 + 替代正确实现/不完整变体实跑证据 + 真实UI截图。不是游戏；按B5验收五项交付。

## 1. 交付位置/内容

- VM `~/b2_20261226/18772/`；本地 `b2_20261226/18772/`。Maven/Java17、Node22/Python Playwright Chromium160已环境。 
- `initial/`：Spring Boot3.3.5/Java17 `pom.xml` + `src/main/java/com/harborlight/desk/{HarborlightApplication,StudioService,StudioController,ApiException,Room,Reservation}.java` + `application.properties` + `static/{index.html,app.js,styles.css,vendor/vue.global.prod.js,vendor/VUE_LICENSE.md}` + README/.gitignore。可`mvn -q -DskipTests package`/java jar：真实初始启动health200、种子report bug 5/420/33550/33863。 
- `solution/workspace/`：完整修好workspace（只改StudioService.java+static/app.js，同结构可独立build/start）；`solution/reference.patch`：对initial的LF unified diff，`git apply --check`通过；`solution/README.md`根因。 
- `verifier/verify.py`：独立黑盒41 checks(API32+UI9，stdlib HTTP+Playwright真实Vue)，不import应用源码；`run_workspace.py`一键Maven build→free port启动→health poll→verify→terminate；`README.md`,`REPORT.md`；`variants/alternative/StudioService.java`、`variants/incomplete_ui_stale/app.js`、variants README。
- `reports/`：initial/reference/alternative/incomplete_ui_stale的 `.json`, `.verify.log`, `.server.log`, `.build.log`, `.stdout.log`；JSON每项passed/detail/build_seconds/port。
- `renders/`：reference/{ui_seed_ledger.png,ui_after_booking.png,ui_after_cancel.png} 1440宽全页真实图；initial同三状态对照缺陷；`mobile_initial.png`390px无横向溢出probe。 
- 根文档 README/PROBLEM/ENVIRONMENT/RIGHTS/CHANGES/HANDOFF/SHA256SUMS。

## 2. 缺陷/参考解摘要

初始bug：①`price`按整小时截断（annex1.5h4200而非6300；loft2.5h13600非17000；kiln0.5h0非1750）；②重叠闭区间`<=`+未滤CANCELLED，背靠背误409、取消不释槽；③cancel fee0/refund全额；④report把cancelled计入confirmed、net错；⑤create先检查后写入无锁+35ms legacy settle→并发多201/500；⑥Vue create/cancel后只load list不load report→ledger stale。 
参考修：halfHours=分钟/30→rate*halfHours/2；半开严格`a1<b2 && b1<a2`且只CONFIRMED；fee=min(price,50+ceil(price*15/100)),refund=price−fee；report仅confirmed入confirmed、cancelled入cancelled/fees/refunds，net=confirmed+fees；create/cancel/report/list/find/rooms统一synchronized同一service，移除人为sleep；app.js两处await this.loadReport()。无硬编码测试数据/绕过。细节solution/README、PROBLEM §3。

## 3. VM实测证据（关键结果）

| 变体 | 命令 | 结果 |
|---|---|---|
| initial | `python3 verifier/run_workspace.py --workspace initial --report reports/initial.json --screenshots-dir renders/initial` | **passed=False 21/41 pass,20 fail**（6.57s verify；build15.3s）。种子ledger5/420/33550/33863；价错；相邻409；fee0；取消不放槽；账本错；24并发15×201+9×409多成功；UI旧账本/旧价/stale。 |
| reference | `... --workspace solution/workspace --report reports/reference.json --screenshots-dir renders/reference` | **passed=True 41/41 pass,0 fail**（6.08s; build14.4s）。UI真实form toast Saved HL-… row€102.00 ledger1/1.5h/€102/net€102；真cancel toast refund€86.20 row kept€15.80/refund86.20，ledger0/0h/0/1cancel/€15.80/€86.20/€15.80，全程无reload；无page/console error。 |
| alternative | temp copy reference + `variants/alternative/StudioService.java` (ReentrantLock+Supplier所有读写，0处synchronized，BigDecimal HALF_UP/CEILING)；orchestrator | **passed=True 41/41**（3.77s; build12.5s）。验证黑盒接受不同正确实现。 |
| incomplete_ui_stale | temp copy reference + 原app.js（backend正确但Vue不重载ledger） | **passed=False 39/41,2fail**（3.66s）：仅2条WITHOUT reload ledger刷新失败；API32/32及其它UI通过。证明能抓不完整修法。 |

- 初始/reference各真实Maven build/jar启动；`/api/health`200；初始/参考manual server logs。`reports/reference.server.log`里有Tomcat启动多线程。 
- Verifier checks详单：baseline4、validation/regression8、half-hour pricing4、overlap/release8、cancellation/rounding6、report isolated3、concurrency2、UI9 =41。源代码/工程师逃逸分析见verifier/REPORT.md。 
- 测试/独立复核真实修正：最初verifier一项用非半点10:15–10:45期待409实为400 INVALID_TIME（规格只允半点），改合法10:00–10:30内部重叠409；替代第一轮因远端目录缺失未实际覆盖（误跑reference副本）被弃用，补目录后再验证0 synchronized真实替代版41/41；patch首版CRLF`git apply --check`失败改LF后成功。全部在CHANGES公开。 
- 390px手工probe：`{scrollWidth:390,innerWidth:390,scrollHeight:2785}`无横溢；`renders/mobile_initial.png`用初始UI布局（初始/参考CSS相同）。 

## 4. 原始B5五项验收→证据

| B5验收 | 证据 |
|---|---|
| ①任务说明、保留模块/依赖/业务数据/服务的初始workspace、参考解、verifier齐全 | PROBLEM（任务/规则/AC）；initial全栈模块/pom/种子5行/3房/Vue真实UI可启动；solution patch+完整workspace；verifier+README/REPORT；README/RIGHTS |
| ②环境独立启动稳定复现 | ENVIRONMENT：Ubuntu22.04.3/Java17.0.21.1/Maven3.9.9/SpringBoot3.3.5/Vue3.5.48/Node22.24/Python3.10.12/Playwright Chromium160；Maven阿里镜像；jar启动/health200；4变体random ports多次一致；无DB/外服务运行时 |
| ③verifier工程师独立设计复核覆盖功能+回归，含正确性/性能/交互适用 | verify.py不import源码、oracle手算、41 checks API32(含11错误码回归/定价/取消/账本/24线程并发)+UI9(real Vue form/date/cancel,no console error)；REPORT.md检查矩阵/逃逸分析/局限；适用交互真实键鼠/click；无性能SLA，合理时间out；替代与不完整变体复核 |
| ④不完整实现与规避测试不通过；不同正确实现均通过 | initial20fail；incomplete_ui_stale2fail；reference41/41；alternative41/41（详细reports）。动态日期/随机guest/并发/真实UI避免硬编码；黑盒oracle不绑类名。见REPORT §4逃逸分析 |
| ⑤来源授权 | RIGHTS：原创全部代码/故事/种子/截图；Vue3.5.48 MIT原文随包，sha；Spring Boot3.3.5等Maven依赖Apache2等不重分发jar；AI训练评测改写授权；无真实数据/凭证/隐私 |
| 加分：改版轨迹/试玩反馈 | CHANGES：缺陷注入→参考解根因→verifier自检错误改→替代/不完整结果→截图确认；工具输出原始。非真人评分/非生产数据明确 |

## 5. 诚实局限/后继

- 原创脱敏模拟，不是真实客户项目/真实用户轨迹；B5允许资深工程师构建。无登录/权限/支付网关/数据库/多实例/时区/币种/国际化/发票/持久化；内存store单实例synchronized仅本process有效。无真人试玩/评审。verifier41checks不是穷尽形式验证；mobile probe不入自动checks；未在Windows本地单独跑浏览器/Java（全部VM）。 
- `target/`未打包；Maven首次build需Aliyun网络/本地m2缓存；vendor Vue全局prod已随仓库（唯一第三方runtime文件）；无外链。 
- **提交未做**：需本地zip（排除target/.git）、公开GitHub repo+Release、POST `/api/v1/problems/18772/solution`、买家说明、飞书；最新飞书seq1507，不要重复提交。 
