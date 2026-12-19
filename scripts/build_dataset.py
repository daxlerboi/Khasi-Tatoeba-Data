import csv
import json
import unicodedata
from pathlib import Path

RAW = Path.home() / "Khasi-Tatoeba-Research" / "raw"
OUTPUT = Path("data/tatoeba_kha_eng.jsonl")

def read_sentences(path, wanted=None):
    results = {}

    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="\t")

        for row in reader:
            if len(row) < 4:
                continue

            sentence_id = row[0].strip()

            if wanted is not None and sentence_id not in wanted:
                continue

            text = unicodedata.normalize("NFC", row[2]).strip()
            username = row[3].strip()

            if text:
                results[sentence_id] = {
                    "text": text,
                    "contributor": username
                }

    return results


def main():
    print("Reading Tatoeba translation links...")

    links = []
    wanted_kha = set()
    wanted_eng = set()

    with open(RAW / "links.tsv", "r", encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="\t"):
            if len(row) < 2:
                continue

            kha_id, eng_id = row[0].strip(), row[1].strip()

            if kha_id.isdigit() and eng_id.isdigit():
                links.append((kha_id, eng_id))
                wanted_kha.add(kha_id)
                wanted_eng.add(eng_id)

    print("Translation links:", len(links))
    print("Loading Khasi sentences...")

    kha = read_sentences(RAW / "kha.tsv", wanted_kha)

    print("Khasi sentences matched:", len(kha))
    print("Scanning English detailed export...")

    eng = read_sentences(RAW / "eng_detailed.tsv", wanted_eng)

    print("English sentences matched:", len(eng))

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    seen = set()
    written = 0
    missing_kha = 0
    missing_eng = 0
    duplicates = 0

    with open(OUTPUT, "w", encoding="utf-8") as out:
        for kha_id, eng_id in links:
            if kha_id not in kha:
                missing_kha += 1
                continue

            if eng_id not in eng:
                missing_eng += 1
                continue

            khasi_text = kha[kha_id]["text"]
            english_text = eng[eng_id]["text"]

            pair = (khasi_text, english_text)

            if pair in seen:
                duplicates += 1
                continue

            seen.add(pair)
            written += 1

            record = {
                "id": f"KHEN_{written:06d}",
                "khasi": khasi_text,
                "english": english_text,
                "domain": "general",
                "variety": "other",
                "source_id": "SRC_TATOEBA_0001",
                "source_type": "external_dataset",
                "translator_id": None,
                "reviewer_id": None,
                "translation_method": "tatoeba_community_translation",
                "verification_status": "pending",
                "license": "CC BY 2.0 FR",
                "khasi_tatoeba_id": kha_id,
                "english_tatoeba_id": eng_id,
                "khasi_contributor": kha[kha_id]["contributor"],
                "english_contributor": eng[eng_id]["contributor"],
                "source_urls": [
                    f"https://tatoeba.org/en/sentences/show/{kha_id}",
                    f"https://tatoeba.org/en/sentences/show/{eng_id}"
                ],
                "notes": "Tatoeba community-contributed translation pair. Pending human review."
            }

            out.write(json.dumps(record, ensure_ascii=False) + "\n")

    print("\nDATASET GENERATION COMPLETE")
    print("---------------------------")
    print("Pairs written:", written)
    print("Missing Khasi IDs:", missing_kha)
    print("Missing English IDs:", missing_eng)
    print("Duplicate pairs skipped:", duplicates)
    print("Output:", OUTPUT)
    print("File size: {:.2f} MB".format(OUTPUT.stat().st_size / (1024 * 1024)))


if __name__ == "__main__":
    main()
