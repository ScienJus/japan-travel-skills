#!/usr/bin/env python3
"""Check publishable source files or a ZIP; report locations/rules, never matching values."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parents[1]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
# Read the entire username component, including Unicode and spaces. In particular,
# an allowed example prefix must not hide a different user's full name.
HOME = re.compile(r"/(?:Users|home)/([^/\\\r\n\"'<>`]+?)(?=/|[\"'<>`\r\n]|$)")
WINDOWS_HOME = re.compile(
    r"(?i)\b[A-Z]:\\+Users\\+([^/\\\r\n\"'<>`]+?)(?=[/\\]|[\"'<>`\r\n]|$)")
TOKENS = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA |ENCRYPTED )?PRIVATE KEY-----"),
    "github_token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b"),
    "cloud_access_key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "google_api_key": re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    "api_token": re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}\b"),
    "slack_token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"),
    "credential_literal": re.compile(
        r"(?i)(?<![\w-])(?P<key_quote>[\"']?)"
        r"(?:api[_-]?key|password|access[_-]?token|secret|sessionid|authenticity_token)"
        r"(?P=key_quote)\s*[:=]\s*(?P<value_quote>[\"'])"
        r"[A-Za-z0-9_+/=-]{20,}(?P=value_quote)"),
    "url_credentials": re.compile(r"https?://[^\s/@:]+:[^\s/@]+@"),
}
EXAMPLE_USERS = {"user", "runner", "username", "example"}
SKIP_DIRS = {".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
             ".mypy_cache", ".ruff_cache", ".tox", ".nox", "node_modules"}
MAX_FILE_BYTES = 8 * 1024 * 1024
# Reviewed Pages images, slide deck and font, served unchanged from the source assets.
# Each entry covers the build path and the same path under site/. See site/README.md.
REVIEWED_SITE_MEDIA = {
    "assets/kyoto-nara/kyoto-nara.pptx": "20a38dfc9205d57364188cc609a511cbe36343e069f8178e2caabfeaa458e173",
    "assets/kyoto-nara/slide-1.webp": "0bd26100a772e663a28e847fdf6fc1757aa8e9eade6180b8b41ada206f965a7f",
    "assets/kyoto-nara/slide-2.webp": "44899858579de9a7afa30b352d2246d727270e525fb3941490d2a097175ec7ec",
    "assets/kyoto-nara/slide-3.webp": "d5ddfcea280c2e3c739e1f929fdef33d18bf9115ec4a0ef78c15bbb3983b7b14",
    "assets/kyoto-nara/slide-4.webp": "c148ec9d104f5ab8d33b55600ccfcf04ebc06d7f5316d018bca127100c9fe327",
    "assets/kyoto-nara/slide-5.webp": "5000403572f283b83f8ebd786d88bd05362e1d0fa31f4f6ccfed563dad46f080",
    "assets/kyoto-nara/slide-6.webp": "992ff65230eb59fd41a4e2c41027d437937f724e6ff870f9bde76b1f694e3f7a",
    "assets/kyoto-nara/slide-7.webp": "8890dc59bdd99c2efc517a174f96b6bfb60b736627c840c8658bae41551e6208",
    "assets/kyoto-nara/slide-8.webp": "496f6be6ca4c87e0995451ea504d6f96d428e7e916678e5609a37762e3aa6470",
    "assets/kyoto-nara/slide-9.webp": "aa3b48de8365e02fb20361d4d9b914d0165666c7a5d12222f2bd9a2c162902f7",
    "assets/manrope.woff2": "8bd97e6bbbc1f602a8f791530eed1064c9a357d5731bbc76e3fc587fb068728f",
    "assets/kyoto-kiyomizu.jpg": "523562554735076d26b79244ad22e258d64c43da5c7d6ffd3e77c6dddee2bdec",
    "assets/nara-park.jpg": "c9f1183a723248ad24c44843b0aa7fa1aed34b4e58f82f24c6e628bf182a6532",
}


def example_domain(domain):
    domain = domain.lower().rstrip(".")
    return any(domain == suffix or domain.endswith("." + suffix)
               for suffix in ("example.com", "example.net", "example.org", "example", "invalid", "test"))


def private_matches(text):
    for match in EMAIL.finditer(text):
        if not example_domain(match[1]):
            yield "email_address", match.span()
    for pattern in (HOME, WINDOWS_HOME):
        for match in pattern.finditer(text):
            if match[1].lower() not in EXAMPLE_USERS:
                yield "personal_home_path", match.span()
    for rule, pattern in TOKENS.items():
        for match in pattern.finditer(text):
            yield rule, match.span()


def display_path(path):
    # Even a filename can contain a token or email. Do not put it in a diagnostic.
    return "[redacted-path]" if any(private_matches(path)) else path


def finding(path, line, rule):
    return {"path": display_path(str(path)), "line": line, "rule": rule}


def scan_bytes(path, data):
    name = PurePosixPath(str(path)).name.lower()
    findings = []
    if (name.startswith(".env") and name not in (".env.example", ".env.sample")
            or name in ("id_rsa", "id_ed25519", ".netrc", ".npmrc", ".pypirc",
                        ".git-credentials", "cookies.txt", "cookies.json")
            or name.endswith((".p12", ".pfx", ".pem", ".key"))):
        findings.append(finding(path, 1, "sensitive_filename"))
    if any(private_matches(str(path))):
        findings.append(finding(path, 1, "sensitive_filename_content"))
    if len(data) > MAX_FILE_BYTES:
        return findings + [finding(path, 1, "oversized_file_requires_review")]
    expected_digest = REVIEWED_SITE_MEDIA.get(str(path).removeprefix("site/"))
    if str(path) == "assets/icon.png":
        # The plugin icon is a PNG export of the site header's two mountain paths.
        expected_digest = "eda55007e3fe2dc31ad0e84f45098c97a365939d9792346d5560e49e8bbc80f1"
    if expected_digest is not None:
        if sha256(data).hexdigest() != expected_digest:
            findings.append(finding(path, 1, "reviewed_media_checksum_mismatch"))
        return findings
    try:
        if b"\0" in data:
            raise UnicodeError()
        text = data.decode("utf-8-sig")
    except UnicodeError:
        return findings + [finding(path, 1, "non_text_requires_review")]
    for number, line in enumerate(text.splitlines(), 1):
        findings.extend(finding(path, number, rule) for rule in
                        sorted({rule for rule, _ in private_matches(line)}))
    return findings


def source_files(root):
    if (root / ".git").exists():
        # Include untracked release candidates and tracked files even if now ignored.
        result = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=root, capture_output=True, check=True)
        return sorted({os.fsdecode(p) for p in result.stdout.split(b"\0") if p})
    files = []
    for current, directories, names in os.walk(root, followlinks=False):
        for name in list(directories):
            path = Path(current) / name
            if path.is_symlink():
                files.append(path.relative_to(root).as_posix())
                directories.remove(name)
            elif name in SKIP_DIRS:
                directories.remove(name)
        files.extend((Path(current) / name).relative_to(root).as_posix() for name in names)
    return sorted(files)


def check_root(root):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected a source directory")
    findings = []
    for relative in source_files(root):
        path = root / relative
        # Do not follow files or parent-directory links outside the source tree.
        parents = path.relative_to(root).parts
        if any((root.joinpath(*parents[:n])).is_symlink() for n in range(1, len(parents) + 1)):
            findings.append(finding(relative, 1, "symlink_requires_review"))
        elif path.exists():
            if not path.is_file():
                findings.append(finding(relative, 1, "non_regular_file"))
            elif path.stat().st_size > MAX_FILE_BYTES:
                findings.append(finding(relative, 1, "oversized_file_requires_review"))
            else:
                findings.extend(scan_bytes(relative, path.read_bytes()))
    return findings


def check_archive(path):
    findings = []
    with ZipFile(path) as archive:
        if len(archive.infolist()) > 5000 or sum(m.file_size for m in archive.infolist()) > 32 * 1024 * 1024:
            return [finding("[archive]", 1, "archive_limit_requires_review")]
        for member in archive.infolist():
            name = PurePosixPath(member.filename)
            if name.is_absolute() or ".." in name.parts or "\\" in member.filename:
                findings.append(finding(member.filename, 1, "unsafe_archive_path"))
            elif member.is_dir():
                continue
            elif (member.external_attr >> 16) & 0o170000 == 0o120000:
                findings.append(finding(member.filename, 1, "symlink_requires_review"))
            elif member.file_size > MAX_FILE_BYTES:
                findings.append(finding(member.filename, 1, "oversized_file_requires_review"))
            else:
                findings.extend(scan_bytes(member.filename, archive.read(member)))
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--root", type=Path, default=ROOT)
    inputs.add_argument("--archive", type=Path)
    args = parser.parse_args()
    try:
        findings = check_archive(args.archive) if args.archive else check_root(args.root)
    except (OSError, ValueError, BadZipFile, RuntimeError, subprocess.SubprocessError):
        print(json.dumps({"status": "error", "reason": "scan_incomplete"}))
        return 2
    print(json.dumps({"status": "fail" if findings else "pass", "findings": findings}, ensure_ascii=True))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
