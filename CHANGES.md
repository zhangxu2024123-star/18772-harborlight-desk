# 18772 · Harborlight Studio Desk — 改动/验证/复核轨迹（如实，非真人）

> 2026-12-26，本地+VM，无GPT外部帮助。B5原创脱敏全栈缺陷修复题；“反馈”来自真实自动HTTP/Playwright/并发运行。没有人类用户访谈或真人评分。

## 1. 初始/参考设计

- 产品：**Harborlight Studio Desk**，虚构滨海工作室预订台；3房3费率、5条种子reservation（含1条已取消）；Vue3.5.48（真实vendored global runtime，无npm/webpack）页面呈现房间卡、当日预订、新预订表单、取消/退款、Day Ledger；Spring Boot3.3.5/Java17同源API。
- 初始版本**故意可运行但有缺陷**（真实业务bug而非语法错）：①定价整小时截断；②重叠用闭区间且不滤CANCELLED；③取消fee=0/full refund；④Day Ledger把cancelled混入confirmed；⑤create冲突检查→写入未加锁且有35ms legacy settle；⑥Vue booking/cancel只重拉list不重拉report。
- 参考解只修改两个文件：`StudioService.java`（synchronized共享状态+六项后端修正）与`app.js`（两处`await loadReport()`）。pom/种子/UI模板/CSS/其他endpoint验证都不改；没有硬编码测试日期/请求特征/空结果。完整patch与说明见solution/README。

## 2. 独立verifier研发/自检真实过程

- 根据PROBLEM业务规则手算oracle：种子账本4/390/31800/1/313/1437/32113；半时价6300/17000/1750；取消费annex1h680/refund3520、kiln半时313/1437、loft1.5h1580/8620；新日期2live+1canceled →2/150/13100/313/13413；并发24→1×201+23×409。verifier不import源码、每候选新JVM随机port、不同动态日期。 
- 第一次跑初始 verifier 输出21/41fail；复核发现一项测试**输入错误**：用`10:15–10:45`预期409，但业务规定只允许整点/半点，应用正确返回400 INVALID_TIME，与参考实现也如此（verifier bug，不是app bug）。改为合法的`10:00–10:30`（在已确认09:00–10:30内）仍检查内部重叠409；改后初始 **21/41 pass，20 fail**；参考 **41/41**。记录在`reports/initial.verify.log`最终版，初次旧日志被本次最终复核覆盖（不要引用旧统计）。
- 替代正确实现：先写`alternative/StudioService.java`（ReentrantLock+Supplier替换所有synchronized，BigDecimal）。第一次scp因远端`verifier/variants/alternative`目录未建失败，cp因此失败但run仍跑了一个未替换的reference副本；我们**没有把这次误跑当有效证据**，发现错误后创建目录、上传、覆盖，`grep -c synchronized`=**0**再build并重跑→**41/41**。`reports/alternative.json`是实际替代版的结果。 
- 不完整修法：正确后端 + 原始未加`loadReport()`的app.js，经orchestrator fresh server→**39/41，2 fail**，恰是booking/cancel无刷新后ledger检查；其他API32/32与其UI通过，证实不存在“只backend也全过”的漏网。
- 初始首轮并发出现15×201+8×409+1×500（ConcurrentModificationException）；后轮15×201+9×409无500；两次都因多成功/非原子fail。参考/替代都是1×201+23×409无500。并发结果非确定性但oracle判定稳定。 
- 真实UI截图核对：初始`ui_seed_ledger.png`显示 confirmedCount5/€335.50/net€338.63（错）；reference显示4/€318.00/net€321.13（对）。Booking后初始UI显示row€68.00（错误，应loft1.5h€102.00），ledger仍旧0；reference显示row€102.00、ledger1/1.5h/€102.00；取消初始UI显示refund €68.00/fee0（错）；reference显示refund€86.20/fee€15.80、ledger1cancel/€15.80net。用图证实bug真实可见。 
- 390px视口手工probe：`scrollWidth=390 innerWidth=390 scrollHeight2785`，无横向溢出，`renders/mobile_initial.png`；这个probe不在41 checks/非必需，仅补证响应式可用（用初始服务器UI与原布局同）。

## 3. 最终复核结果

| 变体 | passed | checks | 关键结果 |
|---|---:|---:|---|
| initial（原始bug工作区） | False | 21/41 | 种子账本5/420/33550/33863；半时价4200/13600/0；相邻409；cancel fee0；cancelled不释放；账本混；并发多201；Vue stale/旧价 |
| solution/workspace（参考） | **True** | **41/41** | 所有API/UI/并发通过；无page/console error |
| alternative（ReentrantLock+BigDecimal，0 synchronized） | **True** | **41/41** | 黑盒oracle接受不同正确实现 |
| incomplete_ui_stale（后端已修+原始frontend） | False | 39/41 | 仅2条无刷新ledger刷新检查fail，API32/32通过 |

报告JSON/原日志在`reports/`，每项detail实际值/失败原因保留。Maven quiet build成功；初始/reference各真实启动；`git apply --check`对initial通过；`report.patch` LF统一。首次写patch因Windows newline CRLF git apply失败，改以二进制LF重写后再check成功——这也是真实修正。 

## 4. 局限/否定声明

- **不是真人项目/真人反馈**：脱敏虚构、资深工程师视角设计（B5允许）；没有真人UI测试/用户评分；全部自动机器结果。verifier只是给定41 checks，不是完整形式化验证，不能证明所有可能bug/所有正确实现；但4变体证据+替代实现通过+动态输入显示非脆性/非硬编码。 
- 内存store单instance同步，无数据库事务/持久化/多节点；作业聚焦业务缺陷与Vue联动，不是性能/压力/安全测试。 
- 没有真实支付退款网关/发票/时区DST/登录权限/RBAC；`datetime.now`仅用于createdAt/cancelledAt审计字符串，不参与定价/过期策略。若用于真实产品需加DB、多实例事务/唯一约束、时区/币种、鉴权、审计、隐私等。 
- 初次verifier错误输入已修，没有隐瞒；替代第一轮误跑未采用。所有统计/日志真实来自VM；无GPT外部、无伪造通过。
