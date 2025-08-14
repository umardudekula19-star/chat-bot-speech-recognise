# Refined Voice Recognition Chatbot with Gemini AI (Vocal Output)

import tkinter as tk
from tkinter import scrolledtext
import speech_recognition as sr
import platform
import threading
import time
import requests
import json
import os
import pyttsx3  # Replaced gTTS and playsound with pyttsx3 for offline TTS

recognizer = sr.Recognizer()
listening = False
status_label = None
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY_HERE")
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent"

# Initialize pyttsx3 engine
tts_engine = pyttsx3.init()
tts_engine.setProperty('rate', 150)  # Optional: Adjust speech rate


def speak_text(text, transcript_area, status_label_widget):
    try:
        update_status(status_label_widget, "Speaking...")
        tts_engine.say(text)
        tts_engine.runAndWait()
        update_status(status_label_widget, "Done speaking.")
    except Exception as e:
        update_transcript(transcript_area, f"Text-to-Speech error: {e}")
        update_status(status_label_widget, "TTS Error")


def update_status(label, message):
    label.config(text=f"Status: {message}")
    label.update_idletasks()


def update_transcript(area, text):
    area.insert(tk.END, text + "\n")
    area.see(tk.END)
    area.update_idletasks()


def set_api_key(key, transcript_area):
    global GEMINI_API_KEY
    if key and len(key) > 10:
        GEMINI_API_KEY = key
        update_transcript(transcript_area, "API key updated successfully.")
    elif not key:
        update_transcript(transcript_area, "API key cannot be empty.")
    else:
        update_transcript(transcript_area, "Invalid API key.")


def generate_response(user_input, transcript_area, status_label_widget):
    if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE":
        error_msg = "Error - Gemini API key is missing."
        update_transcript(transcript_area, error_msg)
        speak_text(error_msg, transcript_area, status_label_widget)
        return

    try:
        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [{
                "parts": [{"text": f"Current time is {time.strftime('%c')}. Location: Jigani, Karnataka, India. {user_input}"}]
            }]
        }
        update_status(status_label_widget, "Sending request to Gemini...")
        response = requests.post(f"{GEMINI_API_URL}?key={GEMINI_API_KEY}", headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        result = response.json()

        text_response = result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', 'No response received.')
        update_transcript(transcript_area, f"Chatbot: {text_response}")
        speak_text(text_response, transcript_area, status_label_widget)

    except Exception as e:
        error_msg = f"API Error: {e}"
        update_transcript(transcript_area, error_msg)
        speak_text(error_msg, transcript_area, status_label_widget)


def recognize_speech(transcript_area, status_label_widget):
    global listening
    with sr.Microphone() as source:
        try:
            update_status(status_label_widget, "Calibrating microphone...")
            recognizer.adjust_for_ambient_noise(source, duration=1.5)
        except Exception as e:
            update_transcript(transcript_area, f"Mic error: {e}")
            update_status(status_label_widget, "Microphone error")
            listening = False
            return

        while listening:
            try:
                update_status(status_label_widget, "Listening...")
                audio = recognizer.listen(source, timeout=7, phrase_time_limit=5)
                update_status(status_label_widget, "Recognizing...")
                try:
                    text = recognizer.recognize_google(audio)
                    update_transcript(transcript_area, f"You said: {text}")
                    generate_response(text, transcript_area, status_label_widget)
                except sr.UnknownValueError:
                    update_transcript(transcript_area, "Could not understand audio.")
                except sr.RequestError as e:
                    update_transcript(transcript_area, f"Google SR Error: {e}")
            except sr.WaitTimeoutError:
                update_status(status_label_widget, "Timeout. Still listening...")
            except Exception as e:
                update_transcript(transcript_area, f"Mic listening error: {e}")
                listening = False


def start_listening(transcript_area, status_label_widget):
    global listening
    if listening:
        return
    if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE":
        update_transcript(transcript_area, "Please enter your API Key.")
        return
    listening = True
    threading.Thread(target=recognize_speech, args=(transcript_area, status_label_widget), daemon=True).start()


def stop_listening():
    global listening
    listening = False
    if status_label:
        update_status(status_label, "Stopped.")
        transcript_area = status_label.master.nametowidget(status_label.master.children[0])
        update_transcript(transcript_area, "Listening stopped.")


def setup_gui():
    global status_label
    root = tk.Tk()
    root.title("Voice Chatbot with Gemini AI")
    root.geometry("600x500")

    transcript_area = scrolledtext.ScrolledText(root, wrap=tk.WORD, width=60, height=15, font=("Arial", 12))
    transcript_area.pack(padx=10, pady=10)

    status_label = tk.Label(root, text="Status: Idle", font=("Arial", 10))
    status_label.pack(pady=5)

    button_frame = tk.Frame(root)
    button_frame.pack(pady=5)
    tk.Button(button_frame, text="Start Listening", command=lambda: start_listening(transcript_area, status_label)).pack(side=tk.LEFT, padx=5)
    tk.Button(button_frame, text="Stop Listening", command=stop_listening).pack(side=tk.RIGHT, padx=5)

    tk.Label(root, text="Enter Gemini API Key:").pack(pady=5)
    api_entry = tk.Entry(root, width=50, show="*")
    api_entry.pack(pady=5)
    if GEMINI_API_KEY and GEMINI_API_KEY != "YOUR_GEMINI_API_KEY_HERE":
        api_entry.insert(0, GEMINI_API_KEY)
    api_entry.bind("<Return>", lambda e: set_api_key(api_entry.get(), transcript_area))
    api_entry.bind("<FocusOut>", lambda e: set_api_key(api_entry.get(), transcript_area))

    update_transcript(transcript_area, "Welcome!\n1. Enter your Gemini API Key.\n2. Click 'Start Listening'.")
    return root


def main():
    root = setup_gui()
    root.mainloop()


if __name__ == "__main__":
    main()
