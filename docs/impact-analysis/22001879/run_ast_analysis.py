#!/usr/bin/env python3
"""Standalone Python 3 AST static analysis helper for AuthS3.verify_email impact."""

import ast
import os
import subprocess
import sys


def read_source(target, rel_path):
    """Read file from a directory path or via `git show <rev>:<path>`."""
    if os.path.isdir(target):
        with open(os.path.join(target, rel_path), encoding="utf-8") as fh:
            return fh.read()
    repo_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    )
    cwd = repo_root if os.path.isdir(os.path.join(repo_root, ".git")) else None
    return subprocess.check_output(
        ["git", "show", f"{target}:{rel_path}"], text=True, cwd=cwd
    )


def class_methods(tree, class_name):
    """Return (ClassDef, {method_name: FunctionDef}) for a top-level class."""
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            methods = {
                item.name: item
                for item in node.body
                if isinstance(item, ast.FunctionDef)
            }
            return node, methods
    raise LookupError(f"Class {class_name} not found")


def self_calls(func_node):
    """Return sorted [(lineno, method_name)] for `self.<method>()` calls."""
    calls = []
    for node in ast.walk(func_node):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "self"
        ):
            calls.append((node.lineno, node.col_offset, node.func.attr))
    calls.sort()
    return [(lineno, name) for lineno, _, name in calls]


def resolve_method(name, auth_methods, lock_methods):
    """Resolve a `self.<name>()` target against AuthS3, AccountLockingMixin, or Auth."""
    if name in auth_methods:
        return f"[AuthS3:L{auth_methods[name].lineno}]", "auth"
    if name in lock_methods:
        return f"[AccountLockingMixin(lock.py):L{lock_methods[name].lineno}]", "lock"
    return "[gluon.tools.Auth (inherited)]", "inherited"


def format_import(node):
    """Format an ImportFrom node, wrapping long import lists cleanly."""
    names = [a.name if not a.asname else f"{a.name} as {a.asname}" for a in node.names]
    prefix = f"from {'.' * node.level}{node.module or ''} import "
    full = prefix + ", ".join(names)
    if len(full) <= 78 or len(names) <= 3:
        return [f"  L{node.lineno}: {full}"]
    lines = [f"  L{node.lineno}: {prefix}" + ", ".join(names[:3]) + ","]
    for idx in range(3, len(names), 3):
        chunk = ", ".join(names[idx : idx + 3])
        suffix = "," if idx + 3 < len(names) else ""
        lines.append(f"       {chunk}{suffix}")
    return lines


def print_section_1(auth_tree, auth_cls, auth_methods):
    bases = ", ".join(ast.unparse(base) for base in auth_cls.bases)
    print("[1] CLASS INHERITANCE & KEY IMPORTS :: modules/core/aaa/auth.py")
    print(
        f"  class {auth_cls.name}({bases}) "
        f"[L{auth_cls.lineno}-L{auth_cls.end_lineno}, {len(auth_methods)} methods]"
    )
    for node in auth_tree.body:
        if isinstance(node, ast.ImportFrom) and (
            node.module == "gluon.tools" or node.level > 0
        ):
            for line in format_import(node):
                print(line)
    print()


def print_section_2_and_collect(auth_methods, lock_methods):
    verify_fn = auth_methods["verify_email"]
    print(
        f"[2] STATIC CALL GRAPH :: AuthS3.verify_email "
        f"(L{verify_fn.lineno}-L{verify_fn.end_lineno}) -> Depth 1..3"
    )
    reachable = set()

    print("  Level 1 (direct self.* calls from verify_email):")
    level1_targets = []
    for lineno, callee in self_calls(verify_fn):
        tag, owner = resolve_method(callee, auth_methods, lock_methods)
        print(f"    verify_email:L{lineno} -> self.{callee}() {tag}")
        reachable.add(callee)
        if owner != "inherited":
            level1_targets.append((owner, callee))

    print("  Level 2 (calls from Level 1 AuthS3 methods):")
    level2_targets = []
    for owner, mname in level1_targets:
        mnode = auth_methods[mname] if owner == "auth" else lock_methods[mname]
        for lineno, callee in self_calls(mnode):
            tag, next_owner = resolve_method(callee, auth_methods, lock_methods)
            print(f"    {mname}:L{lineno} -> self.{callee}() {tag}")
            reachable.add(callee)
            if next_owner != "inherited":
                level2_targets.append((next_owner, callee))

    print("  Level 3 (calls from Level 2 AuthS3 / Mixin methods):")
    for owner, mname in level2_targets:
        mnode = auth_methods[mname] if owner == "auth" else lock_methods[mname]
        prefix = f"lock.py::{mname}" if owner == "lock" else mname
        calls = self_calls(mnode)
        if not calls:
            print(f"    {prefix} -> (no further self.* calls)")
            continue
        for lineno, callee in calls:
            tag, _ = resolve_method(callee, auth_methods, lock_methods)
            print(f"    {prefix}:L{lineno} -> self.{callee}() {tag}")
            reachable.add(callee)
    print()
    return reachable


def print_section_3(auth_methods, lock_methods, verify_reachable):
    reg_fn = auth_methods["register"]
    print(
        f"[3] STATIC CALL GRAPH :: AuthS3.register "
        f"(L{reg_fn.lineno}-L{reg_fn.end_lineno}) -> Level 1"
    )
    for lineno, callee in self_calls(reg_fn):
        tag, _ = resolve_method(callee, auth_methods, lock_methods)
        shared = " <SHARED>" if callee in verify_reachable else ""
        print(f"    register:L{lineno} -> self.{callee}() {tag}{shared}")
    print()


def _is_name_bound(nodes, target_name):
    for root in nodes:
        for node in ast.walk(root):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    bound = alias.asname or alias.name.split(".", 1)[0]
                    if bound == target_name:
                        return True
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                if node.id == target_name:
                    return True
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.name == target_name:
                    return True
            elif isinstance(node, ast.arg) and node.arg == target_name:
                return True
    return False


def _collect_single_line_stmts(stmts):
    lines = []
    for stmt in stmts:
        if isinstance(stmt, ast.If):
            lines.extend(_collect_single_line_stmts(stmt.body))
            lines.extend(_collect_single_line_stmts(stmt.orelse))
        elif stmt.lineno == stmt.end_lineno:
            lines.append(stmt.lineno)
    return lines


def print_section_4(default_src, default_tree):
    src_lines = default_src.splitlines()
    imports = [n for n in ast.walk(default_tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
    auth_s3_imports = [
        n
        for n in imports
        if (isinstance(n, ast.ImportFrom) and n.module and "core.aaa.auth" in n.module)
        or any("AuthS3" in a.name or "core.aaa.auth" in a.name for a in n.names)
    ]

    user_fn = next(
        n
        for n in default_tree.body
        if isinstance(n, ast.FunctionDef) and n.name == "user"
    )
    module_other = [n for n in default_tree.body if n is not user_fn]
    auth_bound = _is_name_bound([user_fn, *module_other], "auth")

    verify_if = None
    for node in ast.walk(user_fn):
        if (
            isinstance(node, ast.If)
            and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name)
            and node.test.left.id == "arg"
            and len(node.test.comparators) == 1
            and isinstance(node.test.comparators[0], ast.Constant)
            and node.test.comparators[0].value == "verify_email"
        ):
            verify_if = node
            break

    attr_calls = []
    direct_calls = []
    for node in ast.walk(user_fn):
        if isinstance(node, ast.Call):
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "auth"
            ):
                attr_calls.append((node.lineno, node.col_offset, node.func.attr))
            elif isinstance(node.func, ast.Name) and node.func.id == "auth":
                direct_calls.append(node.lineno)
    attr_calls.sort()
    direct_calls.sort()

    print("[4] STATIC AST INSPECTION :: controllers/default.py :: user()")
    print(
        f"  Total imports in controllers/default.py: {len(imports)} | "
        f"Imports of AuthS3/core.aaa.auth: {len(auth_s3_imports)}"
    )
    print(
        f"  def user() [L{user_fn.lineno}-L{user_fn.end_lineno}] | "
        f"'auth' bound locally/imported: {auth_bound}"
    )

    if verify_if is not None:
        print(
            f"  Pre-lookup branch: if arg == 'verify_email'  "
            f"[L{verify_if.lineno}-L{verify_if.end_lineno}]"
        )
        for lineno in _collect_single_line_stmts(verify_if.body):
            print(f"    L{lineno}: {src_lines[lineno - 1].strip()}")

    print("  Explicit auth.<method>() calls:")
    explicit_fmt = ", ".join(f"L{ln}:{name}()" for ln, _, name in attr_calls)
    print(f"    {explicit_fmt}")

    direct_fmt = ", ".join(f"L{ln}" for ln in direct_calls)
    print(f"  Dynamic auth() global calls  : {direct_fmt}")
    if direct_calls:
        last_ln = direct_calls[-1]
        comment = ""
        for probe in range(last_ln - 2, max(user_fn.lineno - 1, last_ln - 5), -1):
            stripped = src_lines[probe - 1].strip()
            if stripped.startswith("#"):
                comment = stripped
                break
        call_line = src_lines[last_ln - 1].strip()
        start_ln = probe if comment else last_ln
        snippet = f"{comment} | {call_line}" if comment else call_line
        print(f"    -> L{start_ln}-L{last_ln}: {snippet}")
        print(
            "    -> FINDING: auth() is an unbound web2py global; static import/call graphs MISS"
        )
        print(
            f"       the runtime dispatch controllers/default.py:L{last_ln} -> AuthS3.verify_email()!"
        )


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "1b8433842~1"

    auth_src = read_source(target, "modules/core/aaa/auth.py")
    lock_src = read_source(target, "modules/core/aaa/lock.py")
    default_src = read_source(target, "controllers/default.py")

    auth_tree = ast.parse(auth_src)
    lock_tree = ast.parse(lock_src)
    default_tree = ast.parse(default_src)

    auth_cls, auth_methods = class_methods(auth_tree, "AuthS3")
    _, lock_methods = class_methods(lock_tree, "AccountLockingMixin")

    print_section_1(auth_tree, auth_cls, auth_methods)
    verify_reachable = print_section_2_and_collect(auth_methods, lock_methods)
    print_section_3(auth_methods, lock_methods, verify_reachable)
    print_section_4(default_src, default_tree)


if __name__ == "__main__":
    main()
