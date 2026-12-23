# miot-command-channel

## ADDED Requirements

### Requirement: MIoT 客户端身份

系统 SHALL 在导入阶段将 `miservice.miioservice` 模块级 `UA_MIIO` 替换为 MiService 上游 main 的 iOS 18.5 客户端身份，使 `api.io.mi.com/app/miotspec/*` 接受指令。

#### Scenario: 默认 UA 生效

- **WHEN** 进程启动且未设置 `XIAOGPT_MIIO_UA`
- **THEN** 所有 MIoT 请求的 `User-Agent` 为 `iOS-18.5-9.6.603-iPhone12,3--D7744744F7AF32F0544445285880DD63E47D9BE9-8816080-84A3F44E137B71AE-iPhone`（与 MiService main 分支一致）

#### Scenario: 环境变量覆盖

- **WHEN** 设置了 `XIAOGPT_MIIO_UA`
- **THEN** MIoT 请求使用该值作为完整 `User-Agent`

#### Scenario: -127 消失

- **WHEN** `use_command: true` 且 UA 已替换
- **THEN** `miio_command` 调用不再收到 `{"code":-127,"message":"client withdraw"}`

### Requirement: 停止指令

Config 的 `stop_mode` SHALL 默认为 `ubus`（上游行为，所有机型可用）。`stop_if_xiaoai_is_playing` SHALL 按 `stop_mode` 选择停止方式：`miot` 发 MIoT 指令 `stop_command`（默认 `3-4 []`，即 L15A spec `Play Control → Stop`，无入参；**无参数 action 必须带字面量 `[]`**，否则 miservice 将其路由为属性读取并静默返回 `[None]`）；`ubus` 调 `mina_service.player_pause`；`both` 先发 MIoT 再调 ubus。MIoT 路径返回非 0 码或 `[None]` 时 SHALL 视为失败并回落到 ubus。

#### Scenario: 默认 ubus 模式

- **WHEN** `stop_mode` 未配置且小爱正在播放
- **THEN** 仅调用 `mina_service.player_pause`，不发送 MIoT 指令

#### Scenario: miot 模式成功

- **WHEN** `stop_mode: miot` 且小爱正在播放，设备返回 `0`
- **THEN** 发送 `miio_command(miio_service, mi_did, "3-4 []")`，底层调用 `miot_action(did, (3, 4), [])`，不调用 `player_pause`

#### Scenario: 设备拒绝 MIoT 指令

- **WHEN** `stop_mode: miot` 且 `miot_action` 返回负数码（如 L15A 真机对 `3-4` 返回 `-704220008` 无效 ID）
- **THEN** 记录 warning 并回落到 `player_pause`

#### Scenario: 裸指令自动补 []

- **WHEN** `stop_command: "3-4"`（用户漏写参数列表）
- **THEN** 系统自动补为 `"3-4 []"` 再发送，仍作为 action 执行

#### Scenario: 自定义停止指令

- **WHEN** `stop_command: "5-4 停止播放 #0"`（L05C 等机型走 Execute Text Directive）
- **THEN** 发送该文本指令

#### Scenario: MIoT 失败回落

- **WHEN** `stop_mode=miot` 且 `miio_command` 抛出异常
- **THEN** 调用 `mina_service.player_pause`，并记录 warning

#### Scenario: 去重

- **WHEN** 1.5 秒内再次进入 `stop_if_xiaoai_is_playing`
- **THEN** 不发送任何停止指令
- **AND** 去重对所有调用方生效：`run_forever` 的口令处理与 `poll_latest_ask` 共享同一个时间戳

#### Scenario: ubus 回退模式

- **WHEN** `stop_mode=ubus`
- **THEN** 行为与上游一致，仅调用 `player_pause`

### Requirement: L15A 系列唤醒命令

`HARDWARE_COMMAND_DICT` 中 `L15A` / `L17A` / `X6A` / `X10A` / `X08E` 的 wakeup_command SHALL 为 `7-1`（MIoT spec siid=7 action#1 Wake Up，`in=[]`）。`wakeup_xiaoai` SHALL 以 `"<wakeup_command> <唤醒词>"` 发送指令；Config SHALL 提供 `wakeup_silent_arg: str = ""`，非空时追加到指令末尾（miservice `str2val`：`#0` → 字符串 `"0"`，`0` → 整数 `0`）。

#### Scenario: 默认唤醒不带第二入参

- **WHEN** 持续对话模式下触发 `wakeup_xiaoai`，hardware 为 L15A，`wakeup_silent_arg` 未配置
- **THEN** 指令文本为 `7-1 小爱同学`

#### Scenario: 显式追加第二入参

- **WHEN** `wakeup_silent_arg: "#0"`
- **THEN** 指令文本为 `7-1 小爱同学 #0`

#### Scenario: 同系列型号一致

- **WHEN** hardware 为 L17A / X6A / X10A / X08E
- **THEN** wakeup_command 同样解析为 `7-1`
