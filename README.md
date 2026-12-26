 # Anki Japanese Sentence Audio Updater

[![Discord](https://img.shields.io/discord/754001738184392704?logo=discord&label=Discord)](https://characterdictionary.tokyo/discord)

This script connects to Anki via AnkiConnect, retrieves cards from a specified Japanese deck, and updates their audio fields using a locally hosted text-to-speech API (Kokoro).

## What it does

- Connects to Anki using AnkiConnect
- Finds all cards in the `deck:Default::Japanese::MiningNew` deck with note type `lapis`
- For each card:
  - Extracts the text from the `Sentence` field
  - Strips any HTML tags from the sentence (e.g., `<b>text</b>` becomes `text`)
  - Calls the local Kokoro API to generate an MP3 file of that sentence
  - Replaces the `SentenceAudio` field with the generated MP3 file
  - Stores the audio file in Anki's media collection

## Requirements

- Python 3.6+
- Anki with [AnkiConnect](https://git.sr.ht/~foosoft/anki-connect) addon installed
- Local [Kokoro FastAPI](https://github.com/remsky/Kokoro-FastAPI) server running
- Python packages:
  - `requests`
  - `openai`

## Installation

1. Make sure you have Anki installed with the AnkiConnect addon
2. Ensure the Kokoro FastAPI server is running at `http://localhost:8880`
3. Install the required Python packages:

```bash
pip install requests openai
```

Or install using the requirements.txt file:

```bash
pip install -r requirements.txt
```

## Testing Your Setup

Before running the main script, you can verify that your setup is working correctly using the included test scripts:

### Test AnkiConnect

Run the following command to test your AnkiConnect setup:

```bash
python test_anki_connect.py
```

This will:
- Verify that Anki is running with AnkiConnect
- Check if the specified deck exists
- Verify that the required note type and fields are available

### Test Kokoro API

Run the following command to test your Kokoro API setup:

```bash
python test_kokoro_api.py
```

This will:
- Attempt to connect to the Kokoro API
- Generate a test audio file with a sample Japanese sentence
- Verify that the API is working correctly

## Usage

1. Make sure Anki is running
2. Make sure the Kokoro FastAPI server is running
3. Run the script:

```bash
python anki_audio_updater.py
```

The script will:
- Find all cards matching the search criteria
- Generate audio files for each sentence
- Update the cards in Anki with the new audio
- Save the audio files in an `audio_files` directory (these are also stored in Anki's media collection)

### Command-line Arguments

The script supports several command-line arguments for customization:

```
usage: anki_audio_updater.py [-h] [--deck DECK] [--note-type NOTE_TYPE]
                            [--sentence-field SENTENCE_FIELD]
                            [--audio-field AUDIO_FIELD] [--voice VOICE]
                            [--random-voice] [--limit LIMIT] [--dry-run]
                            [--output-dir OUTPUT_DIR] [--query QUERY]
                            [--new]

options:
  -h, --help            show this help message and exit
  --deck DECK           Deck name (default: Default::Japanese::MiningNew)
  --note-type NOTE_TYPE
                        Note type (default: lapis)
  --sentence-field SENTENCE_FIELD
                        Field containing the sentence (default: Sentence)
  --audio-field AUDIO_FIELD
                        Field to update with audio (default: SentenceAudio)
  --voice VOICE         Voice to use for TTS (default: jf_nezumi)
  --random-voice        Randomly select a voice for each card from: jf_tebukuro, jf_nezumi, jf_alpha, jf_gongitsune
  --limit LIMIT         Limit the number of notes to process (default: all)
  --dry-run             Preview changes without modifying Anki
  --output-dir OUTPUT_DIR
                        Directory to save audio files (default: audio_files)
  --query QUERY         Custom search query (overrides deck and note-type)
  --new                 Only process cards that don't have audio yet
```

### Examples

Process a different deck:
```bash
python anki_audio_updater.py --deck "Default::Japanese::Core2k"
```

Use a different voice:
```bash
python anki_audio_updater.py --voice "another_voice"
```

Dry run to preview changes without modifying Anki:
```bash
python anki_audio_updater.py --dry-run
```

Process only 5 cards:
```bash
python anki_audio_updater.py --limit 5
```

Use a custom search query:
```bash
python anki_audio_updater.py --query "deck:Default::Japanese::MiningNew is:new"
```

Only process cards that don't have audio yet:
```bash
python anki_audio_updater.py --new
```

Use a random voice for each card:
```bash
python anki_audio_updater.py --random-voice
```

## Customization

You no longer need to modify the script directly. Use the command-line arguments described above to customize the behavior.

## Troubleshooting

- **AnkiConnect Error**: Make sure Anki is running and the AnkiConnect addon is installed
- **API Connection Error**: Ensure the Kokoro FastAPI server is running at `http://localhost:8880`
- **No Cards Found**: Verify that your deck name and note type are correct in the search query
- **Permission Issues**: Make sure you have write permissions for the directory where the script is running
- **HTML in Sentences**: The script automatically strips HTML tags from sentences (e.g., `<b>text</b>` becomes `text`) before generating audio