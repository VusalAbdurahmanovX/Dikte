"""Offline inference, microphone capture and local history."""
import ctypes
from ctypes import wintypes as win
from datetime import datetime
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import sounddevice as sd
import soundfile as sf
from PySide6.QtCore import QObject, Signal

RATE = 16000
user = ctypes.windll.user32


def pressed(key):
    return bool(user.GetAsyncKeyState(key) & 0x8000)


class GuiThreadInfo(ctypes.Structure):
    _fields_ = [('size', win.DWORD), ('flags', win.DWORD),
                ('active', win.HWND), ('focus', win.HWND),
                ('capture', win.HWND), ('menu', win.HWND),
                ('move', win.HWND), ('caret', win.HWND), ('rect', win.RECT)]


def window_class(hwnd):
    buf = ctypes.create_unicode_buffer(128)
    if hwnd:
        user.GetClassNameW(hwnd, buf, len(buf))
    return buf.value


def input_target():
    """Pin a Notepad dictation to the focused tab, not just its top-level window."""
    hwnd = user.GetForegroundWindow()
    if window_class(hwnd) != 'Notepad':
        return hwnd, None
    info = GuiThreadInfo()
    info.size = ctypes.sizeof(info)
    if (user.GetGUIThreadInfo(0, ctypes.byref(info)) and info.active == hwnd
            and not info.menu and user.IsChild(hwnd, info.focus)
            and window_class(info.focus).lower() in ('edit', 'richeditd2dpt', 'richedit50w')):
        return hwnd, info.focus
    return hwnd, 0


def insert_text(target, text):
    if not target[0] or target != input_target():
        return False
    _, editor = target
    if editor is None:
        return paste_unicode(text)
    if not editor:
        return False
    # EM_REPLACESEL inserts one Unicode string, preserves the selection semantics
    # and makes the dictation a single undoable action. Do not retry on timeout.
    result = ctypes.c_size_t()
    return bool(user.SendMessageTimeoutW(editor, 0x00C2, 1, ctypes.c_wchar_p(text),
                                         0x0002, 750, ctypes.byref(result)))


def paste_unicode(text):
    """Send Unicode keystrokes to the active editor without touching the clipboard."""
    from ctypes import wintypes as w

    class Keyboard(ctypes.Structure):
        _fields_ = [('vk', w.WORD), ('scan', w.WORD), ('flags', w.DWORD),
                    ('time', w.DWORD), ('extra', ctypes.c_size_t)]

    class Input(ctypes.Structure):
        _fields_ = [('kind', w.DWORD), ('key', Keyboard), ('padding', ctypes.c_byte * 8)]

    raw = text.encode('utf-16-le')
    events = [Input(1, Keyboard(0, code, flags, 0, 0))
              for code in memoryview(raw).cast('H') for flags in (4, 6)]
    block = (Input * len(events))(*events)
    return user.SendInput(len(block), block, ctypes.sizeof(Input)) == len(block)


def recognizer(project):
    if project:
        sys.path.insert(0, str(project))
        import torch
        from xlsr_stt import XlsrRecognizer, fix_terms
        payload = torch.load(project / 'models/az-xlsr-stage2.pt',
                             map_location='cpu', weights_only=True)
        engine = XlsrRecognizer(payload, 'cuda' if torch.cuda.is_available() else 'cpu')
        # Silence alone never exercises the terminology dictionary on first use.
        fix_terms(engine.transcribe(np.zeros(RATE, dtype='float32')))
        engine.subword.scores(['salam', 'bu bir testdir'])
        return lambda samples: fix_terms(engine.transcribe(samples))
    from faster_whisper import WhisperModel
    engine = WhisperModel('small', device='cpu', compute_type='int8')

    def transcribe(samples):
        segments, _ = engine.transcribe(samples, language='az', vad_filter=True)
        return ' '.join(s.text.strip() for s in segments).strip()
    return transcribe


def save_pair(folder, audio, text):
    folder.mkdir(exist_ok=True, parents=True)
    base = folder / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    sf.write(base.with_suffix('.wav'), audio, RATE)
    base.with_suffix('.txt').write_text(text + '\n', encoding='utf-8')


class Engine(QObject):
    ready = Signal()
    failed = Signal(str)
    result = Signal(str, str)

    def __init__(self):
        super().__init__()
        # Keep warm CUDA resources on the same worker across utterances.
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="stt")

    def load(self, project):
        def work():
            try:
                self.transcribe = recognizer(project)
                self.ready.emit()
            except Exception as exc:
                self.failed.emit(str(exc))
        self.worker.submit(work)

    def start(self, device):
        self.frames = []
        self.level = 0

        def capture(data, *_):
            self.frames.append(data[:, 0].copy())
            self.level = min(1, float(np.abs(data).max()) * 6)

        self.stream = sd.InputStream(samplerate=RATE, channels=1, dtype='float32',
                                     device=device, callback=capture)
        self.stream.start()

    def finish(self, folder, cancel=False):
        self.stream.stop()
        self.stream.close()
        if cancel:
            self.frames = []
            return
        samples = np.concatenate(self.frames) if self.frames else np.zeros(0)
        self.frames = []

        def work():
            text = ''
            try:
                if len(samples) >= RATE * .25:
                    text = self.transcribe(samples)
                    if folder:
                        save_pair(folder, samples, text)
                self.result.emit(text, '')
            except Exception as exc:
                self.result.emit(text, str(exc))
        self.worker.submit(work)