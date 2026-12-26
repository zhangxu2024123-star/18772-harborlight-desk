# 18772 · Verifier engineering review — Harborlight Studio Desk

> 独立黑盒 verifier：`verify.py`（stdlib HTTP + Playwright Chromium），由一名不实现参考解的“验收工程师视角”从原始业务规则/缺陷报告重写；不 import `StudioService`、不读类名/方法体、不依赖测试用日期硬编码。本文记录设计、check coverage、对4个workspace变体的真实复核结果与逃逸分析。证据JSON/日志在`../reports/`。

## 1. 运行方式 & 隔离

```bash
python3 verifier/run_workspace.py --workspace solution/workspace --report reports/reference.json
# 内部：mvn -q -DskipTests package → java -jar target/... --server.port=<free random> → health等待 → verify.py → terminate
```
- 每个workspace用**新JVM进程/新随机端口**，内存种子重置。候选实现无法看到verifier预置状态；日期/guest/ids都是运行时生成/固定不同无关日期，没有“只要看到测试请求就返回假数据”的捷径（即便硬编码个别响应，也无法同时满足11种错误码、3房间不同费率/半时价、24并发随机响应顺序、Vue真实交互后DOM ledger/row）。
- `verify.py`只通过`urllib`调用REST+`Playwright`打开真实`/`页面；它只读取DOM文本/属性/click/select/fill，不调用Vue组件方法/不执行`window`内部状态写入。UI的new booking/cancel用真实点击表单/按钮。结果写入`reports/*.json`（41 checks逐项）。 
- 工程师复核：检查不依赖参考解的私有类/同步方式；替代实现（ReentrantLock+BigDecimal）也41/41通过。检查中若应用程序返回500/挂起/console error必须失败（初始并发race出现500等即记fail）。

## 2. Checks（41 = API32 + UI9）

| 域 | 数量 | 覆盖要点 |
|---|---:|---|
| baseline |4| health200；rooms3间费率/cap；种子report精确（取消行不计confirmed）；种子list按start排序、cancelled行保留可审计 |
| validation/regression |8| 11个非法输入组合（date, half-hour alignment, open/close, range equal/reversed, room, guest blank/too long, party0/overcap）→400+error code；malformed JSON→400 INVALID_BODY；拒绝后无脏数据；report invalid date；unused date空不泄漏 |
| half-hour pricing |4| annex1.5h=6300；loft2.5h=17000；kiln0.5h=1750（不是0）；response id/code/status/guest字段规范|
| overlap/release |8| 相邻前/后/kiln相邻3项必须201（半开区间）；内部full/30min重叠409；不同房同级409规则；不同日期隔离；取消后释放重订；跨区间冲突 → 正确次数|
| cancellation/rounding |6| annex1h fee680 refund3520 cancelledAt；二次取消409不重退；取消释放槽；kiln€17.50 fee313/refund1437验证ceil；未知id404；cancelled行仍 visible with refunds|
| report isolated |3| 新日期全0；2 live+1 canceled → confirmedCount2/min150/revenue13100/fee313/net13413（不是3/180/11000）；day after cancel/reclaim fees993/refund4957/net5193|
| concurrency |2| 24并发同room/date/overlap slot：exact1×201，23×409 SLOT_CONFLICT（其余500/其它均fail）；list最后只1条confirmed（无重复/丢失）|
| UI real Vue |9| 启动/标题/3卡；种子ledger正确；种子cancelled行退款note+4 live cancel按钮；改日期→空/全0；真实表单订loft1.5h→toast+row€102.00；**无刷新ledger1/1.5h/€102/net€102**；真实Cancel→toast/row退款€86.20 kept€15.80；**无刷新ledger0/0h/0/1 cancel/€15.80/€86.20/€15.80**；全程0 page/console error|

独立oracle数值从业务规则手算（非运行参考取输出回填）；真实参考跑出与表一致后才冻结报告。

## 3. 4变体实际复核（VM，2026-12-26）

| 变体 | workspace | checks | 结果 | 说明 |
|---|---|---:|---|---|
| 初始缺陷版 | `initial/` | 21/41 pass，**20 fail** | ❌ fail | 种子ledger5/420/33550/33863错；三价错（4200/13600/0）；3相邻被拒；取消费0/full refund；取消后不释放；账本错误；**并发15个201、9个409**（本次运行；无500，之前一次含500仍失败）；UI旧ledger/旧价/stale |
| 参考解 | `solution/workspace/` | **41/41 pass，0 fail** | ✅ pass | `reports/reference.json`；6.08s verifier；build14.4s（缓存后） |
| 不同正确实现 | alt: `ReentrantLock` + `Supplier` wrapper替换全部`synchronized`（0 occurrences），BigDecimal HALF_UP/CEILING算价/费 | **41/41 pass，0 fail** | ✅ pass | `reports/alternative.json`；证明verifier不依赖特定同步语法/具体实现 |
| 不完整修法 | 正确后端 + 原Vue app.js（未在create/cancel后loadReport） | **39/41 pass，2 fail** | ❌ fail | `reports/incomplete_ui_stale.json`；仅2条“WITHOUT reload ledger刷新”失败，API32/32和其余UI通过，证明能抓只修后端/页面不同步 |

计数与详情见`reports/*.json`、`.verify.log`。原始`initial`运行有一次24并发出现少量500（ConcurrentModification/无保护），另一次15/9全无500但仍是错误多成功；两者都fail。结果不是人为设定：它真启动Java与Chromium。 

## 4. “不正确/规避” 逃逸分析

- **Hardcode fake report/seed**：verifier用2027-01-15/16/17、02-01、03-01、04-01多个未知日期与变化房间/时段；账面/fee/refund都要逐项与规则吻合；UI fresh date然后book/cancel后ledger变动需实时反映，不刷新。硬编码不可覆盖。
- **只修前端显示/改测试**：verifier在独立进程/源码目录外，评分不读应用自带测试；后端HTTP错误立即fail。初始`tests`不参与结果。 
- **只get到final seed数值**：UI表单创建后要live update，随后取消再次变；API动态新日期和并发验证。 
- **吞异常返200/空数组**：baseline与validation期待具体error code/HTTP404/409，不会通过。
- **只加`synchronized`但保留价格错/闭区间/账本**：大量targeted checks fail。
- **用单一全局锁但未保护读**：verifier只行为观察；理论上小概率可见并发不一致，但24并发create/report不验report并发；不存在要求必须特定锁实现。 
- **性能/超时**：verify脚本每请求默认15s（并发30s），javaboot最多~60s，Maven build最多300s；没有严格毫秒SLA，故不适合作为性能benchmark，但正确性/交互/并发足够。该单B5不是性能题。 
- **残余风险/局限**：内存单实例，不能证明真实多实例/DB事务；不过本workspace设计就是单进程内存service，符合spec。检查41项不是全部可能（无fuzz全排列、无浏览器跨版本、无视觉pixel diff、无移动端自动化在verify内；另做390px手工probe无横向溢出但没入41 checks）。不声称绝对无缺陷，仅对给定业务规则/验收标准独立复核。 
- **不完整修复**只修backend和initial原始版本均fail已实际验证；没有用“过关用假数据”的恶意实现专门试，但动态未知输入+真实UI设计覆盖主要规避。

## 5. 原始证据索引

`reports/initial.json`(21/41) / `initial.verify.log`；`reference.json`(41/41)；`alternative.json`(41/41)；`incomplete_ui_stale.json`(39/41)；每个`.build.log/.server.log/.verify.log/.stdout.log`。`renders/reference/ui_seed_ledger.png`/`ui_after_booking.png`/`ui_after_cancel.png`真实Vue页面；`renders/initial/*`对照；`renders/mobile_initial.png`390px。 
