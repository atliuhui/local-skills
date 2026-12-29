#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Install skills from the local skill library into Qoder skill directories."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_SOURCE = Path(r"C:\Users\atliu\spaces\Codespaces\local-skills")
USER_SKILLS_ROOT = Path.home() / ".qoder" / "skills"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".git")


def is_link(path: Path) -> bool:
    if path.is_symlink():
        return True
    checker = getattr(path, "is_junction", None)
    if checker is not None:
        try:
            return checker()
        except OSError:
            return False
    return False


def read_skill_name(skill_dir: Path):
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        raise ValueError("missing SKILL.md: %s" % skill_dir)
    text = skill_md.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip().strip("\"'")
    return None


def available_skills(source: Path):
    if not source.is_dir():
        raise ValueError("source directory not found: %s" % source)
    items = []
    for child in sorted(source.iterdir()):
        if child.is_dir() and (child / "SKILL.md").is_file():
            items.append(child.name)
    return items


def target_root(scope, project):
    if scope == "user":
        return USER_SKILLS_ROOT
    if project:
        base = Path(project).expanduser()
        if not base.is_dir():
            raise ValueError("project directory not found: %s" % base)
        base = base.resolve()
    else:
        base = Path.cwd().resolve()
    return base / ".qoder" / "skills"


def ensure_inside(target: Path, root: Path):
    target_abs = Path(os.path.abspath(str(target)))
    root_abs = Path(os.path.abspath(str(root)))
    try:
        target_abs.relative_to(root_abs)
    except ValueError:
        raise ValueError("target escapes skills root: %s" % target)
    if target_abs == root_abs:
        raise ValueError("refusing to operate on skills root itself: %s" % root)
    return target_abs


def remove_path(target: Path, root: Path):
    ensure_inside(target, root)
    if not os.path.lexists(str(target)):
        return
    if is_link(target):
        if target.is_dir():
            os.rmdir(target)
        else:
            target.unlink()
    elif target.is_dir():
        shutil.rmtree(target)
    else:
        target.unlink()


def create_link(source: Path, target: Path):
    if os.name == "nt":
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(target), str(source)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()
            raise RuntimeError("failed to create junction: %s" % detail)
    else:
        os.symlink(str(source), str(target), target_is_directory=True)


def install(source_root: Path, name: str, scope: str, project,
            mode: str, force: bool, dry_run: bool):
    source = source_root / name
    if not source.is_dir() or not (source / "SKILL.md").is_file():
        raise ValueError("skill not found in source library: %s" % name)
    declared = read_skill_name(source)
    if declared and declared != name:
        raise ValueError(
            "skill name mismatch: folder=%s, SKILL.md name=%s" % (name, declared))

    root = target_root(scope, project)
    target = ensure_inside(root / name, root)
    link_exists = is_link(target)
    target_exists = os.path.lexists(str(target))
    if target_exists and not force:
        kind = "link" if link_exists else "directory"
        raise ValueError(
            "%s already exists (%s); use --force to replace: %s"
            % (kind, target_exists, target))

    other = USER_SKILLS_ROOT / name if scope == "project" else None
    warning = ""
    if scope == "project" and other is not None and os.path.lexists(str(other)):
        warning = "Note: same-name skill also exists at user level: %s" % other

    if dry_run:
        print("[dry-run] would install %s" % name)
        print("[dry-run] source: %s" % source)
        print("[dry-run] target: %s (%s)" % (target, mode))
        if warning:
            print(warning)
        return

    root.mkdir(parents=True, exist_ok=True)
    if target_exists:
        remove_path(target, root)

    if mode == "copy":
        shutil.copytree(str(source), str(target), ignore=IGNORE)
    else:
        create_link(source, target)

    print("Installed %s" % name)
    print("Scope: %s" % scope)
    print("Mode: %s" % mode)
    print("Source: %s" % source)
    print("Target: %s" % target)
    if warning:
        print(warning)
    print("Invoke with /%s in Qoder after reloading the session." % name)


def uninstall(name: str, scope: str, project, dry_run: bool):
    root = target_root(scope, project)
    target = ensure_inside(root / name, root)
    if not os.path.lexists(str(target)):
        raise ValueError("skill is not installed in %s: %s" % (scope, target))
    if dry_run:
        print("[dry-run] would remove: %s" % target)
        return
    remove_path(target, root)
    print("Uninstalled %s from %s" % (name, scope))
    print("Removed: %s" % target)


def show_list(source_root: Path, scope: str, project):
    names = available_skills(source_root)
    root = target_root(scope, project)
    print("Local skills (%s):" % source_root)
    if names:
        for name in names:
            print("  - %s" % name)
    else:
        print("  (none)")
    print("Installed in %s (%s):" % (scope, root))
    if not root.is_dir():
        print("  (none)")
        return
    found = []
    for child in sorted(root.iterdir()):
        if not child.is_dir():
            continue
        if not (child / "SKILL.md").is_file():
            continue
        kind = "link" if is_link(child) else "copy"
        found.append("  - %s (%s)" % (child.name, kind))
    if found:
        print("\n".join(found))
    else:
        print("  (none)")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="install_skill.py",
        description="Install local skills into Qoder skill directories.")
    parser.add_argument("name", nargs="?", help="skill folder name")
    parser.add_argument("--source", default=os.environ.get("LOCAL_SKILLS_ROOT", str(DEFAULT_SOURCE)),
                        help="local skills root (default: %(default)s)")
    parser.add_argument("--scope", choices=("project", "user"), default="project",
                        help="install scope (default: project)")
    parser.add_argument("--project", default=None,
                        help="project root for project scope (default: current directory)")
    parser.add_argument("--mode", choices=("copy", "link"), default="copy",
                        help="copy or directory junction/symlink (default: copy)")
    parser.add_argument("--force", action="store_true", help="replace existing installation")
    parser.add_argument("--uninstall", action="store_true", help="uninstall the skill")
    parser.add_argument("--list", action="store_true", help="list available and installed skills")
    parser.add_argument("--dry-run", action="store_true", help="show changes without applying")
    args = parser.parse_args(argv)

    try:
        source_root = Path(args.source).expanduser()
        if args.list:
            show_list(source_root, args.scope, args.project)
            return 0
        if not args.name:
            parser.error("name is required unless --list is used")
        if args.uninstall:
            uninstall(args.name, args.scope, args.project, args.dry_run)
            return 0
        install(source_root, args.name, args.scope, args.project,
                args.mode, args.force, args.dry_run)
        return 0
    except (ValueError, RuntimeError, OSError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
