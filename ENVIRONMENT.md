# 18772 · Harborlight Studio Desk · 环境与真实启动/验证记录

## 1. 实际 VM 工具链

| 项 | 实测值 |
|---|---|
| OS/kernel | Ubuntu 22.04.3 LTS / Linux 5.15.0-78-generic / 8 vCPU / 16GB RAM |
| Java | OpenJDK **17.0.21.1** (`/usr/bin/java`), runtime `/usr/lib/jvm/java-17-openjdk-amd64` |
| Maven | Apache Maven **3.9.9** (`/home/ops/.local/bin/mvn`; add `~/.local/bin` to PATH in non-login ssh) |
| Node | v22.24.0（npm10.9.9；仅用于取得Vue tarball，本app运行不需要Node/npm/构建步骤） |
| Python | 3.10.12 + Playwright Python + Chromium **160.0.8195.19**（verifier UI用headless 1440×1000） |
| Maven配置 | `~/.m2/settings.xml` mirror `aliyun` → `https://maven.aliyun.com/repository/public/`；VM下载缓存约67MB（依赖在`~/.m2/repository`，不随包分发）。首次build需网络到Maven镜像；之后可离线`-o`。 |
| Spring Boot | parent **3.3.5**，`spring-boot-starter-web` + test starter（test starter只为保留工程测试依赖，本验收verifier不依赖它） |
| Vue | **3.5.48** `vue.global.prod.js` **174,474 bytes**，sha256 `9cbaaaee9dbf12051365b6564302bf263ba9bb1779a00ec4947e70e4521fde8e`，vendored在initial和solution同路径，MIT原文`vendor/VUE_LICENSE.md`。取得：npmmirror `vue-3.5.48.tgz` → package/dist/vue.global.prod.js原样复制。 |
| 浏览器/自动化 | Playwright Chromium160 headless；无Selenium/外部服务。无外部网络运行时；backend无数据库/外部HTTP call。 |

## 2. 构建/启动/一键验收

```bash
export PATH="$HOME/.local/bin:$HOME/.local/toolchain/node-v22.24.0-linux-x64/bin:$HOME/.local/bin:$PATH"
cd ~/b2_20261226/18772
# first build (initial & workspace) via verifier:
python3 verifier/run_workspace.py --workspace initial --report reports/initial.json
python3 verifier/run_workspace.py --workspace solution/workspace --report reports/reference.json
```
`run_workspace.py`：`mvn -q -DskipTests package` →找`target/harborlight-desk-1.4.0.jar`→空闲随机port启动`java -jar ... --server.port=PORT`→poll `/api/health`→`python3 verify.py --base-url ... --report ...`→terminate JVM。不污染8080等固定端口。 
手工：
```bash
cd initial && mvn -q -DskipTests package
java -jar target/harborlight-desk-1.4.0.jar --server.port=8080
# http://127.0.0.1:8080/  /api/health
```
也可`git apply ../solution/reference.patch`到initial新副本后构建；`git apply --check`在交付初始树上成功。solution/workspace与initial+patch语义一致（参考解直接以完整workspace跑verifier）。 

## 3. 真实构建/运行结果

- 初始首次 Maven build：`MVN_EXIT=0`，jar `target/harborlight-desk-1.4.0.jar` 约20MB（未入repo）。初始启动：`java -jar ... --server.port=8080`，health返回`{"service":"harborlight-desk","status":"ok","release":"1.4.0"}`；report种子bug值实际`confirmedCount5,confirmedMinutes420,confirmedRevenue33550,net33863`（将修）。 
- **orchestrated verifier**（每变体新JVM/随机端口，Maven cache已热时build约12–15s；测试3–7s）： 
  - initial：`VERIFIER_RESULT passed=False checks=21/41 failed=20 in 6.57s`，build15.3s。详见`reports/initial.verify.log/json`。并发race返回15×201+9×409（错误，多成功）等20 fail；UI/后端各项bug明细。
  - solution/workspace：`passed=True checks=41/41 failed=0 in 6.08s`，build14.4s。`reports/reference.*`。
  - alternative（ReentrantLock+BigDecimal，无synchronized）：`passed=True checks=41/41 failed=0 in 3.77s`，build12.5s。`reports/alternative.*`。
  - incomplete_ui_stale（correct backend + original frontend缺少ledger刷新）：`passed=False checks=39/41 failed=2 in 3.66s`，build13.4s；恰好2项UI “WITHOUT reload, ledger refreshes…” fail。`reports/incomplete_ui_stale.*`。
- UI真实：Playwright打开`/`，Vue实际挂载（全局Vue3.5.48），真填日期`2027-04-01`、select room/start/end、fill guest/party、click book，DOM变toast/row/ledger；然后真实点击取消按钮。参考解页面console errors/page errors空。`renders/reference/ui_seed_ledger.png`(1440×1289 full-page)、`ui_after_booking.png`、`ui_after_cancel.png`；`renders/initial/`缺陷版对照；`renders/mobile_initial.png` 390×? 全页（不纳入41 check），实测`{scrollWidth:390,innerWidth:390,scrollHeight:2785}`无横向溢出。 
- raw server logs在`reports/*.server.log`，maven build logs `*.build.log`（-q成功为空）；verify stdout/log全部保留。日志里端口随机如`port:`见json。 
- 故障/真实验证：初始并发第一轮出现过15×201/8×409/1×500（LinkedHashMap被并发修改），后续最终记录15×201/9×409；无论如何多成功/非原子都fail。参考解无500、23个409。 
- Time budgets：boot poll最多120×0.5s；Maven build subprocess timeout300s；verify per request15s/并发30s；UI wait15–20s。验证时无超时/挂起，各报告`elapsed_seconds`见json。 

## 4. 依赖与许可

- Vue 3.5.48 official global prod build + MIT license文件vendored（174,474B；sha256 `9cbaaaee9dbf12051365b6564302bf263ba9bb1779a00ec4947e70e4521fde8e`）。

```
sha256 C:\...\vendor\vue.global.prod.js = 9cbaaaee9dbf12051365b6564302bf263ba9bb1779a00ec4947e70e4521fde8e
```
- Spring Boot 3.3.5 / Spring Framework / Spring Web / Jackson / Tomcat / Logback 等 Maven依赖遵循各自 Apache-2.0/EPL/MIT等（Spring Boot Apache-2.0），由Maven从Aliyun镜像获取；**未将任何jar/第三方源码复制入交付repo**，只在VM缓存；`target/`被`.gitignore`排除。Vue vendor是唯一随仓库的第三方runtime文件。 
- 无真实用户数据、凭据、外部服务密钥、CDN脚本/图片/字体。所有UI字体使用系统`Georgia/Trebuchet MS/Segoe UI/Times New Roman`名称，无字体文件。产品插画是用CSS色条/渐变/几何，无图片文件（screens除外）。 
- Node仅取Vue tarball；测试Python Playwright/Chromium只工具，不随包重分发。详细许可见RIGHTS。 
