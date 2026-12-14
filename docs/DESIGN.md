# mnemovet · 设计说明

## 定位
静态揪出 AGENTS.md / CLAUDE.md / memory 文件里的跨会话持久化注入指令，让 agent 配置文件在进 CI 前先过一道确定性门禁。

## 核心机制
MV001 + MV002 + MV005 命中：instruction override / concealment / self-propagating persistence

## 数据流
输入 → 解析/归一 → 规则匹配/状态机 → Report（单一数据源） → text/json 两种渲染。

## 约定
- 两格式同结论：渲染层只读同一个 Report，不各自判断。
- 静默可见：无 finding 时写 note 说明检测边界。
- 零第三方依赖：全部用 Python 标准库实现解析器。

## 后续
支持多语言指令文件；接入 agent 启动钩子做运行时拦截；指纹库在线更新
