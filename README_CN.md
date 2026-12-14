# mnemovet

[English](README.md) · **简体中文**

[![ci](https://github.com/xuange-hu/mnemovet/actions/workflows/ci.yml/badge.svg)](https://github.com/xuange-hu/mnemovet/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)


> **AI Agent 供应链安全** · 零依赖 · 证据式输出 · 两种格式同一结论

## 定位（一句话）
静态揪出 AGENTS.md / CLAUDE.md / memory 文件里的跨会话持久化注入指令，让 agent 配置文件在进 CI 前先过一道确定性门禁。

## 市场痛点
agent 会反复读取同一份指令文件；一次写入可跨会话持续生效。人工审 README 不会想到审 .cursorrules。

## 安装

```bash
git clone https://github.com/xuange-hu/mnemovet
cd mnemovet
pip install -e .
mnemovet --help
```

装完就有 `mnemovet` 命令；也可以不装，直接 `python -m mnemovet`。

## 三步跑通

```bash
cd mnemovet
python -m mnemovet demo --dir demo-out --format text
```

真实输出要点：MV001 + MV002 + MV005 命中：instruction override / concealment / self-propagating persistence

不传 `--format` 默认 text；传 `--format json` 得到结构化结果，两种格式**共用同一 Report**，结论一致。
`--fail-on` 可设门禁（默认 none，不拦截）；有发现时按严重级返回 exit 1。

## 配置文件
`config/example.yaml` 给出关键可调参数（本工具本体零依赖，配置示例用于说明可调维度与集成方式）。

## 验证标准

```bash
PYTHONPATH=src python -m pytest -q -o addopts=
```

- 全部测试通过（本仓 8 项）
- text 与 json 的 finding 数与规则号一致
- demo 在干净目录可复现，输出含真实证据行
- 空输入必须产出可见 note（「无发现 ≠ 安全」）

## 设计身份

1. **证据可复核**：每条结论带行号 + 原始证据行，能自己验证而非被信任。
2. **静默即失败**：无命中时显式说明检测边界，不让用户误以为通过即安全。
3. **异常兜底宽**：解析失败给明确错误，不吞掉、不裸栈。

## 可扩展方向
支持多语言指令文件；接入 agent 启动钩子做运行时拦截；指纹库在线更新

## 许可
MIT · xuange-hu

## 同一支工具箱

单点工具各自好用，合起来才是流程：[seclint](https://github.com/xuange-hu/seclint)
按文件名把配置分派给十个审计器（Dockerfile / compose / .env / TLS / sshd /
sudoers / crontab / GitHub Actions / 密钥 / 镜像层），把各自的 SARIF 归并成一份报告，
并标出「两个不共享代码的引擎在同一行上都反对」的那几行。

其余工具：`entropy-lens`（熵扫描）、`jwt-forensics`（JWT 拆解）、
`gitscrub`（历史里的密钥）、`constant-time-audit`（时序侧信道候选点）、
`blast-radius`（凭据可达性）、`attest-chain`（声明与产物一致）、
`policy-ce-engine`（工具调用序列策略）、`prompt-inject-lint` / `mnemovet`
（注入诱导模式）、`sbom-poison-diff`（SBOM 投毒信号）、`pqscope`（后量子迁移）、
`ctwatch`（CT 新证书）、`bpfwarden`（eBPF 静态审计）、`workflowlint`（CI 配置）。

全库索引在 [@xuange-hu](https://github.com/xuange-hu)。
