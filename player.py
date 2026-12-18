"""One active WAV at a time, with pause and automatic end detection."""
import time
import sounddevice as sd
import soundfile as sf


class Player:
    def __init__(self):
        self.stream = self.path = None
        self.paused = False
        self.position = 0

    def stop(self):
        if self.stream is not None:
            self.stream.abort()
            self.stream.close()
        self.stream = self.path = None
        self.paused = False
        self.position = 0

    def toggle(self, path, device=None):
        if self.path == path and self.stream.active:
            self.paused = not self.paused
            return
        self.stop()
        self.audio, self.rate = sf.read(path.with_suffix('.wav'), dtype='float32', always_2d=True)
        if not len(self.audio):
            raise ValueError('Səs faylı boşdur.')
        self.stream = sd.OutputStream(device=device, samplerate=self.rate, channels=self.audio.shape[1],
                                      dtype='float32', callback=self._fill, blocksize=512)
        self.path = path
        self.ended = None
        self.stream.start()

    def _fill(self, out, frames, *_):
        out.fill(0)
        if self.paused:
            return
        chunk = self.audio[self.position:self.position + frames]
        out[:len(chunk)] = chunk
        self.position += len(chunk)
        if len(chunk) < frames:
            self.ended = time.monotonic()
            raise sd.CallbackStop
