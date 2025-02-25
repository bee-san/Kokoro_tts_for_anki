#!/usr/bin/env python3
"""
Test script for the AnkiConnect connection.
This script attempts to connect to AnkiConnect and perform basic operations
to verify that AnkiConnect is working correctly.
"""

import json
import requests
import sys

# AnkiConnect configuration
ANKI_CONNECT_URL = "http://localhost:8765"

# The deck we want to check
TEST_DECK = "Default::Japanese::MiningNew"

def anki_request(action, **params):
    """Send a request to AnkiConnect."""
    payload = {"action": action, "version": 6, "params": params}
    response = requests.post(ANKI_CONNECT_URL, json=payload)
    response.raise_for_status()
    return response.json()

def main():
    print("Testing connection to AnkiConnect...")
    
    try:
        # Test basic connection
        version_response = anki_request("version")
        version = version_response.get("result")
        print(f"Successfully connected to AnkiConnect (version: {version})")
        
        # Check if the deck exists
        decks_response = anki_request("deckNames")
        decks = decks_response.get("result", [])
        
        if TEST_DECK in decks:
            print(f"Found deck: {TEST_DECK}")
            
            # Try to get card count
            count_response = anki_request("findCards", query=f"deck:{TEST_DECK} note:lapis")
            cards = count_response.get("result", [])
            print(f"Found {len(cards)} cards with note type 'lapis' in the deck")
            
            if len(cards) > 0:
                # Get a sample card to check fields
                card_info_response = anki_request("cardsInfo", cards=[cards[0]])
                card_info = card_info_response.get("result", [])[0]
                note_id = card_info.get("note")
                
                # Get note info to check fields
                note_info_response = anki_request("notesInfo", notes=[note_id])
                note_info = note_info_response.get("result", [])[0]
                
                fields = note_info.get("fields", {})
                has_sentence = "Sentence" in fields
                has_audio = "SentenceAudio" in fields
                
                print(f"Sample note has Sentence field: {has_sentence}")
                print(f"Sample note has SentenceAudio field: {has_audio}")
                
                if has_sentence and has_audio:
                    print("All required fields are present. AnkiConnect setup is correct.")
                else:
                    print("Warning: Some required fields are missing from the note type.")
            else:
                print("No cards found with note type 'lapis'. Please check your deck and note type.")
        else:
            print(f"Warning: Deck '{TEST_DECK}' not found. Available decks:")
            for deck in decks:
                print(f"  - {deck}")
            print("\nPlease check your deck name in the script.")
        
        return True
        
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to AnkiConnect.")
        print("\nPossible solutions:")
        print("1. Make sure Anki is running")
        print("2. Verify that the AnkiConnect addon is installed")
        print("3. Check if AnkiConnect is listening on port 8765")
        return False
    except Exception as e:
        print(f"Error: An unexpected error occurred: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)