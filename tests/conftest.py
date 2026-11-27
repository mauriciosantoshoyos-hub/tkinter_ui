import gc
import time
import tkinter as tk

import pytest


@pytest.fixture
def root():
    try:
        window = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f'No working Tk display: {exc}')
    window.geometry('900x640+0+0')
    yield window
    try:
        window.destroy()
    except tk.TclError:
        pass
    # Collect Tk variables here, on the main thread: if a worker thread's GC runs
    # their __del__ later, tkinter raises "main thread is not in main loop".
    gc.collect()


@pytest.fixture
def manager(root):
    import tkui
    return tkui.ThemeManager(root)


def pump(root, until=None, timeout=5.0):
    """Run the Tk event loop until ``until()`` is true (or for ``timeout`` seconds)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        root.update()
        if until is not None and until():
            return True
        time.sleep(.005)
    return until is None


@pytest.fixture
def run():
    return pump
