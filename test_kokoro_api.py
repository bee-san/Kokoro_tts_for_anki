#!/usr/bin/env python3
"""
Test script for the Kokoro API connection.
This script attempts to generate a sample audio file using the Kokoro API
to verify that the API is working correctly.
"""

from openai import OpenAI
import sys
import random

# Available voices for random selection
AVAILABLE_VOICES = ["jf_tebukuro", "jf_nezumi", "jf_alpha", "jf_gongitsune"]

# Test Japanese sentence
TEST_SENTENCE = "こんにちは、元気ですか？"

def main():
    print("Testing connection to Kokoro API...")
    
    try:
        # Initialize the OpenAI client with the local API
        client = OpenAI(
            base_url="http://localhost:8880/v1", 
            api_key="not-needed"
        )
        # Test file path
        output_path = "test_audio.mp3"
        
        print(f"Generating test audio for: {TEST_SENTENCE}")
        
        # Select a random voice
        selected_voice = random.choice(AVAILABLE_VOICES)
        print(f"Using voice: {selected_voice}")
        
        # Try to generate audio
        with client.audio.speech.with_streaming_response.create(
            model="kokoro",
            voice=selected_voice,
            input=TEST_SENTENCE
        ) as response:
            response.stream_to_file(output_path)
        
        print(f"Success! Test audio file generated at: {output_path}")
        print("The Kokoro API is working correctly.")
        return True
        
    except Exception as e:
        print(f"Error: Failed to connect to the Kokoro API: {e}")
        print("\nPossible solutions:")
        print("1. Make sure the Kokoro FastAPI server is running at http://localhost:8880")
        print("2. Check if the API endpoint or parameters have changed")
        print("3. Verify network connectivity to the local server")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)