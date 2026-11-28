"""Molena the Parrot — Bilingual (English & Arabic) Auditory Desktop Companion.

Listens to your microphone in a responsive background worker (automatically
stopping after 15 seconds of continuous silence), displays every recognized
phrase in a tropical parrot-themed Tkinter UI, echoes it aloud with automatic
language-matched TTS voice selection, lets you repeat the last phrase on demand,
and logs everything to `My_Words.txt`.
"""
from datetime import datetime
from pathlib import Path
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pyttsx3
import speech_recognition as sr

TRANSCRIPT_FILE = Path("My_Words.txt")

SILENCE_AUTO_STOP_SECONDS = 15.0  # auto-stop listening after 15s of continuous silence
LISTEN_CHUNK_TIMEOUT = 1.5        # short poll interval so Stop stays responsive
PHRASE_TIME_LIMIT = 45            # allow long, continuous spoken phrases (seconds)
PAUSE_THRESHOLD = 1.2             # seconds of brief pause allowed inside a phrase

LANGUAGES = {
    "English": {"sr_code": "en-US", "voice_hints": ("english", "en_", "en-", "zira", "david", "hazel")},
    "Arabic": {"sr_code": "ar-SA", "voice_hints": ("arabic", "ar_", "ar-", "hoda", "naayf", "tarik", "maged")},
}

# Tropical Parrot Palette
BG_MAIN = "#0f2922"       # deep rainforest green
BG_CARD = "#173b31"       # canopy panel
TEXT_BG = "#f9fbf7"       # crisp feather-cream transcript paper
TEXT_FG = "#132a23"
ACCENT_GOLD = "#ffb703"   # macaw yellow-gold
BTN_HEAR = "#2a9d8f"      # emerald green
BTN_STOP = "#e76f51"      # coral red
BTN_REPEAT = "#f4a261"    # tropical orange
BTN_EXPORT = "#3a86ff"    # sky blue
BTN_CLEAR = "#6c757d"     # slate


class ParrotSpeaker:
    """Dedicated TTS worker thread so `pyttsx3` stays on one COM apartment and never freezes Tk."""

    def __init__(self) -> None:
        self._queue: "queue.Queue[tuple[str, str, bool] | None]" = queue.Queue()
        self.muted = False
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    def speak(self, text: str, language_name: str, force: bool = False) -> None:
        if (force or not self.muted) and text.strip():
            self._queue.put((text, language_name, force))

    def shutdown(self) -> None:
        self._queue.put(None)

    @staticmethod
    def _pick_voice(engine: pyttsx3.Engine, language_name: str) -> None:
        hints = LANGUAGES.get(language_name, LANGUAGES["English"])["voice_hints"]
        try:
            voices = engine.getProperty("voices") or []
        except Exception:
            return
        for voice in voices:
            haystack = " ".join(
                [
                    str(getattr(voice, "name", "")),
                    str(getattr(voice, "id", "")),
                    " ".join(str(x) for x in (getattr(voice, "languages", []) or [])),
                ]
            ).lower()
            if any(h in haystack for h in hints):
                try:
                    engine.setProperty("voice", voice.id)
                except Exception:
                    pass
                return

    @staticmethod
    def _speak_windows_sapi(text: str, language_name: str) -> bool:
        """Use native Windows SAPI5 directly to avoid the pyttsx3 multi-utterance deadlock."""
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            try:
                voice = win32com.client.Dispatch("SAPI.SpVoice")
                hints = LANGUAGES.get(language_name, LANGUAGES["English"])["voice_hints"]
                voices = voice.GetVoices()
                for idx in range(voices.Count):
                    item = voices.Item(idx)
                    desc = (item.GetDescription() or "").lower()
                    if any(h in desc for h in hints):
                        voice.Voice = item
                        break
                voice.Speak(text)
                return True
            finally:
                pythoncom.CoUninitialize()
        except Exception:
            return False

    def _worker(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                break
            text, lang_name, force = item
            if self.muted and not force:
                continue
            if sys.platform == "win32" and self._speak_windows_sapi(text, lang_name):
                continue
            engine = None
            try:
                engine = pyttsx3.init()
                engine.setProperty("rate", 175)
                self._pick_voice(engine, lang_name)
                engine.say(text)
                engine.runAndWait()
            except Exception as exc:
                print(f"[Molena TTS error: {exc}]")
            finally:
                if engine is not None:
                    try:
                        engine.stop()
                    except Exception:
                        pass


class MolenaApp:
    """Thread-safe Tkinter GUI for Molena the Parrot."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("🦜 Molena the Parrot — Speech Companion")
        self.root.geometry("780x560")
        self.root.minsize(700, 480)
        self.root.configure(bg=BG_MAIN)

        self.recognizer = sr.Recognizer()
        self.recognizer.pause_threshold = PAUSE_THRESHOLD
        self.stop_event = threading.Event()
        self.listen_thread: threading.Thread | None = None
        self.ui_queue: "queue.Queue[tuple[str, object]]" = queue.Queue()
        self.speaker = ParrotSpeaker()

        self.last_phrase: str | None = None
        self.last_language: str = "English"

        self._build_ui()
        self._load_existing_transcript()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(100, self._poll_ui_queue)

    def _build_ui(self) -> None:
        # Header banner
        header = tk.Frame(self.root, bg=BG_MAIN, pady=12)
        header.pack(fill=tk.X, padx=20)

        tk.Label(
            header,
            text="🦜 Molena the Parrot",
            font=("Segoe UI", 20, "bold"),
            fg=ACCENT_GOLD,
            bg=BG_MAIN,
        ).pack()

        tk.Label(
            header,
            text="“Repeat after me, for I am Molena — the master of speech and all things heard!”",
            font=("Segoe UI", 10, "italic"),
            fg="#cce3dc",
            bg=BG_MAIN,
        ).pack(pady=(2, 6))

        # Status badge
        self.status_var = tk.StringVar(value="🦜 Idle — Click 'Hear' to wake Molena (auto-stops after 15s silence)")
        self.status_label = tk.Label(
            header,
            textvariable=self.status_var,
            font=("Segoe UI", 10, "bold"),
            fg=BG_MAIN,
            bg="#a8dadc",
            padx=14,
            pady=4,
        )
        self.status_label.pack(pady=(4, 0))

        # Transcript area with scrollbar
        text_card = tk.Frame(self.root, bg=BG_CARD, padx=10, pady=10)
        text_card.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        scrollbar = ttk.Scrollbar(text_card)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.text_display = tk.Text(
            text_card,
            height=12,
            wrap=tk.WORD,
            font=("Segoe UI", 11),
            bg=TEXT_BG,
            fg=TEXT_FG,
            relief=tk.FLAT,
            padx=12,
            pady=10,
            yscrollcommand=scrollbar.set,
            state=tk.DISABLED,
        )
        self.text_display.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.text_display.yview)

        # Control bar
        controls = tk.Frame(self.root, bg=BG_MAIN, pady=10)
        controls.pack(fill=tk.X, padx=20, pady=(0, 12))

        btn_style = {
            "font": ("Segoe UI", 10, "bold"),
            "fg": "white",
            "relief": tk.FLAT,
            "padx": 12,
            "pady": 6,
            "cursor": "hand2",
        }

        self.hear_button = tk.Button(
            controls, text="🎙️ Hear", bg=BTN_HEAR, activebackground="#21867a", command=self.start_listening, **btn_style
        )
        self.hear_button.pack(side=tk.LEFT, padx=(0, 6))

        self.stop_button = tk.Button(
            controls, text="⏹️ Stop", bg=BTN_STOP, activebackground="#cf5c3f", state=tk.DISABLED, command=self.stop_listening, **btn_style
        )
        self.stop_button.pack(side=tk.LEFT, padx=6)

        self.repeat_button = tk.Button(
            controls, text="🔊 Repeat", bg=BTN_REPEAT, activebackground="#e08b49", state=tk.DISABLED, command=self.repeat_last, **btn_style
        )
        self.repeat_button.pack(side=tk.LEFT, padx=6)

        self.export_button = tk.Button(
            controls, text="💾 Export", bg=BTN_EXPORT, activebackground="#2b6ed9", command=self.export_transcript, **btn_style
        )
        self.export_button.pack(side=tk.LEFT, padx=6)

        self.delete_button = tk.Button(
            controls, text="🗑️ Delete Old", bg=BTN_CLEAR, activebackground="#565e64", command=self.clear_transcript, **btn_style
        )
        self.delete_button.pack(side=tk.LEFT, padx=6)

        # Right-aligned language selector + Mute toggle
        right_box = tk.Frame(controls, bg=BG_MAIN)
        right_box.pack(side=tk.RIGHT)

        self.mute_var = tk.BooleanVar(value=False)
        self.mute_check = tk.Checkbutton(
            right_box,
            text="🔇 Mute",
            variable=self.mute_var,
            command=self._toggle_mute,
            font=("Segoe UI", 9, "bold"),
            fg="#e9f5f2",
            bg=BG_MAIN,
            selectcolor=BG_CARD,
            activebackground=BG_MAIN,
            activeforeground=ACCENT_GOLD,
        )
        self.mute_check.pack(side=tk.RIGHT, padx=(8, 0))

        self.language_var = tk.StringVar(value="English")
        self.lang_menu = ttk.Combobox(
            right_box,
            textvariable=self.language_var,
            values=list(LANGUAGES.keys()),
            width=9,
            state="readonly",
            font=("Segoe UI", 10),
        )
        self.lang_menu.pack(side=tk.RIGHT, padx=4)

        tk.Label(
            right_box,
            text="🌍",
            font=("Segoe UI", 11),
            fg="#e9f5f2",
            bg=BG_MAIN,
        ).pack(side=tk.RIGHT)

    def _load_existing_transcript(self) -> None:
        if TRANSCRIPT_FILE.exists():
            content = TRANSCRIPT_FILE.read_text(encoding="utf-8", errors="replace").strip()
            if content:
                self._append_to_display(content + "\n")
                # Restore the last spoken phrase so Repeat works even after reopening Molena
                last_line = content.splitlines()[-1].strip()
                if "] " in last_line:
                    header_part, phrase = last_line.split("] ", 1)
                    self.last_phrase = phrase.strip()
                    if "| Arabic" in header_part:
                        self.last_language = "Arabic"
                    else:
                        self.last_language = "English"
                else:
                    self.last_phrase = last_line
                if self.last_phrase:
                    self.repeat_button.config(state=tk.NORMAL)

    def _toggle_mute(self) -> None:
        self.speaker.muted = self.mute_var.get()

    def _set_status(self, message: str, badge_bg: str = "#a8dadc") -> None:
        self.status_var.set(message)
        self.status_label.config(bg=badge_bg)

    def _append_to_display(self, line: str) -> None:
        self.text_display.config(state=tk.NORMAL)
        self.text_display.insert(tk.END, line)
        self.text_display.see(tk.END)
        self.text_display.config(state=tk.DISABLED)

    def _poll_ui_queue(self) -> None:
        """Process all pending events from the background microphone worker safely on the main thread."""
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "phrase":
                    text, lang = payload
                    stamp = datetime.now().strftime("%H:%M:%S")
                    entry = f"[{stamp} | {lang}] {text}\n"
                    self._append_to_display(entry)
                    with TRANSCRIPT_FILE.open("a", encoding="utf-8") as f:
                        f.write(entry)
                    self.last_phrase = text
                    self.last_language = lang
                    self.repeat_button.config(state=tk.NORMAL)
                    self.speaker.speak(text, lang)
                elif kind == "status":
                    msg = str(payload)
                    bg = "#90be6d" if "Listening" in msg else "#f9c74f"
                    self._set_status(msg, badge_bg=bg)
                elif kind == "stopped":
                    reason = str(payload) or "🦜 Idle — Click 'Hear' to wake Molena"
                    self.hear_button.config(state=tk.NORMAL)
                    self.stop_button.config(state=tk.DISABLED)
                    self._set_status(reason, badge_bg="#a8dadc")
                elif kind == "error":
                    self.hear_button.config(state=tk.NORMAL)
                    self.stop_button.config(state=tk.DISABLED)
                    self._set_status(f"⚠️ {payload}", badge_bg="#f9844a")
        except queue.Empty:
            pass
        self.root.after(100, self._poll_ui_queue)

    def _listen_worker(self) -> None:
        """Listen continuously for long phrases; auto-stop after 15s of silence."""
        stop_reason = "🦜 Idle — Click 'Hear' to wake Molena"
        try:
            with sr.Microphone() as source:
                self.ui_queue.put(("status", "🎧 Calibrating ambient noise..."))
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                last_activity = time.monotonic()

                while not self.stop_event.is_set():
                    silent_for = time.monotonic() - last_activity
                    if silent_for >= SILENCE_AUTO_STOP_SECONDS:
                        stop_reason = f"🦜 Stopped automatically after {int(SILENCE_AUTO_STOP_SECONDS)}s of silence"
                        break

                    lang_name = self.language_var.get()
                    sr_code = LANGUAGES[lang_name]["sr_code"]
                    remaining = max(1, int(SILENCE_AUTO_STOP_SECONDS - silent_for))
                    self.ui_queue.put(("status", f"🦜 Listening ({lang_name})... Speak now! (auto-stop in {remaining}s)"))

                    try:
                        audio = self.recognizer.listen(
                            source,
                            timeout=LISTEN_CHUNK_TIMEOUT,
                            phrase_time_limit=PHRASE_TIME_LIMIT,
                        )
                    except sr.WaitTimeoutError:
                        continue  # Loop back to update countdown and check 15s silence / stop_event

                    if self.stop_event.is_set():
                        break

                    # Speech audio was captured — reset silence timer
                    last_activity = time.monotonic()
                    self.ui_queue.put(("status", "✨ Recognizing speech..."))
                    try:
                        recognized = self.recognizer.recognize_google(audio, language=sr_code).strip()
                        if recognized:
                            last_activity = time.monotonic()
                            self.ui_queue.put(("phrase", (recognized, lang_name)))
                    except sr.UnknownValueError:
                        continue
                    except sr.RequestError as exc:
                        self.ui_queue.put(("error", f"Speech service unreachable: {exc}"))
                        return
        except OSError as exc:
            self.ui_queue.put(("error", f"Microphone unavailable: {exc}"))
            return
        except Exception as exc:
            self.ui_queue.put(("error", f"Audio error: {exc}"))
            return

        self.ui_queue.put(("stopped", stop_reason))

    def start_listening(self) -> None:
        if self.listen_thread and self.listen_thread.is_alive():
            return
        self.stop_event.clear()
        self.hear_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self._set_status("🦜 Starting microphone...", badge_bg="#90be6d")
        self.listen_thread = threading.Thread(target=self._listen_worker, daemon=True)
        self.listen_thread.start()

    def stop_listening(self) -> None:
        self.stop_event.set()
        self.stop_button.config(state=tk.DISABLED)
        self._set_status("⏹️ Stopping listener...", badge_bg="#f9c74f")

    def repeat_last(self) -> None:
        """Speak the last recognized phrase aloud again (even if Mute is toggled on)."""
        if not self.last_phrase:
            messagebox.showinfo("Molena Repeat", "Molena hasn't heard anything yet — click Hear and speak first!")
            return
        self._set_status(f"🔊 Repeating ({self.last_language}): “{self.last_phrase[:45]}”", badge_bg="#ffd166")
        self.speaker.speak(self.last_phrase, self.last_language, force=True)

    def export_transcript(self) -> None:
        content = self.text_display.get("1.0", tk.END).strip()
        if not content:
            messagebox.showinfo("Molena Export", "Nothing to export yet — speak to Molena first!")
            return
        dest = filedialog.asksaveasfilename(
            title="Export Molena Transcript",
            defaultextension=".txt",
            initialfile=f"Molena_Transcript_{datetime.now():%Y%m%d_%H%M%S}.txt",
            filetypes=[("Text Files", "*.txt"), ("Markdown Files", "*.md"), ("All Files", "*.*")],
        )
        if dest:
            Path(dest).write_text(content + "\n", encoding="utf-8")
            messagebox.showinfo("Molena Export", f"Transcript saved to:\n{dest}")

    def clear_transcript(self) -> None:
        if not messagebox.askyesno("Clear Transcript", "Clear the screen and reset My_Words.txt?"):
            return
        TRANSCRIPT_FILE.write_text("", encoding="utf-8")
        self.last_phrase = None
        self.repeat_button.config(state=tk.DISABLED)
        self.text_display.config(state=tk.NORMAL)
        self.text_display.delete("1.0", tk.END)
        self.text_display.config(state=tk.DISABLED)
        self._set_status("🧹 Transcript cleared!", badge_bg="#a8dadc")

    def _on_close(self) -> None:
        self.stop_event.set()
        self.speaker.shutdown()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    MolenaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
