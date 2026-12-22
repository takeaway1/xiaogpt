# Proposal

## Why

开启 `use_command: true` 后，所有 MIoT 指令（7-3 TTS、7-4 唤醒、5-4 停止）都被 `api.io.mi.com` 以 `-127 client withdraw` 拒绝，LLM 的回答发不到音箱。根因是 miservice 3.0.1 内置的 `UA_MIIO` 是 2020 年的 iOS 客户端身份，已被小米下线（MiService 上游 PR #68 *Fix: -127 client withdraw by updating stale UA_MIIO* 已确认并修复，但未发版到 PyPI）。此外唤醒指令的第二入参类型存疑：上游发 `" 0"`（miservice 解析为整数 `0`），nchao 在 L05C 上实测 `" #0"`（解析为字符串 `"0"`）才能静默唤醒，但该结论未在 L15A 验证。

同时，fork 的 CI 只构建 `linux/amd64` 单架构镜像，且没有 GitHub Release 流程；LAN k8s 节点如果是 ARM 就拉不到镜像。

## What Changes

- **MIoT 通道修复**：在 `xiaogpt/xiaogpt.py` 导入阶段替换 `miservice.miioservice.UA_MIIO` 为 MiService 上游 main 的 `iOS-18.5-9.6.603` 值（PyPI 3.0.1 未发版；nchao 实测的 Android UA 作为备选写入文档），可用 `XIAOGPT_MIIO_UA` 环境变量覆盖
- **L15A 命令表修正**：`HARDWARE_COMMAND_DICT["L15A"]` 的唤醒命令从 `7-4` 改为 `7-1`（MIoT 官方 spec：siid=7 action#1 = Wake Up，无入参；`7-4` 是 Execute Text Directive）。同系列的 L17A / X10A / X6A / X08E 共用 `7-4`，一并改为 `7-1`
- **停止指令改用 spec 原生 Stop**：`stop_mode=miot` 时发 MIoT `3-4`（Play Control → Stop，无入参），而非 nchao 在 L05C 上用的 `5-4 停止播放 #0` 文本指令；指令可配 `stop_command`
- **唤醒参数可配**：新增 `wakeup_silent_arg: str = ""`（默认不带第二入参，对应 spec `in=[]`）；`wakeup_xiaoai` 以该值作为第二入参拼接
- **停止指令改走 MIoT**：`stop_if_xiaoai_is_playing` 优先发 `5-4 停止播放 #0`，失败时回落到 ubus `player_pause`；1.5s 去重；`XIAOGPT_STOP_MODE=miot|ubus|both` 可控
- **日期注入**：新增 `inject_date: bool` 配置，为 true 时在 system prompt 前拼接"今天是 YYYY 年 M 月 D 日，星期 X。"（移植自 redcatH）
- **Web 暴露新配置**：`use_command`、`inject_date` 加入 Web 的 `EDITABLE_KEYS`（`use_command` 归 RECONNECT 类，需重连生效）
- **多架构镜像**：`docker-ghcr.yaml` 的 `platforms` 改为 `linux/amd64,linux/arm64`，增加 tag 触发（`v*`）并产出 `semver` 标签
- **GitHub Release**：`release.yaml` 在 fork 上跳过 PyPI，改为创建 GitHub Release（附 changelog）并依赖多架构镜像 job
- **BACKWARD-COMPATIBLE**：所有新行为都有默认值或环境变量回退，不改变现有 `use_command: false` 用户的行为

## Capabilities

### New Capabilities

- `miot-command-channel` — MIoT 指令通道的客户端身份、停止/唤醒指令的行为契约
- `prompt-context` — 注入到 LLM system prompt 的运行时上下文（日期）

### Modified Capabilities

（无现有 spec，本项目首次使用 OpenSpec）

> 注：PR #627 基线已内置 `_conversation_command()`（`xiaogpt.py` L866-895），覆盖"开始/开启/打开/启动/进入 × 持续/连续"及"结束/退出/关闭"全部口令变体，nchao 修的 `==` 精确匹配问题在本基线不存在，不再纳入。

## Impact

- **代码**：`xiaogpt/xiaogpt.py`（UA 替换、wakeup、stop）、`xiaogpt/config.py`（`inject_date`、`stop_mode`）、`xiaogpt/bot.py`（prompt 拼接）、`xiaogpt/web/state.py`（EDITABLE_KEYS）
- **依赖**：无新增；仍锁 `miservice==3.0.1`
- **CI/CD**：`.github/workflows/docker-ghcr.yaml`、`.github/workflows/release.yaml`
- **部署**：镜像 tag 从 `ghcr.io/takeaway1/xiaogpt:sha-xxx` 扩展到同时有 `v*.*.*`；k8s 清单可钉任一
- **配置文档**：`xiao_config.yaml.example` 增加 `inject_date`、`stop_mode` 示例
