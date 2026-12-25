#!/usr/bin/env python
"""GUI end-to-end tests for the UGENE x OpenCloning launcher (Windows only).

Run with the bundled Python:
    runtime/python/python.exe tests/e2e_gui_test.py

Covers:
  1. Launcher language combo order (English, 简体中文, 繁體中文, Русский, 日本語,
     Français, 한국어, Deutsch), OS-default selection, live switching, persistence.
  2. Each of the 6 workflow buttons opens its UGENE wizard window directly (no
     "Choose Output Directory" blocking dialog, no missing-template error).
  3. "Open local OpenCloning" button starts the bundled web app on localhost.
"""

from __future__ import annotations

import argparse
import ctypes
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import win32con
import win32gui
import win32process

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIST = ROOT / "dist" / "UGENE-OpenCloning-Portable"

USER32 = ctypes.windll.user32
CB_GETCOUNT = 0x0146
CB_GETCURSEL = 0x0147
CB_GETLBTEXT = 0x0148
CB_SETCURSEL = 0x014E
LB_GETCURSEL = 0x0188
LB_SETCURSEL = 0x0186
LBN_SELCHANGE = 1
CBN_SELCHANGE = 1
BM_CLICK = 0x00F5
WM_COMMAND = 0x0111

LANGUAGES = [
    ("en", "English", "Flow Launcher", "Open selected workflow", "Open local OpenCloning"),
    ("zh-CN", "简体中文", "流程启动器", "打开所选流程", "打开本地 OpenCloning 网页"),
    ("zh-TW", "繁體中文", "流程啟動器", "開啟所選流程", "開啟本地 OpenCloning 網頁"),
    ("ru", "Русский", "запуск процессов", "Открыть выбранный процесс", "Открыть локальный OpenCloning"),
    ("ja", "日本語", "ワークフローランチャー", "選択したワークフローを開く", "ローカル OpenCloning"),
    ("fr", "Français", "lanceur de workflows", "Ouvrir le workflow choisi", "Ouvrir OpenCloning local"),
    ("ko", "한국어", "워크플로 런처", "선택한 워크플로 열기", "로컬 OpenCloning 열기"),
    ("de", "Deutsch", "Workflow-Launcher", "Gewählten Workflow öffnen", "Lokales OpenCloning öffnen"),
]

WIZARDS = [
    "OpenCloning Gibson Assembly Wizard",
    "OpenCloning Gibson Assembly (3 fragments) Wizard",
    "OpenCloning Golden Gate Wizard",
    "OpenCloning Golden Gate (3 fragments) Wizard",
    "OpenCloning PCR Wizard",
    "OpenCloning Restriction Digest Wizard",
]

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" -- {detail}" if detail and not ok else ""))


def proc_name(pid: int) -> str:
    try:
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        buf = ctypes.create_unicode_buffer(1024)
        size = ctypes.c_uint(1024)
        ok = ctypes.windll.kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
        ctypes.windll.kernel32.CloseHandle(h)
        return os.path.basename(buf.value) if ok else ""
    except Exception:
        return ""


def visible_windows() -> list[tuple[int, int, str, str]]:
    out = []
    def cb(h, _):
        if win32gui.IsWindowVisible(h) and win32gui.GetWindowText(h):
            _, pid = win32process.GetWindowThreadProcessId(h)
            out.append((h, pid, proc_name(pid), win32gui.GetWindowText(h)))
        return True
    win32gui.EnumWindows(cb, None)
    return out


def children(h: int) -> list[int]:
    out = []
    win32gui.EnumChildWindows(h, lambda c, _: out.append(c) or True, None)
    return out


def find_launcher_window(pid: int, timeout: float = 10.0) -> int | None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        for h, wpid, pname, title in visible_windows():
            if wpid == pid and pname == "UGENE-OpenCloning-Launcher.exe":
                return h
        time.sleep(0.1)
    return None


def controls(h: int) -> dict[str, object]:
    res: dict[str, object] = {"buttons": {}, "labels": [], "combo": None, "listbox": None}
    for c in children(h):
        cls = win32gui.GetClassName(c).upper()
        txt = win32gui.GetWindowText(c)
        if "COMBOBOX" in cls:
            res["combo"] = c
        elif "LISTBOX" in cls:
            res["listbox"] = c
        elif "BUTTON" in cls and txt:
            res["buttons"][txt] = c
        elif txt:
            res["labels"].append(txt)
    return res


def combo_items(combo: int) -> list[str]:
    n = win32gui.SendMessage(combo, CB_GETCOUNT, 0, 0)
    items = []
    for i in range(n):
        buf = ctypes.create_unicode_buffer(256)
        USER32.SendMessageW(combo, CB_GETLBTEXT, i, buf)
        items.append(buf.value)
    return items


def select_combo(combo: int, idx: int) -> None:
    win32gui.SendMessage(combo, CB_SETCURSEL, idx, 0)
    parent = win32gui.GetParent(combo)
    cid = win32gui.GetDlgCtrlID(combo) & 0xFFFF
    win32gui.SendMessage(parent, WM_COMMAND, (CBN_SELCHANGE << 16) | cid, combo)


def kill_ugene() -> None:
    subprocess.run(["taskkill", "/IM", "ugeneui.exe", "/F"], capture_output=True)
    subprocess.run(["taskkill", "/IM", "ugenecl.exe", "/F"], capture_output=True)
    deadline = time.time() + 6
    while time.time() < deadline:
        if not any(pname == "ugeneui.exe" for _, _, pname, _ in visible_windows()):
            break
        time.sleep(0.2)


def launch_launcher(exe: Path, cwd: Path, env: dict | None = None) -> tuple[subprocess.Popen, int]:
    p = subprocess.Popen([str(exe)], cwd=str(cwd), env=env)
    h = find_launcher_window(p.pid)
    if not h:
        p.terminate()
        raise RuntimeError("launcher window did not appear")
    time.sleep(0.4)
    return p, h


def stop_proc(p: subprocess.Popen) -> None:
    p.terminate()
    try:
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        p.kill()


def test_languages(exe: Path, dist: Path) -> None:
    print("\n=== launcher languages ===")
    langfile = dist / "launcher_language.txt"
    if langfile.exists():
        langfile.unlink()
    p, lh = launch_launcher(exe, dist)
    try:
        ctl = controls(lh)
        combo = ctl["combo"]
        items = combo_items(combo)
        expected_names = [x[1] for x in LANGUAGES]
        check("combo order matches requested 8 languages", items == expected_names, str(items))
        check("default OS language (zh-CN) selected", "流程启动器" in win32gui.GetWindowText(lh) and not langfile.exists(),
              f"title={win32gui.GetWindowText(lh)!r} file_exists={langfile.exists()}")
        check("flow list initially has 6 items + no error dialog", len(ctl["labels"]) > 0 and
              not any("不存在" in t for t in ctl["labels"]))
        for idx, (code, _name, title_part, open_btn, web_btn) in enumerate(LANGUAGES):
            select_combo(combo, idx)
            time.sleep(0.35)
            ctl = controls(lh)
            btns = ctl["buttons"]
            title = win32gui.GetWindowText(lh)
            saved = langfile.read_text(encoding="utf-8").strip() if langfile.exists() else ""
            check(f"language {code} applied and saved",
                  title_part in title
                  and any(open_btn in k for k in btns)
                  and any(web_btn in k for k in btns)
                  and saved == code,
                  f"title={title!r} saved={saved!r} buttons={list(btns)}")
        # persistence: select zh-TW, close, relaunch
        select_combo(combo, 2)
        time.sleep(0.25)
        stop_proc(p)
        p, lh = launch_launcher(exe, dist)
        title = win32gui.GetWindowText(lh)
        combo = controls(lh)["combo"]
        cur = win32gui.SendMessage(combo, CB_GETCURSEL, 0, 0)
        check("selected language persists after restart", "流程啟動器" in title and cur == 2,
              f"title={title!r} cur={cur}")
        stop_proc(p)
        # remove saved file -> OS default restored
        if langfile.exists():
            langfile.unlink()
        p, lh = launch_launcher(exe, dist)
        title = win32gui.GetWindowText(lh)
        check("removing saved file falls back to OS default zh-CN", "流程启动器" in title, title)
    finally:
        stop_proc(p)
        if langfile.exists():
            langfile.unlink()


def test_workflows(exe: Path, dist: Path) -> None:
    print("\n=== launcher -> UGENE wizard (6 workflows) ===")
    if (dist / "launcher_language.txt").exists():
        (dist / "launcher_language.txt").unlink()
    kill_ugene()
    p, lh = launch_launcher(exe, dist)
    try:
        ctl = controls(lh)
        lb = ctl["listbox"]
        open_btn = next(v for k, v in ctl["buttons"].items() if "打开所选流程" in k)
        for idx, expected in enumerate(WIZARDS):
            kill_ugene()
            win32gui.SendMessage(lb, LB_SETCURSEL, idx, 0)
            time.sleep(0.15)
            win32gui.PostMessage(open_btn, BM_CLICK, 0, 0)
            t0 = time.time()
            found = None
            seen: list[str] = []
            blocked_dialog = False
            while time.time() - t0 < 30:
                titles = [t for _, _, pname, t in visible_windows() if pname == "ugeneui.exe"]
                for t in titles:
                    if t not in seen:
                        seen.append(t)
                if "Choose Output Directory" in titles:
                    blocked_dialog = True
                if expected in titles:
                    found = expected
                    break
                time.sleep(0.2)
            check(f"flow {idx + 1} opens wizard: {expected}", found == expected and not blocked_dialog,
                  f"seen={seen} blocked={blocked_dialog} elapsed={time.time() - t0:.1f}s")
            print(f"  -> opened in {time.time() - t0:.2f}s")
    finally:
        kill_ugene()
        stop_proc(p)
        if (dist / "launcher_language.txt").exists():
            (dist / "launcher_language.txt").unlink()


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_web_button(exe: Path, dist: Path) -> None:
    print("\n=== launcher -> local OpenCloning web ===")
    if (dist / "launcher_language.txt").exists():
        (dist / "launcher_language.txt").unlink()
    port = _free_port()
    env = os.environ.copy()
    env.update({"OPENCLONING_NO_BROWSER": "1", "OPENCLONING_WEB_PORT": str(port)})
    p, lh = launch_launcher(exe, dist, env=env)
    ok = False
    detail = ""
    try:
        ctl = controls(lh)
        web_btn = next(v for k, v in ctl["buttons"].items() if "打开本地 OpenCloning" in k)
        win32gui.PostMessage(web_btn, BM_CLICK, 0, 0)
        t0 = time.time()
        while time.time() - t0 < 75:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=3) as r:
                    body = r.read().decode("utf-8", "replace")
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/config.json", timeout=5) as r:
                    cfg = r.read().decode("utf-8", "replace")
                ok = r.status == 200 and '<div id="root">' in body and '"backendUrl":"/"' in cfg.replace(" ", "")
                detail = f"elapsed={time.time() - t0:.1f}s cfg={cfg}"
                break
            except Exception as exc:
                detail = f"last_error={exc}"
                time.sleep(0.5)
        check("launcher local OpenCloning button starts web server", ok, detail)
    finally:
        stop_proc(p)
        # stop the spawned web server and its batch console window
        ps = (
            "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*opencloning_web.py*' -or "
            "$_.CommandLine -like '*OpenCloningWeb.bat*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
        time.sleep(0.4)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dist", default=str(DEFAULT_DIST))
    args = ap.parse_args()
    dist = Path(args.dist).resolve()
    exe = dist / "UGENE-OpenCloning-Launcher.exe"
    if not exe.is_file():
        print(f"launcher not found: {exe}", file=sys.stderr)
        return 2
    try:
        test_languages(exe, dist)
        test_workflows(exe, dist)
        test_web_button(exe, dist)
    finally:
        kill_ugene()
        for name in ("launcher_language.txt",):
            f = dist / name
            if f.exists():
                f.unlink()
    failed = [(n, d) for n, ok, d in RESULTS if not ok]
    print(f"\n{'=' * 60}\n{len(RESULTS) - len(failed)}/{len(RESULTS)} GUI checks passed")
    for n, d in failed:
        print(f" FAIL {n}: {d}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
