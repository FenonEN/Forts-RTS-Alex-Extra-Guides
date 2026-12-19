"""Forts Weapon Sprite Constructor for Alex Extra Upgrades + AEU: Super Weapons.

Parses Forts weapon Lua definitions (`Sprites` and `Root` scene graphs), decodes
`.tga`, `.png`, and `.dds` (including DX10 BC7) textures natively via Forts' own
`DevIL.dll`, applies exact `Pivot`, `PivotOffset`, `Scale`, `Angle`, and `colour`
transforms, and exports transparent PNGs + a detailed `manifest.txt`.
"""

from __future__ import annotations

import argparse
import ctypes
import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image


DEFAULT_FORTS_DIR = Path(r"c:\Program Files (x86)\Steam\steamapps\common\Forts")
DEFAULT_AEU_DIR = Path(r"c:\Program Files (x86)\Steam\steamapps\workshop\content\410900\2189600200")
DEFAULT_SW_DIR = Path(r"c:\Program Files (x86)\Steam\steamapps\workshop\content\410900\2447980297")
DEFAULT_OUT_DIR = Path(__file__).resolve().parent / "Weapon Sprites"


# ---------------------------------------------------------------------------
# DevIL.dll native texture loader (supports .tga, .png, .dds including BC7)
# ---------------------------------------------------------------------------

class DevILLoader:
    """Thin ctypes wrapper around Forts' 64-bit DevIL.dll."""

    IL_ORIGIN_SET = 0x0600
    IL_ORIGIN_UPPER_LEFT = 0x0602  # IMPORTANT: 0x0601 is LOWER_LEFT
    IL_IMAGE_WIDTH = 0x0DE4
    IL_IMAGE_HEIGHT = 0x0DE5
    IL_RGBA = 0x1908
    IL_UNSIGNED_BYTE = 0x1401

    def __init__(self, forts_dir: Path) -> None:
        os.add_dll_directory(str(forts_dir))
        self._il = ctypes.CDLL(str(forts_dir / "DevIL.dll"))
        self._il.ilInit()
        self._il.ilEnable(self.IL_ORIGIN_SET)
        self._il.ilOriginFunc(self.IL_ORIGIN_UPPER_LEFT)
        self._il.ilLoadImage.argtypes = [ctypes.c_char_p]
        self._il.ilLoadImage.restype = ctypes.c_ubyte
        self._il.ilConvertImage.argtypes = [ctypes.c_uint, ctypes.c_uint]
        self._il.ilConvertImage.restype = ctypes.c_ubyte
        self._il.ilGetInteger.argtypes = [ctypes.c_uint]
        self._il.ilGetInteger.restype = ctypes.c_int
        self._il.ilGetData.restype = ctypes.c_void_p
        self._il.ilGenImages.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_uint)]
        self._il.ilBindImage.argtypes = [ctypes.c_uint]
        self._il.ilDeleteImages.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_uint)]
        self._cache: dict[Path, Image.Image] = {}

    def load_rgba(self, file_path: Path) -> Image.Image:
        resolved = file_path.resolve()
        if resolved in self._cache:
            return self._cache[resolved]

        img_id = ctypes.c_uint(0)
        self._il.ilGenImages(1, ctypes.byref(img_id))
        self._il.ilBindImage(img_id)
        try:
            ok = self._il.ilLoadImage(str(resolved).encode("mbcs"))
            if not ok:
                err = self._il.ilGetError()
                raise RuntimeError(f"DevIL failed to load {resolved} (err={err})")
            self._il.ilConvertImage(self.IL_RGBA, self.IL_UNSIGNED_BYTE)
            w = self._il.ilGetInteger(self.IL_IMAGE_WIDTH)
            h = self._il.ilGetInteger(self.IL_IMAGE_HEIGHT)
            ptr = self._il.ilGetData()
            raw = ctypes.string_at(ptr, w * h * 4)
            im = Image.frombytes("RGBA", (w, h), raw)
        finally:
            self._il.ilDeleteImages(1, ctypes.byref(img_id))

        self._cache[resolved] = im
        return im


# ---------------------------------------------------------------------------
# Lightweight Lua tokenizer + recursive-descent parser + evaluator
# ---------------------------------------------------------------------------

class LuaTable:
    """Lua table preserving both list indices (1-based via list) and dict keys."""

    def __init__(self) -> None:
        self.array: list[Any] = []
        self.mapping: dict[Any, Any] = {}

    def append(self, val: Any) -> None:
        self.array.append(val)
        self.mapping[len(self.array)] = val

    def get(self, key: Any, default: Any = None) -> Any:
        if isinstance(key, int) and 1 <= key <= len(self.array):
            return self.array[key - 1]
        return self.mapping.get(key, default)

    def __getitem__(self, key: Any) -> Any:
        return self.mapping[key]

    def __setitem__(self, key: Any, val: Any) -> None:
        self.mapping[key] = val
        if isinstance(key, int):
            if 1 <= key <= len(self.array):
                self.array[key - 1] = val
            elif key == len(self.array) + 1:
                self.array.append(val)

    def _sync_array_keys(self) -> None:
        for k in [k for k in self.mapping if isinstance(k, int)]:
            del self.mapping[k]
        for idx, val in enumerate(self.array, 1):
            self.mapping[idx] = val

    def __contains__(self, key: Any) -> bool:
        return key in self.mapping

    def items(self):
        return self.mapping.items()

    def keys(self):
        return self.mapping.keys()


@dataclass
class Token:
    kind: str  # IDENT, NUMBER, STRING, OP, EOF
    value: Any
    pos: int


def tokenize_lua(src: str) -> list[Token]:
    tokens: list[Token] = []
    i = 0
    n = len(src)

    while i < n:
        ch = src[i]
        # Whitespace / UTF-8 BOM
        if ch in " \t\r\n\ufeff":
            i += 1
            continue

        # Comments
        if src.startswith("--", i):
            if src.startswith("--[[", i):
                end = src.find("]]", i + 4)
                i = n if end == -1 else end + 2
            else:
                end = src.find("\n", i + 2)
                i = n if end == -1 else end + 1
            continue

        # Wide string literal L"..."
        if ch == "L" and i + 1 < n and src[i + 1] in ('"', "'"):
            i += 1
            ch = src[i]

        # Quoted strings
        if ch in ('"', "'"):
            quote = ch
            j = i + 1
            out = []
            while j < n and src[j] != quote:
                if src[j] == "\\" and j + 1 < n:
                    esc = src[j + 1]
                    esc_map = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}
                    out.append(esc_map.get(esc, esc))
                    j += 2
                else:
                    out.append(src[j])
                    j += 1
            tokens.append(Token("STRING", "".join(out), i))
            i = j + 1
            continue

        # Long strings [[...]]
        if src.startswith("[[", i):
            end = src.find("]]", i + 2)
            j = n if end == -1 else end
            tokens.append(Token("STRING", src[i + 2:j], i))
            i = j + 2
            continue

        # Numbers (including leading dot like .5)
        if ch.isdigit() or (ch == "." and i + 1 < n and src[i + 1].isdigit()):
            m = re.match(r"0[xX][0-9a-fA-F]+|(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?", src[i:])
            assert m is not None
            raw = m.group(0)
            val = float(int(raw, 16)) if raw.lower().startswith("0x") else float(raw)
            if val.is_integer() and "." not in raw and "e" not in raw.lower():
                val = int(val)
            tokens.append(Token("NUMBER", val, i))
            i += len(raw)
            continue

        # Identifiers / keywords
        if ch.isalpha() or ch == "_":
            m = re.match(r"[A-Za-z_]\w*", src[i:])
            assert m is not None
            word = m.group(0)
            tokens.append(Token("IDENT", word, i))
            i += len(word)
            continue

        # Multi-char operators
        for op in ("..", "==", "~=", "<=", ">="):
            if src.startswith(op, i):
                tokens.append(Token("OP", op, i))
                i += len(op)
                break
        else:
            tokens.append(Token("OP", ch, i))
            i += 1

    tokens.append(Token("EOF", None, n))
    return tokens


class LuaParser:
    """Parse and evaluate a subset of Lua used in Forts weapon/string scripts."""

    KEYWORDS = {
        "and", "break", "do", "else", "elseif", "end", "false", "for",
        "function", "if", "in", "local", "nil", "not", "or", "repeat",
        "return", "then", "true", "until", "while",
    }

    def __init__(self, tokens: list[Token]) -> None:
        self.toks = tokens
        self.pos = 0

    def peek(self, offset: int = 0) -> Token:
        idx = min(self.pos + offset, len(self.toks) - 1)
        return self.toks[idx]

    def match(self, kind: str, value: Any = None) -> Token | None:
        t = self.peek()
        if t.kind == kind and (value is None or t.value == value):
            self.pos += 1
            return t
        return None

    def expect(self, kind: str, value: Any = None) -> Token:
        t = self.match(kind, value)
        if t is None:
            got = self.peek()
            raise SyntaxError(f"Expected {kind} {value!r}, got {got.kind} {got.value!r} at pos {got.pos}")
        return t

    # -- Statement skipping for unsupported blocks (if/for/function) --
    def skip_block_until(self, stop_words: set[str]) -> str:
        depth = 0
        while self.peek().kind != "EOF":
            t = self.peek()
            if t.kind == "IDENT":
                if t.value in ("if", "for", "while", "function"):
                    depth += 1
                elif t.value in ("do",) and depth == 0:
                    # standalone do..end
                    depth += 1
                elif t.value == "end":
                    if depth == 0 and "end" in stop_words:
                        return "end"
                    depth = max(0, depth - 1)
                elif depth == 0 and t.value in stop_words:
                    return t.value
            self.pos += 1
        return "EOF"

    def run(self, env: dict[str, Any]) -> None:
        self.exec_block(env, stop_words={"EOF"})

    def exec_block(self, env: dict[str, Any], stop_words: set[str]) -> None:
        while self.peek().kind != "EOF":
            t = self.peek()
            if t.kind == "IDENT" and t.value in stop_words:
                return
            if self.match("OP", ";"):
                continue
            self.exec_stmt(env)

    def exec_stmt(self, env: dict[str, Any]) -> None:
        t = self.peek()
        if t.kind == "IDENT":
            if t.value == "local":
                self.pos += 1
                if self.peek().kind == "IDENT" and self.peek().value == "function":
                    self.pos += 1
                    self.skip_function()
                    return
                names = [self.expect("IDENT").value]
                while self.match("OP", ","):
                    names.append(self.expect("IDENT").value)
                vals: list[Any] = []
                if self.match("OP", "="):
                    vals.append(self.eval_expr(env))
                    while self.match("OP", ","):
                        vals.append(self.eval_expr(env))
                for idx, name in enumerate(names):
                    env[name] = vals[idx] if idx < len(vals) else None
                return

            if t.value == "function":
                self.pos += 1
                self.skip_function()
                return

            if t.value == "if":
                self.exec_if(env)
                return

            if t.value in ("for", "while"):
                self.pos += 1
                self.skip_block_until({"end"})
                self.match("IDENT", "end")
                return

            if t.value == "return":
                self.pos += 1
                if self.peek().kind != "EOF" and not (self.peek().kind == "IDENT" and self.peek().value in ("end", "else", "elseif")):
                    self.eval_expr(env)
                    while self.match("OP", ","):
                        self.eval_expr(env)
                return

        # Assignment or function call starting with suffixed expression
        start_pos = self.pos
        target_info = self.parse_lvalue_or_call(env)
        if self.match("OP", "="):
            val = self.eval_expr(env)
            # Support single-target assignment
            self.assign_lvalue(env, target_info, val)
            while self.match("OP", ","):
                self.eval_expr(env)
        else:
            # Already evaluated as a call if it ended with ()
            pass

    def skip_function(self) -> None:
        # skip name(...) ... end
        while self.peek().kind != "EOF" and not self.match("OP", ")"):
            self.pos += 1
        self.skip_block_until({"end"})
        self.match("IDENT", "end")

    def exec_if(self, env: dict[str, Any]) -> None:
        self.expect("IDENT", "if")
        taken = False
        cond = self.eval_expr(env)
        self.expect("IDENT", "then")
        if truthy(cond):
            taken = True
            self.exec_block(env, {"elseif", "else", "end"})
        else:
            self.skip_block_until({"elseif", "else", "end"})

        while self.match("IDENT", "elseif"):
            cond = self.eval_expr(env)
            self.expect("IDENT", "then")
            if not taken and truthy(cond):
                taken = True
                self.exec_block(env, {"elseif", "else", "end"})
            else:
                self.skip_block_until({"elseif", "else", "end"})

        if self.match("IDENT", "else"):
            if not taken:
                self.exec_block(env, {"end"})
            else:
                self.skip_block_until({"end"})

        self.expect("IDENT", "end")

    def parse_lvalue_or_call(self, env: dict[str, Any]) -> tuple[Any, Any, Any]:
        """Parse primary + suffixes; returns (container, key, current_value)."""
        if self.match("OP", "("):
            val = self.eval_expr(env)
            self.expect("OP", ")")
            container, key = None, None
        else:
            ident = self.expect("IDENT").value
            container = env
            key = ident
            val = env.get(ident)

        while True:
            if self.match("OP", "."):
                field_name = self.expect("IDENT").value
                container = val
                key = field_name
                if isinstance(val, LuaTable):
                    val = val.get(field_name)
                elif isinstance(val, dict):
                    val = val.get(field_name)
                else:
                    val = None
            elif self.match("OP", "["):
                idx_val = self.eval_expr(env)
                self.expect("OP", "]")
                container = val
                key = idx_val
                if isinstance(val, LuaTable):
                    val = val.get(idx_val)
                elif isinstance(val, dict):
                    val = val.get(idx_val)
                else:
                    val = None
            elif self.match("OP", "("):
                args = []
                if not self.match("OP", ")"):
                    args.append(self.eval_expr(env))
                    while self.match("OP", ","):
                        args.append(self.eval_expr(env))
                    self.expect("OP", ")")
                val = val(*args) if callable(val) else None
                container, key = None, None
            else:
                break
        return (container, key, val)

    def assign_lvalue(self, env: dict[str, Any], target_info: tuple[Any, Any, Any], val: Any) -> None:
        container, key, _ = target_info
        if container is None or key is None:
            return
        if isinstance(container, (LuaTable, dict)):
            container[key] = val

    # -- Expressions with precedence --
    def eval_expr(self, env: dict[str, Any]) -> Any:
        return self.eval_or(env)

    def eval_or(self, env: dict[str, Any]) -> Any:
        left = self.eval_and(env)
        while self.match("IDENT", "or"):
            right = self.eval_and(env)
            left = left if truthy(left) else right
        return left

    def eval_and(self, env: dict[str, Any]) -> Any:
        left = self.eval_cmp(env)
        while self.match("IDENT", "and"):
            right = self.eval_cmp(env)
            left = right if truthy(left) else left
        return left

    def eval_cmp(self, env: dict[str, Any]) -> Any:
        left = self.eval_concat(env)
        while self.peek().kind == "OP" and self.peek().value in ("==", "~=", "<", ">", "<=", ">="):
            op = self.toks[self.pos].value
            self.pos += 1
            right = self.eval_concat(env)
            if op == "==":
                left = (left == right)
            elif op == "~=":
                left = (left != right)
            elif op == "<":
                left = (left < right) if (left is not None and right is not None) else False
            elif op == ">":
                left = (left > right) if (left is not None and right is not None) else False
            elif op == "<=":
                left = (left <= right) if (left is not None and right is not None) else False
            elif op == ">=":
                left = (left >= right) if (left is not None and right is not None) else False
        return left

    def eval_concat(self, env: dict[str, Any]) -> Any:
        left = self.eval_add(env)
        if self.match("OP", ".."):
            right = self.eval_concat(env)
            return f"{'' if left is None else left}{'' if right is None else right}"
        return left

    def eval_add(self, env: dict[str, Any]) -> Any:
        left = self.eval_mul(env)
        while self.peek().kind == "OP" and self.peek().value in ("+", "-"):
            op = self.toks[self.pos].value
            self.pos += 1
            right = self.eval_mul(env)
            if isinstance(left, (int, float)) and isinstance(right, (int, float)):
                left = (left + right) if op == "+" else (left - right)
            else:
                left = None
        return left

    def eval_mul(self, env: dict[str, Any]) -> Any:
        left = self.eval_unary(env)
        while self.peek().kind == "OP" and self.peek().value in ("*", "/"):
            op = self.toks[self.pos].value
            self.pos += 1
            right = self.eval_unary(env)
            if isinstance(left, (int, float)) and isinstance(right, (int, float)):
                if op == "*":
                    left = left * right
                else:
                    left = left / right if right != 0 else 0
            else:
                left = None
        return left

    def eval_unary(self, env: dict[str, Any]) -> Any:
        if self.match("OP", "-"):
            v = self.eval_unary(env)
            return -v if isinstance(v, (int, float)) else None
        if self.match("IDENT", "not"):
            return not truthy(self.eval_unary(env))
        if self.match("OP", "#"):
            v = self.eval_unary(env)
            return len(v.array) if isinstance(v, LuaTable) else (len(v) if v else 0)
        return self.eval_primary(env)

    def eval_primary(self, env: dict[str, Any]) -> Any:
        t = self.peek()
        if t.kind == "NUMBER":
            self.pos += 1
            return t.value
        if t.kind == "STRING":
            self.pos += 1
            return t.value
        if t.kind == "IDENT":
            if t.value == "true":
                self.pos += 1
                return True
            if t.value == "false":
                self.pos += 1
                return False
            if t.value == "nil":
                self.pos += 1
                return None
            if t.value == "function":
                self.pos += 1
                self.skip_function()
                return None
        if t.kind == "OP" and t.value == "{":
            return self.parse_table(env)
        _, _, val = self.parse_lvalue_or_call(env)
        return val

    def parse_table(self, env: dict[str, Any]) -> LuaTable:
        self.expect("OP", "{")
        tbl = LuaTable()
        # Allow table-local self-references like `Idle = Normal` inside States = { Normal = ..., Idle = Normal }
        while not self.match("OP", "}"):
            if self.peek().kind == "EOF":
                break
            if self.match("OP", "["):
                key = self.eval_expr(env)
                self.expect("OP", "]")
                self.expect("OP", "=")
                val = self.eval_expr_in_table(env, tbl)
                tbl[key] = val
            elif (
                self.peek().kind == "IDENT"
                and self.peek().value not in self.KEYWORDS
                and self.peek(1).kind == "OP"
                and self.peek(1).value == "="
            ):
                key = self.expect("IDENT").value
                self.expect("OP", "=")
                val = self.eval_expr_in_table(env, tbl)
                tbl[key] = val
            else:
                val = self.eval_expr_in_table(env, tbl)
                tbl.append(val)

            if not (self.match("OP", ",") or self.match("OP", ";")):
                self.expect("OP", "}")
                break
        return tbl

    def eval_expr_in_table(self, env: dict[str, Any], tbl: LuaTable) -> Any:
        # Handle `Idle = Normal` where `Normal` is a sibling field in `tbl`
        if (
            self.peek().kind == "IDENT"
            and self.peek().value not in self.KEYWORDS
            and self.peek().value not in env
            and self.peek().value in tbl
            and self.peek(1).kind == "OP"
            and self.peek(1).value in (",", ";", "}")
        ):
            name = self.expect("IDENT").value
            return tbl.get(name)
        return self.eval_expr(env)


def truthy(v: Any) -> bool:
    return v is not None and v is not False


def lua_find_sprite_component(root: Any, name: str) -> Any:
    if not isinstance(root, LuaTable):
        return None
    if root.get("Name") == name:
        return root
    for list_key in ("ChildrenBehind", "ChildrenInFront"):
        children = root.get(list_key)
        if isinstance(children, LuaTable):
            for child in children.array:
                found = lua_find_sprite_component(child, name)
                if found is not None:
                    return found
    return None


def lua_find_ammo(tag: str) -> None:
    return None


def lua_deep_copy(obj: Any) -> Any:
    if isinstance(obj, LuaTable):
        cp = LuaTable()
        for v in obj.array:
            cp.append(lua_deep_copy(v))
        for k, v in obj.mapping.items():
            if not (isinstance(k, int) and 1 <= k <= len(obj.array)):
                cp.mapping[k] = lua_deep_copy(v)
        return cp
    return obj


def lua_table_insert(tbl: Any, arg2: Any, arg3: Any = None) -> None:
    if not isinstance(tbl, LuaTable):
        return
    if arg3 is None:
        tbl.array.append(arg2)
    else:
        pos = int(arg2) - 1 if isinstance(arg2, (int, float)) else len(tbl.array)
        pos = max(0, min(pos, len(tbl.array)))
        tbl.array.insert(pos, arg3)
    tbl._sync_array_keys()


def lua_table_remove(tbl: Any, pos: Any = None) -> Any:
    if not isinstance(tbl, LuaTable) or not tbl.array:
        return None
    if pos is None:
        val = tbl.array.pop()
    else:
        idx = int(pos) - 1 if isinstance(pos, (int, float)) else -1
        if not (0 <= idx < len(tbl.array)):
            return None
        val = tbl.array.pop(idx)
    tbl._sync_array_keys()
    return val


# ---------------------------------------------------------------------------
# Forts asset resolution & weapon data structures
# ---------------------------------------------------------------------------

@dataclass
class SpriteDef:
    name: str
    texture_rel: str | None
    colour: tuple[float, float, float, float] | None
    source_mod: Path | None
    hidden_state: bool = False


@dataclass
class WeaponEntry:
    mod_tag: str  # "AEU" or "SW"
    mod_dir: Path
    save_name: str
    display_name: str
    file_rel: str
    inverted: bool


def _load_english_strings_file(p: Path) -> dict[str, str]:
    if not p.exists():
        return {}
    raw = p.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in raw[:64]:
        txt = raw.decode("utf-16", errors="ignore")
    else:
        txt = raw.decode("utf-8", errors="ignore")
    out: dict[str, str] = {}
    for m in re.finditer(r'(\w+)\s*=\s*L"([^"]*)"', txt):
        out[m.group(1)] = m.group(2)
    return out


def load_english_strings(mod_dir: Path) -> dict[str, str]:
    return _load_english_strings_file(mod_dir / "mods" / "language-English" / "weapons" / "strings.lua")


def load_english_device_strings(mod_dir: Path) -> dict[str, str]:
    return _load_english_strings_file(mod_dir / "mods" / "language-English" / "devices" / "strings.lua")


def extract_ammo_from_list(mod_dir: Path, mod_tag: str, strings: dict[str, str]) -> list[WeaponEntry]:
    ammo_list_path = mod_dir / "devices" / "ammo_list.lua"
    if not ammo_list_path.exists():
        return []
    txt = ammo_list_path.read_text(encoding="utf-8", errors="ignore")
    save_by_var: dict[str, str] = {}
    file_by_var: dict[str, str] = {}
    ordered_vars: list[str] = []

    for m in re.finditer(r'(\w+)\.SaveName\s*=\s*"([^"]+)"', txt):
        var, sn = m.group(1), m.group(2)
        if var not in save_by_var:
            ordered_vars.append(var)
        save_by_var[var] = sn

    for m in re.finditer(r'(\w+)\.FileName\s*=\s*path\s*\.\.\s*"([^"]+)"', txt):
        var, fn = m.group(1), m.group(2)
        file_by_var[var] = fn

    entries: list[WeaponEntry] = []
    for var in ordered_vars:
        fn = file_by_var.get(var)
        if not fn:
            continue
        sn = save_by_var[var]
        entries.append(WeaponEntry(
            mod_tag=mod_tag,
            mod_dir=mod_dir,
            save_name=sn,
            display_name=strings.get(sn, sn),
            file_rel=fn,
            inverted=False,
        ))
    return entries


def extract_weapons_from_list(mod_dir: Path, mod_tag: str, strings: dict[str, str]) -> list[WeaponEntry]:
    txt = (mod_dir / "weapons" / "weapon_list.lua").read_text(encoding="utf-8", errors="ignore")
    lines = txt.splitlines()

    savenames_by_var: dict[str, str] = {}
    for m in re.finditer(r'(\w+)\.SaveName\s*=\s*"([^"]+)"', txt):
        savenames_by_var[m.group(1)] = m.group(2)

    entries: list[WeaponEntry] = []
    seen_save: set[str] = set()

    for idx, line in enumerate(lines):
        m_ins = re.search(r'InsertExtraWeaponUpgrade\s*\(\s*"[^"]*"\s*,\s*"([^"]+)"[^;]*?(?:AEUPath|path)\s*\.\.\s*"([^"]+\.lua)"', line)
        if m_ins:
            sn, fn = m_ins.group(1), m_ins.group(2)
            inv = sn.endswith("inv")
        else:
            m_var = re.search(r'(\w+)\.FileName\s*=\s*(?:AEUPath|path)\s*\.\.\s*"([^"]+)"', line)
            if m_var:
                var, fn = m_var.group(1), m_var.group(2)
                sn = savenames_by_var.get(var, var)
                inv = sn.endswith("inv")
            else:
                m_fld = re.search(r'FileName\s*=\s*(?:AEUPath|path)\s*\.\.\s*"([^"]+)"', line)
                if not m_fld:
                    continue
                fn = m_fld.group(1)
                sn = None
                for j in range(idx, max(-1, idx - 10), -1):
                    sm = re.search(r'SaveName\s*=\s*"([^"]+)"', lines[j])
                    if sm:
                        sn = sm.group(1)
                        break
                if not sn:
                    continue
                inv = sn.endswith("inv") or any(
                    "Inverted = true" in lines[j]
                    for j in range(idx, min(len(lines), idx + 5))
                )

        if sn in seen_save:
            continue
        seen_save.add(sn)
        entries.append(WeaponEntry(
            mod_tag=mod_tag,
            mod_dir=mod_dir,
            save_name=sn,
            display_name=strings.get(sn, sn),
            file_rel=fn,
            inverted=inv,
        ))

    return entries


def extract_sprite_from_table(tbl: LuaTable, source_mod: Path | None) -> SpriteDef | None:
    name = tbl.get("Name")
    if not isinstance(name, str):
        return None
    init_state = tbl.get("InitialState")
    state_name = init_state if isinstance(init_state, str) else "Normal"
    if state_name == "Null":
        return SpriteDef(name=name, texture_rel=None, colour=None, source_mod=source_mod, hidden_state=True)

    states = tbl.get("States")
    if not isinstance(states, LuaTable):
        return SpriteDef(name=name, texture_rel=None, colour=None, source_mod=source_mod, hidden_state=True)

    state_tbl = states.get(state_name) or states.get("Normal") or states.get("Idle")
    if not isinstance(state_tbl, LuaTable):
        return SpriteDef(name=name, texture_rel=None, colour=None, source_mod=source_mod, hidden_state=True)

    frames = state_tbl.get("Frames")
    if not isinstance(frames, LuaTable) or not frames.array:
        return SpriteDef(name=name, texture_rel=None, colour=None, source_mod=source_mod, hidden_state=True)

    frame0 = frames.array[0]
    if not isinstance(frame0, LuaTable):
        return SpriteDef(name=name, texture_rel=None, colour=None, source_mod=source_mod, hidden_state=True)

    tex = frame0.get("texture")
    col_tbl = frame0.get("colour")
    colour = None
    if isinstance(col_tbl, LuaTable) and len(col_tbl.array) >= 4:
        colour = tuple(float(col_tbl.array[i]) for i in range(4))
    return SpriteDef(
        name=name,
        texture_rel=tex if isinstance(tex, str) else None,
        colour=colour,
        source_mod=source_mod,
        hidden_state=False,
    )


def register_sprites_from_env(env: dict[str, Any], registry: dict[str, SpriteDef], source_mod: Path | None) -> None:
    sprites_tbl = env.get("Sprites")
    if not isinstance(sprites_tbl, LuaTable):
        return
    for item in sprites_tbl.array:
        if isinstance(item, LuaTable):
            sdef = extract_sprite_from_table(item, source_mod)
            if sdef is not None:
                registry[sdef.name] = sdef


class FortsAssetContext:
    """Resolves Lua dofiles, sprite definitions, and texture paths across Forts + mods."""

    def __init__(self, forts_dir: Path, aeu_dir: Path, sw_dir: Path | None = None) -> None:
        self.forts_dir = forts_dir
        self.forts_data = forts_dir / "data"
        self.aeu_dir = aeu_dir
        self.sw_dir = sw_dir
        self.devil = DevILLoader(forts_dir)
        self.global_sprites: dict[str, SpriteDef] = {}
        self._build_global_sprite_registry()

    def resolve_lua_path(self, rel: str, active_mod_dir: Path | None) -> tuple[Path | None, Path | None]:
        """Resolve a Forts Lua path to (abs_path, owning_mod_dir_or_None)."""
        rel_norm = rel.replace("\\", "/").lstrip("/")
        if rel_norm.startswith("__MOD__/"):
            sub = rel_norm[len("__MOD__/"):]
            if active_mod_dir is not None:
                p = active_mod_dir / sub
                if p.exists():
                    return p, active_mod_dir
            p2 = self.aeu_dir / sub
            if p2.exists():
                return p2, self.aeu_dir
            return None, None

        # Relative to Forts\data (e.g., "weapons/cannon.lua", "mods/weapon_pack/weapons/20mmcannon.lua")
        p = self.forts_data / rel_norm
        if p.exists():
            owner: Path | None = None
            parts = rel_norm.split("/")
            if len(parts) >= 2 and parts[0] == "mods":
                owner = self.forts_data / "mods" / parts[1]
            return p, owner
        return None, None

    def eval_weapon_lua(
        self,
        lua_path: Path,
        active_mod_dir: Path | None,
        local_sprites: dict[str, SpriteDef],
        missing_dofiles: list[str],
    ) -> dict[str, Any]:
        env: dict[str, Any] = {}
        visited: set[Path] = set()

        def run_file(fpath: Path, mod_owner: Path | None) -> None:
            rfp = fpath.resolve()
            if rfp in visited:
                return
            visited.add(rfp)

            # Set up Forts globals per file
            env["path"] = "__MOD__"
            env["FindSpriteComponent"] = lua_find_sprite_component
            env["FindAmmo"] = lua_find_ammo
            env["DeepCopy"] = lua_deep_copy
            env["InterpolateTable"] = lambda *a: 0
            env["GenerateBeamTable"] = lambda *a: None
            env["StandardDeviceSmokeEmitter"] = None
            env["table"] = {"insert": lua_table_insert, "remove": lua_table_remove}
            env["math"] = {
                "sin": math.sin,
                "cos": math.cos,
                "rad": math.radians,
                "deg": math.degrees,
                "abs": abs,
                "floor": math.floor,
                "ceil": math.ceil,
            }

            def clone_reload(src_name: str, dst_name: str, _dur_add: Any = 0) -> None:
                sdef = local_sprites.get(src_name) or self.global_sprites.get(src_name)
                if sdef is not None:
                    local_sprites[dst_name] = SpriteDef(
                        name=dst_name,
                        texture_rel=sdef.texture_rel,
                        colour=sdef.colour,
                        source_mod=sdef.source_mod,
                        hidden_state=sdef.hidden_state,
                    )

            def clone_colour(src_name: str, dst_name: str, col_tbl: Any = None) -> None:
                sdef = local_sprites.get(src_name) or self.global_sprites.get(src_name)
                if sdef is not None:
                    col = sdef.colour
                    if isinstance(col_tbl, LuaTable) and len(col_tbl.array) >= 4:
                        col = tuple(float(col_tbl.array[i]) for i in range(4))
                    local_sprites[dst_name] = SpriteDef(
                        name=dst_name,
                        texture_rel=sdef.texture_rel,
                        colour=col,
                        source_mod=sdef.source_mod,
                        hidden_state=sdef.hidden_state,
                    )

            env["CloneSpriteForNewReloadDurations"] = clone_reload
            env["CloneSpriteWithNewColour"] = clone_colour
            env["Sprites"] = LuaTable()

            def dofile_fn(target: str) -> None:
                resolved, owner = self.resolve_lua_path(target, mod_owner or active_mod_dir)
                if resolved is None:
                    if target.startswith("mods/dlc"):
                        missing_dofiles.append(target)
                    return
                # Snapshot env['path'] and local Sprites before nested file
                prev_sprites = env.get("Sprites")
                run_file(resolved, owner)
                env["Sprites"] = LuaTable()
                if isinstance(prev_sprites, LuaTable):
                    register_sprites_from_env({"Sprites": prev_sprites}, local_sprites, mod_owner)

            env["dofile"] = dofile_fn
            src = fpath.read_text(encoding="utf-8", errors="ignore")
            tokens = tokenize_lua(src)
            LuaParser(tokens).run(env)
            register_sprites_from_env(env, local_sprites, mod_owner)

        run_file(lua_path, active_mod_dir)
        return env

    def _build_global_sprite_registry(self) -> None:
        roots: list[tuple[Path, Path | None]] = [
            (self.forts_data / "weapons", None),
            (self.forts_data / "devices", self.forts_data),
            (self.forts_data / "mods" / "weapon_pack" / "weapons", self.forts_data / "mods" / "weapon_pack"),
            (self.forts_data / "mods" / "weapon_pack" / "devices", self.forts_data / "mods" / "weapon_pack"),
            (self.forts_data / "mods" / "repair_station" / "devices", self.forts_data / "mods" / "repair_station"),
            (self.aeu_dir / "weapons", self.aeu_dir),
        ]
        if self.sw_dir is not None:
            roots.append((self.sw_dir / "weapons", self.sw_dir))
        skip_names = {
            "weapon_list.lua",
            "projectile_list.lua",
            "weapon.lua",
            "device_list.lua",
            "ammo_list.lua",
            "device.lua",
            "device_util.lua",
            "explosivebarreltemp.lua",
        }
        for folder, mod_owner in roots:
            if not folder.exists():
                continue
            for p in sorted(folder.rglob("*.lua")):
                if "projectiles" in p.parts or p.name in skip_names or p.name.endswith("_anim.lua"):
                    continue
                try:
                    env: dict[str, Any] = {
                        "path": "__MOD__",
                        "dofile": lambda *a: None,
                        "FindSpriteComponent": lambda *a: None,
                        "FindAmmo": lambda *a: None,
                        "InterpolateTable": lambda *a: 0,
                        "GenerateBeamTable": lambda *a: None,
                    }
                    src = p.read_text(encoding="utf-8", errors="ignore")
                    LuaParser(tokenize_lua(src)).run(env)
                    register_sprites_from_env(env, self.global_sprites, mod_owner)
                except Exception:
                    pass

        self.global_sprites.setdefault(
            "barrel-base",
            SpriteDef(
                name="barrel-base",
                texture_rel="devices/explosivebarrel/base.dds",
                colour=None,
                source_mod=self.forts_data,
            ),
        )

    def resolve_texture_path(self, tex_expr: str, active_mod_dir: Path | None, sprite_mod: Path | None) -> Path | None:
        norm = tex_expr.replace("\\", "/").lstrip("/")
        candidates_rel: list[tuple[Path, str]] = []

        if norm.startswith("__MOD__/"):
            sub = norm[len("__MOD__/"):]
            for base in (sprite_mod, active_mod_dir, self.aeu_dir, self.sw_dir, self.forts_data):
                if base is not None:
                    candidates_rel.append((base, sub))
        else:
            # Forts searches active mod, then weapon_pack/base data
            for base in (
                sprite_mod,
                active_mod_dir,
                self.forts_data,
                self.forts_data / "mods" / "weapon_pack",
            ):
                if base is not None:
                    candidates_rel.append((base, norm))

        exts = ("", ".tga", ".dds", ".png")
        for base, rel in candidates_rel:
            p = base / rel
            if p.exists():
                return p
            stem = p.with_suffix("")
            for ext in exts[1:]:
                alt = stem.with_suffix(ext)
                if alt.exists():
                    return alt
        return None


# ---------------------------------------------------------------------------
# Scene-graph sprite compositor (exact Forts transform + premultiplied bicubic)
# ---------------------------------------------------------------------------

@dataclass
class DrawOp:
    image: Image.Image
    center_x: float
    center_y: float
    scale: float
    angle_deg: float  # CCW elevation angle in degrees


def rot_vec(dx: float, dy: float, deg_ccw: float) -> tuple[float, float]:
    if deg_ccw == 0:
        return dx, dy
    rad = math.radians(deg_ccw)
    c = math.cos(rad)
    s = math.sin(rad)
    return (dx * c + dy * s, -dx * s + dy * c)


def get_num_pair(tbl: LuaTable | None, key: str, default: tuple[float, float] = (0.0, 0.0)) -> tuple[float, float]:
    if not isinstance(tbl, LuaTable):
        return default
    pair = tbl.get(key)
    if isinstance(pair, LuaTable) and len(pair.array) >= 2:
        x = pair.array[0]
        y = pair.array[1]
        return (
            float(x) if isinstance(x, (int, float)) else default[0],
            float(y) if isinstance(y, (int, float)) else default[1],
        )
    return default


def apply_colour_tint(im: Image.Image, colour: tuple[float, float, float, float]) -> Image.Image:
    r_m, g_m, b_m, a_m = colour
    if (r_m, g_m, b_m, a_m) == (1.0, 1.0, 1.0, 1.0):
        return im
    r, g, b, a = im.split()
    if r_m != 1.0:
        r = r.point(lambda v: min(255, max(0, int(round(v * r_m)))))
    if g_m != 1.0:
        g = g.point(lambda v: min(255, max(0, int(round(v * g_m)))))
    if b_m != 1.0:
        b = b.point(lambda v: min(255, max(0, int(round(v * b_m)))))
    if a_m != 1.0:
        a = a.point(lambda v: min(255, max(0, int(round(v * a_m)))))
    return Image.merge("RGBA", (r, g, b, a))


def premultiply_rgba(im: Image.Image) -> Image.Image:
    r, g, b, a = im.split()
    rb = bytearray(r.tobytes())
    gb = bytearray(g.tobytes())
    bb = bytearray(b.tobytes())
    ab = a.tobytes()
    for i, av in enumerate(ab):
        if av == 255:
            continue
        if av == 0:
            rb[i] = gb[i] = bb[i] = 0
        else:
            f = av / 255.0
            rb[i] = int(rb[i] * f + 0.5)
            gb[i] = int(gb[i] * f + 0.5)
            bb[i] = int(bb[i] * f + 0.5)
    return Image.merge("RGBA", (
        Image.frombytes("L", im.size, bytes(rb)),
        Image.frombytes("L", im.size, bytes(gb)),
        Image.frombytes("L", im.size, bytes(bb)),
        a,
    ))


def unpremultiply_rgba(im: Image.Image) -> Image.Image:
    r, g, b, a = im.split()
    rb = bytearray(r.tobytes())
    gb = bytearray(g.tobytes())
    bb = bytearray(b.tobytes())
    ab = a.tobytes()
    for i, av in enumerate(ab):
        if av == 255:
            continue
        if av == 0:
            rb[i] = gb[i] = bb[i] = 0
        else:
            inv = 255.0 / av
            rb[i] = min(255, int(rb[i] * inv + 0.5))
            gb[i] = min(255, int(gb[i] * inv + 0.5))
            bb[i] = min(255, int(bb[i] * inv + 0.5))
    return Image.merge("RGBA", (
        Image.frombytes("L", im.size, bytes(rb)),
        Image.frombytes("L", im.size, bytes(gb)),
        Image.frombytes("L", im.size, bytes(bb)),
        a,
    ))


def compute_idle_aim_angle(env: dict[str, Any], pose: str) -> float:
    if pose == "flat":
        return 0.0
    dfa = env.get("DefaultFireAngle")
    if isinstance(dfa, (int, float)):
        return float(dfa)
    min_a = env.get("MinFireAngle")
    max_a = env.get("MaxFireAngle")
    if isinstance(min_a, (int, float)) and isinstance(max_a, (int, float)):
        lo, hi = float(min_a), float(max_a)
        if lo <= 0.0 <= hi:
            return 0.0
        # For inverted weapons (angles around 180), treat 180 as horizontal
        if lo <= 180.0 <= hi:
            return 0.0
        return (lo + hi) / 2.0
    return 0.0


def resolve_node_image(
    sprite_name: Any,
    assets: FortsAssetContext,
    local_sprites: dict[str, SpriteDef],
    active_mod_dir: Path,
    missing_sprites: list[str],
) -> Image.Image | None:
    if not isinstance(sprite_name, str) or not sprite_name:
        return None

    # Direct texture path (e.g. "weapons/missilelauncher/Door.tga" or "__MOD__/devices/nil.tga")
    if "/" in sprite_name or sprite_name.lower().endswith((".tga", ".png", ".dds")):
        tp = assets.resolve_texture_path(sprite_name, active_mod_dir, active_mod_dir)
        if tp is None:
            missing_sprites.append(sprite_name)
            return None
        return assets.devil.load_rgba(tp)

    sdef = local_sprites.get(sprite_name) or assets.global_sprites.get(sprite_name)
    if sdef is None:
        # Case-insensitive fallback (e.g. typos in mod Lua)
        low = sprite_name.lower()
        for d in (local_sprites, assets.global_sprites):
            for k, v in d.items():
                if k.lower() == low:
                    sdef = v
                    break
            if sdef is not None:
                break

    if sdef is None:
        missing_sprites.append(sprite_name)
        return None
    if sdef.hidden_state or not sdef.texture_rel:
        return None

    tp = assets.resolve_texture_path(sdef.texture_rel, active_mod_dir, sdef.source_mod)
    if tp is None:
        missing_sprites.append(f"{sprite_name} ({sdef.texture_rel})")
        return None
    im = assets.devil.load_rgba(tp)
    if sdef.colour is not None:
        im = apply_colour_tint(im, sdef.colour)
    return im


def collect_draw_ops(
    node: LuaTable,
    parent_center: tuple[float, float],
    parent_sw: float,
    parent_sh: float,
    parent_angle: float,
    parent_scale: float,
    is_root: bool,
    aim_angle: float,
    assets: FortsAssetContext,
    local_sprites: dict[str, SpriteDef],
    active_mod_dir: Path,
    missing_sprites: list[str],
    ops: list[DrawOp],
    hidden_nodes: set[str] | None = None,
) -> None:
    if node.get("Visible") is False:
        return
    if hidden_nodes and node.get("Name") in hidden_nodes:
        return

    node_scale_val = node.get("Scale")
    node_scale = parent_scale * (float(node_scale_val) if isinstance(node_scale_val, (int, float)) else 1.0)

    node_ang_val = node.get("Angle")
    local_ang = float(node_ang_val) if isinstance(node_ang_val, (int, float)) else 0.0
    extra_aim = aim_angle if (not is_root and node.get("Name") == "Head") else 0.0
    node_angle = local_ang if is_root else (parent_angle + local_ang + extra_aim)

    sprite_name = node.get("Sprite")
    im = resolve_node_image(sprite_name, assets, local_sprites, active_mod_dir, missing_sprites)
    if im is not None and node.get("MirrorLeaf") is True:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    # Determine pixel dimensions of this node (with fallback to Base2/Head2 sibling at Pivot={0,0} for partial DLC renders)
    if im is not None:
        w, h = im.size
    else:
        w, h = 0, 0
        for lk in ("ChildrenInFront", "ChildrenBehind"):
            ch_tbl = node.get(lk)
            if isinstance(ch_tbl, LuaTable):
                for ch in ch_tbl.array:
                    if isinstance(ch, LuaTable) and get_num_pair(ch, "Pivot", (0.0, 0.0)) == (0.0, 0.0):
                        ch_im = resolve_node_image(ch.get("Sprite"), assets, local_sprites, active_mod_dir, [])
                        if ch_im is not None:
                            w, h = ch_im.size
                            break
            if w > 0:
                break

    sw = w * node_scale
    sh = h * node_scale

    if is_root:
        node_center = (0.0, 0.0)
    else:
        px, py = get_num_pair(node, "Pivot", (0.0, 0.0))
        dx, dy = rot_vec(px * parent_sw, py * parent_sh, parent_angle)
        node_pivot = (parent_center[0] + dx, parent_center[1] + dy)
        ox, oy = get_num_pair(node, "PivotOffset", (0.0, 0.0))
        odx, ody = rot_vec(ox * sw, oy * sh, node_angle)
        node_center = (node_pivot[0] + odx, node_pivot[1] + ody)

    behind = node.get("ChildrenBehind")
    if isinstance(behind, LuaTable):
        for ch in behind.array:
            if isinstance(ch, LuaTable):
                collect_draw_ops(
                    ch, node_center, sw, sh, node_angle, node_scale, False,
                    aim_angle, assets, local_sprites, active_mod_dir, missing_sprites, ops,
                    hidden_nodes=hidden_nodes,
                )

    if im is not None:
        # Skip fully transparent textures (like nil.tga or colour={1,1,1,0})
        if im.getbbox() is not None:
            ops.append(DrawOp(
                image=im,
                center_x=node_center[0],
                center_y=node_center[1],
                scale=node_scale,
                angle_deg=node_angle,
            ))

    in_front = node.get("ChildrenInFront")
    if isinstance(in_front, LuaTable):
        for ch in in_front.array:
            if isinstance(ch, LuaTable):
                collect_draw_ops(
                    ch, node_center, sw, sh, node_angle, node_scale, False,
                    aim_angle, assets, local_sprites, active_mod_dir, missing_sprites, ops,
                    hidden_nodes=hidden_nodes,
                )


def render_ops(ops: list[DrawOp], pad: int = 2) -> Image.Image | None:
    if not ops:
        return None

    # Compute exact bounding box of all transformed sprite corners
    xs: list[float] = []
    ys: list[float] = []
    for op in ops:
        hw = (op.image.width * op.scale) / 2.0
        hh = (op.image.height * op.scale) / 2.0
        for lx, ly in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
            rx, ry = rot_vec(lx, ly, op.angle_deg)
            xs.append(op.center_x + rx)
            ys.append(op.center_y + ry)

    min_x = math.floor(min(xs)) - 8
    min_y = math.floor(min(ys)) - 8
    max_x = math.ceil(max(xs)) + 8
    max_y = math.ceil(max(ys)) + 8
    cw = max(1, max_x - min_x)
    ch = max(1, max_y - min_y)

    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))

    for op in ops:
        w, h = op.image.size
        src_cx, src_cy = w / 2.0, h / 2.0
        dst_cx = op.center_x - min_x
        dst_cy = op.center_y - min_y

        # Inverse affine mapping: (dst_x, dst_y) -> (src_x, src_y)
        # Forward: dst = dst_c + S * R(deg_ccw) * (src - src_c)
        # Inverse: src = src_c + (1/S) * R(-deg_ccw) * (dst - dst_c)
        # In screen coords (+X right, +Y down), rot_vec(dx, dy, -theta):
        #   rx = dx * c - dy * s, ry = dx * s + dy * c
        rad = math.radians(op.angle_deg)
        inv_s = 1.0 / op.scale
        a = inv_s * math.cos(rad)
        b = -inv_s * math.sin(rad)
        c = src_cx - a * dst_cx - b * dst_cy
        d = inv_s * math.sin(rad)
        e = inv_s * math.cos(rad)
        f = src_cy - d * dst_cx - e * dst_cy

        premul = premultiply_rgba(op.image)
        warped = premul.transform(
            (cw, ch),
            Image.Transform.AFFINE,
            (a, b, c, d, e, f),
            resample=Image.Resampling.BICUBIC,
        )
        unpre = unpremultiply_rgba(warped)
        canvas = Image.alpha_composite(canvas, unpre)

    bbox = canvas.getbbox()
    if bbox is None:
        return None
    x0 = max(0, bbox[0] - pad)
    y0 = max(0, bbox[1] - pad)
    x1 = min(cw, bbox[2] + pad)
    y1 = min(ch, bbox[3] + pad)
    return canvas.crop((x0, y0, x1, y1))


# ---------------------------------------------------------------------------
# Output naming & batch pipeline
# ---------------------------------------------------------------------------

def sanitize_filename(name: str) -> str:
    cleaned = name.replace("/", "-")
    cleaned = re.sub(r'[:*?"<>|\\]', "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def make_unique_stem(entry: WeaponEntry, used_stems: set[str]) -> str:
    base = sanitize_filename(entry.display_name)
    if entry.save_name.startswith("sub"):
        base = f"{base} (Submarine)"
    elif entry.inverted:
        base = f"{base} (Inverted)"

    stem = base
    n = 2
    while stem.lower() in used_stems:
        stem = f"{base} ({entry.save_name})" if n == 2 else f"{base} ({n})"
        n += 1
    used_stems.add(stem.lower())
    return stem


@dataclass
class RenderResult:
    status: str  # COMPLETE, PARTIAL, SKIPPED_NO_ROOT, SKIPPED_EMPTY, ERROR
    image: Image.Image | None
    aim_angle: float
    missing_unique: list[str]
    note: str = ""


def render_weapon_entry(entry: WeaponEntry, assets: FortsAssetContext, pose: str) -> RenderResult:
    lua_path = entry.mod_dir / entry.file_rel.lstrip("/")
    local_sprites: dict[str, SpriteDef] = {}
    missing_dofiles: list[str] = []
    missing_sprites: list[str] = []

    try:
        env = assets.eval_weapon_lua(lua_path, entry.mod_dir, local_sprites, missing_dofiles)
    except Exception as exc:
        return RenderResult("ERROR", None, 0.0, [], f"parse error: {exc}")

    root = env.get("Root")
    if not isinstance(root, LuaTable):
        return RenderResult("SKIPPED_NO_ROOT", None, 0.0, [], f"missing_dofiles={missing_dofiles}")

    aim_angle = compute_idle_aim_angle(env, pose)
    ops: list[DrawOp] = []
    collect_draw_ops(
        root, (0.0, 0.0), 0.0, 0.0, 0.0, 1.0, True,
        aim_angle, assets, local_sprites, entry.mod_dir, missing_sprites, ops,
    )

    missing_unique = list(dict.fromkeys(missing_sprites))
    is_complete = (len(missing_unique) == 0)
    status = "COMPLETE" if is_complete else "PARTIAL"
    rendered = render_ops(ops)
    if rendered is None:
        return RenderResult("SKIPPED_EMPTY", None, aim_angle, missing_unique, f"missing={missing_unique}")
    note = f"aim={aim_angle:g}deg"
    if missing_unique:
        note += f" | missing_dlc_sprites={missing_unique}"
    return RenderResult(status, rendered, aim_angle, missing_unique, note)


def compare_rendered_images(old_im: Image.Image, new_im: Image.Image) -> tuple[bool, str, bool]:
    """Compare old vs new RGBA weapon renders.

    Returns (is_changed, diff_summary, is_borderline).
    Ignores minor BC7 recompression deltas (<= 25) when dimensions match within 2px.
    """
    ow, oh = old_im.size
    nw, nh = new_im.size
    if abs(ow - nw) > 2 or abs(oh - nh) > 2:
        return True, f"size {ow}x{oh} -> {nw}x{nh}", False

    cw = max(ow, nw)
    ch = max(oh, nh)
    c_old = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    c_new = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    c_old.paste(old_im, ((cw - ow) // 2, (ch - oh) // 2))
    c_new.paste(new_im, ((cw - nw) // 2, (ch - nh) // 2))

    b_old = c_old.tobytes()
    b_new = c_new.tobytes()
    fg_count = 0
    sum_diff = 0
    gt60 = 0
    gt100 = 0
    for i in range(0, len(b_old), 4):
        ao = b_old[i + 3]
        an = b_new[i + 3]
        if ao <= 10 and an <= 10:
            continue
        fg_count += 1
        d = max(
            abs(b_old[i] - b_new[i]),
            abs(b_old[i + 1] - b_new[i + 1]),
            abs(b_old[i + 2] - b_new[i + 2]),
            abs(ao - an),
        )
        sum_diff += d
        if d > 60:
            gt60 += 1
        if d > 100:
            gt100 += 1

    if fg_count == 0:
        return False, "empty", False
    mean_diff = sum_diff / fg_count
    pct_gt60 = (100.0 * gt60) / fg_count
    # DXT/BC7 recompression produces tiny outline deltas (gt100 <= ~130), whereas true art changes have gt100 >= 1300+
    changed = (gt100 >= 400) or (gt60 >= 1000)
    borderline = (not changed) and ((gt100 >= 80) or (gt60 >= 400))
    summary = f"fg={fg_count} gt100={gt100} gt60={gt60} ({pct_gt60:.2f}%) mean={mean_diff:.2f}"
    return changed, summary, borderline


def run_dev_diff(args: argparse.Namespace) -> None:
    dev_dir: Path = args.dev_diff
    old_dir: Path = args.aeu
    out_root: Path = args.out / "Alex Extra Upgrades (Dev Patch 120 - Changed & New)"
    out_root.mkdir(parents=True, exist_ok=True)

    old_assets = FortsAssetContext(args.forts, old_dir, None)
    dev_assets = FortsAssetContext(args.forts, dev_dir, None)

    s_old = load_english_strings(old_dir)
    s_dev = load_english_strings(dev_dir)

    old_weapons = {e.save_name: e for e in extract_weapons_from_list(old_dir, "AEU", s_old)}
    dev_weapons = extract_weapons_from_list(dev_dir, "AEU_DEV", s_dev)

    used_stems_by_folder: dict[Path, set[str]] = {}
    manifest_rows: list[str] = []
    counts = {"NEW": 0, "CHANGED": 0, "UNCHANGED": 0, "SKIPPED_NO_ROOT": 0, "ERROR": 0}
    borderline_list: list[str] = []

    for entry in dev_weapons:
        res_dev = render_weapon_entry(entry, dev_assets, args.pose)
        if res_dev.status == "ERROR":
            counts["ERROR"] += 1
            manifest_rows.append(f"ERROR | {entry.save_name} | {entry.display_name} | - | {res_dev.note}")
            continue
        if res_dev.status in ("SKIPPED_NO_ROOT", "SKIPPED_EMPTY") or res_dev.image is None:
            counts["SKIPPED_NO_ROOT"] += 1
            manifest_rows.append(f"{res_dev.status} | {entry.save_name} | {entry.display_name} | - | {res_dev.note}")
            continue

        old_entry = old_weapons.get(entry.save_name)
        if old_entry is None:
            diff_kind = "NEW"
            diff_info = f"new weapon ({res_dev.image.width}x{res_dev.image.height})"
            export = True
        else:
            res_old = render_weapon_entry(old_entry, old_assets, args.pose)
            if res_old.image is None:
                diff_kind = "NEW"
                diff_info = "no old render"
                export = True
            else:
                changed, summary, borderline = compare_rendered_images(res_old.image, res_dev.image)
                if changed:
                    diff_kind = "CHANGED"
                    diff_info = summary
                    export = True
                else:
                    diff_kind = "UNCHANGED"
                    diff_info = summary
                    export = False
                    if borderline:
                        borderline_list.append(f"{entry.save_name} ({entry.display_name}): {summary}")

        counts[diff_kind] += 1
        name_note = ""
        if old_entry is not None and old_entry.display_name != entry.display_name:
            name_note = f" | renamed_from='{old_entry.display_name}'"

        if export:
            if res_dev.status == "COMPLETE":
                dest_dir = out_root / ("Inverted" if entry.inverted else "")
            else:
                dest_dir = out_root / "Partial (Missing Encrypted DLC Base)" / ("Inverted" if entry.inverted else "")
            dest_dir.mkdir(parents=True, exist_ok=True)
            used = used_stems_by_folder.setdefault(dest_dir, set())
            stem = make_unique_stem(entry, used)
            out_path = dest_dir / f"{stem}.png"
            res_dev.image.save(out_path, "PNG")
            rel_out = str(out_path.relative_to(out_root))
        else:
            rel_out = "-"

        manifest_rows.append(
            f"{diff_kind} | {res_dev.status} | {entry.save_name} | {entry.display_name} | {rel_out} | {diff_info} | {res_dev.note}{name_note}"
        )

    manifest_path = out_root / "manifest_dev120.txt"
    header = [
        f"Forts AEU Dev Patch 120 Diff Output (pose={args.pose})",
        f"Total DEV weapons: {len(dev_weapons)} | NEW: {counts['NEW']} | CHANGED: {counts['CHANGED']} | UNCHANGED: {counts['UNCHANGED']} | SKIPPED_NO_ROOT: {counts['SKIPPED_NO_ROOT']} | ERROR: {counts['ERROR']}",
        f"Borderline unchanged count: {len(borderline_list)}",
        "Columns: DIFF | STATUS | SAVENAME | DISPLAY_NAME | OUTPUT_FILE | DIFF_STATS | NOTES",
        "-" * 120,
    ]
    manifest_path.write_text("\n".join(header + manifest_rows) + "\n", encoding="utf-8")

    print(header[0])
    print(header[1])
    if borderline_list:
        print("Borderline unchanged:")
        for b in borderline_list:
            print(" ", b)
    print(f"Manifest written to: {manifest_path}")


def load_mod_display_name(mod_dir: Path) -> str:
    p = mod_dir / "displayname.lua"
    if p.exists():
        raw = p.read_bytes()
        txt = raw.decode("utf-16", errors="ignore") if (raw[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in raw[:64]) else raw.decode("utf-8", errors="ignore")
        m = re.search(r"\['English'\]\s*=\s*L\"([^\"]+)\"|'English'\s*=\s*L\"([^\"]+)\"|\"English\"\]\s*=\s*L\"([^\"]+)\"", txt)
        if m:
            name = next(g for g in m.groups() if g is not None)
            cleaned = re.sub(r'[:*?"<>|\\]+', " ", name.replace("/", "-"))
            cleaned = re.sub(r"\s+", " ", cleaned).strip()
            if cleaned:
                return cleaned
    return mod_dir.name


def run_extra_mod(args: argparse.Namespace) -> None:
    mod_dir: Path = args.extra_mod
    mod_folder = load_mod_display_name(mod_dir)
    out_root: Path = args.out / mod_folder
    out_root.mkdir(parents=True, exist_ok=True)

    assets = FortsAssetContext(args.forts, mod_dir, None)
    strings = load_english_strings(mod_dir)
    weapons = extract_weapons_from_list(mod_dir, mod_folder, strings)

    used_stems_by_folder: dict[Path, set[str]] = {}
    manifest_rows: list[str] = []
    counts = {"COMPLETE": 0, "PARTIAL": 0, "SKIPPED_NO_ROOT": 0, "ERROR": 0}

    for entry in weapons:
        res = render_weapon_entry(entry, assets, args.pose)
        if res.status == "ERROR":
            counts["ERROR"] += 1
            manifest_rows.append(f"ERROR | {entry.save_name} | {entry.display_name} | - | {res.note}")
            continue
        if res.status in ("SKIPPED_NO_ROOT", "SKIPPED_EMPTY") or res.image is None:
            counts["SKIPPED_NO_ROOT"] += 1
            manifest_rows.append(f"{res.status} | {entry.save_name} | {entry.display_name} | - | {res.note}")
            continue

        if res.status == "COMPLETE":
            dest_dir = out_root / ("Inverted" if entry.inverted else "")
        else:
            dest_dir = out_root / "Partial (Missing Encrypted DLC Base)" / ("Inverted" if entry.inverted else "")

        dest_dir.mkdir(parents=True, exist_ok=True)
        used = used_stems_by_folder.setdefault(dest_dir, set())
        stem = make_unique_stem(entry, used)
        out_path = dest_dir / f"{stem}.png"

        res.image.save(out_path, "PNG")
        counts[res.status] += 1
        rel_out = out_path.relative_to(out_root)
        manifest_rows.append(f"{res.status} | {entry.save_name} | {entry.display_name} | {rel_out} | {res.note}")

    manifest_path = out_root / "manifest.txt"
    header = [
        f"Forts Extra Mod Sprite Output: {mod_folder} (pose={args.pose})",
        f"Total weapons: {len(weapons)} | COMPLETE: {counts['COMPLETE']} | PARTIAL: {counts['PARTIAL']} | SKIPPED_NO_ROOT: {counts['SKIPPED_NO_ROOT']} | ERROR: {counts['ERROR']}",
        "Columns: STATUS | SAVENAME | DISPLAY_NAME | OUTPUT_FILE | NOTES",
        "-" * 110,
    ]
    manifest_path.write_text("\n".join(header + manifest_rows) + "\n", encoding="utf-8")
    print(header[0])
    print(header[1])
    print(f"Manifest written to: {manifest_path}")


def run_ammo(args: argparse.Namespace) -> None:
    """Export all unencrypted Ammunition device sprites from SW and AEU."""
    assets = FortsAssetContext(args.forts, args.aeu, args.sw)
    s_sw = load_english_device_strings(args.sw)
    s_aeu = load_english_device_strings(args.aeu)

    ammo_entries = (
        extract_ammo_from_list(args.sw, "SW", s_sw)
        + extract_ammo_from_list(args.aeu, "AEU", s_aeu)
    )

    out_root: Path = args.out
    out_root.mkdir(parents=True, exist_ok=True)

    used_stems_by_folder: dict[Path, set[str]] = {}
    manifest_rows: list[str] = []
    counts = {"COMPLETE": 0, "MISSING_DLC_BASE": 0, "ERROR": 0}

    for entry in ammo_entries:
        res = render_weapon_entry(entry, assets, "flat")
        if res.status == "ERROR":
            counts["ERROR"] += 1
            manifest_rows.append(
                f"ERROR | {entry.mod_tag} | {entry.save_name} | {entry.display_name} | - | {res.note}"
            )
            continue
        if res.status in ("PARTIAL", "SKIPPED_NO_ROOT", "SKIPPED_EMPTY") or res.image is None:
            counts["MISSING_DLC_BASE"] += 1
            manifest_rows.append(
                f"MISSING_DLC_BASE | {entry.mod_tag} | {entry.save_name} | {entry.display_name} | - | {res.note}"
            )
            continue

        mod_folder = "AEU Super Weapons" if entry.mod_tag == "SW" else "Alex Extra Upgrades"
        dest_dir = out_root / mod_folder / "Ammunition"
        dest_dir.mkdir(parents=True, exist_ok=True)
        used = used_stems_by_folder.setdefault(dest_dir, set())
        stem = make_unique_stem(entry, used)
        out_path = dest_dir / f"{stem}.png"

        res.image.save(out_path, "PNG")
        counts["COMPLETE"] += 1
        rel_out = out_path.relative_to(out_root)
        manifest_rows.append(
            f"COMPLETE | {entry.mod_tag} | {entry.save_name} | {entry.display_name} | {rel_out} | {res.image.width}x{res.image.height}"
        )

    manifest_path = out_root / "manifest_ammo.txt"
    header = [
        "Forts AEU & Super Weapons Ammunition Sprite Output (pose=flat)",
        f"Total ammo devices: {len(ammo_entries)} | COMPLETE: {counts['COMPLETE']} | MISSING_DLC_BASE: {counts['MISSING_DLC_BASE']} | ERROR: {counts['ERROR']}",
        "Columns: STATUS | MOD | SAVENAME | DISPLAY_NAME | OUTPUT_FILE | NOTES",
        "-" * 110,
    ]
    manifest_path.write_text("\n".join(header + manifest_rows) + "\n", encoding="utf-8")

    print(header[0])
    print(header[1])
    print(f"Manifest written to: {manifest_path}")


def render_device_lua(
    lua_path: Path,
    mod_dir: Path,
    assets: FortsAssetContext,
    sprite_tex_overrides: dict[str, str] | None = None,
    hidden_nodes: set[str] | None = None,
) -> Image.Image:
    """Evaluate a Forts device Lua file and composite its scene graph upright."""
    local_sprites: dict[str, SpriteDef] = {}
    missing_dofiles: list[str] = []
    missing_sprites: list[str] = []

    env = assets.eval_weapon_lua(lua_path, mod_dir, local_sprites, missing_dofiles)
    root = env.get("Root")
    if not isinstance(root, LuaTable):
        raise RuntimeError(f"No Root found in {lua_path} (missing_dofiles={missing_dofiles})")

    if sprite_tex_overrides:
        for name, tex_rel in sprite_tex_overrides.items():
            if name in local_sprites:
                local_sprites[name].texture_rel = tex_rel

    ops: list[DrawOp] = []
    collect_draw_ops(
        root, (0.0, 0.0), 0.0, 0.0, 0.0, 1.0, True,
        0.0, assets, local_sprites, mod_dir, missing_sprites, ops,
        hidden_nodes=hidden_nodes,
    )
    if missing_sprites:
        raise RuntimeError(f"Missing sprites in {lua_path}: {missing_sprites}")
    rendered = render_ops(ops, pad=2)
    if rendered is None:
        raise RuntimeError(f"Empty render for {lua_path}")
    return rendered


def run_forts_devices(args: argparse.Namespace) -> None:
    """Export all base Forts Devices and Technology building sprites."""
    forts_data = args.forts / "data"
    assets = FortsAssetContext(args.forts, forts_data, None)

    wp_dir = forts_data / "mods" / "weapon_pack"
    rs_dir = forts_data / "mods" / "repair_station"
    oc_dir = forts_data / "mods" / "commander-da-overclocker"
    s_wp = load_english_device_strings(wp_dir)
    s_rs = load_english_device_strings(rs_dir)

    # Canonical Forts English names for base data/devices/device_list.lua entries
    specs: list[tuple[str, str, Path, str, str, set[str] | None]] = [
        # (category_dir, save_name, mod_dir, lua_rel, display_name, hidden_nodes)
        ("Devices", "reactor", forts_data, "devices/reactor.lua", "Reactor", None),
        ("Devices", "minireactor", forts_data, "devices/minireactor.lua", "Mini Reactor", None),
        ("Devices", "mine", forts_data, "devices/mine.lua", "Mine", None),
        ("Devices", "mine2", forts_data, "devices/mine2.lua", "Upgraded Mine", None),
        ("Devices", "derrick", forts_data, "devices/derrick.lua", "Derrick", {"FlagTeam2"}),
        ("Devices", "turbine", forts_data, "devices/windturbine.lua", "Wind Turbine", None),
        ("Devices", "turbine2", forts_data, "devices/windturbine2.lua", "Upgraded Wind Turbine", None),
        ("Devices", "store", forts_data, "devices/metal_store.lua", "Metal Store", None),
        ("Devices", "battery", forts_data, "devices/battery.lua", "Battery", None),
        ("Devices", "sandbags", forts_data, "devices/sandbags.lua", "Sandbags", None),
        ("Devices", "repairstation", rs_dir, "devices/repairstation.lua", s_rs.get("repairstation", "Repair Station"), None),
        ("Devices", "barrel", forts_data, "devices/explosivebarrel.lua", "Explosive Barrel", None),
        ("Devices", "target", forts_data, "devices/target.lua", "Target Dummy", None),
        ("Technology", "workshop", forts_data, "devices/workshop.lua", "Workshop", None),
        ("Technology", "armoury", wp_dir, "devices/armoury.lua", s_wp.get("armoury", "Armoury"), None),
        ("Technology", "upgrade", forts_data, "devices/upgradecentre.lua", "Upgrade Centre", None),
        ("Technology", "munitions", wp_dir, "devices/munitions.lua", s_wp.get("munitions", "Munitions Plant"), None),
        ("Technology", "factory", forts_data, "devices/factory.lua", "Factory", None),
    ]

    oc_battery_lua = oc_dir / "common" / "devices" / "battery2.lua"
    if oc_battery_lua.exists():
        specs.append(("Devices", "battery2", oc_dir, "common/devices/battery2.lua", "Overclocked Battery", None))

    out_root: Path = args.out / "Forts Base"
    out_root.mkdir(parents=True, exist_ok=True)

    manifest_rows: list[str] = []
    counts = {"Devices": 0, "Technology": 0, "ERROR": 0}

    for category, save_name, mod_dir, lua_rel, display_name, hidden_nodes in specs:
        lua_path = mod_dir / lua_rel
        try:
            im = render_device_lua(lua_path, mod_dir, assets, hidden_nodes=hidden_nodes)
        except Exception as exc:
            counts["ERROR"] += 1
            manifest_rows.append(f"ERROR | {category} | {save_name} | {display_name} | - | {exc}")
            continue

        dest_dir = out_root / category
        dest_dir.mkdir(parents=True, exist_ok=True)
        out_path = dest_dir / f"{sanitize_filename(display_name)}.png"
        im.save(out_path, "PNG")
        counts[category] += 1
        rel_out = out_path.relative_to(out_root)
        manifest_rows.append(f"COMPLETE | {category} | {save_name} | {display_name} | {rel_out} | {im.width}x{im.height}")

    manifest_path = out_root / "manifest.txt"
    total = counts["Devices"] + counts["Technology"]
    header = [
        "Forts Base Devices & Technology Sprite Output",
        f"Total exported: {total} | Devices: {counts['Devices']} | Technology: {counts['Technology']} | ERROR: {counts['ERROR']}",
        "Columns: STATUS | CATEGORY | SAVENAME | DISPLAY_NAME | OUTPUT_FILE | NOTES",
        "-" * 110,
    ]
    manifest_path.write_text("\n".join(header + manifest_rows) + "\n", encoding="utf-8")

    print(header[0])
    print(header[1])
    print(f"Manifest written to: {manifest_path}")


def run_help_screens(args: argparse.Namespace) -> None:
    """Export all Help Screen device tiers, blank variants, slides, and Dev 120 Toothpaste Paint Board."""
    assets = FortsAssetContext(args.forts, args.aeu, args.sw)
    hs_dir = args.out / "Alex Extra Upgrades" / "Help Screens"
    blank_dir = hs_dir / "Blank Screen"
    slides_dir = hs_dir / "Screen Slides"
    hs_dir.mkdir(parents=True, exist_ok=True)
    blank_dir.mkdir(parents=True, exist_ok=True)
    slides_dir.mkdir(parents=True, exist_ok=True)

    tiers = [
        ("helpscreen.lua", "Help Screen"),
        ("helpscreen2.lua", "Reinforced Help Screen"),
        ("helpscreen3.lua", "Solid Help Screen"),
        ("helpscreen4.lua", "Heavy Help Screen"),
        ("helpscreen5.lua", "Tough Help Screen"),
    ]
    for lua_name, display_name in tiers:
        lua_path = args.aeu / "devices" / "helpscreen" / lua_name
        im_tech = render_device_lua(
            lua_path, args.aeu, assets,
            {"helpscreen-anim": "__MOD__/devices/helpscreen/Help_Tech.tga"},
        )
        out_tech = hs_dir / f"{display_name}.png"
        im_tech.save(out_tech, "PNG")
        print(f"Saved: {out_tech} ({im_tech.width}x{im_tech.height})")

        im_blank = render_device_lua(
            lua_path, args.aeu, assets,
            {"helpscreen-anim": "__MOD__/devices/helpscreen/Help_Blank.tga"},
        )
        out_blank = blank_dir / f"{display_name} (Blank).png"
        im_blank.save(out_blank, "PNG")
        print(f"Saved: {out_blank} ({im_blank.width}x{im_blank.height})")

    slides = [
        "Help_Blank.tga",
        "Help_Moddesc.tga",
        "Help_Modrules.tga",
        "Help_Tech.tga",
        "Help_Weapon_Devices.tga",
        "Help_Outro.tga",
    ]
    for slide_name in slides:
        im_slide = assets.devil.load_rgba(args.aeu / "devices" / "helpscreen" / slide_name)
        bbox = im_slide.getbbox()
        if bbox is not None:
            x0 = max(0, bbox[0] - 2)
            y0 = max(0, bbox[1] - 2)
            x1 = min(im_slide.width, bbox[2] + 2)
            y1 = min(im_slide.height, bbox[3] + 2)
            im_slide = im_slide.crop((x0, y0, x1, y1))
        out_slide = slides_dir / f"{Path(slide_name).stem}.png"
        im_slide.save(out_slide, "PNG")
        print(f"Saved: {out_slide} ({im_slide.width}x{im_slide.height})")

    if args.dev_dir and args.dev_dir.exists():
        dev_assets = FortsAssetContext(args.forts, args.dev_dir, None)
        dev_hs_dir = args.out / "Alex Extra Upgrades (Dev Patch 120 - Changed & New)" / "Help Screens"
        dev_hs_dir.mkdir(parents=True, exist_ok=True)
        im_tp = render_device_lua(args.dev_dir / "devices" / "helpscreen" / "helpscreentoothpaste.lua", args.dev_dir, dev_assets)
        out_tp = dev_hs_dir / "Toothpaste Paint Board.png"
        im_tp.save(out_tp, "PNG")
        print(f"Saved: {out_tp} ({im_tp.width}x{im_tp.height})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Construct Forts AEU & Super Weapons sprites.")
    parser.add_argument("--pose", choices=("idle", "flat"), default="idle", help="Weapon elevation pose (default: idle)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR, help="Output directory")
    parser.add_argument("--forts", type=Path, default=DEFAULT_FORTS_DIR, help="Forts install directory")
    parser.add_argument("--aeu", type=Path, default=DEFAULT_AEU_DIR, help="Alex Extra Upgrades workshop directory")
    parser.add_argument("--sw", type=Path, default=DEFAULT_SW_DIR, help="AEU: Super Weapons workshop directory")
    parser.add_argument("--dev-dir", type=Path, default=Path(r"c:\Program Files (x86)\Steam\steamapps\workshop\content\410900\3740891685"), help="Dev patch AEU mod dir")
    parser.add_argument("--dev-diff", type=Path, help="Compare a dev patch AEU mod dir against --aeu and export only new/changed sprites")
    parser.add_argument("--extra-mod", type=Path, help="Render all weapons from an additional standalone/addon Forts mod dir")
    parser.add_argument("--ammo", action="store_true", help="Export unencrypted Ammunition device sprites from AEU and Super Weapons")
    parser.add_argument("--help-screens", action="store_true", help="Export all Help Screen device sprites from AEU and Dev Patch 120")
    parser.add_argument("--forts-devices", action="store_true", help="Export base Forts Devices and Technology sprites")
    args = parser.parse_args()

    if args.forts_devices:
        run_forts_devices(args)
        return
    if args.help_screens:
        run_help_screens(args)
        return
    if args.ammo:
        run_ammo(args)
        return
    if args.dev_diff is not None:
        run_dev_diff(args)
        return
    if args.extra_mod is not None:
        run_extra_mod(args)
        return

    assets = FortsAssetContext(args.forts, args.aeu, args.sw)
    s_aeu = load_english_strings(args.aeu)
    s_sw = load_english_strings(args.sw)

    weapons = (
        extract_weapons_from_list(args.aeu, "AEU", s_aeu)
        + extract_weapons_from_list(args.sw, "SW", s_sw)
    )

    out_root: Path = args.out
    out_root.mkdir(parents=True, exist_ok=True)

    used_stems_by_folder: dict[Path, set[str]] = {}
    manifest_rows: list[str] = []
    counts = {"COMPLETE": 0, "PARTIAL": 0, "SKIPPED_NO_ROOT": 0, "ERROR": 0}

    for entry in weapons:
        res = render_weapon_entry(entry, assets, args.pose)
        if res.status == "ERROR":
            counts["ERROR"] += 1
            manifest_rows.append(
                f"ERROR | {entry.mod_tag} | {entry.save_name} | {entry.display_name} | - | {res.note}"
            )
            continue
        if res.status in ("SKIPPED_NO_ROOT", "SKIPPED_EMPTY") or res.image is None:
            counts["SKIPPED_NO_ROOT"] += 1
            manifest_rows.append(
                f"{res.status} | {entry.mod_tag} | {entry.save_name} | {entry.display_name} | - | {res.note}"
            )
            continue

        mod_folder = "Alex Extra Upgrades" if entry.mod_tag == "AEU" else "AEU Super Weapons"
        if res.status == "COMPLETE":
            dest_dir = out_root / mod_folder / ("Inverted" if entry.inverted else "")
        else:
            dest_dir = out_root / "Partial (Missing Encrypted DLC Base)" / mod_folder / ("Inverted" if entry.inverted else "")

        dest_dir.mkdir(parents=True, exist_ok=True)
        used = used_stems_by_folder.setdefault(dest_dir, set())
        stem = make_unique_stem(entry, used)
        out_path = dest_dir / f"{stem}.png"

        res.image.save(out_path, "PNG")
        counts[res.status] += 1
        rel_out = out_path.relative_to(out_root)
        manifest_rows.append(
            f"{res.status} | {entry.mod_tag} | {entry.save_name} | {entry.display_name} | {rel_out} | {res.note}"
        )

    manifest_path = out_root / "manifest.txt"
    header = [
        f"Forts Weapon Sprite Constructor Output (pose={args.pose})",
        f"Total weapons: {len(weapons)} | COMPLETE: {counts['COMPLETE']} | PARTIAL: {counts['PARTIAL']} | SKIPPED_NO_ROOT: {counts['SKIPPED_NO_ROOT']} | ERROR: {counts['ERROR']}",
        "Columns: STATUS | MOD | SAVENAME | DISPLAY_NAME | OUTPUT_FILE | NOTES",
        "-" * 110,
    ]
    manifest_path.write_text("\n".join(header + manifest_rows) + "\n", encoding="utf-8")

    print(header[0])
    print(header[1])
    print(f"Manifest written to: {manifest_path}")


if __name__ == "__main__":
    main()
