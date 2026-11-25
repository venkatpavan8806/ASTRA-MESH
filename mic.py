import speech_recognition as sr

r = sr.Recognizer()

with sr.Microphone(device_index=17) as source:
    print(" Speak now...")
    audio = r.listen(source)

print("Recognizing...")

try:
    print(" You said:", r.recognize_google(audio))
except Exception as e:
    print(" Error:", e)
