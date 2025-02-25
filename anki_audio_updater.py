#!/usr/bin/env python3
"""
Anki Japanese Sentence Audio Updater

This script connects to Anki via AnkiConnect, retrieves cards from a specified Japanese deck,
and updates their audio fields using a locally hosted text-to-speech API (Kokoro).
"""

import json
import os
import requests
import re
import time
import argparse
import sys
import base64
import random
from openai import OpenAI
from html import unescape

# Available voices for random selection
AVAILABLE_VOICES = ["jf_tebukuro", "jf_nezumi", "jf_alpha", "jf_gongitsune"]

# Default configuration
DEFAULT_DECK = "Default::Japanese::MiningNew"
DEFAULT_NOTE_TYPE = "lapis"
DEFAULT_SENTENCE_FIELD = "Sentence"
DEFAULT_AUDIO_FIELD = "SentenceAudio"
DEFAULT_VOICE = "jf_nezumi"

# AnkiConnect configuration
ANKI_CONNECT_URL = "http://localhost:8765"

# OpenAI client configuration for the local API
client = OpenAI(
    base_url="http://localhost:8880/v1", 
    api_key="not-needed"
)

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Update Anki cards with generated audio from Kokoro API.")
    parser.add_argument("--deck", type=str, default=DEFAULT_DECK,
                        help=f"Deck name (default: {DEFAULT_DECK})")
    parser.add_argument("--note-type", type=str, default=DEFAULT_NOTE_TYPE,
                        help=f"Note type (default: {DEFAULT_NOTE_TYPE})")
    parser.add_argument("--sentence-field", type=str, default=DEFAULT_SENTENCE_FIELD,
                        help=f"Field containing the sentence (default: {DEFAULT_SENTENCE_FIELD})")
    parser.add_argument("--audio-field", type=str, default=DEFAULT_AUDIO_FIELD,
                        help=f"Field to update with audio (default: {DEFAULT_AUDIO_FIELD})")
    parser.add_argument("--voice", type=str, default=DEFAULT_VOICE,
                        help=f"Voice to use for TTS (default: {DEFAULT_VOICE})")
    parser.add_argument("--random-voice", action="store_true",
                        help=f"Randomly select a voice for each card from: {', '.join(AVAILABLE_VOICES)}")
    parser.add_argument("--limit", type=int, default=None,
                        help="Limit the number of notes to process (default: all)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview changes without modifying Anki")
    parser.add_argument("--output-dir", type=str, default="audio_files",
                        help="Directory to save audio files (default: audio_files)")
    parser.add_argument("--query", type=str, default=None,
                        help="Custom search query (overrides deck and note-type)")
    parser.add_argument("--new", action="store_true",
                        help="Only process cards that don't have audio yet")
    return parser.parse_args()

def anki_request(action, **params):
    """Send a request to AnkiConnect."""
    payload = {"action": action, "version": 6, "params": params}
    try:
        response = requests.post(ANKI_CONNECT_URL, json=payload)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error connecting to AnkiConnect: {e}")
        sys.exit(1)

def strip_html_tags(text):
    """Remove HTML tags from text."""
    # Remove HTML tags
    clean_text = re.sub(r'<[^>]+>', '', text)
    # Unescape HTML entities (like &amp;, &lt;, etc.)
    clean_text = unescape(clean_text)
    return clean_text

def sanitize_filename(text):
    """Sanitize the text to be used as a filename."""
    # First strip HTML tags
    text = strip_html_tags(text)
    # Replace characters that are not allowed in filenames
    sanitized = re.sub(r'[\\/*?:"<>|]', "_", text)
    # Limit the length to avoid excessively long filenames
    return sanitized[:100]

def generate_audio(sentence, output_path, voice):
    """Generate audio for the given sentence using the local API."""
    try:
        with client.audio.speech.with_streaming_response.create(
            model="kokoro",
            voice=voice,
            input=sentence
        ) as response:
            response.stream_to_file(output_path)
        return True
    except Exception as e:
        print(f"Error generating audio for '{sentence}': {e}")
        return False

def update_card_audio(note_id, audio_field, audio_filename, dry_run=False):
    """Update the audio field of the card with the generated audio."""
    if dry_run:
        print(f"[DRY RUN] Would update note {note_id} with audio file {os.path.basename(audio_filename)}")
        return {"result": None}
    
    # Get the full path to the audio file
    audio_path = os.path.abspath(audio_filename)
    
    # Create the Anki sound tag
    sound_tag = f"[sound:{os.path.basename(audio_filename)}]"
    
    # Update the audio field
    result = anki_request(
        "updateNoteFields",
        note={
            "id": note_id,
            "fields": {
                audio_field: sound_tag
            }
        }
    )
    
    # Add the media file to Anki
    with open(audio_path, "rb") as audio_file:
        audio_data = audio_file.read()
        
    result = anki_request(
        "storeMediaFile",
        filename=os.path.basename(audio_filename),
        data=base64.b64encode(audio_data).decode("utf-8")
    )
    
    return result

def main():
    # Parse command line arguments
    args = parse_arguments()
    
    # Build the search query if not provided
    if args.query is None:
        search_query = f"deck:{args.deck} note:{args.note_type}"
        
        # Add condition for cards without audio if --new flag is used
        if args.new:
            # This will find cards where the audio field is empty
            search_query += f' "{args.audio_field}:""" -"{args.audio_field}:sound:"'
            print("Looking for cards without existing audio...")
    else:
        search_query = args.query
    
    try:
        # Check if AnkiConnect is available
        try:
            version_response = anki_request("version")
            print(f"Connected to AnkiConnect successfully (version: {version_response.get('result')}).")
        except requests.exceptions.RequestException:
            print("Error: Could not connect to AnkiConnect. Make sure Anki is running with AnkiConnect addon installed.")
            return

        # Find cards matching the search query
        print(f"Searching for cards with query: {search_query}")
        note_ids_response = anki_request("findNotes", query=search_query)
        note_ids = note_ids_response.get("result", [])

        if not note_ids:
            print("No cards found for the given query.")
            return

        # Apply limit if specified
        if args.limit is not None and args.limit > 0:
            note_ids = note_ids[:args.limit]
            print(f"Limiting to {args.limit} notes.")

        print(f"Found {len(note_ids)} notes. {'Preview mode (no changes will be made).' if args.dry_run else 'Processing...'}")

        # Create a directory for audio files if it doesn't exist
        os.makedirs(args.output_dir, exist_ok=True)

        # Process each note
        success_count = 0
        error_count = 0
        skip_count = 0
        
        for i, note_id in enumerate(note_ids):
            try:
                # Get note info
                note_info_response = anki_request("notesInfo", notes=[note_id])
                note_info = note_info_response.get("result", [])[0]
                
                # Get the sentence field and clean it
                sentence_raw = note_info.get("fields", {}).get(args.sentence_field, {}).get("value", "").strip()
                
                if not sentence_raw:
                    print(f"Note {note_id} has no {args.sentence_field} field or it's empty. Skipping.")
                    skip_count += 1
                    continue
                
                # Strip HTML tags from the sentence
                sentence = strip_html_tags(sentence_raw)
                
                # Check if the sentence is in Japanese (basic check)
                if not any(ord(c) > 0x3000 for c in sentence):
                    print(f"Warning: Sentence may not be Japanese: {sentence[:50]}...")
                
                print(f"Processing note {i+1}/{len(note_ids)}: {sentence[:50]}{'...' if len(sentence) > 50 else ''}")
                
                # If the sentence was changed by stripping HTML, log it
                if sentence != sentence_raw:
                    print(f"  HTML tags removed from sentence")
                
                # Generate a filename for the audio file
                sanitized_sentence = sanitize_filename(sentence)
                audio_filename = f"{args.output_dir}/kokoro_{sanitized_sentence}.mp3"
                
                # Select voice (random or specified)
                if args.random_voice:
                    selected_voice = random.choice(AVAILABLE_VOICES)
                    print(f"  Using random voice: {selected_voice}")
                else:
                    selected_voice = args.voice
                
                # Generate audio (skip in dry run mode if file already exists)
                if args.dry_run and os.path.exists(audio_filename):
                    print(f"[DRY RUN] Audio file already exists: {audio_filename}")
                    audio_generated = True
                else:
                    audio_generated = generate_audio(sentence, audio_filename, selected_voice)
                
                if audio_generated:
                    if not args.dry_run:
                        print(f"Audio generated successfully: {audio_filename}")
                    
                    # Update the card
                    update_result = update_card_audio(note_id, args.audio_field, audio_filename, args.dry_run)
                    if update_result.get("error"):
                        print(f"Error updating note {note_id}: {update_result.get('error')}")
                        error_count += 1
                    else:
                        if not args.dry_run:
                            print(f"Note {note_id} updated successfully.")
                        success_count += 1
                else:
                    error_count += 1
                
                # Add a small delay to avoid overwhelming the API
                if not args.dry_run and i < len(note_ids) - 1:
                    time.sleep(0.5)
                    
            except Exception as e:
                print(f"Error processing note {note_id}: {e}")
                error_count += 1
        
        # Print summary
        print("\nSummary:")
        print(f"Total notes found: {len(note_ids)}")
        if args.new:
            print(f"Total notes without existing audio: {len(note_ids)}")
        if args.random_voice:
            print(f"Used random voice selection from: {', '.join(AVAILABLE_VOICES)}")
        else:
            print(f"Used voice: {args.voice}")
        print(f"Successfully processed: {success_count}")
        print(f"Errors: {error_count}")
        print(f"Skipped (empty sentence): {skip_count}")
        
        if args.dry_run:
            print("\nThis was a dry run. No changes were made to Anki.")
        else:
            print("\nAll notes processed. Audio files saved to the Anki media collection.")
        
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()