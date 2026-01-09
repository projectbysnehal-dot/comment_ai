"""
Setup script to create .env file with API keys
Run this once to configure your environment
"""

import os

def setup_env():
    """Create .env file with API keys"""
    
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    
    # Check if .env already exists
    if os.path.exists(env_path):
        print(".env file already exists. Overwriting...")
    
    # API keys (provided by user)
    openrouter_key = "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"
    youtube_key = "AIzaSyCboJ7LIVxamnVhfl0eRLRkHWhzizn7mR8"
    
    # Create .env content
    env_content = f"""# OpenRouter API Configuration
# Get your API key from: https://openrouter.ai/keys
OPENROUTER_API_KEY={openrouter_key}

# YouTube API Configuration
# Get your API key from: https://console.cloud.google.com/apis/credentials
YOUTUBE_API_KEY={youtube_key}
"""
    
    # Write .env file
    try:
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write(env_content)
        print("[SUCCESS] .env file created successfully!")
        print(f"Location: {env_path}")
        print("\nAPI Keys configured:")
        print("   - OpenRouter API Key: OK")
        print("   - YouTube API Key: OK")
        print("\nYou can now run the backend with real analysis!")
    except Exception as e:
        print(f"[ERROR] Error creating .env file: {e}")
        print("\nPlease create .env file manually with:")
        print(f"OPENROUTER_API_KEY={openrouter_key}")
        print(f"YOUTUBE_API_KEY={youtube_key}")

if __name__ == "__main__":
    setup_env()

