# Design

## Context

基线 `takeaway1/xiaogpt @ 7e2e870`（District1655 main）。`xiaogpt/xiaogpt.py` 的 `MiGPT` 类在 PR #627 中重写过主循环（`poll_latest_ask` 含 pause/resume、限额、心跳、priming），**不能整体替换任何方法**，只能在原方法内做最小改动。miservice 锁定 3.0.1，其 `miioservice.py` 通过 `from .miaccount import UA_MIIO` 绑定模块级名字，`miio_request` 运行时读取该名字。

## Goals / Non-Goals

- **Goals**：打通 MIoT 通道（UA + 唤醒参数）；停止指令可切 MIoT 且可回退；日期注入；口令归一化；Web 可编辑新字段；amd64+arm64 镜像；tag 触发 GitHub Release
- **Non-Goals**：白名单路由（Phase 4）；回声过滤（需配合 `use_command` 实测后再做）；换 miservice 版本；PyPI 发布；合并任何 fork 的整体实现

## Decisions

### D1. UA 替换放在 `xiaogpt/xiaogpt.py` 导入区，deviceId 不读 token

`miio_request` 读的是 `miservice.miioservice.UA_MIIO`，放在 `xiaogpt.py` 顶部保证任何路径导入 `MiGPT` 前都已替换。PR #627 的 `.mi.token` 是 Fernet 密文（`security.py` L337），导入阶段 `SecretCipher` 尚未初始化，**无法读 deviceId**。nchao 实测用假 deviceId `8816080` 的 UA 也被小米接受，说明小米不校验该字段。

**替换值的选择**（Round 4 一手核实）：MiService **PR #68**（carrothu-cn，2026-12-08 提交，12-14 合并）标题即为 *Fix: -127 client withdraw by updating stale UA_MIIO*，正文贴出的错误 `{"code":-127,"message":"client withdraw","result":{"wait_second":30,...}}` 与本项目日志完全一致；修法是只改版本段 `iOS-14.4-6.0.103` → `iOS-18.5-9.6.603`，保留设备指纹后缀。PyPI 最新仍为 3.0.1（"Release v3.0.2" 只是 git tag，未发布），因此必须 patch。默认取 PR #68 的值——**针对同一症状、有真机验证、已合并上游**；nchao 的 `Android-7.1.1-1.0.0-ONEPLUS A3010-136-8816080 APP/xiaomi.smarthome APPV/62830` 在 L05C 真机实测有效，作为 `XIAOGPT_MIIO_UA` 的备选写进 `xiao_config.yaml.example`。MiService 下次发版后可直接删除此 patch。

### D2. 停止指令用配置项 `stop_mode`，不用环境变量

**MIoT 停止指令用 spec 原生 action，不用 nchao 的文本指令**（Round 3 核实）：L15A 官方 spec（`urn:miot-spec-v2:device:speaker:0000A015:xiaomi-l15a:2`）的 `siid=3 Play Control` 有 `action#4 Stop`，无入参，等价于音箱遥控器上的停止键。nchao 的 `5-4 停止播放 #0` 是走 `Execute Text Directive` 发自然语言指令，在 L05C 上验证过，但 L15A 的 siid=5 不存在（spec 里没有 siid=5）。默认 `stop_command = "3-4"`；`5-4 停止播放 #0` 作为备选值写进配置示例。

`stop_mode` 是用户级决策（和 `mute_xiaoai` 同级），放进 `Config` 并加入 `HOT_KEYS`（热更新）。`use_command` 同样归 `HOT_KEYS`——`do_tts`（L558）每次调用都读 `self.config.use_command`，不需要重连。默认 `miot`——因为 UA 修复后 MIoT 路径对 L15A 更可能掐得住；`ubus` 作为回退。

### D2b. 无参数 MIoT action 必须带 `[]`（真机发现）

miservice 3.0.1 `miio_command`（`miiocommand.py` L119-121）只在 `argc > 0` 时走 `miot_action` 分支；`"3-4"` 这种裸指令会落到 L123 的 `miio_get_props(did, [(3,4)])`，读一个不存在的属性，返回 `[None]`，**Stop 从未执行**。真机日志 `MIoT stop '3-4' -> [None]` 即此症状。spec 声明的零参数写法是字面量 `[]`。

处理：`stop_command` 默认改为 `"3-4 []"`；新增 `_ensure_action_args()` 对单 token 的纯数字指令自动补 `[]`，用户在 Web 里填 `3-4` 也能正常工作。`wakeup_xiaoai` 发的 `"7-1 小爱同学"` 本身带参数，一直走 action 分支，不受影响。

### D2c. L15A 真机拒绝 `3-4 Stop`，默认回到 ubus（2026-12-23 真机发现）

修完 D2b 的 `[]` 问题后，真机日志变为 `MIoT stop '3-4 []' -> -704220008`。该码在米家错误码表中为 **「无效的 ID」**（mijia-api `errors.md`、ha_xiaomi_home 错误表一致）。spec v1/v2 都声明 `siid=3 action#4 Stop`，但设备固件显然未实现它——**spec 是型号声明，固件可以是子集**。mi-gpt 的 compatibility 表也从未有人在 L15A 上用 `3-x` action（只用 `[3,1,1]` 读状态）。

决策：`stop_mode` 默认改回 `ubus`（上游行为，所有机型可用）；MIoT 路径返回非 0 码或 `[None]` 时**视为失败并回落 ubus**，不再只看异常。`miot` 保留为可选——L05C 用户可用 `5-4 停止播放 #0`。

待验证：`-127` 消失、7-3 TTS 通了之后，**ubus `player_pause` 对 L15A 是否已足够掐断抢答**——之前观察到的"抢答"是在 `-127` 下 AI 回答根本没发出去时看到的，不是 pause 失效的证据。

### D3. 日期注入放在 `ChatBot._messages`，不放 `Config.prompt`

`prompt` 是用户配置，运行时拼日期会污染 Web 显示的配置值。`_messages` 是每次请求构建 messages 的唯一入口（`ask` 和 `ask_stream` 都经过它），在此拼接最干净。`inject_date` 归 `HOT_KEYS`。

### D4. 口令归一化——不做，基线已有

`xiaogpt.py` L866-895 的 `_conversation_command()` 已覆盖全部 ASR 变体（开始/开启/打开/启动/进入 × 持续/连续；结束/退出/关闭），`run_forever` L914 已在用。nchao 修的是上游 `==` 精确匹配，PR #627 重写时已修。本 change 只补一个回归测试。

### D5. 多架构用 Buildx + QEMU（workflow 已有），只改 platforms

`docker/setup-qemu-action` + `docker/build-push-action` 已在 workflow 里，ARM64 通过 QEMU 模拟构建。`pyproject.toml` 的 `lingua-language-detector` 是纯 Python 包，无原生编译，QEMU 构建可接受（预计 5-8 分钟）。若过慢，后续可加 `buildx` 的 `arm64` 原生 runner。

### D5b. L15A 唤醒命令改为 `7-1`，第二入参默认留空

**Round 3 一手证据**（MIoT 官方 spec JSON，`miot-spec-v2/instance?type=...xiaomi-l15a:2`）：

```
siid=7 Intelligent Speaker
   action #1 Wake Up                  in=[]           ← 正牌唤醒
   action #3 Play Text                in=[text]       ← TTS，上游 7-3 正确
   action #4 Execute Text Directive   in=[text, silent(bool)]  ← 上游当成唤醒用的是这个
   prop   #2 Silent Execution         fmt=bool
```

mi-gpt 的 `compatibility.md`（用户实测，标注来源）也写 L15A wakeUpCommand = `[7, 1]`；xiaogpt 上游 `HARDWARE_COMMAND_DICT` 的 `7-4` 无来源标注，与 spec 不符。**结论：`7-4` 是“执行文本指令”，`7-1` 才是“唤醒”**。Round 1 纠结的 `0` / `#0` 是在错误的 action 上调参数——改为 `7-1` 后 spec 说 `in=[]`，第二入参默认应为空。

`HARDWARE_COMMAND_DICT` 中与 L15A 共用 `7-4` 的 L17A / X6A / X10A / X08E 一并改为 `7-1`（Round 3 逐一拉取五个型号的 MIoT spec 核实：siid=7 action#1 均为 Wake Up，`in=[]`；mi-gpt 表中 L17A / X10A 也为 `[7, 1]`）。为防个别机型仍需第二入参，保留 `wakeup_silent_arg: str = ""`（`HOT_KEYS`），非空时拼到指令末尾；miservice 的 `#` 是强制字符串转义（`str2val`），`#0` → `"0"`、`0` → `0`。

### D6. Release 流程：tag → GitHub Release + 多架构镜像，跳过 PyPI

`release.yaml` 的 `release-pypi` job 在 fork 上必失败（无 `PYPI_API_TOKEN`）。改为：tag `v*` 推送 → `create-release` job（`softprops/action-gh-release`，自动生成 changelog）→ `build-image` job（复用 docker-ghcr 的 build 步骤，`platforms: linux/amd64,linux/arm64`，tag 为 `v1.2.3` + `latest`）。`docker-ghcr.yaml` 保留 main 分支的 sha/latest 标签，同时加 `v*` tag 触发。

### D7. Web UI 放在现有「高级配置」区，复用 switch/select 组件

`app.js` 的配置区已有 `mute_xiaoai`（bool switch）和 `tts`（enum select）的渲染模式。`use_command` / `inject_date` 复用 switch，`stop_mode` 复用 select，`wakeup_silent_arg` 复用 text input。实施前先读 `app.js` 对应区块（grep `mute_xiaoai` 定位），不新建组件。

## Risks / Trade-offs

| 风险 | 缓解 |
|---|---|
| ~~`3-4` Stop 在 L15A 上不生效~~ **已发生**：真机返回 `-704220008` | 默认 `stop_mode=ubus`；MIoT 非 0 码自动回落；`stop_command` 可改 |
| X6A 没有 `3-4 Stop`，MIoT 停止对其失败 | MIoT 失败自动回落 ubus；配置示例注明 X6A 用 `stop_mode: ubus` |
| 上游 MiService 发新版含 iOS-18.5 UA（PR #68 已合并，PyPI 未发） | 删除 patch，一行 revert |
| 小米再下线 iOS-18.5 客户端 | `XIAOGPT_MIIO_UA` 换 nchao 的 Android UA，无需改代码 |
| UA 字符串再被下线 | `XIAOGPT_MIIO_UA` 环境变量覆盖 |
| use_command 路径 TTS 不分段，延迟 +0.5~1s | 这是 `use_command` 本身的特性，不在本 change 范围 |
| QEMU 构建 ARM64 慢 | GHA cache；必要时加原生 runner |
| 上游 `xiaogpt.py` 持续变动 | 改动集中在 4 个方法，diff 小，易 rebase |

## Migration Plan

无 breaking change。所有新字段有默认值，`use_command: false` 的用户行为不变。部署侧：push main → 自动出 `sha-xxx` 多架构镜像；打 tag → 出 `v*.*.*` + GitHub Release。

## Open Questions

- ~~L15A 的 MIoT spec 中停止 action 是否就是 `5-4`？~~ **已核实**：spec 为 `3-4 Stop`，无 siid=5
- ~~唤醒第二入参 `#0` / `0` 哪个静默？~~ **已核实**：唤醒是 `7-1`，`in=[]`，无需第二入参
- ~~X6A / X08E 是否也适用 `7-1`？~~ **已核实**：五个型号（L15A / L17A / X10A / X08E / X6A）spec 的 siid=7 完全一致，`7-1` 均为 Wake Up
- `wakeup_xiaoai` 发 `"7-1 小爱同学"`，把唤醒词当成 action 入参传给 spec 声明 `in=[]` 的 Wake Up——音箱是否忽略多余入参？若唤醒行为异常，改为 `"7-1 []"`（去掉唤醒词）对照
- X6A 的 siid=3 **没有 `Stop` action**（只有 Play/Pause/Previous/Next）→ `stop_mode=miot` 对 X6A 发 `3-4` 会失败，由“MIoT 失败自动回落 ubus `player_pause`”兜底；X6A 用户建议显式配 `stop_mode: ubus` 或 `stop_command: "3-3"`（Pause）
- Web 的 `use_command` 是否应该默认显示在"高级配置"？（本 change 只加进 EDITABLE_KEYS，UI 展示位置由 PR #627 的前端决定）
