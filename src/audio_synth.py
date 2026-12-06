import math
import os
import struct
import tempfile
import wave
import threading

try:
    import winsound
    HAS_WINSOUND = True
except ImportError:
    HAS_WINSOUND = False

class RetroSynth:
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp(prefix="netrunner_v4_")
        self.sounds = {}
        self._generate_all()

    def _synthesize_wav(self, filename, freq_start, freq_end, duration, wave_type="square", volume=0.28):
        filepath = os.path.join(self.temp_dir, filename)
        sample_rate = 22050
        n_samples = int(sample_rate * duration)

        with wave.open(filepath, 'w') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)

            frames = bytearray()
            for i in range(n_samples):
                t = i / float(n_samples)
                freq = freq_start + (freq_end - freq_start) * t
                angle = 2.0 * math.pi * freq * (i / float(sample_rate))

                if wave_type == "square":
                    val = 1.0 if math.sin(angle) >= 0 else -1.0
                elif wave_type == "saw":
                    val = 2.0 * ((freq * i / float(sample_rate)) % 1.0) - 1.0
                else:
                    val = math.sin(angle)

                envelope = 1.0 - t
                sample = int(val * envelope * volume * 32767)
                frames.extend(struct.pack('<h', max(-32768, min(32767, sample))))

            wav_file.writeframes(frames)
        return filepath

    def _generate_all(self):
        self.sounds["emp"] = self._synthesize_wav("emp.wav", 960, 85, 0.36, "saw", 0.32)
        self.sounds["rewind"] = self._synthesize_wav("rewind.wav", 180, 1340, 0.44, "square", 0.28)
        self.sounds["patch"] = self._synthesize_wav("patch.wav", 440, 680, 0.14, "square", 0.22)
        self.sounds["squash"] = self._synthesize_wav("squash.wav", 600, 920, 0.10, "square", 0.24)
        self.sounds["alarm"] = self._synthesize_wav("alarm.wav", 190, 125, 0.22, "saw", 0.28)
        self.sounds["scan"] = self._synthesize_wav("scan.wav", 660, 1020, 0.24, "sine", 0.25)
        self.sounds["laser"] = self._synthesize_wav("laser.wav", 1400, 260, 0.12, "saw", 0.26)
        self.sounds["pickup"] = self._synthesize_wav("pickup.wav", 520, 1040, 0.18, "square", 0.25)
        self.sounds["boss"] = self._synthesize_wav("boss.wav", 140, 75, 0.55, "saw", 0.36)
        self.sounds["gameover"] = self._synthesize_wav("gameover.wav", 310, 48, 0.78, "saw", 0.38)

    def play(self, name):
        path = self.sounds.get(name)
        if not path:
            return
        if HAS_WINSOUND:
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        else:
            threading.Thread(
                target=lambda: os.system(f"afplay '{path}' >/dev/null 2>&1 || aplay -q '{path}' >/dev/null 2>&1"),
                daemon=True
            ).start()