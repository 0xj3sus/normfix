#!/usr/bin/env python3
"""norm_fix: fix Norm errors in .c/.h files, then list what is left.

Needs: pip install norminette c_formatter_42   (and gcc/cc for the safety check)
Use:   python3 norm_fix.py file.c src/   (asks login and email if needed)
"""
import argparse
import datetime
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def header(name, login, email):
    now = datetime.datetime.now().strftime("%Y/%m/%d %H:%M:%S")
    art = ["        :::      ::::::::", "      :+:      :+:    :+:",
           "    +:+ +:+         +:+  ", "  +#+  +:+       +#+     ",
           "+#+#+#+#+#+   +#+        ", "     #+#    #+#          ",
           "    ###   ########.fr    "]

    def line(text, i):
        return "/*   " + text[:45].ljust(45) + art[i].ljust(25) + "   */\n"

    border = "/* " + "*" * 74 + " */\n"
    empty = "/*" + " " * 76 + "*/\n"
    return (border + empty
            + line("", 0)
            + line(name, 1)
            + line("", 2)
            + line(f"By: {login} <{email}>", 3)
            + line("", 4)
            + line(f"Created: {now} by {login:<17}", 5)
            + line(f"Updated: {now} by {login:<17}", 6)
            + empty + border)


def add_guard(text, name):
    if re.search(r"^\s*#\s*(ifndef|pragma\s+once)", text, re.M):
        return text
    guard = re.sub(r"\W", "_", name).upper()
    body = re.sub(r"^#(?=\s*[a-z])", "# ", text.strip("\n"), flags=re.M)
    body = re.sub(r"^#  +", "# ", body, flags=re.M)
    return f"#ifndef {guard}\n# define {guard}\n\n{body}\n\n#endif\n"


def split_decls(text):
    """'int a = 0, b;' -> one declaration per line (formatter breaks these)."""
    pat = re.compile(
        r"^([ \t]+)((?:(?:unsigned|signed|static|const)[ \t]+)*"
        r"(?:int|char|long|short|float|double|size_t))[ \t]+"
        r"([^;(){}\[\]'\"/]*,[^;(){}\[\]'\"/]*);[ \t]*$", re.M)

    def repl(m):
        ind, kind = m.group(1), m.group(2)
        return "\n".join(f"{ind}{kind} {d.strip()};"
                         for d in m.group(3).split(","))

    return pat.sub(repl, text)


def include_dirs(path):
    """Folders with headers: under the current folder, plus the file's own."""
    dirs = {path.parent.resolve()}
    dirs |= {h.parent.resolve() for h in Path.cwd().rglob("*.h")}
    return [arg for d in sorted(dirs) for arg in ("-iquote", str(d))]


def norm_errors(text, name):
    """Run norminette on a copy of the text."""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / name).write_text(text)
        out = run(["norminette", "--no-colors", name], cwd=tmp).stdout
    return [ln for ln in out.splitlines() if ln.startswith("Error:")]


def add_blank_lines(text, name):
    lines = text.split("\n")
    bad = [int(m.group(1)) for e in norm_errors(text, name)
           if "NEWLINE_PRECEDES_FUNC" in e
           and (m := re.search(r"line:\s*(\d+)", e))]
    for n in sorted(bad, reverse=True):
        lines.insert(n - 1, "")
    return "\n".join(lines)


def remove_extra_tabs(text, name):
    """Drop the extra tabs norminette reports, e.g. on wrapped array lines."""
    for _ in range(5):
        bad = {int(m.group(1)) for e in norm_errors(text, name)
               if "TOO_MANY_TAB" in e
               and (m := re.search(r"line:\s*(\d+)", e))}
        if not bad:
            break
        lines = text.split("\n")
        for n in bad:
            lines[n - 1] = lines[n - 1].replace("\t", "", 1)
        text = "\n".join(lines)
    return text


def build(text, path, cc):
    """Return compiled bytes (.c), True (.h is valid), or None on failure."""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / path.name).write_text(text)
        cmd = [cc, "-w", *include_dirs(path)]
        if path.suffix == ".h":
            cmd += ["-fsyntax-only", "-x", "c", path.name]
        else:
            cmd += ["-c", path.name, "-o", "out.o"]
        if run(cmd, cwd=tmp).returncode != 0:
            return None
        return True if path.suffix == ".h" else (Path(tmp) / "out.o").read_bytes()


def fix(path, args, cc):
    old = path.read_text()
    res = run([sys.executable, "-m", "c_formatter_42"], input=split_decls(old))
    if res.returncode != 0 or not res.stdout.strip():
        print(f"{path}: SKIPPED, formatter failed (check syntax)")
        return False
    new = res.stdout
    has_header = old.startswith("/* ****")
    if path.suffix == ".h":
        body = new
        top = ""
        if has_header:
            parts = new.split("\n", 11)
            top, body = "\n".join(parts[:11]) + "\n\n", parts[11]
        guarded = add_guard(body, path.name)
        if guarded != body:
            new = top + guarded
    if not has_header and args.login:
        email = args.email or f"{args.login}@student.1337.ma"
        new = header(path.name, args.login, email) + "\n" + new.lstrip("\n")
    new = add_blank_lines(new, path.name)
    new = remove_extra_tabs(new, path.name)

    note = "not compile-checked"
    if cc:
        before = build(old, path, cc)
        if before is not None:
            if build(new, path, cc) != before:
                print(f"{path}: SKIPPED, the fix would change the compiled code")
                return False
            note = "compile check OK"

    left = norm_errors(new, path.name)
    if new != old and not args.check:
        backup = path.with_name(path.name + ".bak")
        if not backup.exists():
            shutil.copy2(path, backup)
        path.write_text(new)
    state = "no change" if new == old else "would fix" if args.check else "fixed"
    print(f"{path}: {state} ({note}), {len(left)} error(s) left")
    for err in left:
        print("   ", err)
    return not left


def ask_identity(args):
    """Ask for the login and email that go in a new 42 header."""
    print("Some files have no 42 header. Press Enter to accept [value].")
    default = os.environ.get("USER", "")
    while not args.login:
        args.login = input(f"42 login [{default}]: ").strip() or default
    default = args.email or f"{args.login}@student.1337.ma"
    while True:
        email = input(f"Email [{default}]: ").strip() or default
        if re.fullmatch(r"[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+", email):
            args.email = email
            return
        print("That is not a valid email, try again.")


def main():
    ap = argparse.ArgumentParser(description="Fix 42 Norm errors.")
    ap.add_argument("paths", nargs="+", type=Path, help=".c/.h files or folders")
    ap.add_argument("--login", default=os.environ.get("USER42"),
                    help="your 42 login, used to add a missing header")
    ap.add_argument("--email", help="email for a missing header (asked if not given)")
    ap.add_argument("--check", action="store_true", help="do not write files")
    args = ap.parse_args()

    if not shutil.which("norminette"):
        sys.exit("norminette not found: pip install norminette")
    if run([sys.executable, "-c", "import c_formatter_42"]).returncode:
        sys.exit("formatter not found: pip install c_formatter_42")
    cc = shutil.which("cc") or shutil.which("gcc")

    files = []
    for p in args.paths:
        found = sorted(p.rglob("*")) if p.is_dir() else [p]
        files += [f for f in found if f.is_file() and f.suffix in (".c", ".h")]
    if not files:
        sys.exit("no .c or .h files found")
    missing = any(not f.read_text().startswith("/* ****") for f in files)
    if missing and not (args.login and args.email) and sys.stdin.isatty():
        ask_identity(args)
    results = [fix(f, args, cc) for f in files]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
