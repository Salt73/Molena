<!-- 🎙️ Molena the parrot 🎙️ -->
<h1 align="center">🦜 Molena the Parrot</h1>
<p align="center">
  <i>“Repeat after me, for I am Molena—the master of speech and all things heard!”</i><br>
  — <b>Not just a parrot... but your new favorite desktop companion!</b>
</p>
<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-green.svg" alt="Python">
  <img src="https://img.shields.io/badge/Tkinter-GUI-blue.svg" alt="Tkinter">
  <img src="https://img.shields.io/badge/SpeechRecognition-Bilingual-orange.svg" alt="SpeechRecognition">
</p>

---

## 🦜 Meet Your Auditory Sidekick

<p align="center">
  <img src="./img1.jfif" alt="Molena Listening" width="300">
</p>

**Molena the parrot** is your vibrant, chatty desktop companion who transforms your spoken words into timestamped text and echoes them right back with crystal-clear speech.

- 🌍 **Supports Arabic & English** — bridging languages, one phrase at a time, with automatic Arabic/English TTS voice selection when installed on your system.
- 🗣️ **Speaks back everything you say** — with a **🔇 Mute Parrot** toggle when you only want live transcription.
- 📝 **Stores & exports conversations** — saves automatically to `My_Words.txt` and lets you export clean transcripts anywhere with one click.
- 🔊 **Instant Start & Stop** — responsive, thread-safe listener that stops cleanly whenever you command.

---

## ⚡ Features

- 🎙️ **Live Speech Recognition (Extended Window + 15s Silence Auto-Stop):** Captures long, natural phrases (up to 45s) and automatically stops listening if there are more than 15 seconds of continuous silence.
- 🦜 **Language-Aware Text-to-Speech + On-Demand Repeat:** Automatically switches to an installed Arabic/English TTS voice, with a **🔊 Repeat** button to replay the last spoken phrase anytime and a **🔇 Mute** toggle.
- 🚥 **Responsive Controls:** Live status banner with silence countdown, **Hear**, **Stop**, **Repeat**, **Export**, and **Delete Old**.
- 📚 **Automatic Saving & Export:** Every phrase is logged to `My_Words.txt`, plus a **💾 Export** button to save `.txt` or `.md` transcripts anywhere.
- ✨ **Tropical Parrot Tkinter UI:** Rainforest theme, colorful action buttons, and a feather-light experience.

---

## 🛠️ Molena’s Toolkit — Installation Guide

*"Molena needs her tools — make sure your environment is ready!"*

1. **Install Python 3.10+**
2. **Clone the project folder:**
   ```bash
   git clone https://github.com/Salt73/Molena.git
   cd Molena
   ```
3. **Create and activate a virtual environment (recommended):**
   - **Windows:**
     ```bash
     python -m venv venv
     .\venv\Scripts\activate
     ```
   - **Mac/Linux:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

> 📌 **Note:**
> - Installing `pyaudio` might need `portaudio` on macOS/Linux (`brew install portaudio` or `sudo apt install python3-pyaudio`).
> - For spoken Arabic playback on Windows, install the **Arabic Speech Pack** under *Settings → Time & Language → Speech* so Molena can auto-select an Arabic voice!

---

## 🎬 How to Wake Molena

Open your terminal inside the project folder and run:

```bash
python molena.py
```

In the GUI:
- 🌍 Choose your language (**English** or **Arabic**).
- 🎙️ Click **Hear** and start speaking — watch the live status badge turn green!
- 🦜 Watch your timestamped words appear and listen as Molena repeats them aloud (or check **🔇 Mute Parrot** for silent transcription).
- ⏹️ Click **Stop** anytime to pause listening cleanly.
- 💾 Click **Export** to save your transcript to a file, or **🗑️ Delete Old** to clear `My_Words.txt` and the screen.

---

## 👩‍🔬 For Curious Techies

Want more? Add extra languages to `LANGUAGES` in `molena.py`, experiment with speech rates, or use Molena for language pronunciation practice, dictation, and accessibility!

> *“If Molena can hear it, Molena will repeat it. That’s the code of Molena!”*  
> — Definitely not a real parrot... but still wise.

---

<h3 align="center">🦜 Enjoy Listening with Molena!</h3>
<p align="center"><i>“Molena listens, Molena speaks, Molena remembers. Try it now!”</i></p>
<p align="center">Made with Python by Mohammed Sultan</p>
<p align="center">
  <img src="https://forthebadge.com/images/badges/built-with-love.svg" alt="Built with Love">
  <img src="https://forthebadge.com/images/badges/powered-by-coffee.svg" alt="Powered by Coffee">
</p>
<p align="center">
  <img src="./img2.jfif" alt="Molena Talking" width="250">
</p>
