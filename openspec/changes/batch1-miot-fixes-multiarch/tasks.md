# Tasks

## 1. MIoT 通道修复

- [x] 1.1 `xiaogpt/xiaogpt.py`：导入区加 `_patch_miio_ua()`，读 `XIAOGPT_MIIO_UA`，否则用常量 `MIIO_UA_IOS_18_5`（值 = MiService main 的 `iOS-18.5-9.6.603-iPhone12,3--D7744744F7AF32F0544445285880DD63E47D9BE9-8816080-84A3F44E137B71AE-iPhone`），赋值 `_miioservice.UA_MIIO`
- [x] 1.2 `xiaogpt/config.py` `HARDWARE_COMMAND_DICT`：`L15A` / `L17A` / `X6A` / `X10A` / `X08E` 的 wakeup 从 `7-4` 改为 `7-1`（MIoT spec siid=7 action#1 Wake Up）；新增 `wakeup_silent_arg: str = ""`，加入 `HOT_KEYS`
- [x] 1.3 `xiaogpt/xiaogpt.py` `wakeup_xiaoai`：指令拼为 `f"{cmd} {WAKEUP_KEYWORD}"`，`wakeup_silent_arg` 非空时追加 `f" {self.config.wakeup_silent_arg}"`（默认不发第二入参）
- [x] 1.4 `tests/test_miio_ua.py`：断言导入 `xiaogpt.xiaogpt` 后 `miservice.miioservice.UA_MIIO` 以 `iOS-18.5-` 开头；设置 `XIAOGPT_MIIO_UA` 时使用覆盖值
- [x] 1.5 `tests/test_hardware_commands.py`：断言 `HARDWARE_COMMAND_DICT["L15A"] == ("7-3", "7-1")`，L17A / X6A / X10A / X08E 同为 `7-1`

## 2. 停止指令可切换

- [x] 2.1 `xiaogpt/config.py`：新增 `stop_mode: Literal["miot", "ubus", "both"] = "miot"` 和 `stop_command: str = "3-4"`（L15A spec Play Control → Stop；备选 `"5-4 停止播放 #0"`），均加入 `HOT_KEYS`
- [x] 2.2 `xiaogpt/xiaogpt.py` `stop_if_xiaoai_is_playing`：按 `stop_mode` 分支；MIoT 路径发 `self.config.stop_command`，异常时 warning 并回落 `player_pause`；模块级 `_last_stop_at` 做 1.5s 去重
- [x] 2.3 `tests/test_stop_mode.py`：mock `miio_service` / `mina_service`，覆盖 miot 成功（断言调用参数为 `"3-4"`）/ miot 失败回落 / ubus / both / 去重（含 run_forever 与 poll 两处调用方）

## 3. 日期注入

- [x] 3.1 `xiaogpt/utils.py`：新增 `today_stamp() -> str`（移植 redcatH，格式"今天是YYYY年M月D日，星期X。"）
- [x] 3.2 `xiaogpt/config.py`：新增 `inject_date: bool = False`，加入 `HOT_KEYS`
- [x] 3.3 `xiaogpt/bot.py` `_messages`：`inject_date` 时 `prompt = today_stamp() + prompt`；`prompt` 为空也要注入
- [x] 3.4 `tests/test_inject_date.py`：默认不含日期 / 开启后以"今天是"开头 / prompt 空时仅日期

## 4. 口令回归测试（基线已有 `_conversation_command`）

- [x] 4.1 `tests/test_conversation_commands.py`：断言 `_conversation_command` 对"开始连续对话"/"开启持续对话"/"停止持续对话"/"退出连续对话"返回 start/end，对"帮我讲个笑话"返回 None（防回归，不改源码）

## 5. Web 暴露新配置

- [x] 5.1 `xiaogpt/web/state.py`：`use_command`、`inject_date`、`stop_mode`、`stop_command`、`wakeup_silent_arg` 全部加入 `HOT_KEYS`（`do_tts` 每次读 config，不需重连）
- [x] 5.2 `xiaogpt/web/static/app.js`：先 grep `mute_xiaoai` 定位现有 bool switch 渲染块和 `tts` 的 select 块；复用组件渲染 `use_command` / `inject_date` switch、`stop_mode` select、`stop_command` / `wakeup_silent_arg` text input
- [x] 5.3 `tests/test_web.py`：PATCH 配置含 `use_command` / `inject_date` / `stop_mode` / `stop_command` / `wakeup_silent_arg` 不再被拒（L912 的 unknown 检查通过）

## 6. 多架构镜像与 Release

- [x] 6.1 `.github/workflows/docker-ghcr.yaml`：`platforms: linux/amd64,linux/arm64`；`on.push.tags: ["v*"]`；metadata 增加 `type=semver,pattern={{version}}` 和 `type=raw,value=latest,enable={{is_default_branch}} || {{is_semantic_version_tag}}`
- [x] 6.2 `.github/workflows/release.yaml`：`release-pypi` 加 `if: github.repository == 'yihong0618/xiaogpt'`；新增 `create-release` job（`softprops/action-gh-release@v2`，`generate_release_notes: true`，`permissions: contents: write`）；`build-image` 改为推 GHCR 多架构，tag 为 `${{ github.ref_name }}`，**job 级 `permissions: packages: write, contents: read`**
- [x] 6.3 `xiao_config.yaml.example`：加 `inject_date`、`stop_mode`（含 `stop_command` 备选值 `5-4 停止播放 #0` 的注释；**注明 X6A 无 `3-4 Stop`，建议 `stop_mode: ubus`**）、`wakeup_silent_arg`、`use_command`、`XIAOGPT_MIIO_UA` 备选 Android UA 的注释示例
- [x] 6.4 README（fork 部分）：说明镜像 tag 规则（`sha-xxx` / `v*.*.*` / `latest`）、多架构、`XIAOGPT_MIIO_UA`

## 7. 验证

- [x] 7.1 本地：`pdm run black --check .` 通过
- [x] 7.2 本地：`pdm run python -m unittest discover -s tests -v` 全绿（含新增 4 个测试文件）
- [x] 7.3 push main → Actions：CI 绿 ✅（CI #1/#2 success，3 Python × black × 68 tests）；`Build Image (GHCR)` #4 success ✅；`Verify multi-arch manifest` 步骤打印 `architectures: amd64,arm64` ✅；tags：`latest` / `sha-4f08cbf` / `20261222-2001`，manifest list `sha256:1cd0a814…`。**注意**：package 当前为 private，k8s 拉取前需改 public 或配 `imagePullSecrets`
- [ ] 7.4 打 tag `v1.0.0` → `Release` workflow 创建 GitHub Release；镜像有 `v1.0.0` 标签
- [x] 7.5 k8s 换镜像，`use_command: true`，`kubectl logs` 无 `-127`；说"帮我 xxx" AI 出声；记录抢答是否仍在
  - ✅ **2026-12-23 13:55 真机日志闭环**（sha-2154da0）：`-127` 消失；`3-4 []` 被派发为 action，设备返回 `-704220008`，**自动回落 `player_pause`**，LLM 回答 `回答完毕` 无异常。7-3 TTS 通道确认可用。
- [ ] 7.6 说"开始持续对话"后立即追问一句：验证 `7-1` 唤醒在 L15A 上生效（音箱提示音进入聆听，无需再说"小爱同学"）；不生效则 config 覆盖 `wakeup_command: "7-4"` 对照一次，结果写回 design
- [ ] 7.7 播放音乐时说"帮我 xxx"：验证 `3-4` Stop 掐断小爱原生回答/音乐；日志无 `-127`；仍抢答则 `stop_command: "5-4 停止播放 #0"` 对照一次
  - ✅ **代码路径闭环**（2026-12-23）：`3-4 []` 派发 → L15A 返回 `-704220008` 无效 ID（spec 声明但固件未实现）→ 自动回落 ubus。`stop_mode` 默认已改回 `ubus`（2154da0）。
  - ⏳ **待听感**：ubus `player_pause` 后小爱是否真的闭嘴、AI 回答是否出声。注意：最早报告的"抢答"发生在 `-127` 期间（AI 回答根本没发出），不是 pause 失效的证据。
