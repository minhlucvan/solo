"""Stub generator — parse interface spec markdown and emit a Python stub class.

Called by workflows to generate lightweight fakes of dependency modules
so that each module can develop and test in isolation.

The interface spec is a markdown file with a specific structure (see the PRD
for the full format).  This parser extracts:

- The interface name and version
- Data types / schemas
- Function signatures
- Stub behaviour specification

Output: a syntactically valid Python file with stub classes.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class StubFunc:
    name: str
    params: list[tuple[str, str]] = field(default_factory=list)  # (name, type_hint)
    return_type: str = "None"
    body: str = "pass"
    doc: str = ""


@dataclass
class InterfaceSpec:
    name: str
    version: int = 1
    provider: str = ""
    consumer: str = ""
    types: dict[str, str] = field(default_factory=dict)  # name -> code
    functions: list[StubFunc] = field(default_factory=list)
    stub_spec: str = ""


def parse_interface(path: Path) -> InterfaceSpec:
    """Parse a markdown interface spec into an ``InterfaceSpec``."""
    text = path.read_text()
    spec = InterfaceSpec(name=path.stem)

    # Name from heading
    m = re.search(r"^# Interface:\s*(.+)", text, re.MULTILINE)
    if m:
        spec.name = m.group(1).strip()

    # Version
    m = re.search(r"Contract version:\s*(\d+)", text)
    if m:
        spec.version = int(m.group(1))

    # Provider / Consumer
    m = re.search(r"Provided by:\s*(.+)", text)
    if m:
        spec.provider = m.group(1).strip()
    m = re.search(r"Consumed by:\s*(.+)", text)
    if m:
        spec.consumer = m.group(1).strip()

    # Data types — code blocks under "## Data Types"
    current_type = None
    in_data_types = False
    in_stub = False
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("## Data Types"):
            in_data_types = True
            in_stub = False
            i += 1
            continue
        if line.startswith("## Functions"):
            in_data_types = False
            in_stub = False
            i += 1
            continue
        if line.startswith("## Stub"):
            in_data_types = False
            in_stub = True
            i += 1
            continue
        if line.startswith("## "):
            in_data_types = False
            in_stub = False
            i += 1
            continue

        if in_data_types:
            m = re.match(r"^###\s+(.+)", line)
            if m:
                current_type = m.group(1).strip()
                spec.types[current_type] = ""
                i += 1
                continue
            if current_type and line.strip():
                spec.types.setdefault(current_type, "")
                spec.types[current_type] += line + "\n"

        if line.startswith("### `"):
            m = re.match(r"^###\s+`(.+)\((.+)?\)\s*->\s*(.+)`", line)
            if m:
                func = StubFunc(name=m.group(1), return_type=m.group(3).strip())
                # Parse params
                params_str = m.group(2) or ""
                for part in params_str.split(","):
                    part = part.strip()
                    if ":" in part:
                        pname, ptype = part.split(":", 1)
                        func.params.append((pname.strip(), ptype.strip()))
                    elif part:
                        func.params.append((part, "Any"))
                # Collect body lines from subsequent indented lines
                j = i + 1
                body_lines = []
                while j < len(lines) and (lines[j].startswith("  ") or lines[j].startswith("\t") or not lines[j].strip()):
                    if lines[j].strip():
                        body_lines.append(lines[j].strip())
                    j += 1
                if body_lines:
                    func.doc = " ".join(body_lines)
                spec.functions.append(func)

        if in_stub and line.startswith("-"):
            spec.stub_spec += line.strip() + "\n"

        i += 1

    return spec


def generate_stub(spec: InterfaceSpec, class_name: Optional[str] = None) -> str:
    """Generate a Python stub module from an ``InterfaceSpec``."""
    cn = class_name or spec.name.split("::")[-1].capitalize() + "Stub"

    lines = [
        f'"""Stub for {spec.name} (v{spec.version}).',
        "",
        f"Auto-generated from interface spec.  Provider: {spec.provider}",
        f"Consumer: {spec.consumer}",
        "",
        "This is a lightweight fake for isolated development.",
        '"""',
        "",
        "from __future__ import annotations",
        "",
        "import uuid",
        "from datetime import datetime",
        "",
    ]

    # Generate data types
    if spec.types:
        lines.append("")
        lines.append("# --- Data types ---")
        for type_name, type_code in spec.types.items():
            lines.append(f"class {type_name}:")
            has_members = False
            for attr_line in type_code.strip().split("\n"):
                attr_line = attr_line.strip()
                if attr_line.startswith("- `"):
                    m = re.match(r"- `(\w+)`:\s*(\w+)", attr_line)
                    if m:
                        lines.append(f"    {m.group(1)}: {m.group(2)}")
                        has_members = True
            if not has_members:
                lines.append("    pass")
        lines.append("")

    # Generate the stub class
    lines.append(f"class {cn}:")
    lines.append(f'    """Stub for {spec.name}."""')
    lines.append("")

    for func in spec.functions:
        params = ", ".join(
            f"{n}: {t}" for n, t in func.params
        )
        lines.append(f"    def {func.name}(self{', ' + params if params else ''}) -> {func.return_type}:")
        if func.doc:
            lines.append(f'        """{func.doc}"""')
        # Generate stub body based on return type
        rt = func.return_type.lower()
        if "str" == rt or "str" in rt:
            lines.append('        return uuid.uuid4().hex')
        elif "int" in rt:
            lines.append("        return 0")
        elif "float" in rt:
            lines.append("        return 0.0")
        elif "bool" in rt:
            lines.append("        return True")
        elif "list" in rt or "list" in func.return_type:
            lines.append("        return []")
        elif "dict" in rt or "dict" in func.return_type:
            lines.append("        return {}")
        elif "none" in rt:
            lines.append("        return None")
        else:
            lines.append("        return None")
        lines.append("")

    return "\n".join(lines)


def run_stub(args: list[str]) -> None:
    """Entry point for ``solo-stub``.

    Usage: solo-stub <interface-spec.md> [output-dir]
    """
    if not args:
        print("Usage: solo-stub <interface-spec.md> [output-dir]", file=sys.stderr)
        sys.exit(1)

    spec_path = Path(args[0])
    if not spec_path.is_file():
        print(f"Interface spec not found: {spec_path}", file=sys.stderr)
        sys.exit(1)

    spec = parse_interface(spec_path)
    stub_code = generate_stub(spec)

    if len(args) > 1:
        out_dir = Path(args[1])
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{spec_path.stem}_stub.py"
        out_path.write_text(stub_code)
        json.dump({"ok": True, "path": str(out_path)}, sys.stdout)
    else:
        sys.stdout.write(stub_code)
