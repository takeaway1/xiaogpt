# xiaogpt Fork 生态分析与工作计划

> 分析日期：2026-12-23 · 基线：takeaway1/xiaogpt @ 7e2e870（= District1655 main = 上游 main + PR #627 Web 管理中心）
> 数据来源：GitHub API 全量 300 个 fork（newest 排序 3 页）+ 对所有非空 fork 的 compare + 关键源码逐文件阅读 + 社区资料（smzdm / imgki / 搜索）
> 目标音箱：**L15A（小米 Sound Pro）** · 部署：LAN k8s · LLM：OpenAI 兼容端点 group/group-fast · 已开 stream、关思考

---

## 0. 一页结论

```
                       你的位置
  ────────────────────────────────────────────────────────────────────
  上游 yihong0618/xiaogpt (main, 11-20 fix #623)
        │
        ├── District1655 (PR #627)  ──►  takeaway1/xiaogpt  ◄── 你在这里
        │       +9550 行 Web 管理中心（加密配置/多模型/限额/扫码/MiMo TTS）
        │
  ───────┼─────────────────────────────────────────────────────────────
         │  同期活跃、各解决一个正交问题的 fork
         │
         ├── nchao (12-02)   「能不能出声」 MIoT UA 修复 + 5-4 停止 + 回声过滤  ★ 你的刚需
         ├── eust-w (12-08)  「谁来答」     白名单路由反转 + 独立扫码脚本       ★ 第二阶段
         ├── friddle (12-20) 「看发生什么」 心跳 + 对话日志 + MiniMax TTS       ○ 参考
         ├── redcatH (12-13) 「答得准」     日期注入 + 联网搜索 + wakeup 容错  ★ 低成本可带
         ├── jack-yu (11-18) 「登录稳」     miservice OTP 修复 + slim 镜像     ○ 按需
         └── Skylarrkuo / ajteter (09/05)  大改但 diverged（behind 6，基于 02 月基线） ✗ 不合并，当文档读
```

**核心判断**

1. **UA 修复是一切 MIoT 路径的前置条件**。你开 `use_command` 撞的 `-127 client withdraw` 根因已坐实：miservice 3.0.1 内置 `UA_MIIO` 是 2020 年 iOS 14.4 客户端，已被小米下线。nchao 实测替换后 `5-4` 返回 code 0。
2. **没有一个 fork 可以直接合并**。它们都改了 `xiaogpt.py`，且 District1655 的 +540 行重写了主循环。正确姿势是**以你的 fork 为基线，逐点移植**。
3. 生态处于「上游刚大改 + 多 fork 分头探索」的窗口期。**所有 fork 都当参考实现，不当依赖**。

---

## 1. Fork 全景（300 个）

```
  按最后 push 时间分桶
  ─────────────────────────────────────────────────────────
  2024  ████████████████████ 185 (62%)  「ChatGPT 刚火」期，几乎全是玩具
  2025  █████ 45            (15%)
  2026  ███████ 70          (23%)       ← 价值全在这里
  ─────────────────────────────────────────────────────────
  2026 的 70 个里：
    02-24 同日推送   24 个   ← 上游发版触发的批量同步，全部 ahead=0
    10-07 同日推送    9 个   ← 同上
    11-20 同日推送   11 个   ← 同上（#623 修复当天）
    非批次日期       26 个   ← 真正需要逐个看的
```

**非批次 26 个里，ahead=0 的空 fork**：jsmith5181、cnkang、lazydao、octo-patch、levin56、firstrain311、comanche2008、PythonLearn5、xrunda、lylexist、ch3ngxuyuan、nianmu、binro、yangrudan、ycwkz、georgeatparallel、paul010

**有实质代码的 fork**（含上两轮已评估的）：

| Fork | 最后推送 | ahead/behind | 文件 | 定位 | 镜像 |
|---|---|---|---|---|---|
| **District1655** | 12-18 | — (你的基线) | 39 | Web 管理中心 | ✅ ghcr |
| **friddle** | 12-20 | +6 / 0 | 18 | admin 后台 + 心跳 + MiniMax TTS | ✗ |
| **redcatH** | 12-13 | +4 / 0 | 10 | 日期注入 + 联网搜索 + wakeup 容错 | ✗ |
| **eust-w** | 12-08 | +10 / 0 | 12 | 白名单路由 + login_qr.py | ✗ |
| **nchao** | 12-02 | +3 / 0 | 9 | l05c/ 外挂：UA 修复 + 5-4 停止 + 回声过滤 | ✗ |
| **jack-yu** | 11-18 | +3 / 1 | 6 | miservice OTP 修复 + slim 镜像 + 请稍等并行 | ✗ |
| **hangtaduc02** | 08-11 | +2 / 6 | 1 | 提醒意图 → HA webhook（硬编码 IP） | ✗ |
| **ZiyiGaoCN** | 02-25 | +2 / 7 | 7 | xiaogpt/server.py + openclaw_bot | ✗ |
| **AndersHsueh** | 02-23 | +1 / 7 | 3 | minimax_bot provider | ✗ |
| **shinezyy** | 01-17 | +1 / 7 | 3 | glm_bot 小修 | ✗ |
| **Skylarrkuo** | 09-19 | +8 / 6 | **49** | L05C 深度改造（device.py + fallback + learn + doubao TTS） | ✗ |
| **ajteter** | 05-08 | +10 / 6 | **24** | Gemini 搜索 + 树莓派部署 + CI | ✗ |
| carlvon17 | 07-15 | +1 / 6 | 5 | mi_token_gen / list_devices 脚本 + 豆包流式 | ✗ |
| llmsc-security-test | 03-31 | +1 / 7 | 1 | Dockerfile +7 | ✗ |
| hanxi | 2024-05 | +1 / 51 | 1 | 2 行：播 BGM 时无法停止的修复 | ✗ |

> 注：Skylarrkuo / ajteter 的 behind=6 是相对上游 main 的落后数，它们的分叉基线是 02-24 的 `3de0af6`（#602），**没有** Republic 重构（#619）之后的代码，和你的基线差异很大。

---

## 2. 逐个深入：值得移植的点

### 2.1 nchao — MIoT 通道修复（你的刚需）

`l05c/run.py` 701 行 monkey-patch 外挂，针对 L05C 实测。和型号无关、对所有机型有效的三个点：

```python
# ① UA 修复 (L111-128) —— 让 api.io.mi.com 的 MIoT 通道可用
import miservice.miioservice as _miioservice
_miioservice.UA_MIIO = ("Android-7.1.1-1.0.0-ONEPLUS A3010-136-%s "
                        "APP/xiaomi.smarthome APPV/62830" % device_id)
# 在 3.0.1 上生效的原因：miioservice.py 是 `from .miaccount import UA_MIIO`，
# miio_request 运行时读的是 miioservice 模块自己的全局名

# ② 停止指令 (L189, L327) —— 替换 stop_if_xiaoai_is_playing
_STOP_TEXT = "5-4 停止播放 #0"    # #0 = 静默执行，不让音箱回"好的"
miio_command(self.miio_service, mi_did, _STOP_TEXT)   # 1.5s 去重

# ③ 唤醒参数修正 (L340-349) —— 对所有型号都对
# 上游发 "7-4 <唤醒词> 0"，第二入参是字符串；siid 第二入参要整数
# miservice 只对 "#" 前缀做类型转换 → 发 "7-4 <唤醒词> #0" 才是真静默
```

**L15A 的差异**：nchao 的 `wakeup_command` 是 `5-4`（L05C），L15A 在 `HARDWARE_COMMAND_DICT` 里是 `("7-3", "7-4")`。停止指令 `5-4` 是 MIoT spec 的 `speaker` 服务（siid=5），**大概率跨型号通用**，但未在 L15A 上验证。

**其他可选**：`XIAOGPT_POLL_INTERVAL=0.3`（L213）、`XIAOGPT_DUCK_VOLUME=1` 音量快通道（默认关）、回声过滤 `limit=2→10`（L487）。

### 2.2 eust-w — 白名单路由（第二阶段）

30 行 `whitelist.py` + config 加两个字段 + `need_ask_gpt` 分支。**和 PR #627 不冲突**（改的是 `need_ask_gpt` 和 `run_forever` 开头，PR #627 没动这两处）。

```
  keyword 模式 (上游默认)              whitelist 模式 (eust-w)
  ────────────────────────             ─────────────────────────
  "打开加湿器"  → 小爱原生               "打开加湿器"  → 白名单命中 → 小爱原生
  "帮我讲个笑话" → LLM                  "讲个笑话"   → 未命中 → LLM
  "讲个笑话"   → 小爱原生(没说"帮我")    "闭嘴/停止"  → 永远原生(能打断 AI)
```

`routing_mode: whitelist` 时强制 `mute_xiaoai: true`（否则音箱会答两遍）。附带的 `login_qr.py`（122 行）独立扫码脚本，和 PR #627 内置的扫码重复，**不需要**。

### 2.3 redcatH — 低成本可带的三件事

基于上游 main（+4 / 0），改动小、带 3 个测试文件：

| 点 | 实现 | 对你的价值 |
|---|---|---|
| `inject_date: true` | `bot._messages` 在 prompt 前拼 "今天是2026年12月23日，星期三。" | ★ 修日期幻觉，所有型号通用，零风险 |
| `wakeup_xiaoai` 容错 | try/except 包住 miio_command，失败只 warning 不 crash | ★ 对应你日志里的 `client withdraw`，**PR #627 已经有这个容错**（L830-841），不需要 |
| 联网搜索 `search_keyword` | 命中关键词 → `extra_body.tools` 传智谱 web_search + 30s 首句超时 | ○ 绑定智谱，你的端点是 group-fast，**用不上** |

→ **只带日期注入**。

### 2.4 jack-yu — miservice OTP 修复（按需）

`patches/miservice-otp-fix.patch`（16 行）：登录链路停在 `/fe/service/verifyPhone` 时，跟随 `confirmUrl` 继续。来源是 **Yonsm/MiService PR #64（2026-10-15 已合并）**，PyPI 3.0.1 没包含。

**对你的影响**：PR #627 用扫码登录（`mi_login.py`），不走密码登录链路，**大概率不触发**。但如果你以后要 fallback 到密码登录，这是必需的。另外他的 slim Dockerfile（792MB vs 上游 2.76GB）值得参考——但 PR #627 的 Dockerfile 已经改过了，要看具体差异。

### 2.5 friddle — 可观测性（参考）

`admin.py` 419 行独立后台 + 心跳 + 对话日志。**PR #627 的 Web 已经有「对话接管页」（8 秒刷新、暂停/恢复）**，功能重叠。MiniMax TTS 需要额外 API key，等 `mi` 音质不满意再说。→ **不移植**。

### 2.6 Skylarrkuo / ajteter — 当文档读，不合并

两者都基于 02 月基线，behind 6，`xiaogpt.py` 分别 +678/-105 和 +325/-157，和 PR #627 的 +540/-26 **必然冲突**。但 Skylarrkuo 的 `CHANGELOG.md`（1203 行）是**全网最详细的 L05C 实战记录**，这些结论可以直接用：

- "兜底词干表要取辨识部分而不是整句"——「我暂时还回答不上」能覆盖「这个…」和「这个问题…」两种变体
- 静音任务按轮次分配所有权，旧轮次不能发迟到的停止命令（否则误杀 AI）
- `device.py` 记录了 `_USE_PLAY_MUSIC_API` 名单（LX04/LX05/L05B/L05C/L06/L06A/X08A/X10A）的行为差异
- 豆包 TTS 结尾 3 秒静音 + 提前 2.5 秒发停止的技巧（切掉的是静音，不是正文）

---

## 3. 社区背景（为什么现在做这件事）

| 事实 | 来源 | 对你的意义 |
|---|---|---|
| mi-gpt / migpt-next / migpt-cli / mi-gpt-tts **全部归档** | smzdm 11 月文 | xiaogpt 是「不刷机外接大脑」路线**唯一还在维护**的第一代项目 |
| open-xiaoai 走刷机路线，一周 12→100 星 | 同上 | 另一条赛道，有变砖风险，只支持两款机型，**不走** |
| xiaogpt 6900+ 星，10 月仍在推代码 | 同上 | 基础设施稳定，fork 生态活跃是好事 |
| 「主号容易被风控，得用备用号」 | 豆包教程评论区 | 你已经扫码登录跑通，**已过这一关** |
| 「LX06 固定 ttsCommand/wakeUpCommand」 | 同上 | 和 nchao 的 UA 修复是同一个坑的不同表现 |
| Hermes Agent 桥接（OpenAI 兼容 → 本机 Agent） | imgki 12 月文 | 以后想让音箱控制家电时的参考架构 |

---

## 4. 你的问题链（从症状到根因）

```
  症状                      根因                              来源 fork    状态
  ──────────────────────  ────────────────────────────────  ──────────  ──────
  开 use_command 后        miservice 3.0.1 UA_MIIO 过老，       nchao       已确诊
  -127 client withdraw    小米下线了该客户端身份

  小爱抢答半句             stop_if_xiaoai_is_playing 走 ubus    nchao       待验证
                           player_pause，对部分机型停不住        Skylarrkuo  (UA 修好后才能测)

  说"开始连续对话"没反应   上游 == 精确匹配，ASR 把"持续"       nchao       待验证
                           听成"连续"

  问了被处理两次 /         云端对话记录回声：自己发的 5-4        nchao       待验证
  问了没反应               被记成用户说的话，limit=2 覆盖真问题

  唤醒后多一句"在"         wakeup 第二入参是字符串 "0"，         nchao       确定存在
                           应该是 "#0"（静默）

  LLM 不知道今天几号       prompt 没注入日期                   redcatH     确定存在
```

---

## 5. 工作计划

### 原则

```
  ① 以 takeaway1/xiaogpt 为唯一基线，所有改进直接改进源文件，不整体搬任何 fork
  ② 每一步可独立验证、可独立回退
  ③ PR #627 的 Web 功能（pause/resume、限额、心跳、priming）一个都不能丢
  ④ 改完 push → Actions 出 ghcr.io/takeaway1/xiaogpt:sha-xxx → k8s 换镜像
```

### Phase 0 — 基线固化（零代码，部署侧）

```
  □ GitHub: takeaway1/xiaogpt → Settings → Actions → General
          → Workflow permissions → Read and write  (否则推不了 ghcr)
  □ 确认 docker-ghcr.yaml 的 image name 会变成 ghcr.io/takeaway1/xiaogpt
          (PR #627 的 workflow 用的是 ${{ github.repository }}，fork 后自动变，确认一下)
  □ k8s: imagePullPolicy: Always + 钉 sha 标签，不用 latest
  □ 备份 /config 四个文件 (config.yaml / secrets.yaml / .xiaogpt.key / .mi.token)
```

### Phase 1 — 打通 MIoT 通道（1 个文件，~15 行）

**目标**：`-127` 消失，`use_command: true` 时 AI 能出声。

```
  xiaogpt/xiaogpt.py
  ├─ import 区末尾
  │    import miservice.miioservice as _miioservice
  │    _miioservice.UA_MIIO = _android_ua()      ← nchao L115-128 的函数
  │                                              deviceId 从 .mi.token 读，兜底 "8816080"
  └─ wakeup_xiaoai
       f"{cmd} {WAKEUP_KEYWORD} 0"  →  f"{cmd} {WAKEUP_KEYWORD} #0"
```

**验证**：
```bash
kubectl logs -f deploy/xiaogpt | grep -iE "withdraw|miio|error"
# 说 3 句 "帮我 xxx"
#  ✓ 无 -127        → MIoT 通了
#  ✓ AI 出声        → L15A 的 7-3 命令正确
#  ? 抢答还在吗     → 决定 Phase 2 做不做
```

**回退**：revert commit，换回上一版镜像。`use_command: false` 也能立刻回到 ubus 路径。

### Phase 2 — 掐断抢答（视 Phase 1 结果）

**前提**：Phase 1 验证 UA 修复有效，但抢答仍在。

```
  stop_if_xiaoai_is_playing:
      现: if is_playing → mina.player_pause()
      改: if is_playing → miio_command("5-4 停止播放 #0")
                        └ 失败 (非 -127) → 回落 player_pause
      + 1.5s 去重 (nchao _STOP_MIN_GAP)
      + 环境变量 XIAOGPT_STOP_MODE = miot | ubus | both  (默认 miot，可回退)
```

**L15A 的未知数**：`5-4` 是 MIoT spec 的 `speaker` 服务 action，跨型号通用性高但未在 L15A 验证。如果不行，用 `miot_spec` 查 L15A 的 spec 找对应的停止 action。

### Phase 3 — 体验补丁（低风险，可并行）

| 改动 | 来源 | 风险 | 验证 |
|---|---|---|---|
| 日期注入 `inject_date: true` | redcatH | 零 | 问"今天几号" |
| 持续对话口令归一化 | nchao `_normalize_query` | 零 | 说"开始连续对话" |
| 回声过滤 limit 2→10 + 跳过自己的指令 | nchao `_get_last_query` | 低 | 连续问两句不重复 |
| 轮询 1s → 0.5s（可配） | nchao | 中（请求量 ×2） | 体感延迟 |

### Phase 4 — 路由反转（用一周后决定）

**触发条件**：你发现 AI 接管了不该接的指令（"音量大一点"被送去 LLM）。

移植 eust-w 的 `whitelist.py` + `routing_mode` + `native_whitelist`，加到 Web 的 `EDITABLE_KEYS` 里（PR #627 的 Web 不知道这两个字段）。

### 不做

- ✗ 不合并 Skylarrkuo / ajteter（diverged 太远）
- ✗ 不移植 friddle 的 admin（PR #627 已有）
- ✗ 不移植 redcatH 的联网搜索（绑定智谱）
- ✗ 不移植 hangtaduc02 的提醒（硬编码 HA IP）
- ✗ 不换 miservice 版本（3.0.1 的 UA 用 monkey-patch 处理，升级会带别的变化）

---

## 6. 风险与未知

```
  ┌──────────────────────────────────────────────────────────────────────┐
  │ ⚠ UA 字符串的选择                                                     │
  │   nchao 用 ONEPLUS A3010 + 米家 6.8.x 的 Android UA，实测有效          │
  │   但小米随时可能再下线一轮。做成环境变量可覆盖 XIAOGPT_MIIO_UA          │
  ├──────────────────────────────────────────────────────────────────────┤
  │ ⚠ 5-4 停止指令在 L15A 上未验证                                        │
  │   Phase 2 要有回退路径 (ubus player_pause)                             │
  ├──────────────────────────────────────────────────────────────────────┤
  │ ⚠ use_command 路径的 TTS 不分段                                       │
  │   do_tts 一次性发整段文本，stream 的首 token 优势没了                   │
  │   长回答延迟 +0.5~1s。取舍：抢答消失 vs 首声延迟                        │
  ├──────────────────────────────────────────────────────────────────────┤
  │ ⚠ PR #627 的 EDITABLE_KEYS 不含 use_command                            │
  │   Web 保存配置时不会抹掉它，但也不显示。改它要 kubectl exec 改文件       │
  │   可考虑加进 Web 的"高级配置"（Phase 3 顺手）                           │
  ├──────────────────────────────────────────────────────────────────────┤
  │ ⚠ 上游 12 月还在改 xiaogpt.py                                          │
  │   你的 fork 落后上游越多，以后 rebase 越痛。每两周看一眼上游 main         │
  └──────────────────────────────────────────────────────────────────────┘
```

---

## 附录 A：数据文件

- fork 列表（300 个，含 pushed_at / stars / forks）：`%TEMP%\xg_forks_all.json`
- nchao 补丁全文：`%TEMP%\nchao_run.py`（702 行）
- miservice 3.0.1 解包源码：`%TEMP%\miservice_301\x\miservice\`

## 附录 B：GitHub API 用量

本次分析消耗 ~60 次 compare/contents 请求，未认证配额已耗尽。后续如需再拉 fork 数据，建议配 `GITHUB_TOKEN`` 或等配额重置（每小时）。

## 附录 C：参考链接

- 上游：<https://github.com/yihong0618/xiaogpt> · PR #627：<https://github.com/yihong0618/xiaogpt/pull/627>
- nchao l05c：<https://github.com/nchao/xiaogpt/tree/main/l05c>
- eust-w WHITELIST.md：<https://github.com/eust-w/xiaogpt/blob/main/WHITELIST.md>
- Skylarrkuo CHANGELOG：<https://github.com/Skylarrkuo/xiaogpt/blob/main/CHANGELOG.md>
- MiService OTP 修复 PR：<https://github.com/Yonsm/MiService/pull/64>
- 社区背景：<https://post.smzdm.com/p/a4qx72kk/> · <https://www.imgki.com/archives/1109.html>
