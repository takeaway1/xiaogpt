# prompt-context

## ADDED Requirements

### Requirement: 日期注入

Config SHALL 提供 `inject_date: bool`（默认 `false`）。为 `true` 时，`ChatBot` 构建 messages 时 SHALL 在 system prompt 最前面拼接当前本地日期"今天是 YYYY 年 M 月 D 日，星期 X。"。

#### Scenario: 默认关闭

- **WHEN** `inject_date` 未配置
- **THEN** system prompt 与上游一致，不含日期

#### Scenario: 开启后拼接

- **WHEN** `inject_date: true` 且 `prompt: "请用300字以内回答"`
- **THEN** system message 为 `"今天是2026年12月23日，星期三。请用300字以内回答"`

#### Scenario: prompt 为空时仍注入

- **WHEN** `inject_date: true` 且 `prompt` 为空
- **THEN** system message 仅含日期句子
