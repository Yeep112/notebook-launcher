"""Tk windows (self-tests with real windows; skipped where Tk has no display, e.g. Linux without X).
Linux: run with  xvfb-run -a python -m pytest -q -rs tests
Nothing here starts a Jupyter server: running_servers() is replaced by a slow stub."""
import os
import subprocess
import sys
import threading
import time

import pytest


def _shared_root():
    """One Tk for every test in this file: the Windows Python 3.9 on the cloud test machines
    sometimes fails to load Tk's files when a process creates many Tk() one after another
    (the launcher itself only ever makes one per process)."""
    try:
        import tkinter as tk
        root = tk.Tk()
        root.geometry("200x60+10+10")
        return root
    except Exception:
        return None


ROOT = _shared_root()
pytestmark = pytest.mark.skipif(ROOT is None, reason="Tk 沒有可用的顯示器（Linux 請用 xvfb-run）")


@pytest.fixture
def tk_root():
    import tkinter as tk
    window = tk.Toplevel(ROOT)
    window.geometry("+20+20")
    yield window
    try:
        window.destroy()
    except Exception:
        pass


def _settle(root, seconds=0.3):
    end = time.time() + seconds
    while time.time() < end:
        root.update()
        time.sleep(0.02)


# ---------------------------------------------------------------- cursor at the end
def test_clicking_into_a_text_box_puts_the_cursor_at_the_end(launcher, tk_root):
    import tkinter as tk
    from tkinter import ttk
    launcher.put_cursor_at_end_on_click(ROOT)
    boxes = [tk.Entry(tk_root), ttk.Entry(tk_root), ttk.Combobox(tk_root), tk.Spinbox(tk_root, from_=0, to=10)]
    for box in boxes:
        box.pack()
        box.delete(0, "end")
        box.insert(0, "hello world")
    text = tk.Text(tk_root, height=3)
    text.insert("1.0", "line one\nline two")
    text.pack()
    _settle(tk_root)
    # The focus events are generated directly: on the Windows / macOS test machines this test
    # program is not the active app, so a real focus change may never arrive.
    for box in boxes:
        box.icursor(0)
        box.selection_range(0, 5)
        box.event_generate("<Button-1>", x=2, y=4)       # a click near the start of the text
        box.event_generate("<FocusIn>")
        _settle(tk_root, 0.2)
        assert box.index("insert") == len("hello world"), type(box).__name__
        assert not box.selection_present(), type(box).__name__
    text.mark_set("insert", "1.0")
    text.tag_add("sel", "1.0", "1.4")
    text.event_generate("<FocusIn>")
    _settle(tk_root, 0.2)
    assert text.index("insert") == text.index("end-1c")
    assert not text.tag_ranges("sel")


def test_the_cursor_can_still_be_moved_after_clicking_in(launcher, tk_root):
    import tkinter as tk
    launcher.put_cursor_at_end_on_click(ROOT)
    box = tk.Entry(tk_root)
    box.insert(0, "abcdef")
    box.pack()
    box.focus_force()
    _settle(tk_root)
    box.icursor(2)                     # already focused: moving the cursor is not undone
    _settle(tk_root)
    assert box.index("insert") == 2


# ---------------------------------------------------------------- background work
def test_background_work_does_not_freeze_the_window(launcher, tk_root):
    ticks, results, busy = [], [], []

    def tick():
        ticks.append(time.time())
        tk_root.after(50, tick)

    def slow():
        busy.append(time.time())
        time.sleep(1.0)
        busy.append(time.time())
        return ["server"]

    def done(result):
        results.append((result, threading.current_thread() is threading.main_thread()))

    tk_root.after(50, tick)
    launcher.run_in_background(tk_root, slow, done)
    end = time.time() + 3
    while not results and time.time() < end:
        tk_root.update()
        time.sleep(0.01)
    assert results == [(["server"], True)]          # handed back on the Tk thread
    during = [t for t in ticks if busy[0] < t < busy[1]]
    assert len(during) >= 3                         # the window kept running meanwhile (a frozen one: 0; a busy cloud Mac managed 9 in all)


def test_background_work_that_fails_hands_back_none(launcher, tk_root):
    results = []

    def broken():
        raise RuntimeError("boom")

    launcher.run_in_background(tk_root, broken, results.append)
    end = time.time() + 3
    while not results and time.time() < end:
        tk_root.update()
        time.sleep(0.01)
    assert results == [None]


# ---------------------------------------------------------------- settings window on a small screen
def test_the_settings_window_fits_a_small_screen_and_scrolls(launcher, monkeypatch):
    """1366×768 at 125 %: the window must not be taller than the screen and 關閉 stays visible."""
    monkeypatch.setattr(launcher, "running_servers", lambda this_env_only=True: [])
    monkeypatch.setattr(launcher, "usable_screen_height", lambda window: 360)
    seen = {}

    def check(window):
        try:
            window.update()
            seen["height"] = window.winfo_height()
            buttons = [w for w in _all_widgets(window) if w.winfo_class() == "TButton"
                       and str(w.cget("text")) == "關閉"]
            seen["close"] = len(buttons)
            close = buttons[0]
            seen["close_inside"] = close.winfo_y() + close.winfo_height() <= close.master.winfo_height() \
                and close.master.winfo_y() + close.master.winfo_height() <= window.winfo_height()
            canvas = [w for w in _all_widgets(window) if w.winfo_class() == "Canvas"][0]
            seen["scrollbar"] = any(w.winfo_class() == "TScrollbar" and w.winfo_ismapped()
                                    for w in _all_widgets(window))
            before = canvas.yview()
            canvas.yview_scroll(3, "units")
            window.update()
            seen["scrolled"] = canvas.yview()[0] > before[0]
        finally:
            window.destroy()

    launcher.run_settings_window(parent=ROOT, on_ready=check)
    assert seen["close"] == 1
    assert seen["height"] <= 360 + 80, seen
    assert seen["close_inside"], seen
    assert seen["scrollbar"] and seen["scrolled"], seen


def test_the_settings_window_needs_no_scroll_bar_on_a_big_screen(launcher, monkeypatch):
    monkeypatch.setattr(launcher, "running_servers", lambda this_env_only=True: [])
    monkeypatch.setattr(launcher, "usable_screen_height", lambda window: 3000)
    seen = {}

    def check(window):
        try:
            window.update()
            seen["scrollbar"] = any(w.winfo_class() == "TScrollbar" and w.winfo_ismapped()
                                    for w in _all_widgets(window))
        finally:
            window.destroy()

    launcher.run_settings_window(parent=ROOT, on_ready=check)
    assert seen == {"scrollbar": False}


def test_the_settings_window_works_with_the_keyboard_only(launcher, monkeypatch):
    """Tab reaches every button, box and check box; what it reaches scrolls into view; Escape closes."""
    monkeypatch.setattr(launcher, "running_servers", lambda this_env_only=True: [])
    monkeypatch.setattr(launcher, "usable_screen_height", lambda window: 360)
    seen = {}

    def check(window):
        try:
            window.update()
            want = {str(w) for w in _all_widgets(window)
                    if w.winfo_class() in ("TButton", "TCombobox", "TEntry", "TCheckbutton")
                    and w.winfo_viewable() and not w.instate(["disabled"])}
            canvas = [w for w in _all_widgets(window) if w.winfo_class() == "Canvas"][0]
            reached, hidden, widget = set(), [], window
            for _ in range(80):
                widget = widget.tk_focusNext()
                if str(widget) in reached:
                    break
                reached.add(str(widget))
                if str(widget).startswith(str(canvas) + "."):
                    widget.event_generate("<FocusIn>")
                    window.update()
                    top = widget.winfo_rooty() - canvas.winfo_rooty()
                    if top < 0 or top + widget.winfo_height() > canvas.winfo_height():
                        hidden.append(str(widget))
            seen["missed"], seen["hidden"] = want - reached, hidden
            window.focus_force()
            window.update()
            window.event_generate("<Escape>")
            seen["closed"] = not window.winfo_exists()
        finally:
            if window.winfo_exists():
                window.destroy()

    launcher.run_settings_window(parent=ROOT, on_ready=check)
    assert seen == {"missed": set(), "hidden": [], "closed": True}


def test_enter_presses_a_button(launcher, tk_root):
    from tkinter import ttk
    launcher.enter_presses_buttons(ROOT)
    pressed = []
    button = ttk.Button(tk_root, text="ok", command=lambda: pressed.append(1))
    button.pack()
    tk_root.update()
    button.focus_force()
    tk_root.update()
    button.event_generate("<Return>")
    tk_root.update()
    assert pressed == [1]


def _all_widgets(widget):
    for child in widget.winfo_children():
        yield child
        yield from _all_widgets(child)


# ---------------------------------------------------------------- startup window
def test_the_startup_window_shows_and_closes_when_the_launcher_is_ready(launcher):
    process = subprocess.Popen(launcher.splash_command(), stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        line = _read_line(process, timeout=20)
        assert line == "shown", process.stderr.read() if process.poll() is not None else line
        assert process.poll() is None
        process.stdin.close()                       # the launcher is ready (or ended)
        assert process.wait(timeout=10) == 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()


def test_a_fast_start_shows_no_startup_window(launcher):
    process = subprocess.Popen(launcher.splash_command(), stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, err = process.communicate(timeout=20)      # stdin closes at once: ready before SPLASH_DELAY
    assert process.returncode == 0, err
    assert b"shown" not in out


def test_the_startup_window_closes_itself_after_its_lifetime(launcher):
    process = subprocess.Popen(launcher.splash_command(lifetime=1), stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert process.wait(timeout=20) == 0       # stdin still open: the lifetime ends it
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        process.stdin.close()


def test_start_and_stop_splash(launcher, monkeypatch):
    monkeypatch.setattr(launcher, "_splash", None)
    if not launcher.IS_WINDOWS:
        assert launcher.start_splash() is None     # only Windows needs it (macOS opens its window first)
    process = launcher.start_splash(force=True)
    assert process is not None and launcher.start_splash(force=True) is process
    time.sleep(1.0)
    launcher.stop_splash()
    assert launcher._splash is None
    assert process.poll() is not None
    launcher.stop_splash()                          # twice is fine


def test_no_startup_window_without_a_window(launcher, monkeypatch):
    monkeypatch.setattr(launcher, "_splash", None)
    monkeypatch.setattr(launcher, "IS_WINDOWS", True)
    monkeypatch.setenv("LAUNCHER_NO_WINDOW", "1")
    assert launcher.start_splash() is None


def _read_line(process, timeout):
    box = []
    reader = threading.Thread(target=lambda: box.append(process.stdout.readline()), daemon=True)
    reader.start()
    reader.join(timeout)
    return box[0].decode().strip() if box else ""


# ---------------------------------------------------------------- before giving it to other people
def _contrast(a, b):
    def lum(color):
        parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
    high, low = sorted((lum(a), lum(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_small_print_is_readable(launcher):
    for background in ("#ffffff", "#f0f0f0", "#ececec", "#d9d9d9"):        # Windows, macOS, Linux windows
        assert _contrast(launcher.SMALL_TEXT, background) >= 4.5, background


def test_the_privacy_page_names_every_site_the_launcher_contacts(launcher):
    import pathlib
    import re
    root = pathlib.Path(launcher.__file__).resolve().parent
    page = (root / "docs" / "隱私.md").read_text(encoding="utf-8")
    source = pathlib.Path(launcher.__file__).read_text(encoding="utf-8")
    for host in set(re.findall(r"https?://([A-Za-z0-9.-]+\.[a-z]{2,})", source)):
        assert host in page, f"{host} is not in docs/隱私.md"
    assert os.path.basename(launcher.DATA_DIR) and "怎麼全部刪掉" in page
