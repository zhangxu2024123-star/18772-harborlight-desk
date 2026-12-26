# 18772 · Harborlight Studio Desk — Vue 3 + Spring Boot 缺陷修复（专家）完整题包

> 新中标单 **18772**：`[客户代发] B5 缺陷修复·Vue + Spring Boot·专家·#09759（平台托管 $110）`。B5真实全栈缺陷修复题：**初始可运行 workspace（带真实多模块/种子数据/API/UI 缺陷） + 任务说明 + 参考解 patch/固定workspace + 独立黑盒 verifier + 工程复核报告/运行证据**。不是游戏；按B5单验收标准交付。全部原创/脱敏，无外部GPT。

## 看什么

| 路径 | 内容 |
|---|---|
| `PROBLEM.md` | 给解题者的任务说明：产品/架构/现有UI与API契约、真实缺陷报告（定价/重叠/取消/账本/并发/前端联动）、验收标准与可复验命令。**不泄露根因/补丁** |
| `initial/` | 可启动的**初始workspace**：Spring Boot3.3.5/Java17后端(in-memory seeded service)+真实 **Vue3.5.48** 前端(vendor runtime，无需npm)，带缺陷；`initial/README.md`启动/API样例 |
| `solution/workspace/` | **参考解**：完整修好的 workspace（与initial同结构，可单独mvn/启动/验证） |
| `solution/reference.patch` | 对 `initial` 的 `git apply` unified diff（只改 `StudioService.java` 和 `app.js`；供审阅/应用） |
| `solution/README.md` | 根因、改动摘要、如何应用/回滚、为何不是硬编码 |
| `verifier/verify.py` | **独立工程师设计的黑盒 verifier**：纯stdlib HTTP并发+Playwright真实Vue交互，**41 checks**，不import应用代码、不读源码实现细节 |
| `verifier/run_workspace.py` | 一键构建候选workspace→随机空闲端口启动Spring Boot→跑verify→停服→报告；可自动跑initial/reference/variants |
| `verifier/REPORT.md` | 工程复核结果：initial**21/41失败20**、reference**41/41**、alternative**41/41**、incomplete UI stale**39/41失败2**；checklist/逃逸分析 |
| `verifier/variants/` | 独立正确替代实现（ReentrantLock+BigDecimal，无synchronized）与不完整修法（只修后端不改Vue联动）的源文件/说明；不是硬编码 |
| `reports/` | 4个变体的真实验证JSON/原始verify/server日志（VM Maven+Chromium） |
| `renders/` | 真实Vue运行截图：`reference/ui_seed_ledger.png`,`ui_after_booking.png`,`ui_after_cancel.png`；`initial/`同状态（坏账本/旧价）对照；`mobile_initial.png`390px无横向溢出证据 |
| `ENVIRONMENT.md` | VM Java17/Maven3.9.9/Node22.24/Chromium160/Spring Boot3.3.5/Vue3.5.48/vendor sha/真实构建/验证命令与结果 |
| `RIGHTS.md` | 原创代码/数据/文案；Vue MIT vendor原文；Spring Boot/依赖 Apache-2.0等来源，不重分发jar；AI训练/评测/改写授权 |
| `CHANGES.md` | 初始→参考解的真实改动轨迹、verifier独立设计/自检、误写invalid 10:15测试修正、结果对照；非真人吹评 |
| `HANDOFF.md` | B5五项验收要求→证据映射、实测命令、局限、待打包提交 |

## 快速验收（VM，已实测）

```bash
cd ~/b2_20261226/18772
export PATH="$HOME/.local/bin:$HOME/.local/toolchain/node-v22.24.0-linux-x64/bin:$HOME/.local/bin:$PATH"
# 构建/启动/验证一次（内部选随机空闲端口）
python3 verifier/run_workspace.py --workspace solution/workspace --report reports/reference.json
# 应输出 VERIFIER_RESULT passed=True checks=41/41 failed=0
python3 verifier/run_workspace.py --workspace initial --report reports/initial.json
# 应输出 passed=False checks=21/41 failed=20（初始bug确实可复现）
```

**实测结果（2026-12-26，VM）**：initial `passed=false 21/41 passed,20 failed`；reference `41/41 passed`；alternative ReentrantLock+BigDecimal `41/41 passed`；incomplete（后端已修、Vue仍不刷新ledger）`39/41 passed,2 failed`。41项覆盖：HTTP API基础/种子/错误码回归、半小时价格/取消费整除与上取整、半开区间相邻可约/重叠409/取消释放、取消幂等、账本剔除取消行、**24并发同槽仅1成功23个409**、真实Vue表单订房→toast→列表/账本刷新、真实取消按钮→状态/退款/账本刷新、无console/pageerror。完整报告见`verifier/REPORT.md`/`reports/`。 

**局限**：不是真实客户生产项目，是基于真实全栈故障类型的原创脱敏模拟（B5允许“资深工程师构建”）。内存store；单实例同步；不含登录/支付/持久化DB/微服务/CI；verifier 41 checks不是全部可能需求但覆盖给定验收规则与回归，黑盒测试无法证明绝对不存在其他bug。详见CHANGES/HANDOFF。**尚未提交平台**。
