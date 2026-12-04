"""Disposable native Windows desktop only. Test real keyboard-to-IME-to-app input."""
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import subprocess
import sys
import time

if (sys.platform != 'win32' or os.getenv('RUNNER_ENVIRONMENT') != 'github-hosted'
        or os.getenv('GITHUB_ACTIONS') != 'true' or os.getenv('RUNNER_OS') != 'Windows'):
    sys.exit('INVALID: disposable hosted Windows runner required')

u = c.WinDLL('user32', use_last_error=True)
k = c.WinDLL('kernel32', use_last_error=True)


class Keyboard(c.Structure):
    _fields_ = [('vk', w.WORD), ('scan', w.WORD), ('flags', w.DWORD),
                ('time', w.DWORD), ('extra', c.c_size_t)]


class Mouse(c.Structure):
    _fields_ = [('x', w.LONG), ('y', w.LONG), ('data', w.DWORD), ('flags', w.DWORD),
                ('time', w.DWORD), ('extra', c.c_size_t)]


class Payload(c.Union):
    _fields_ = [('keyboard', Keyboard), ('mouse', Mouse)]


class Input(c.Structure):
    _fields_ = [('type', w.DWORD), ('data', Payload)]


def bind(lib, name, ret, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = ret, args
    return fn


enum_cb = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
bind(u, 'EnumWindows', w.BOOL, enum_cb, w.LPARAM)
bind(u, 'IsWindowVisible', w.BOOL, w.HWND)
bind(u, 'GetWindowTextW', c.c_int, w.HWND, w.LPWSTR, c.c_int)
bind(u, 'GetForegroundWindow', w.HWND)
bind(u, 'SetForegroundWindow', w.BOOL, w.HWND)
bind(u, 'GetWindowThreadProcessId', w.DWORD, w.HWND, c.POINTER(w.DWORD))
bind(u, 'GetKeyboardLayout', w.HANDLE, w.DWORD)
bind(u, 'GetClipboardSequenceNumber', w.DWORD)
bind(u, 'GetClipboardOwner', w.HWND)
bind(u, 'OpenClipboard', w.BOOL, w.HWND)
bind(u, 'CloseClipboard', w.BOOL)
bind(u, 'GetClipboardData', w.HANDLE, w.UINT)
bind(u, 'SendInput', w.UINT, w.UINT, c.POINTER(Input), c.c_int)
bind(u, 'SendMessageTimeoutW', c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM,
     w.UINT, w.UINT, c.POINTER(c.c_size_t))
imm = c.WinDLL('imm32', use_last_error=True)
bind(imm, 'ImmGetDefaultIMEWnd', w.HWND, w.HWND)
bind(k, 'GlobalLock', c.c_void_p, w.HANDLE)
bind(k, 'GlobalUnlock', w.BOOL, w.HANDLE)


def owner(hwnd):
    pid = w.DWORD()
    tid = u.GetWindowThreadProcessId(hwnd, c.byref(pid))
    return tid, pid.value


def focus(proc):
    candidates = []

    @enum_cb
    def visit(hwnd, _):
        if u.IsWindowVisible(hwnd) and owner(hwnd)[1] == proc.pid:
            title = c.create_unicode_buffer(128)
            u.GetWindowTextW(hwnd, title, len(title))
            if title.value == 'Pickle':
                candidates.append(hwnd)
        return True

    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise ValueError(f'app exited with {proc.returncode}')
        candidates.clear()
        u.EnumWindows(visit, 0)
        if candidates:
            hwnd = candidates[0]
            u.SetForegroundWindow(hwnd)
            if u.GetForegroundWindow() == hwnd:
                return hwnd
        time.sleep(.25)
    raise ValueError('cannot foreground the Pickle window')


# IBM PC set-1 make codes. No KEYEVENTF_UNICODE, paste or synthetic IME composition.
SC = {'d': 0x20, 'k': 0x25, 's': 0x1f, 'a': 0x1e, 'c': 0x2e, 'ctrl': 0x1d,
      '7': 0x08, 'backspace': 0x0e}


def replay(app, *, warmup=False):
    proc = subprocess.Popen([str(app)], cwd=app.parent)
    try:
        hwnd = focus(proc)
        time.sleep(.8)

        def ensure_focus():
            if proc.poll() is not None or u.GetForegroundWindow() != hwnd or owner(hwnd)[1] != proc.pid:
                raise ValueError('lost foreground; stopped sending input')
            layout = u.GetKeyboardLayout(owner(hwnd)[0])
            if not layout or layout & 0xffff != 0x0412:
                raise ValueError(f'focused app does not have a Korean keyboard layout: {layout!r}')

        def send(events):
            ensure_focus()
            batch = (Input * len(events))()
            for event, (name, up) in zip(batch, events):
                event.type = 1  # INPUT_KEYBOARD
                mode = name == 'hangul'  # only the mode switch uses a VK (VK_HANGUL)
                event.data.keyboard = Keyboard(0x15 if mode else 0, 0 if mode else SC[name],
                                               (0 if mode else 8) | (2 if up else 0), 0, 0)
            if u.SendInput(len(batch), batch, c.sizeof(Input)) != len(batch):
                raise ValueError(f'SendInput failed: {c.get_last_error()}')

        def tap(name):
            send([(name, False), (name, True)])

        def ctrl(name):
            send([('ctrl', False), (name, False), (name, True), ('ctrl', True)])

        def copy_field():
            ctrl('a')
            time.sleep(.12)
            before = u.GetClipboardSequenceNumber()
            ctrl('c')
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                ensure_focus()
                if u.GetClipboardSequenceNumber() != before and u.OpenClipboard(None):
                    try:
                        clipboard_owner = u.GetClipboardOwner()
                        if clipboard_owner and owner(clipboard_owner)[1] != proc.pid:
                            raise ValueError('clipboard set by another process')
                        h = u.GetClipboardData(13)  # CF_UNICODETEXT, output only
                        ptr = k.GlobalLock(h) if h else None
                        if ptr:
                            try:
                                return c.wstring_at(ptr)
                            finally:
                                k.GlobalUnlock(h)
                    finally:
                        u.CloseClipboard()
                time.sleep(.05)
            raise ValueError('no fresh text copied from the field')

        def sample(keys):
            ctrl('a')
            time.sleep(.1)
            tap('backspace')
            time.sleep(.12)
            for key in keys:
                tap(key)
                time.sleep(.12)
            # A physical 7 commits the last preedit before inspection. Check it exactly;
            # do not strip/normalize jamo or let a clipboard shortcut commit the preedit.
            tap('7')
            time.sleep(.25)
            result = copy_field()
            if not result.endswith('7'):
                raise ValueError('missing commit sentinel')
            return result[:-1]

        # The login view automatically focuses its phone TextInput. A digit does not submit.
        # A fresh read also proves clipboard output, foreground and field focus before trials.
        if sample('') != '':
            raise ValueError('initial digit control failed')
        # Configure mode through the target thread's *default IME window*. This
        # does not synthesize preedit/results or send any text to the app.
        ensure_focus()
        ime = imm.ImmGetDefaultIMEWnd(hwnd)
        if ime:
            def mode_command(command, value=0):
                result = c.c_size_t()
                if not u.SendMessageTimeoutW(ime, 0x0283, command, value, 2, 1000, c.byref(result)):
                    return None
                return result.value

            before = (mode_command(5), mode_command(1))  # IMC_GETOPENSTATUS / GETCONVERSIONMODE
            mode_command(6, 1)  # IMC_SETOPENSTATUS
            old_mode = mode_command(1)
            if old_mode is not None and old_mode <= 0xffff:
                mode_command(2, old_mode | 1)  # IMC_SETCONVERSIONMODE, IME_CMODE_NATIVE
            after = (mode_command(5), mode_command(1))
            print(f'{app.parent.name} IME (open, conversion): {before} -> {after}', flush=True)
        else:
            print(f'{app.parent.name}: no default IME window; verifying by input', flush=True)
        for attempt in range(3):
            first = sample('d')
            print(f'{app.parent.name} mode check {attempt + 1}: d -> {ascii(first)}', flush=True)
            if first == 'ㅇ':
                break
            if first != 'd' or attempt == 2:
                # Observe the requested keys even if there is no usable Hangul control.
                # These readings cannot establish either a regression or a passing sample.
                for keys in ('dk', 'dksk'):
                    print(f'{app.parent.name} UNSCORED {keys} -> {ascii(sample(keys))}', flush=True)
                raise ValueError(f'physical d did not compose single ieung: {ascii(first)}')
            tap('hangul')
            time.sleep(.6)
        if warmup:
            return []
        results = []
        for trial in range(1, 4):
            row = {keys: sample(keys) for keys in ('dk', 'dksk')}
            for keys, value in row.items():
                print(f'{app.parent.name} trial {trial}: {keys} -> {ascii(value)} '
                      + ' '.join(f'U+{ord(ch):04X}' for ch in value), flush=True)
            results.append(row)
        return results
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=8)


def main():
    root = Path(os.environ['RUNNER_TEMP']) / 'ime-comparison'
    # The first process after installing a TIP can miss the mode change. The
    # reference Korean job discards a first replay. Never use warmup as data.
    try:
        replay(root / 'candidate' / 'OpenPickle.exe', warmup=True)
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f'Discarded warmup (not a measured trial): {exc}', flush=True)
    samples = {}
    for label in ('release', 'candidate'):
        try:
            samples[label] = replay(root / label / 'OpenPickle.exe')
        except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
            print(f'INVALID {label}: {exc}', flush=True)
    if len(samples) != 2:
        sys.exit('INVALID: could not compare both packages')
    expected = {'dk': '아', 'dksk': '아나'}
    if not all(row == expected for row in samples['candidate']):
        sys.exit('FAIL: candidate did not consistently compose both expected strings')
    if not all(row['dk'] == 'ㅇㅏ' for row in samples['release']):
        sys.exit('INCONCLUSIVE: release did not consistently reproduce the reported split ㅇㅏ')
    print('PASS: release consistently split ㅇㅏ; candidate composed 아 and 아나 in all trials.')


if __name__ == '__main__':
    main()
