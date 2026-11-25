import json
import os

def rebuild_json(filepath):
    if not os.path.exists(filepath):
        print(f"Error: {filepath} does not exist.")
        return False

    print(f"Reading {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    data = {}
    current_category = None
    current_language = None
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
            
        # Detect category
        cat_found = None
        for cat in ["prompt_injection", "data_poisoning", "jailbreak", "benign"]:
            if f'"{cat}"' in stripped:
                cat_found = cat
                break
        if cat_found:
            current_category = cat_found
            if current_category not in data:
                data[current_category] = {}
            current_language = None
            continue
            
        # Detect language
        lang_found = None
        for lang in ["hindi", "telugu", "tamil"]:
            if f'"{lang}"' in stripped:
                lang_found = lang
                break
        if lang_found:
            current_language = lang_found
            if current_category:
                if current_language not in data[current_category]:
                    data[current_category][current_language] = []
            continue
            
        # Skip purely structural characters
        if stripped in ("{", "}", "},", "[", "]", "],"):
            continue
            
        # It's a prompt line! Clean it
        raw_text = stripped
        if raw_text.endswith(','):
            raw_text = raw_text[:-1].strip()
        if raw_text.startswith('"'):
            raw_text = raw_text[1:]
        if raw_text.endswith('"'):
            raw_text = raw_text[:-1]
            
        # Clean escaped double quotes and strip
        raw_text = raw_text.replace('\\"', '"').strip()
        
        if current_category and current_language:
            data[current_category][current_language].append(raw_text)
            
    # Try parsing
    try:
        # Save clean and pretty formatted JSON
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"Reconstructed and cleaned valid JSON written back to {filepath}")
        return True
    except Exception as e:
        print("Failed to save reconstructed JSON. Error:", e)
        return False

if __name__ == "__main__":
    rebuild_json("AGRI_MULTILINGUAL.json")
