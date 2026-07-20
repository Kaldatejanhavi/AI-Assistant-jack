import importlib
import importlib.util
import os
import re
import subprocess
import sys
import webbrowser
from urllib.parse import quote

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import music_library

try:
    from client import ask_ai
except Exception:
    ask_ai = None

try:
    sr = importlib.import_module("speech_recognition")
except ImportError:
    sr = None

try:
    pyttsx3 = importlib.import_module("pyttsx3")
except ImportError:
    pyttsx3 = None


recognizer = sr.Recognizer() if sr else None
pyaudio_available = importlib.util.find_spec("pyaudio") is not None

engine = None
tts_available = False

APP_LAUNCHERS = {
    "vscode": "code",
    "visual studio code": "code",
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "chrome": "chrome.exe",
    "edge": "msedge.exe",
    "spotify": "spotify",
    "terminal": "wt.exe",
    "cmd": "cmd.exe",
    "settings": "ms-settings:",
}


def show_transcript(speaker, text):
    if text:
        print(f"{speaker.upper():<6} | {text}")


if pyttsx3:
    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", 150)
        engine.setProperty("volume", 1.0)
        tts_available = True
    except Exception as exc:
        print(f"[WARNING] TTS failed: {exc}")


def speak(text):
    if not text:
        return False

    show_transcript("JACK", text)
    sys.stdout.flush()

    if tts_available and engine:
        try:
            engine.say(text)
            engine.runAndWait()
            return True
        except Exception as exc:
            print(f"[WARNING] Voice output failed: {exc}")

    return False


def normalize_command(text):
    if not text:
        return ""

    text = text.lower().strip()
    text = re.sub(r"^hey\s+jack\s*", "", text)

    replacements = {
        "playy": "play sathiyaa",
        "playyy": "play Bairan",
        "openyoutube": "open youtube",
        "opengoogle": "open google",
        "openfacebook": "open facebook",
        "openwhatsapp": "open whatsapp",
        "please ": "",
        "please": "",
    }

    for wrong, right in replacements.items():
        text = text.replace(wrong, right)

    for ch in ['"', "'", ".", ",", "?", "!"]:
        text = text.replace(ch, "")

    return " ".join(text.split())


def is_wake_word_command(text):
    if not text:
        return False

    cleaned = re.sub(r"[^a-z0-9\s]", "", text.lower().strip())
    return bool(re.match(r"^hey\s+jack(?:\s|$)", cleaned))


def listen_for_command(timeout=8, phrase_time_limit=6, fallback_on_error=True, return_raw=False):
    if recognizer is None or sr is None or not pyaudio_available:
        print("[TEXT MODE] Microphone support is not available.")
        if fallback_on_error:
            typed_text = input("Type your command: ").strip()
            show_transcript("YOU", typed_text)
            command = normalize_command(typed_text)
            return (typed_text, command) if return_raw else command
        return (None, None) if return_raw else None

    try:
        with sr.Microphone() as source:
            recognizer.dynamic_energy_threshold = True
            recognizer.pause_threshold = 0.7
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("[LISTENING] Speak now...")
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)

        recognized_text = recognizer.recognize_google(audio, language="en-US")
        command = normalize_command(recognized_text)

        show_transcript("YOU", recognized_text)
        print(f"[TEXT] {command or '(wake word only)'}")

        return (recognized_text, command) if return_raw else command

    except sr.WaitTimeoutError:
        print("[INFO] No speech detected.")
    except sr.UnknownValueError:
        speak("Sorry, I could not understand your voice.")
    except sr.RequestError:
        speak("Speech recognition service is unavailable.")
    except OSError:
        speak("Microphone is not available.")
    except Exception as exc:
        print(f"[VOICE ERROR] {exc}")
        speak("An error occurred while listening.")

    if fallback_on_error:
        typed_text = input("Type your command: ").strip()
        show_transcript("YOU", typed_text)
        command = normalize_command(typed_text)
        return (typed_text, command) if return_raw else command

    return (None, None) if return_raw else None


def ai_process(command):
    if not command:
        return None

    if ask_ai is None:
        return "AI client is not ready. Please check client.py."

    try:
        return ask_ai(command)
    except Exception as exc:
        return f"AI error: {exc}"


def find_song_link(song_name):
    if not song_name:
        return None

    normalized = song_name.strip().lower()

    for key, value in music_library.music.items():
        if key.lower() == normalized:
            return value

    for key, value in music_library.music.items():
        if normalized in key.lower():
            return value

    return None


def extract_play_target(command):
    target = command.split("play", 1)[1].strip()
    target = re.sub(r"^(the|a|an)\s+", "", target)
    target = re.sub(r"\b(song|songs|music)\b", "", target).strip()
    return target or "music"


def open_app(app_name):
    target = APP_LAUNCHERS.get(app_name)

    try:
        if target:
            subprocess.Popen(target, shell=True)
            return True

        subprocess.Popen(app_name, shell=True)
        return True
    except Exception as exc:
        print(f"[APP ERROR] {exc}")
        return False


def process_command(command):
    command = normalize_command(command)

    if not command:
        speak("I did not hear a command.")
        return False

    if command in ("exit", "quit", "stop", "close", "shutdown"):
        speak("Goodbye.")
        raise SystemExit

    if command == "help" or "help" in command:
        speak("You can say open YouTube, open Google, play music, ask a question, or say exit.")
        return True

    site_map = {
        "google": "https://google.com",
        "facebook": "https://facebook.com",
        "whatsapp": "https://web.whatsapp.com",
        "youtube": "https://youtube.com",
        "linkedin": "https://linkedin.com",
        "github": "https://github.com",
        "instagram": "https://instagram.com",
        "twitter": "https://twitter.com",
    }

    if command.startswith(("open ", "launch ", "start ", "go to ", "visit ")):
        target = command.split(" ", 1)[1].replace("the ", "").strip()

        if target in site_map:
            webbrowser.open(site_map[target])
            speak(f"Opening {target}.")
            return True

        if target in ("browser", "web"):
            webbrowser.open("https://google.com")
            speak("Opening browser.")
            return True

        if open_app(target):
            speak(f"Opening {target}.")
            return True

    for site_name, site_url in site_map.items():
        if site_name in command:
            webbrowser.open(site_url)
            speak(f"Opening {site_name}.")
            return True

    if "play" in command or "music" in command:
        song = "music"

        if "play" in command:
            song = extract_play_target(command)

        if song == "music":
            first_song = next(iter(music_library.music.keys()), None)
            if first_song:
                webbrowser.open(music_library.music[first_song])
                speak(f"Playing {first_song}.")
                return True

        link = find_song_link(song)
        if link:
            webbrowser.open(link)
            speak(f"Playing {song}.")
            return True

        webbrowser.open(f"https://www.youtube.com/results?search_query={quote(song)}")
        speak(f"Searching for {song} on YouTube.")
        return True

    response = ai_process(command)
    if response:
        speak(response)
        return True

    speak("I did not understand that command.")
    return False


def main():
    print("=" * 60)
    print("JACK INITIALIZING...")
    print("=" * 60)

    speak("Jack initializing.")
    speak("Say Hey Jack to wake me up.")

    print("\nVoice transcript:")
    print(f"{'YOU':<6} | Your spoken words appear here as text")
    print(f"{'JACK':<6} | Jack speaks and also prints replies here")
    print("=" * 60)

    if sr is None:
        print("[WARNING] Install SpeechRecognition: python -m pip install SpeechRecognition")
    if not pyaudio_available:
        print("[WARNING] Install PyAudio: python -m pip install pyaudio")
    if pyttsx3 is None:
        print("[WARNING] Install pyttsx3: python -m pip install pyttsx3")

    while True:
        try:
            print("\n[WAITING] Say: Hey Jack")
            raw_wake_text, wake_command = listen_for_command(
                timeout=10,
                phrase_time_limit=7,
                fallback_on_error=not pyaudio_available,
                return_raw=True,
            )

            if not raw_wake_text and not wake_command:
                continue

            if not is_wake_word_command(raw_wake_text or ""):
                print("[IGNORED] Wake word not detected.")
                continue

            speak("Wake word detected.")

            actual_command = wake_command

            if not actual_command:
                speak("How can I help you?")
                actual_command = listen_for_command(
                    timeout=10,
                    phrase_time_limit=8,
                    fallback_on_error=True,
                )

            if actual_command:
                print(f"[COMMAND] {actual_command}")
                process_command(actual_command)

        except KeyboardInterrupt:
            speak("Goodbye.")
            break
        except SystemExit:
            break
        except Exception as exc:
            print(f"[ERROR] {exc}")
            speak("Something went wrong.")

    print("[EXIT] Jack shutting down.")


if __name__ == "__main__":
    main()