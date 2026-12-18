#!/usr/bin/env python3
"""Install a skill from a GitHub repo path into the configured skills directory."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
import lifecycle as life
from dataclasses import dataclass
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import zipfile

from github_utils import github_request
from paths import default_skills_dir

DEFAULT_REF = "main"


@dataclass
class Args:
    url: str | None = None
    repo: str | None = None
    path: list[str] | None = None
    ref: str | None = DEFAULT_REF
    dest: str | None = None
    name: str | None = None
    method: str = "auto"
    action: str = "install"
    backup: bool = False
    run_tests: bool = False
    restore: str | None = None


@dataclass
class Source:
    owner: str
    repo: str
    ref: str
    paths: list[str]
    repo_url: str | None = None


class InstallError(Exception):
    pass


def _tmp_root() -> str:
    base = os.path.join(tempfile.gettempdir(), "agent-skills")
    os.makedirs(base, exist_ok=True)
    return base


def _request(url: str) -> bytes:
    return github_request(url, "agent-skill-install")


def _parse_github_url(url: str, default_ref: str) -> tuple[str, str, str, str | None]:
    parsed = urllib.parse.urlparse(url)
    if parsed.netloc != "github.com":
        raise InstallError("Only GitHub URLs are supported for download mode.")
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        raise InstallError("Invalid GitHub URL.")
    owner, repo = parts[0], parts[1]
    ref = default_ref
    subpath = ""
    if len(parts) > 2:
        if parts[2] in ("tree", "blob"):
            if len(parts) < 4:
                raise InstallError("GitHub URL missing ref or path.")
            ref = parts[3]
            subpath = "/".join(parts[4:])
        else:
            subpath = "/".join(parts[2:])
    return owner, repo, ref, subpath or None


def _download_repo_zip(owner: str, repo: str, ref: str, dest_dir: str) -> str:
    zip_url = f"https://codeload.github.com/{owner}/{repo}/zip/{ref}"
    zip_path = os.path.join(dest_dir, "repo.zip")
    try:
        payload = _request(zip_url)
    except urllib.error.HTTPError as exc:
        raise InstallError(f"Download failed: HTTP {exc.code}") from exc
    with open(zip_path, "wb") as file_handle:
        file_handle.write(payload)
    with zipfile.ZipFile(zip_path, "r") as zip_file:
        _safe_extract_zip(zip_file, dest_dir)
        top_levels = {name.split("/")[0] for name in zip_file.namelist() if name}
    if not top_levels:
        raise InstallError("Downloaded archive was empty.")
    if len(top_levels) != 1:
        raise InstallError("Unexpected archive layout.")
    return os.path.join(dest_dir, next(iter(top_levels)))


def _run_git(args: list[str]) -> None:
    result = subprocess.run(
        args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    if result.returncode != 0:
        raise InstallError(result.stderr.strip() or "Git command failed.")


def _safe_extract_zip(zip_file: zipfile.ZipFile, dest_dir: str) -> None:
    dest_root = os.path.realpath(dest_dir)
    for info in zip_file.infolist():
        extracted_path = os.path.realpath(os.path.join(dest_dir, info.filename))
        if extracted_path == dest_root or extracted_path.startswith(dest_root + os.sep):
            continue
        raise InstallError("Archive contains files outside the destination.")
    zip_file.extractall(dest_dir)


def _validate_relative_path(path: str) -> None:
    if os.path.isabs(path) or os.path.normpath(path).startswith(".."):
        raise InstallError("Skill path must be a relative path inside the repo.")


def _validate_skill_name(name: str) -> None:
    altsep = os.path.altsep
    if not name or os.path.sep in name or (altsep and altsep in name):
        raise InstallError("Skill name must be a single path segment.")
    if name in (".", ".."):
        raise InstallError("Invalid skill name.")


def _git_sparse_checkout(repo_url, ref, paths, dest_dir):
    repo = tempfile.mkdtemp(dir=dest_dir)
    git = ["git", "-C", repo]
    _run_git(git + ["init", "-q"])
    _run_git(git + ["remote", "add", "origin", repo_url])
    _run_git(git + ["fetch", "--depth=1", "--filter=blob:none", "origin", ref])
    if "." not in paths:
        _run_git(git + ["sparse-checkout", "set", "--cone", "--", *paths])
    _run_git(git + ["checkout", "--detach", "FETCH_HEAD"])
    sha = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
    return repo, sha


def _validate_skill(path: str, repo_root: str) -> None:
    resolved_repo_root = os.path.realpath(repo_root)
    resolved_path = os.path.realpath(path)
    try:
        inside_repo = (
            os.path.commonpath([resolved_repo_root, resolved_path])
            == resolved_repo_root
        )
    except ValueError:
        inside_repo = False
    if not inside_repo:
        raise InstallError("Skill path must be inside the repo.")

    relative_path = os.path.relpath(path, repo_root)
    current_path = repo_root
    for component in relative_path.split(os.path.sep):
        current_path = os.path.join(current_path, component)
        if os.path.islink(current_path):
            raise InstallError(
                f"Symbolic links are not allowed in skills: {os.path.relpath(current_path, repo_root)}"
            )

    if not os.path.isdir(path):
        raise InstallError(f"Skill path not found: {path}")
    skill_md = os.path.join(path, "SKILL.md")
    if not os.path.isfile(skill_md):
        raise InstallError("SKILL.md not found in selected skill directory.")

    for root, directories, files in os.walk(path):
        for name in directories + files:
            entry_path = os.path.join(root, name)
            relative_entry = os.path.relpath(entry_path, repo_root)
            if os.path.islink(entry_path):
                resolved_entry = os.path.realpath(entry_path)
                try:
                    inside_skill = (
                        os.path.commonpath([resolved_path, resolved_entry])
                        == resolved_path
                    )
                except ValueError:
                    inside_skill = False
                if not inside_skill or not os.path.isfile(resolved_entry):
                    raise InstallError(
                        f"Unsupported symbolic link in skill: {relative_entry}"
                    )
                continue
            if not os.path.isdir(entry_path) and not os.path.isfile(entry_path):
                raise InstallError(f"Unsupported file type in skill: {relative_entry}")


def _build_repo_url(owner: str, repo: str) -> str:
    return f"https://github.com/{owner}/{repo}.git"


def _build_repo_ssh(owner: str, repo: str) -> str:
    return f"git@github.com:{owner}/{repo}.git"


def _prepare_repo(source: Source, method: str, tmp_dir: str) -> tuple[str, str]:
    if method in ("download", "auto"):
        try:
            ref = urllib.parse.quote(source.ref, safe="")
            api = f"https://api.github.com/repos/{source.owner}/{source.repo}/commits/{ref}"
            try:
                sha = json.loads(_request(api)).get("sha", "")
            except urllib.error.HTTPError as exc:
                raise InstallError(f"Commit lookup HTTP {exc.code}") from exc
            if not re.fullmatch("[0-9a-f]{40}", sha):
                raise InstallError("Invalid GitHub commit")
            return _download_repo_zip(source.owner, source.repo, sha, tmp_dir), sha
        except InstallError as exc:
            if method == "download":
                raise
            err_msg = str(exc)
            if "HTTP 401" in err_msg or "HTTP 403" in err_msg or "HTTP 404" in err_msg:
                pass
            else:
                raise
    if method in ("git", "auto"):
        repo_url = source.repo_url or _build_repo_url(source.owner, source.repo)
        try:
            return _git_sparse_checkout(repo_url, source.ref, source.paths, tmp_dir)
        except InstallError:
            repo_url = _build_repo_ssh(source.owner, source.repo)
            return _git_sparse_checkout(repo_url, source.ref, source.paths, tmp_dir)
    raise InstallError("Unsupported method.")


def _resolve_source(args: Args) -> Source:
    if args.url:
        owner, repo, ref, url_path = _parse_github_url(args.url, args.ref)
        if args.path is not None:
            paths = list(args.path)
        elif url_path:
            paths = [url_path]
        else:
            paths = []
        if not paths:
            raise InstallError("Missing --path for GitHub URL.")
        return Source(owner=owner, repo=repo, ref=ref, paths=paths)

    if not args.repo:
        raise InstallError("Provide --repo or --url.")
    if "://" in args.repo:
        return _resolve_source(
            Args(url=args.repo, repo=None, path=args.path, ref=args.ref)
        )

    repo_parts = [p for p in args.repo.split("/") if p]
    if len(repo_parts) != 2:
        raise InstallError("--repo must be in owner/repo format.")
    if not args.path:
        raise InstallError("Missing --path for --repo.")
    paths = list(args.path)
    return Source(
        owner=repo_parts[0],
        repo=repo_parts[1],
        ref=args.ref,
        paths=paths,
    )


def _default_dest() -> str:
    return default_skills_dir()


def _parse_args(argv: list[str]) -> Args:
    parser = argparse.ArgumentParser(description="Install a skill from GitHub.")
    parser.add_argument("--repo", help="owner/repo")
    parser.add_argument("--url", help="https://github.com/owner/repo[/tree/ref/path]")
    parser.add_argument(
        "--path",
        nargs="+",
        help="Path(s) to skill(s) inside repo",
    )
    parser.add_argument("action", nargs="?", default="install", choices=["install", "check", "update", "rollback"])
    parser.add_argument("--backup", action="store_true", help="Allow update of locally edited files with backup")
    parser.add_argument("--restore", help="Backup directory printed by update or rollback")
    parser.add_argument("--run-tests", action="store_true", help="Execute installed unittest code only if trusted")
    parser.add_argument("--ref", default=None, help="Install defaults to main, check/update follow recorded ref. HEAD tracks default branch.")
    parser.add_argument(
        "--dest",
        help="Destination skills directory (default: $SKILLS_HOME, $CODEX_HOME/skills, or ~/.agents/skills)",
    )
    parser.add_argument(
        "--name", help="Destination skill name (defaults to basename of path)"
    )
    parser.add_argument(
        "--method",
        choices=["auto", "download", "git"],
        default="auto",
    )
    return parser.parse_args(argv, namespace=Args(ref=None))


def main(argv: list[str]) -> int:
    args = _parse_args(argv)
    try:
        parent = Path(args.dest or _default_dest()).expanduser().resolve()
        old = local = None
        if args.action != "install":
            if args.repo or args.url or args.path or not args.name:
                raise InstallError("Use --name for an existing installation, without source parameters")
            safe_name(args.name)
            dest = parent / args.name
            if dest.is_symlink() or dest.resolve() != dest or not dest.is_dir():
                raise InstallError("Invalid installation directory")
            old = life.load(dest)
            local = life.hashes(dest)
            edits = life.diff(old["files"], local)
            print("Local vs installed:", edits)
            if args.action == "rollback":
                if not args.restore:
                    raise InstallError("Supply --restore BACKUP_DIRECTORY")
                src = Path(args.restore).resolve()
                if src.parent != parent / ".skill-backups" or not re.fullmatch(re.escape(args.name) + "-[0-9a-f]{32}", src.name):
                    raise InstallError("Backup does not belong to this skill")
                _validate_skill(str(src), str(src.parent))
                life.hashes(src)
                life.replace(dest, src, args.action, args.run_tests, baseline=local)
                return 0
            if edits and args.action == "update" and not args.backup:
                raise InstallError("Local changes detected. Use --backup to preserve and replace.")
            args.repo, args.path = old["repo"], [old["path"]]
            args.ref = args.ref or old["ref"]
        args.ref = args.ref or DEFAULT_REF
        source = _resolve_source(args)
        for part in (source.owner, source.repo):
            if not re.fullmatch(r"[a-zA-Z0-9_.-]+", part) or part in (".", ".."):
                raise InstallError("Invalid GitHub repository")
        if not re.fullmatch(r"[\w./+-]+", source.ref) or source.ref.startswith("-"):
            raise InstallError("Invalid ref")
        for path in source.paths:
            _validate_relative_path(path)
            if not path or ":" in path or ".." in Path(path).parts or ".git" in Path(path).parts:
                raise InstallError("Invalid repository path")
        with tempfile.TemporaryDirectory(dir=_tmp_root()) as tmp:
            repo, sha = _prepare_repo(source, args.method, tmp)
            for path in source.paths:
                name = args.name if len(source.paths) == 1 else None
                name = name or os.path.basename(path.rstrip("/"))
                safe_name(name)
                dest = parent / name
                src = Path(repo) / path
                _validate_skill(str(src), repo)
                if old:
                    incoming = life.hashes(src)
                    print(f"Commit {old['commit']} -> {sha}")
                    print("Source vs remote:", life.diff(old["files"], incoming))
                    print("Local vs remote:", life.diff(local, incoming))
                    if args.action == "check":
                        continue
                    if not edits and old["commit"] == sha and old["ref"] == source.ref and incoming == local:
                        print(f"{name} is already up to date.")
                        if args.run_tests:
                            life.hook(dest, True)
                        continue
                provenance = (f"{source.owner}/{source.repo}", path, source.ref, sha)
                life.replace(dest, src, args.action, args.run_tests, provenance, local)
        return 0
    except (InstallError, ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def safe_name(name):
    _validate_skill_name(name)
    if name.startswith(".") or ":" in name or name.rstrip(" .") != name:
        raise InstallError("Reserved skill name")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
