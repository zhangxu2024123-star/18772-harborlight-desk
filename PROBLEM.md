# 18772 · B5 缺陷修复 · Vue + Spring Boot · 专家

> 原始订单：`[客户代发] B5 缺陷修复·Vue + Spring Boot·专家·#09759（平台托管 $110）`。**Harborlight Studio Desk** 是一间摄影/排练工作室的前台预订台：Vue 3 单页 + Spring Boot 3 REST 服务，同一Spring Boot进程托管页面与`/api/*`。本单是**真实开发场景全栈缺陷修复/用户反馈持续修改且保留已有功能**的实践题：给一个可启动、界面完整、有真实业务种子数据和多模块关系的`initial/`，按缺陷报告修复到可验收。原创脱敏、资深工程师构建，无外部生产数据。

## 1. 任务/交付范围（B5）

- **任务说明**：本文给出产品、API/UI契约、用户反馈的缺陷与正确业务规则、验收标准（不直接给补丁位置）。
- **初始 workspace**：`initial/`保留模块关系/依赖/业务数据/必要服务（Spring Boot后端 `StudioService`→`StudioController` REST→Vue模板/`app.js`（Vue vendored global运行时，不需要vite/npm）→响应式CSS；Maven构建；无外部DB）。它是可运行的缺陷版，不得为了通过验收删掉既有功能、种子数据或把校验/错误反馈删掉。
- **参考解**：`solution/reference.patch`（`git apply`到initial）及`solution/workspace/`完整修好副本。 
- **verifier**：`verifier/verify.py`（独立黑盒：纯stdlib HTTP+Playwright真实Vue交互，**41 checks**）；`verifier/run_workspace.py`负责构建、随机端口启动、运行、停服。工程师独立设计复核/逃逸分析见`verifier/REPORT.md`。 
- **来源授权**：见`RIGHTS.md`；全部原创/许可兼容，授权AI训练评测改写。

## 2. 启动/现有结构

```bash
cd initial
export PATH="$HOME/.local/bin:$PATH"  # 交付VM上Maven；Java17在PATH
mvn -q -DskipTests package
java -jar target/harborlight-desk-1.4.0.jar --server.port=8080
# http://127.0.0.1:8080/   Vue页面+API同源；GET /api/health → {"status":"ok","service":"harborlight-desk","release":"1.4.0"}
```
- Java17、Spring Boot**3.3.5**（`spring-boot-starter-web`，测试starter在pom但本单独立verifier不依赖它）、Maven3.9.9、Vue**3.5.48** global prod build vendored在`src/main/resources/static/vendor/vue.global.prod.js`（MIT原文同目录）；无npm/node构建步骤、无外网运行时、无数据库/外部服务。 
- 后端：`HarborlightApplication`；`StudioService`（内存`rooms`/`reservations`种子、校验、定价、冲突检测、取消、账本汇总）；`StudioController`（`/api/health /api/rooms /api/reservations /api/report`及`POST /api/reservations/{id}/cancel`）；`ApiException` advice返回`{error,message,status}`。错误码INVALID_DATE/INVALID_TIME/OUTSIDE_HOURS/INVALID_RANGE/ROOM_NOT_FOUND/INVALID_GUEST/INVALID_PARTY/INVALID_BODY/SLOT_CONFLICT/ALREADY_CANCELLED/RESERVATION_NOT_FOUND为已对外契约必须保留。
- 前端：`index.html` Vue模板+`app.js` options API+`styles.css`。页面：Harborlight标题/日期选择；房型卡3张（annex-a/north-loft/kiln-room）；今日预订列表（含取消行、取消按钮、toast/error）；新预订表单（房间/开始/结束/客人/人数）；Day Ledger（confirmedCount/booked hours/confirmedRevenue/cancelledCount/fees/refunds/net；`data-testid`如`confirmed-count`,`confirmed-revenue`,`net-revenue`,`cancelled-count`,`fees`,`refunds`,`date-input`,`room-select`,`start-select`,`end-select`,`guest-input`,`party-input`,`book-button`,`toast`,`error`,`reservation-<id>`,`cancel-<id>`）。布局桌面1440与≤820 mobile响应（390px实测无横向溢出）。 
- 必须保留：成功启动、种子列表顺序、已有验证错误码/HTTP状态、创建201/冲突409/取消200/重复取消409/不存在404、日期切换重载列表与账本、成功toast/错误提示、取消行可审计展示退款/保留费、房间/费率等。 

## 3. 业务规则（正确行为，规范）

### 3.1 房间与时间
`annex-a` Annex A·Photo Bay：**4200 cents/h**，cap4；`north-loft` North Loft：**6800 cents/h**，cap8；`kiln-room` Kiln Room：**3500 cents/h**，cap2。全部金额为整数cents（€1=100cents），显示€两位。日期`YYYY-MM-DD`；时间`HH:mm`，start/end必须整点或半点（分钟00或30），开放**08:00–22:00**（开区间结束可22:00），`end>start`，partySize 1..room.capacity，guest trim后非空≤80字符，未知房/非法参数返回400对应error code。只允许同一date内预订；不同房间/不同日期独立。 

### 3.2 定价（用户反馈#1）
**每30分钟一段计费，按房间小时费率等比**：`priceCents = hourlyRateCents × (durationMinutes/30) / 2`（cents整除；例如annex-a 1.5h=€63.00/6300；north-loft2.5h=€170.00；kiln-room0.5h=€17.50/1750；不得丢掉半小时或按整小时截断）。创建响应`201`，新reservation `status:"CONFIRMED"`,`feeCents:null`,`refundCents:null`,`cancelledAt:null`,`priceCents`正确，`id`递增/`code="HL-"+id`。 

### 3.3 占用/重叠（用户反馈#2）
已确认预订占用**半开区间 [start,end)**：同room同date的CONFIRMED才阻塞；相邻背靠背（新.start == existing.end 或新.end == existing.start）**必须允许**；真正部分或完全包含重叠返回**409 `{error:"SLOT_CONFLICT",...}`**。已`CANCELLED`的行立即**不再占槽**（可以重新预订它覆盖的任何窗口）；取消行仍保留在列表/审计。不同room或不同date永不冲突。 
样例：annex-a 09:00–10:30之后10:30–11:00和之前08:30–09:00都可约；09:30–10:00 /10:00–10:30与已确认窗口重叠应409。

### 3.4 取消/退款（用户反馈#3）
仅`CONFIRMED`可取消（`POST /api/reservations/{id}/cancel`→200），取消后`status:"CANCELLED"`、`cancelledAt`非空、**保留的取消费** `feeCents = min(priceCents, 50 + ceil(priceCents × 15%))`（欧元€0.50处理费+15%向上取整到整cent），`refundCents = priceCents - feeCents`。即 annex-a€42.00→fee680/refund3520；kiln半时€17.50→fee313/refund1437（15%=262.5→向上取整263，+50）；north-loft€102.00→fee1580/refund8620。重复取消同id→409 ALREADY_CANCELLED不重复退款；未知id→404 RESERVATION_NOT_FOUND。已取消行继续在`GET /api/reservations?date=`中返回且字段可审计。 

### 3.5 日账本（用户反馈#4）
`GET /api/report?date=` 只统计当天： 
- `confirmedCount`、`confirmedMinutes`、`confirmedRevenueCents`只累加`CONFIRMED`（取消行不得计入这些）； 
- `cancelledCount`、`cancellationFeesCents`（取消行fee之和）、`refundCents`（取消行refund之和）只统计`CANCELLED`； 
- `netRevenueCents = confirmedRevenueCents + cancellationFeesCents`（保留费仍属于当天；退款已从取消原价扣出）；`date`回显。
空日期全0。2026-12-28种子正确账本：confirmedCount **4**，confirmedMinutes **390**，confirmedRevenueCents **31800**，cancelledCount **1**，cancellationFeesCents **313**，refundCents **1437**，netRevenueCents **32113**（初始bug版显示5/420/33550/33863）。 

### 3.6 并发/一致性（用户反馈#5，专家关键）
预订创建是**读冲突检查→分配id→写入**的复合操作。必须保证**同room/date/重叠窗口的并发POST原子互斥**：例如24个客户端同时POST同一annex-a/date/15:00–16:00，恰好**1个201成功**，其余**23个409 SLOT_CONFLICT**，最后列表只存1个confirmed，不出现500/ConcurrentModification/丢/重复。不同不冲突窗口并发应可正常成功。单实例Spring Boot多线程request；所有会读写共享状态/报告/取消/列表的操作须一致保护（不只修某个测试路径）。禁止依赖人为`Thread.sleep`的legacy settle window来通过/或删除数据绕过。 

### 3.7 前端联动（用户反馈#6）
Vue `app.js`：日期输入变化时已经同时重拉`reservations`和`report`。但通过**真实表单**创建成功、或点**Cancel booking**成功时，必须**无需刷新页面**就同时从服务端重新加载预订列表和日账本（ledger），使Confirmed count/Booked hours/Confirmed revenue/Net/Cancelled/Fees/Refunds立即一致，新/取消行也按新status显示正确toast和退款文字。不得靠硬编码数值、只重载列表不重载report、或要求用户刷新。 
成功订房默认north-loft 2027-04-01 10:00–11:30 UI Test Guest3 → toast Saved HL-…，行€102.00，ledger1 / 1.5h / €102.00 / net€102.00；随后点取消→toast refund€86.20，行CANCELLED Refunded€86.20 kept€15.80，ledger0 /0h /€0 revenue /1 cancelled /€15.80 fee/€86.20 refund/net€15.80（全部不刷新）。输入错误/冲突等应显示后端error message于页面且不清空既有列表。 
- 零pageerror/console error；Vue实际运行（vendor runtime，无CDN/外网）；中文UI不是必须，参考英文UI。 

## 4. 种子/业务数据保留

`StudioService`启动种子：id1000 kiln-room 2026-12-28 08:00–08:30 Noor Vale1 **CANCELLED** price1750 fee313 refund1437；id1001 annex-a09–11 Mira Sol3 CONFIRMED price8400；id1002 north-loft13–15 Devon Pike6 CONFIRMED13600；id1003 annex-a14–15:30 June Alabaster2 CONFIRMED6300；id1004 kiln-room10–11 Ari Feng2 CONFIRMED3500。新id从1005继续（`AtomicLong`）。服务重启恢复种子（verifier每次fresh server）。不要硬编码测试日期结果；验证用2027-01-15/16/17、02-01、03-01、04-01等动态日期。 

## 5. 验收标准（B5五项→明确可复验）

| 客户要求 | 本包证据/达标条件 |
|---|---|
| ①完整题：任务说明、初始workspace保留模块/依赖/业务数据/必要服务、参考解、verifier | PROBLEM（本文）；initial可mvn package/启动、3房间/5种子/Vue完整UI/API模块；solution/reference.patch + 完整`workspace/`；verifier/verify.py 41checks+run_workspace.py；RIGHTS/README |
| ②环境独立启动稳定复现 | ENVIRONMENT：VM Java17.0.21/Maven3.9.9/Spring Boot3.3.5/Vue3.5.48/Node22.24/Chromium160；mvn package成功；initial/reference各自随机端口boot health200；多次verifier一致；无外部DB/服务/网络运行时 |
| ③verifier由工程师独立设计复核，覆盖功能+回归，含正确性检查，适用含交互 | `verify.py`不import源码、纯HTTP+Playwright真实UI；41checks覆盖：3.2价格/3.3半开重叠/3.4取消费+幂等/3.5账本/3.6 24线程race/3.7真实Vueform+cancel无刷新ledger+所有已有校验error codes回归。`REPORT.md`有matrix/独立设计原则/逃逸分析/替代实现复核。UI真实交互+并发+HTTP，满足性能/交互适用项（无性能SLA宣称） |
| ④不完整/规避不通过；不同正确实现均通过 | VM真实：initial（缺陷版）**21/41 pass，20 fail**；只修后端但不修Vue联动的incomplete**39/41，2 fail**；参考解**41/41 pass**；不同实现alternative（ReentrantLock+Supplier+BigDecimal，无synchronized关键字）**41/41 pass**。报告JSON/日志随包；动态日期/随机ports/唯一guest输入、无隐藏测试名依赖、黑盒全行为所以一般正确实现都可过，具体硬编码/绕过无法覆盖并发/新日期/rounding |
| ⑤来源授权 | RIGHTS：原创代码/故事/种子/UI，Vue3.5.48 MIT原文随包，Spring Boot/依赖Apache2等仅经Maven引用未重分发jar，授予买家/AI训练评测改写永久免费。无生产数据/凭证/隐私/侵权素材 |
| 加分：改版轨迹/试玩反馈 | CHANGES真实记录参考解根因/修正+verifier测试误用10:15非半点被实际拒绝后改为10:00的修正；4变体真实运行数据。非真人评分；机器验证结果。 |

**不合格/绕过例**：只修前端把账本写死、只修价格但取消/剩余bug、只加`synchronized`不修重叠、删掉种子/校验、catch所有异常返回200、仅同步create但list/report无保护导致不一致、把trace隐藏。Verifier不看实现而看行为，不完整/取巧会掉check。所有以实际可重跑为准，非自称通过。 

## 6. 交付/验收命令（VM真实）

```bash
cd ~/b2_20261226/18772
export PATH="$HOME/.local/bin:$HOME/.local/toolchain/node-v22.24.0-linux-x64/bin:$HOME/.local/bin:$PATH"
python3 verifier/run_workspace.py --workspace solution/workspace --report reports/reference.json
# → VERIFIER_RESULT passed=True checks=41/41 failed=0（约6s测试/Maven~15s）
python3 verifier/run_workspace.py --workspace initial --report reports/initial.json
# → passed=False checks=21/41 failed=20
```
报告`reports/{initial,reference,alternative,incomplete_ui_stale}.json`、`.verify.log`、`.server.log`、`.build.log`为VM原始；`renders/reference/ui_after_booking.png`等为1440真实Vue截图（full page 1440×~1289）；`renders/initial/`是缺陷版对照（显示旧错误账本/旧价格），`mobile_initial.png`390px。 
