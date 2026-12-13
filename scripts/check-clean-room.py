#!/usr/bin/env python3
"""
Workgrade Clean-Room & Compliance Gate (MIT)

Scans the public repository for:
  1. Em dashes (\u2014) in public prose/files
  2. PII patterns (non-example emails, SSNs, non-555 real-looking phone numbers)
  3. Secrets, private keys, and local workstation home paths
  4. Internal operational codenames via salted SHA-256 token digests (zero literal internal names stored in public code)
  5. Non-permissive copyleft/restricted licenses or banned dependencies in package manifests
  6. Optional external private blocklist (--private-blocklist, WORKGRADE_PRIVATE_BLOCKLIST, or ~/.config/workgrade/cleanroom-blocklist.txt)

Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys
from typing import Iterable

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent

SKIP_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "dist",
    "coverage",
    "tmp",
}

TEXT_EXTENSIONS = {
    ".md",
    ".txt",
    ".json",
    ".jsonl",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".py",
    ".html",
    ".css",
    ".yaml",
    ".yml",
    ".toml",
    ".sh",
    ".csv",
    ".svg",
    "",
}

ALLOWED_EXAMPLE_EMAIL_DOMAINS = {
    "example.com",
    "example.org",
    "example.net",
    "workgrade.org",
    "workgrade.dev",
    "alderbrookmillwork.example",
    "canyoncrest.example",
    "harborviewinn.example",
    "clearwaterpg.example",
    "meridianservices.example",
    "apexfield.example",
}

# Salted SHA-256 prefixes ("wg-r668-v1:<lowercase-token>") blocking internal operational codenames
# without storing literal internal identifiers in the public repository.
INTERNAL_TOKEN_SALT = "wg-r668-v1:"
INTERNAL_TOKEN_HASHES = {
    "007d9ef15e9dcf54",
    "067cc6700a027c77",
    "0749880114319dcb",
    "19f08b89afe8663a",
    "1e544a9c8c62467c",
    "2caeffa962f082b7",
    "34dd42766f37a6c3",
    "38b5fcd41cf5eb21",
    "49d2de1392f009c4",
    "4f1299dac9f00995",
    "555f82c7c26917cf",
    "56d7af956fdb9cb5",
    "5cc1d09c3670d470",
    "61b637277c6d55a3",
    "699affac831dcec8",
    "69a840c5afe22902",
    "6ce1c19dde4ad160",
    "6e9cc8e437dc7244",
    "76df3bc81efae0f1",
    "84ba52bd4fb3f86a",
    "8d0362708dd85fa0",
    "8d34b402451a6164",
    "8e6b7f1ada9c7b45",
    "8f415bf71fd19c37",
    "95e0dafb7a37a3dc",
    "9919a10e3fdea157",
    "a1709a8686fb1c10",
    "a3fcc469da6dbcbb",
    "b3c8bfd1eda84ff9",
    "b82f3db97f00bbcd",
    "bf4e9b2121cfee43",
    "c5057ea00c1e56df",
    "c6f5640a9d92c84c",
    "c7d48cd8d2e3f43d",
    "cd21b4a584fa2587",
    "d000efaf22845610",
    "d3924b2d98daea37",
    "d4ea29f993a93302",
    "dccb3905812290f4",
    "e338d5e69dd4bbcf",
    "f19550c356051b3b",
    "f220084be8231067",
    "f2624096699be8ee",
    "f5a233d3b37b78f4",
    "fd8de8a56825cf87",
}

BANNED_LICENSE_TOKENS = (
    "GPL",
    "AGPL",
    "LGPL",
    "SSPL",
    "BSL",
    "BUSL",
    "ELASTIC-2.0",
    "COMMONS-CLAUSE",
    "UNLICENSED",
    "PROPRIETARY",
)

BANNED_PACKAGES = {
    "gpl-package",
    "agpl-package",
    "readline-sync-gpl",
    "mysql-gpl",
    "mongodb-sspl",
    "redis-rsal",
    "minio-agpl",
    "n8n",
    "odoo",
}

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
SSN_RE = re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?1[-.\s]?)?\(?\b([2-9]\d{2})\)?[-.\s]+([2-9]\d{2})[-.\s]+(\d{4})\b")
HOME_PATH_RE = re.compile(r"(?:/Users/|/home/|C:\\Users\\)[A-Za-z0-9._-]+")
WORD_TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*")

SECRET_PATTERNS = [
    ("private_key_block", re.compile(r"-----BEGIN " + r"(?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----")),
    ("api_key_sk", re.compile(r"\b" + "sk" + r"-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{20,}\b")),
    ("api_key_google", re.compile(r"\b" + "AIza" + r"[0-9A-Za-z_-]{30,}\b")),
    ("api_key_github", re.compile(r"\b" + "gh" + r"[pousr]_[A-Za-z0-9]{30,}\b")),
    ("api_key_slack", re.compile(r"\b" + "xox" + r"[baprs]-[0-9A-Za-z-]{15,}\b")),
    ("api_key_aws", re.compile(r"\b" + "AKIA" + r"[0-9A-Z]{16}\b")),
]


def load_private_blocklist(explicit_path: str | None) -> tuple[pathlib.Path | None, list[tuple[str, re.Pattern[str]]]]:
    candidates: list[pathlib.Path] = []
    if explicit_path:
        candidates.append(pathlib.Path(explicit_path).expanduser())
    env_path = os.environ.get("WORKGRADE_PRIVATE_BLOCKLIST")
    if env_path:
        candidates.append(pathlib.Path(env_path).expanduser())
    default_cfg = pathlib.Path.home() / ".config" / "workgrade" / "cleanroom-blocklist.txt"
    if not explicit_path and not env_path and default_cfg.exists():
        candidates.append(default_cfg)

    chosen: pathlib.Path | None = None
    for cand in candidates:
        if cand.exists() and cand.is_file():
            chosen = cand
            break
        if explicit_path:
            raise FileNotFoundError(f"Explicit --private-blocklist file not found: {cand}")

    if not chosen:
        return None, []

    compiled: list[tuple[str, re.Pattern[str]]] = []
    for raw_line in chosen.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("regex:"):
            expr = line[len("regex:") :].strip()
            compiled.append((f"private_regex:{hashlib.sha256(expr.encode()).hexdigest()[:10]}", re.compile(expr, re.I)))
        else:
            pat = re.compile(r"(?<![A-Za-z0-9])" + re.escape(line) + r"(?![A-Za-z0-9])", re.I)
            compiled.append((f"private_term:{hashlib.sha256(line.lower().encode()).hexdigest()[:10]}", pat))
    return chosen, compiled


def iter_repo_files(root: pathlib.Path) -> Iterable[pathlib.Path]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            fpath = pathlib.Path(dirpath) / fname
            if fpath.suffix.lower() in TEXT_EXTENSIONS or fpath.name in {"LICENSE", "LICENSE-DATASET"}:
                yield fpath


def check_manifest_licenses(root: pathlib.Path, violations: list[dict]) -> None:
    pkg_path = root / "package.json"
    if pkg_path.exists():
        pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
        lic = str(pkg.get("license", "")).upper()
        for banned in BANNED_LICENSE_TOKENS:
            if re.search(r"\b" + re.escape(banned) + r"\b", lic):
                violations.append(
                    {
                        "file": "package.json",
                        "line": 1,
                        "rule": "r618_banned_license",
                        "detail": f"Non-permissive license '{pkg.get('license')}' is blocked.",
                    }
                )
        for section in ("dependencies", "devDependencies", "optionalDependencies"):
            deps = pkg.get(section) or {}
            if isinstance(deps, dict):
                for dep_name in deps:
                    if dep_name.lower() in BANNED_PACKAGES:
                        violations.append(
                            {
                                "file": "package.json",
                                "line": 1,
                                "rule": "r618_banned_package",
                                "detail": f"Banned package '{dep_name}' in {section}.",
                            }
                        )


def scan_file(
    root: pathlib.Path,
    fpath: pathlib.Path,
    private_patterns: list[tuple[str, re.Pattern[str]]],
    violations: list[dict],
) -> None:
    rel = str(fpath.relative_to(root))
    try:
        text = fpath.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return

    for lineno, line in enumerate(text.splitlines(), start=1):
        # 1. Em dash check
        if "\u2014" in line:
            violations.append(
                {
                    "file": rel,
                    "line": lineno,
                    "rule": "no_em_dash",
                    "detail": "Literal em dash character found in public file.",
                }
            )

        # 2. Local home-directory path leakage
        if HOME_PATH_RE.search(line) and rel != "scripts/check-clean-room.py":
            violations.append(
                {
                    "file": rel,
                    "line": lineno,
                    "rule": "local_path_leak",
                    "detail": "Local workstation user home path found in public file.",
                }
            )

        # 3. Email PII check (RFC 2606 .example TLD and explicit synthetic domains allowed)
        for m in EMAIL_RE.finditer(line):
            domain = m.group(1).lower()
            if domain not in ALLOWED_EXAMPLE_EMAIL_DOMAINS and not domain.endswith(".example"):
                violations.append(
                    {
                        "file": rel,
                        "line": lineno,
                        "rule": "pii_email",
                        "detail": f"Non-synthetic email domain '@{domain}' detected.",
                    }
                )

        # 4. SSN check
        if SSN_RE.search(line):
            violations.append(
                {
                    "file": rel,
                    "line": lineno,
                    "rule": "pii_ssn",
                    "detail": "Potential SSN pattern detected.",
                }
            )

        # 5. Non-555 phone check
        for pm in PHONE_RE.finditer(line):
            exchange = pm.group(2)
            if exchange != "555":
                violations.append(
                    {
                        "file": rel,
                        "line": lineno,
                        "rule": "pii_phone",
                        "detail": "Non-555 phone number pattern detected.",
                    }
                )

        # 6. Secret / API key patterns
        for sec_name, sec_re in SECRET_PATTERNS:
            if sec_re.search(line):
                violations.append(
                    {
                        "file": rel,
                        "line": lineno,
                        "rule": f"secret_{sec_name}",
                        "detail": f"Matched secret/key pattern '{sec_name}'.",
                    }
                )

        # 7. Internal codenames (salted SHA-256 token check)
        for token_match in WORD_TOKEN_RE.finditer(line):
            raw_tok = token_match.group(0).lower()
            candidates = {raw_tok}
            if "-" in raw_tok or "_" in raw_tok:
                candidates.update(part for part in re.split(r"[-_]", raw_tok) if part)
            for tok in candidates:
                digest = hashlib.sha256((INTERNAL_TOKEN_SALT + tok).encode("utf-8")).hexdigest()[:16]
                if digest in INTERNAL_TOKEN_HASHES:
                    violations.append(
                        {
                            "file": rel,
                            "line": lineno,
                            "rule": "internal_codename",
                            "detail": f"Blocked internal identifier digest '{digest}' detected.",
                        }
                    )

        # 8. Optional private blocklist patterns (external file; never echo raw private term to public logs)
        for tag, pat in private_patterns:
            if pat.search(line):
                violations.append(
                    {
                        "file": rel,
                        "line": lineno,
                        "rule": "private_blocklist_match",
                        "detail": f"Matched external private blocklist rule '{tag}'.",
                    }
                )


def run_scan(root: pathlib.Path, private_blocklist_path: str | None) -> dict:
    blocklist_file, private_patterns = load_private_blocklist(private_blocklist_path)
    violations: list[dict] = []
    files_scanned = 0

    check_manifest_licenses(root, violations)
    for fpath in iter_repo_files(root):
        files_scanned += 1
        scan_file(root, fpath, private_patterns, violations)

    return {
        "passed": len(violations) == 0,
        "root": str(root),
        "files_scanned": files_scanned,
        "private_blocklist_loaded": blocklist_file is not None,
        "private_blocklist_terms": len(private_patterns),
        "violations_count": len(violations),
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Workgrade clean-room, PII, secret, license, and blocklist gate.")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Directory to scan (defaults to repository root).")
    parser.add_argument(
        "--private-blocklist",
        default=None,
        help="Optional path to external private blocklist file (outside public repo).",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON report only.")
    args = parser.parse_args(argv)

    result = run_scan(pathlib.Path(args.root).resolve(), args.private_blocklist)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "PASS" if result["passed"] else "FAIL"
        print(
            f"[Workgrade Clean-Room Gate] {status} | files={result['files_scanned']} "
            f"| private_blocklist={'loaded' if result['private_blocklist_loaded'] else 'none'} "
            f"({result['private_blocklist_terms']} rules) | violations={result['violations_count']}"
        )
        for v in result["violations"]:
            print(f"  - {v['file']}:{v['line']} [{v['rule']}] {v['detail']}")

    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
