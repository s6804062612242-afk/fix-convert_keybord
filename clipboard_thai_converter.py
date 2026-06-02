"""Clipboard layout converter for Windows.

Hotkeys:
    Ctrl+Alt+T -> convert clipboard text from English layout to Thai.
    Ctrl+Alt+E -> convert clipboard text from Thai layout to English.
"""

from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes


if sys.platform != "win32":
    raise SystemExit("This utility is only supported on Windows.")


user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.OpenClipboard.restype = wintypes.BOOL
user32.CloseClipboard.argtypes = []
user32.CloseClipboard.restype = wintypes.BOOL
user32.EmptyClipboard.argtypes = []
user32.EmptyClipboard.restype = wintypes.BOOL
user32.GetClipboardData.argtypes = [wintypes.UINT]
user32.GetClipboardData.restype = wintypes.HANDLE
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.SetClipboardData.restype = wintypes.HANDLE
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = ctypes.c_int
user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.TranslateMessage.restype = wintypes.BOOL
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.restype = ctypes.c_ssize_t
user32.PostQuitMessage.argtypes = [ctypes.c_int]
user32.PostQuitMessage.restype = None
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalLock.restype = wintypes.LPVOID
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalUnlock.restype = wintypes.BOOL
kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalFree.restype = wintypes.HGLOBAL

WM_HOTKEY = 0x0312
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
HOTKEY_TO_THAI = 1
HOTKEY_TO_ENGLISH = 2

def _raise_last_error(prefix: str) -> None:
    raise ctypes.WinError(ctypes.get_last_error(), prefix)


EN_TO_THAI = {
    "1": "ๅ",
    "2": "/",
    "3": "-",
    "4": "ภ",
    "5": "ถ",
    "6": "ุ",
    "7": "ึ",
    "8": "ค",
    "9": "ต",
    "0": "จ",
    "-": "ข",
    "=": "ช",
    "q": "ๆ",
    "w": "ไ",
    "e": "ำ",
    "r": "พ",
    "t": "ะ",
    "y": "ั",
    "u": "ี",
    "i": "ร",
    "o": "น",
    "p": "ย",
    "[": "บ",
    "]": "ล",
    "\\": "ฃ",
    "a": "ฟ",
    "s": "ห",
    "d": "ก",
    "f": "ด",
    "g": "เ",
    "h": "้",
    "j": "่",
    "k": "า",
    "l": "ส",
    ";": "ว",
    "'": "ง",
    "z": "ผ",
    "x": "ป",
    "c": "แ",
    "v": "อ",
    "b": "ิ",
    "n": "ื",
    "m": "ท",
    ",": "ม",
    ".": "ใ",
    "/": "ฝ",
}

for key, value in list(EN_TO_THAI.items()):
    if key.isalpha():
        EN_TO_THAI[key.upper()] = value

THAI_TO_EN = {value: key.lower() for key, value in EN_TO_THAI.items() if key.isalpha() or key in "1234567890-=[]\\;',./"}


def _open_clipboard():
    for _ in range(20):
        if user32.OpenClipboard(None):
            return
        time.sleep(0.02)
    _raise_last_error("Unable to open clipboard")


def get_clipboard_text() -> str:
    _open_clipboard()
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return ""
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            _raise_last_error("Unable to lock clipboard text")
        try:
            return ctypes.wstring_at(ptr)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def set_clipboard_text(text: str) -> None:
    _open_clipboard()
    try:
        if not user32.EmptyClipboard():
            _raise_last_error("Unable to clear clipboard")

        data = ctypes.create_unicode_buffer(text)
        size = ctypes.sizeof(data)
        handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, size)
        if not handle:
            _raise_last_error("Unable to allocate clipboard memory")

        locked = kernel32.GlobalLock(handle)
        if not locked:
            kernel32.GlobalFree(handle)
            _raise_last_error("Unable to lock clipboard memory")

        try:
            ctypes.memmove(locked, data, size)
        finally:
            kernel32.GlobalUnlock(handle)

        if not user32.SetClipboardData(CF_UNICODETEXT, handle):
            kernel32.GlobalFree(handle)
            _raise_last_error("Unable to write clipboard text")
    finally:
        user32.CloseClipboard()


def convert_layout(text: str, mapping: dict[str, str]) -> str:
    return "".join(mapping.get(ch, ch) for ch in text)


def convert_clipboard_to_thai() -> str:
    original = get_clipboard_text()
    converted = convert_layout(original, EN_TO_THAI)
    if converted != original:
        set_clipboard_text(converted)
    return converted


def convert_clipboard_to_english() -> str:
    original = get_clipboard_text()
    converted = convert_layout(original, THAI_TO_EN)
    if converted != original:
        set_clipboard_text(converted)
    return converted


def register_hotkeys() -> None:
    if not user32.RegisterHotKey(None, HOTKEY_TO_THAI, MOD_CONTROL | MOD_ALT, ord("T")):
        _raise_last_error("Unable to register Ctrl+Alt+T")
    if not user32.RegisterHotKey(None, HOTKEY_TO_ENGLISH, MOD_CONTROL | MOD_ALT, ord("E")):
        _raise_last_error("Unable to register Ctrl+Alt+E")


def unregister_hotkeys() -> None:
    user32.UnregisterHotKey(None, HOTKEY_TO_THAI)
    user32.UnregisterHotKey(None, HOTKEY_TO_ENGLISH)


def main() -> int:
    print("Clipboard Thai Converter is running.")
    print("Ctrl+Alt+T = English layout -> Thai")
    print("Ctrl+Alt+E = Thai layout -> English")
    print("Press Ctrl+C in this window to exit.\n")

    register_hotkeys()

    message = wintypes.MSG()
    try:
        while True:
            result = user32.GetMessageW(ctypes.byref(message), None, 0, 0)
            if result == 0:
                break
            if result == -1:
                _raise_last_error("Message loop failed")

            if message.message == WM_HOTKEY:
                if message.wParam == HOTKEY_TO_THAI:
                    text = convert_clipboard_to_thai()
                    print(f"Converted to Thai: {text}")
                elif message.wParam == HOTKEY_TO_ENGLISH:
                    text = convert_clipboard_to_english()
                    print(f"Converted to English: {text}")

            user32.TranslateMessage(ctypes.byref(message))
            user32.DispatchMessageW(ctypes.byref(message))
    except KeyboardInterrupt:
        pass
    finally:
        unregister_hotkeys()
        user32.PostQuitMessage(0)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
