"""
fetch_comments.py
------------------
Unified comment fetcher for:
- YouTube (via official API)
- Instagram / Twitter / Facebook / LinkedIn
  (manual input, CSV, Excel)

Returns:
    List[Dict]: [
        {
            "text": str,
            "likes": int,
            "replies": int,
            "shares": int
        },
        ...
    ]
"""

from googleapiclient.discovery import build
import json
import csv
import pandas as pd
import os
from dotenv import load_dotenv

load_dotenv()

# =====================================================
# CONFIG
# =====================================================
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "AIzaSyCboJ7LIVxamnVhfl0eRLRkHWhzizn7mR8")


# =====================================================
# YOUTUBE CLIENT
# =====================================================
youtube = build(
    "youtube",
    "v3",
    developerKey=YOUTUBE_API_KEY
)


# =====================================================
# YOUTUBE COMMENTS FETCHER
# =====================================================
def fetch_youtube_comments(video_id, max_comments=300):
    comments = []

    try:
        request = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=100,
            textFormat="plainText"
        )

        while request and (max_comments is None or len(comments) < max_comments):
            response = request.execute()

            for item in response.get("items", []):
                snippet = item["snippet"]["topLevelComment"]["snippet"]
                text = snippet["textDisplay"]
                likes = int(snippet.get("likeCount", 0))
                replies = int(item["snippet"].get("totalReplyCount", 0))
                
                comments.append({
                    "text": text,
                    "likes": likes,
                    "replies": replies,
                    "shares": 0  # YouTube API doesn't provide share count for comments
                })

            request = youtube.commentThreads().list_next(request, response)
            
    except Exception as e:
        print(f"Error fetching YouTube comments: {e}")
        # Return whatever we managed to fetch
        return comments

    return comments


# =====================================================
# CSV READER
# =====================================================
def read_comments_from_csv(file_path):
    comments = []
    with open(file_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        # Check for required column
        if "comment" not in reader.fieldnames:
            # Fallback: try to find any column that looks like a comment
            possible_cols = [c for c in reader.fieldnames if "text" in c.lower() or "content" in c.lower() or "comment" in c.lower()]
            if not possible_cols:
                raise ValueError("CSV must contain a 'comment', 'text', or 'content' column")
            text_col = possible_cols[0]
        else:
            text_col = "comment"

        # Check for optional metric columns
        like_col = next((c for c in reader.fieldnames if "like" in c.lower()), None)
        reply_col = next((c for c in reader.fieldnames if "reply" in c.lower() or "replies" in c.lower()), None)
        share_col = next((c for c in reader.fieldnames if "share" in c.lower()), None)

        for row in reader:
            if row[text_col].strip():
                comments.append({
                    "text": row[text_col].strip(),
                    "likes": int(row[like_col]) if like_col and row[like_col].isdigit() else 0,
                    "replies": int(row[reply_col]) if reply_col and row[reply_col].isdigit() else 0,
                    "shares": int(row[share_col]) if share_col and row[share_col].isdigit() else 0
                })

    return comments


# =====================================================
# EXCEL READER
# =====================================================
def read_comments_from_excel(file_path):
    df = pd.read_excel(file_path)
    
    # Normalize column names
    df.columns = [c.lower() for c in df.columns]
    
    # Find text column
    text_col = next((c for c in df.columns if "comment" in c or "text" in c or "content" in c), None)
    if not text_col:
        raise ValueError("Excel must contain a 'comment', 'text', or 'content' column")

    # Find metric columns
    like_col = next((c for c in df.columns if "like" in c), None)
    reply_col = next((c for c in df.columns if "reply" in c or "replies" in c), None)
    share_col = next((c for c in df.columns if "share" in c), None)

    comments = []
    for _, row in df.iterrows():
        if pd.notna(row[text_col]) and str(row[text_col]).strip():
            comments.append({
                "text": str(row[text_col]).strip(),
                "likes": int(row[like_col]) if like_col and pd.notna(row[like_col]) else 0,
                "replies": int(row[reply_col]) if reply_col and pd.notna(row[reply_col]) else 0,
                "shares": int(row[share_col]) if share_col and pd.notna(row[share_col]) else 0
            })

    return comments


# =====================================================
# GENERIC COMMENT HANDLER
# =====================================================
def fetch_generic_comments(source):
    """
    source can be:
    - list[str]
    - list[dict] (already parsed)
    - path to CSV file
    - path to Excel file
    """

    # Case 1: List of comments
    if isinstance(source, list):
        normalized = []
        for c in source:
            if isinstance(c, str) and c.strip():
                normalized.append({
                    "text": c.strip(),
                    "likes": 0,
                    "replies": 0,
                    "shares": 0
                })
            elif isinstance(c, dict) and "text" in c:
                normalized.append({
                    "text": str(c["text"]).strip(),
                    "likes": int(c.get("likes", 0)),
                    "replies": int(c.get("replies", 0)),
                    "shares": int(c.get("shares", 0))
                })
        return normalized

    # Case 2: CSV file
    if isinstance(source, str) and source.lower().endswith(".csv"):
        return read_comments_from_csv(source)

    # Case 3: Excel file
    if isinstance(source, str) and source.lower().endswith(".xlsx"):
        return read_comments_from_excel(source)

    raise ValueError("Invalid source for generic comments")


# =====================================================
# MAIN UNIFIED FUNCTION (UI / API WILL USE THIS)
# =====================================================
def fetch_comments(platform, source, max_comments=300):
    platform = platform.lower().strip()

    if platform == "youtube":
        if not isinstance(source, str):
            raise ValueError("YouTube source must be a video_id string")

        return fetch_youtube_comments(
            video_id=source,
            max_comments=max_comments
        )

    elif platform in ["instagram", "twitter", "facebook", "linkedin", "manual"]:
        return fetch_generic_comments(source)

    else:
        # Fallback for unknown platforms - treat as generic
        return fetch_generic_comments(source)


# =====================================================
# STANDALONE TEST
# =====================================================
if __name__ == "__main__":
    print("Test run...")
    # Add simple test logic if needed
