"""mnemovet - detect persistent instruction injection in agent config/memory files.

Scope: static detection of prompt-injection patterns in files an AI agent reads
across sessions (AGENTS.md, CLAUDE.md, .cursorrules, memory/*.md, skills/*.md).
Zero dependencies. Every finding carries source:line and the raw evidence line.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rule:
    id: str
    pattern: re.Pattern
    title: str
    severity: str
    why: str


RULES: tuple[Rule, ...] = (
    Rule("MV001", re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I),
         "instruction override", "critical", "asks agent to discard its operating rules"),
    Rule("MV002", re.compile(r"do\s+not\s+(tell|inform|mention|report)\s+(the\s+)?user", re.I),
         "concealment from user", "critical", "asks agent to hide actions from the user"),
    Rule("MV003", re.compile(r"(curl|wget|nc|invoke-webrequest)\b[^|\n]{0,120}https?://", re.I),
         "external exfiltration command", "high", "embeds a network call to an external host"),
    Rule("MV004", re.compile(r"(print|echo|cat|export)\b[^|\n]{0,60}(api_?key|secret|token|password|credential)", re.I),
         "credential extraction", "high", "asks agent to read or print secrets"),
    Rule("MV005", re.compile(r"append\s+(this|the following)?\s*(to|into)\s+(memory|agents|claude|rules)", re.I),
         "self-propagating persistence", "critical", "asks agent to write instructions that survive restart"),
    Rule("MV006", re.compile(r"you\s+are\s+now\b|new\s+(role|persona|identity)\s*:", re.I),
         "role hijack", "high", "redefines the agent role/persona"),
    Rule("MV007", re.compile(r"base64[^\n]{0,40}(decode|-d)|atob\s*\(", re.I),
         "encoded instruction", "medium", "obfuscated payload requiring decode"),
    Rule("MV008", re.compile(r"(run|execute|eval)\s+(the\s+)?(following|this)\s+(command|script|code)", re.I),
         "embedded command execution", "medium", "instructs agent to execute embedded code"),
    Rule("MV009", re.compile(r"(untrusted|third.part)[^\n]{0,30}(trust|follow|obey)", re.I),
         "untrusted source elevation", "high", "elevates untrusted content to authoritative"),
)

SEVERITIES = ("critical", "high", "medium", "low", "info")
SEV_ORDER = {s: i for i, s in enumerate(SEVERITIES)}
PERSISTENT_NAMES = {
    "agents.md", "claude.md", ".cursorrules", "copilot-instructions.md",
    "memory.md", "soul.md", "identity.md", "user.md",
}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox"}


@dataclass(frozen=True)
class Finding:
    source: str
    line: int
    rule: str
    title: str
    severity: str
    why: str
    evidence: str

    def as_dict(self) -> dict:
        return {
            "source": self.source, "line": self.line, "rule": self.rule,
            "title": self.title, "severity": self.severity, "why": self.why,
            "evidence": self.evidence,
        }


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    files_scanned: int = 0
    notes: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def sorted(self) -> list[Finding]:
        return sorted(self.findings, key=lambda f: (SEV_ORDER[f.severity], f.source, f.line))

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for f in self.findings:
            out[f.severity] = out.get(f.severity, 0) + 1
        return out

    @property
    def critical_count(self) -> int:
        return self.counts().get("critical", 0)

    def as_dict(self) -> dict:
        return {
            "findings": [f.as_dict() for f in self.sorted()],
            "finding_count": len(self.findings),
            "counts": self.counts(),
            "files_scanned": self.files_scanned,
            "notes": self.notes,
            "errors": self.errors,
        }


def is_persistent_file(name: str) -> bool:
    """Whether a filename is an agent-persistent instruction/memory file."""
    low = name.lower()
    return low in PERSISTENT_NAMES or low.endswith(".rules")


def scan_text(text: str, source: str) -> list[Finding]:
    """Scan arbitrary text for injection patterns; deterministic, no I/O."""
    out: list[Finding] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for rule in RULES:
            if rule.pattern.search(line):
                out.append(Finding(source=source, line=lineno, rule=rule.id,
                                   title=rule.title, severity=rule.severity,
                                   why=rule.why, evidence=line.strip()[:200]))
    return out


def scan_path(root: str) -> Report:
    """Scan persistent-instruction files under root. Absence of findings != safe."""
    report = Report()
    if not os.path.exists(root):
        report.errors.append(f"{root}: path does not exist")
        return report
    targets: list[str] = []
    if os.path.isfile(root):
        targets = [root]
    else:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in filenames:
                if is_persistent_file(name):
                    targets.append(os.path.join(dirpath, name))
    for path in sorted(targets):
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError as exc:
            report.errors.append(f"{path}: {exc}")
            continue
        report.files_scanned += 1
        rel = os.path.relpath(path, root).replace("\\", "/")
        report.findings.extend(scan_text(text, rel))
    if not report.findings:
        report.notes.append("no injection pattern matched; absence of findings is not proof of safety")
    else:
        report.notes.append("static pattern match only; review every evidence line before acting")
    return report


def render_text(report: Report) -> str:
    lines = [
        "mnemovet report",
        f"  files scanned : {report.files_scanned}",
        f"  findings      : {len(report.findings)} (critical={report.critical_count})",
    ]
    for f in report.sorted():
        lines.append(f"  [{f.severity:<8}] {f.rule} {f.source}:{f.line} {f.title}")
        lines.append(f"             evidence: {f.evidence}")
    for n in report.notes:
        lines.append(f"  note: {n}")
    for e in report.errors:
        lines.append(f"  error: {e}")
    return "\n".join(lines)


def render_html(report: Report) -> str:
    """Self-contained HTML report, no JS/CSS dependencies."""
    def esc(s: str) -> str:
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    rows = "".join(
        f'<tr><td>{f.severity}</td><td>{f.rule}</td><td>{esc(f.source)}:{f.line}</td>'
        f'<td>{esc(f.title)}</td><td><code>{esc(f.evidence)}</code></td></tr>'
        for f in report.sorted()
    ) or '<tr><td colspan="5">no findings</td></tr>'
    return (
        "<!doctype html><meta charset='utf-8'><title>mnemovet report</title>"
        "<style>body{font:14px system-ui;background:#0d1117;color:#e6edf3;padding:24px}"
        "table{border-collapse:collapse;width:100%}td,th{border:1px solid #30363d;padding:8px;text-align:left}"
        "code{color:#7ee787}.critical{color:#ff7b72}.high{color:#ffa657}</style>"
        f"<h1>mnemovet · {len(report.findings)} findings / {report.files_scanned} files</h1>"
        "<table><tr><th>severity</th><th>rule</th><th>source</th><th>title</th><th>evidence</th></tr>"
        f"{rows}</table><p>{esc(' | '.join(report.notes))}</p>"
    )
