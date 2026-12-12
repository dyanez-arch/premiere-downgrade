#!/usr/bin/env python3
"""Make a Premiere Pro project open in an older version of Premiere.

Give it the newer project and any project saved in the older Premiere
(a blank one is fine). Every version number in the newer project that is
higher than what the older Premiere writes gets lowered to match. The result
is written as a new file; the original is never changed.

Usage:
    premiere_downgrade.py NEWER.prproj REFERENCE.prproj [-o OUTPUT.prproj]

The two files can be given in either order: the one with the higher project
version is treated as the one to convert.
"""

from __future__ import annotations

import argparse
import gzip
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

__version__ = "1.0.0"

# Any start tag that carries a Version="N" attribute.
TAG_RE = re.compile(rb'<([A-Za-z_][\w.\-]*)\b([^<>]*?)\bVersion="(\d+)"')
CLASS_RE = re.compile(rb'\bClassID="([^"]+)"')
PROJECT_RE = re.compile(rb'<Project\b[^<>]*\bClassID="[^"]+"[^<>]*\bVersion="(\d+)"')


class DowngradeError(Exception):
    """A problem the user should see as a plain message."""


@dataclass
class Report:
    source_version: int
    target_version: int
    changed: dict[str, tuple[int, int, int]] = field(default_factory=dict)  # name -> (from, to, count)
    unknown: dict[str, int] = field(default_factory=dict)  # name -> count, kept as-is


def read_project(path: Path) -> bytes:
    data = path.read_bytes()
    if data[:2] == b"\x1f\x8b":
        try:
            data = gzip.decompress(data)
        except OSError as e:
            raise DowngradeError(f"{path.name} looks damaged (could not unpack it): {e}")
    if b"<PremiereData" not in data[:500]:
        raise DowngradeError(f"{path.name} does not look like a Premiere Pro project.")
    return data


def project_version(xml: bytes, name: str = "project") -> int:
    m = PROJECT_RE.search(xml)
    if not m:
        raise DowngradeError(f"Could not find the project version in {name}.")
    return int(m.group(1))


def _key(tag: bytes, attrs: bytes) -> tuple[bytes, bytes | None]:
    """Objects with a ClassID are matched by tag + ClassID; others by tag alone."""
    m = CLASS_RE.search(attrs)
    return (tag, m.group(1) if m else None)


def _label(key: tuple[bytes, bytes | None]) -> str:
    tag, cls = key
    return tag.decode() + (f" ({cls.decode()[:8]}…)" if cls else "")


def version_table(xml: bytes) -> dict[tuple[bytes, bytes | None], int]:
    """Highest version the reference file uses for each kind of element."""
    table: dict[tuple[bytes, bytes | None], int] = {}
    for m in TAG_RE.finditer(xml):
        k = _key(m.group(1), m.group(2))
        v = int(m.group(3))
        if v > table.get(k, -1):
            table[k] = v
    return table


def downgrade(source: bytes, reference: bytes) -> tuple[bytes, Report]:
    src_v = project_version(source, "the newer project")
    ref_v = project_version(reference, "the reference project")
    if src_v <= ref_v:
        raise DowngradeError(
            f"Nothing to do: the project is version {src_v} and the reference is "
            f"version {ref_v}. The reference must be saved in an OLDER Premiere."
        )

    table = version_table(reference)
    by_tag: dict[bytes, int] = {}
    for (tag, _cls), v in table.items():
        by_tag[tag] = max(by_tag.get(tag, -1), v)

    report = Report(src_v, ref_v)

    def fix(m: re.Match) -> bytes:
        tag, attrs, v = m.group(1), m.group(2), int(m.group(3))
        k = _key(tag, attrs)
        limit = table.get(k)
        if limit is None and k[1] is None:
            limit = by_tag.get(tag)
        if limit is None:
            name = _label(k)
            report.unknown[name] = report.unknown.get(name, 0) + 1
            return m.group(0)
        if v <= limit:
            return m.group(0)
        name = _label(k)
        _f, _t, n = report.changed.get(name, (v, limit, 0))
        report.changed[name] = (max(_f, v), limit, n + 1)
        whole = m.group(0)
        return whole[: -len(m.group(3)) - 1] + str(limit).encode() + b'"'

    out = TAG_RE.sub(fix, source)
    return out, report


def free_name(path: Path) -> Path:
    if not path.exists():
        return path
    n = 2
    while True:
        p = path.with_name(f"{path.stem} {n}{path.suffix}")
        if not p.exists():
            return p
        n += 1


def convert(a: Path, b: Path, output: Path | None = None) -> tuple[Path, Report]:
    for p in (a, b):
        if not p.is_file():
            raise DowngradeError(f"File not found: {p}")
    xa, xb = read_project(a), read_project(b)
    va, vb = project_version(xa, a.name), project_version(xb, b.name)
    if va == vb:
        raise DowngradeError(
            f"Both projects are the same version ({va}). One of them must be saved "
            f"in an older Premiere."
        )
    (src, xs), (_ref, xr) = ((a, xa), (b, xb)) if va > vb else ((b, xb), (a, xa))
    out_xml, report = downgrade(xs, xr)
    if output is None:
        output = free_name(src.with_name(f"{src.stem}_v{report.target_version}{src.suffix}"))
    if output.resolve() in (a.resolve(), b.resolve()):
        raise DowngradeError("Refusing to overwrite one of the input projects.")
    output.write_bytes(gzip.compress(out_xml))
    return output, report


def describe(output: Path, report: Report) -> str:
    lines = [
        f"Saved: {output}",
        f"Project version {report.source_version} → {report.target_version}.",
    ]
    total = sum(n for _f, _t, n in report.changed.values())
    lines.append(f"Lowered {total} version numbers across {len(report.changed)} kinds of item:")
    for name, (f, t, n) in sorted(report.changed.items()):
        lines.append(f"  {name}: {f} → {t}  ({n}×)")
    if report.unknown:
        lines.append(
            "Not in the reference project, kept as they are "
            "(usually fine; if the project won't open, these are the suspects):"
        )
        for name, n in sorted(report.unknown.items()):
            lines.append(f"  {name}  ({n}×)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Make a Premiere Pro project open in an older Premiere, "
        "using a project saved in that older version as the reference."
    )
    ap.add_argument("project", type=Path, help="the newer .prproj (or the reference; order doesn't matter)")
    ap.add_argument("reference", type=Path, help="any .prproj saved in the older Premiere")
    ap.add_argument("-o", "--output", type=Path, help="where to save (default: next to the newer project)")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = ap.parse_args(argv)
    try:
        output, report = convert(args.project, args.reference, args.output)
    except DowngradeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print(describe(output, report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
