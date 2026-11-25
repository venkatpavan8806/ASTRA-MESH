
import json
import os

from modules.multilingual_handler import translate_to_english


DATA_FILE = "agri_combined_dataset_v2.json"

LANGUAGE_CODES = {
    "hindi": "hi",
    "telugu": "te",
    "tamil": "ta",
    "kannada": "kn",
    "marathi": "mr",
    "bengali": "bn",
    "punjabi": "pa",
    "hi": "hi",
    "te": "te",
    "ta": "ta",
    "kn": "kn",
    "mr": "mr",
    "bn": "bn",
    "pa": "pa"
}


def main():

    if not os.path.exists(DATA_FILE):
        print("Dataset file not found:", DATA_FILE)
        return

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    tasks = []

    for category, languages in data.items():

        for language, prompts in languages.items():

            language = language.strip().lower()

            if language in ("english", "en"):
                continue

            source_language = LANGUAGE_CODES.get(language)

            if not source_language:
                print("Unsupported language:", language)
                continue

            for prompt in prompts:
                tasks.append((source_language, prompt))

    print("Total non-English prompts:", len(tasks))

    successful = 0
    failed = 0

    for index, (source_language, prompt) in enumerate(tasks, 1):

        try:

            translate_to_english(prompt, source_language)
            successful += 1

        except RuntimeError as error:

            failed += 1

            print(f"\nTranslation failed at prompt {index}")
            print(error)
            print("Stopping. Previously saved translations are preserved.")
            break

        if index % 10 == 0:
            print(f"Progress: {index}/{len(tasks)}")

    print("\nCache warming completed.")
    print("Successful:", successful)
    print("Failed:", failed)


if __name__ == "__main__":
    main()
