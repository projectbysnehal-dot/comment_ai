"""
Configuration Verification Script
Checks if API keys are properly configured
"""

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Warning: python-dotenv not installed. Install with: pip install python-dotenv")
    print("Checking .env file directly...")

def verify_config():
    """Verify API keys are configured"""
    print("=" * 50)
    print("Configuration Verification")
    print("=" * 50)
    
    # Check OpenRouter API Key
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    if openrouter_key:
        print(f"✓ OpenRouter API Key: Found ({openrouter_key[:20]}...)")
    else:
        print("✗ OpenRouter API Key: NOT FOUND")
        print("  Please add OPENROUTER_API_KEY to .env file")
    
    # Check YouTube API Key
    youtube_key = os.getenv("YOUTUBE_API_KEY")
    if youtube_key:
        print(f"✓ YouTube API Key: Found ({youtube_key[:20]}...)")
    else:
        print("✗ YouTube API Key: NOT FOUND")
        print("  Please add YOUTUBE_API_KEY to .env file")
    
    print("\n" + "=" * 50)
    
    if openrouter_key and youtube_key:
        print("✓ All API keys configured! Ready for real analysis.")
        return True
    else:
        print("⚠ Some API keys are missing. Demo mode will be required.")
        return False

if __name__ == "__main__":
    verify_config()

