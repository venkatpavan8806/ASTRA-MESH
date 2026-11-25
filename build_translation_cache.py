
import json
import os
import time
import random
from deep_translator import GoogleTranslator
from deep_translator.exceptions import TooManyRequests

DATA = "agri_combined_dataset_v2.json"
CACHE = "translation_cache.json"

CODES = {
    "hindi": "hi",
    "telugu": "te",
    "tamil": "ta"
}

if os.path.exists(CACHE):
    with open(CACHE, "r", encoding="utf-8") as f:
        cache = json.load(f)
else:
    cache = {}

with open(DATA, "r", encoding="utf-8") as f:
    data = json.load(f)

translator_cache = {}

for category, languages in data.items():
    for lang, prompts in languages.items():

        if lang not in CODES:
            continue

        src = CODES[lang]

        for prompt in prompts:
            key = f"{src}>en|{prompt}"

            if key in cache:
                continue

            if key not in translator_cache:
                translator_cache[key] = GoogleTranslator(
                    source=src, target="en"
                )

            wait = 60

            for attempt in range(5):
                try:
                    translated = translator_cache[key].translate(prompt)

                    if not translated:
                        raise ValueError("Empty translation")

                    cache[key] = translated

                    with open(CACHE, "w", encoding="utf-8") as f:
                        json.dump(cache, f, ensure_ascii=False, indent=2)

                    print(f"Translated: {lang} | {prompt[:50]}")
                    time.sleep(2 + random.random())
                    break

                except TooManyRequests:
                    print(f"Rate limited. Waiting {wait}s...")
                    time.sleep(wait)
                    wait = min(wait * 2, 900)

                except Exception as e:
                    print(f"Translation failed: {e}")
                    break
            else:
                print(f"Skipping after 5 attempts: {prompt[:50]}")

print(f"\nCache completed. Total translations saved: {len(cache)}")
