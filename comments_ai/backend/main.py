"""
FastAPI Backend for AI Comment Analysis System
Main API endpoints for comprehensive comment analysis
"""

import warnings
warnings.filterwarnings("ignore")

import json
from fastapi import FastAPI, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Any, Dict
import re

from fetch_comments import fetch_comments
from analysis_service import AnalysisService
from demo_data import DEMO_ANALYSIS_RESULT, DEMO_COMMENTS


# =====================================================
# APP INIT
# =====================================================
app = FastAPI(
    title="AI Comment Analyzer",
    description="Comprehensive comment analysis using GPT via OpenRouter API",
    version="2.0"
)


# =====================================================
# CORS (Frontend + Demo)
# =====================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # demo ke liye
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================
# REQUEST SCHEMAS
# =====================================================
class ComprehensiveAnalyzeRequest(BaseModel):
    platform: str                # youtube / instagram / twitter / facebook / linkedin / manual
    source: str | List[str]      # video_id OR list of comments OR CSV/Excel path
    demo_mode: Optional[bool] = False  # Use demo data instead of real analysis
    analysis_mode: Optional[str] = "normal"


class ChatRequest(BaseModel):
    sentiment: Optional[Dict[str, Any]] = None
    most_talked_topics: Optional[List[Dict[str, Any]]] = None
    viral_comments: Optional[List[Dict[str, Any]]] = None
    repeated_questions: Optional[List[Dict[str, Any]]] = None
    final_insight: Optional[Dict[str, Any]] = None
    question: str


# =====================================================
# HELPER FUNCTIONS
# =====================================================
def extract_youtube_video_id(url_or_id: str) -> str:
    """
    Extract YouTube video ID from URL or return as-is if already an ID
    
    Supports:
    - https://www.youtube.com/watch?v=VIDEO_ID
    - https://youtu.be/VIDEO_ID
    - https://www.youtube.com/embed/VIDEO_ID
    - Direct VIDEO_ID
    """
    if not url_or_id:
        return ""
    
    # If it's already a short ID (11 characters, alphanumeric)
    if re.match(r'^[a-zA-Z0-9_-]{11}$', url_or_id):
        return url_or_id
    
    # Extract from various URL formats
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
        r'youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)
    
    # If no pattern matches, return as-is (might be a valid ID)
    return url_or_id


# =====================================================
# ANALYSIS SERVICE INSTANCE
# =====================================================
try:
    analysis_service = AnalysisService()
    print("[SUCCESS] Analysis service initialized successfully")
except Exception as e:
    print(f"[WARNING] Analysis service initialization failed: {e}")
    print("[WARNING] Demo mode will be required if API key is missing")
    analysis_service = None


# =====================================================
# MAIN COMPREHENSIVE ANALYSIS ENDPOINT
# =====================================================
@app.post("/api/analyze-comprehensive")
async def analyze_comprehensive(data: ComprehensiveAnalyzeRequest):
    """
    Comprehensive comment analysis endpoint
    
    Returns:
        - Sentiment analysis (percentages)
        - Top topics with explanations
        - Most talked topics (semantic clustering by frequency)
        - Most viral comments
        - Repeated questions
        - Final AI insight
    """
    try:
        # Demo mode - return static data
        if data.demo_mode:
            return {
                "success": True,
                "demo_mode": True,
                **DEMO_ANALYSIS_RESULT
            }
        
        # Check if analysis service is available
        if analysis_service is None:
            return {
                "success": False,
                "error": "Analysis service not available. Please check your OpenRouter API key in .env file. You can use demo mode as a fallback.",
                "demo_mode": False,
                "sentiment": {"positive": 0, "neutral": 0, "negative": 0, "total": 0},
                "topics": [],
                "most_talked_topics": [],
                "viral_comments": [],
                "repeated_questions": [],
                "final_insight": {}
            }
        
        # Fetch comments
        comments = []
        mode = (data.analysis_mode or "normal").lower().strip()
        
        if data.platform.lower() == "youtube":
            # Extract video ID from URL if needed
            video_id = extract_youtube_video_id(str(data.source))
            if mode == "full":
                max_count = None
            elif mode == "deep":
                max_count = 1000
            else:
                max_count = 300
            comments = fetch_comments(
                platform="youtube",
                source=video_id,
                max_comments=max_count
            )
        elif data.platform.lower() == "manual":
            # Direct list of comments
            if isinstance(data.source, list):
                if mode == "full":
                    comments = [str(c).strip() for c in data.source if str(c).strip()]
                else:
                    max_count = 1000 if mode == "deep" else 300
                    comments = [str(c).strip() for c in data.source if str(c).strip()][:max_count]
            else:
                comments = [str(data.source).strip()] if str(data.source).strip() else []
        else:
            # Other platforms (CSV, Excel, etc.)
            if mode == "full":
                max_count = None
            elif mode == "deep":
                max_count = 1000
            else:
                max_count = 300
            comments = fetch_comments(
                platform=data.platform,
                source=data.source,
                max_comments=max_count
            )
        
        if not comments:
            return {
                "success": False,
                "error": "No comments found. Please check your input.",
                "sentiment": {"positive": 0, "neutral": 0, "negative": 0, "total": 0},
                "topics": [],
                "most_talked_topics": [],
                "viral_comments": [],
                "repeated_questions": [],
                "final_insight": {}
            }
        
        # Perform comprehensive analysis
        if mode == "deep":
            result = await analysis_service.analyze_comprehensive_batched(comments, batch_size=250)
            result["analysis_mode"] = "deep"
        elif mode == "full":
            result = await analysis_service.analyze_comprehensive_full_batched(comments, batch_size=250)
            result["analysis_mode"] = "full"
        else:
            result = await analysis_service.analyze_comprehensive(comments)
            result["analysis_mode"] = "normal"
        
        return {
            "success": True,
            "demo_mode": False,
            **result
        }
    
    except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "sentiment": {"positive": 0, "neutral": 0, "negative": 0, "total": 0},
                "topics": [],
                "most_talked_topics": [],
                "viral_comments": [],
                "repeated_questions": [],
                "final_insight": {}
            }


# =====================================================
# INDIVIDUAL ANALYSIS ENDPOINTS (Optional)
# =====================================================
@app.post("/api/sentiment-only")
async def analyze_sentiment_only(comments: List[str]):
    """Analyze sentiment only"""
    try:
        result = await analysis_service.analyze_sentiment(comments)
        total = result.get("total", len(comments))
        if total > 0:
            return {
                "positive": round((result.get("positive", 0) / total) * 100, 1),
                "neutral": round((result.get("neutral", 0) / total) * 100, 1),
                "negative": round((result.get("negative", 0) / total) * 100, 1),
                "total": total
            }
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/topics-only")
async def analyze_topics_only(comments: List[str]):
    """Extract topics only"""
    try:
        return await analysis_service.extract_topics(comments)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/viral-comments")
async def analyze_viral_comments(comments: List[str]):
    """Detect viral comments only"""
    try:
        return await analysis_service.detect_viral_comments(comments)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/repeated-questions")
async def analyze_repeated_questions(comments: List[str]):
    """Detect repeated questions only"""
    try:
        return await analysis_service.detect_repeated_questions(comments)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# AI CHAT ENDPOINT (For Q&A functionality)
# =====================================================
@app.post("/api/chat")
async def chat_with_comments(data: ChatRequest):
    """
    Answer questions using GPT strictly over computed summaries
    """
    try:
        from gpt_service import get_gpt_service
        
        gpt_service = get_gpt_service()

        if gpt_service is None:
            return {"error": "GPT service not available. Please configure your OpenRouter API key."}

        sentiment = data.sentiment or {}
        most_talked_topics = data.most_talked_topics or []
        viral_comments = data.viral_comments or []
        repeated_questions = data.repeated_questions or []
        final_insight = data.final_insight or {}

        sentiment_total = 0
        try:
            sentiment_total = int(sentiment.get("total", 0) or 0)
        except Exception:
            sentiment_total = 0

        final_insight_has_content = any(
            bool(final_insight.get(k))
            for k in ["summary", "key_findings", "patterns", "insights", "recommendations"]
        )

        has_any_summary = any([
            sentiment_total > 0,
            len(most_talked_topics) > 0,
            len(viral_comments) > 0,
            len(repeated_questions) > 0,
            final_insight_has_content
        ])

        if not has_any_summary:
            return {
                "answer": "On the basis of the analyzed comments, I don’t have enough summarized insight available yet to answer that. Please run the analysis first.",
                "used_summaries": False
            }

        topics_for_gpt = []
        for t in most_talked_topics[:10]:
            try:
                topics_for_gpt.append({
                    "topic": str(t.get("topic", "")).strip(),
                    "percentage": float(t.get("percentage", 0) or 0),
                    "comment_count": int(t.get("comment_count", 0) or 0)
                })
            except Exception:
                continue
        topics_for_gpt = [t for t in topics_for_gpt if t.get("topic")]

        viral_for_gpt = []
        for v in viral_comments[:5]:
            try:
                viral_for_gpt.append({
                    "score": float(v.get("score", 0) or 0),
                    "engagement": v.get("engagement", {}) or {},
                    "reason": str(v.get("reason", "")).strip()
                })
            except Exception:
                continue
        viral_for_gpt = [v for v in viral_for_gpt if v.get("reason")]

        questions_for_gpt = []
        for q in repeated_questions[:10]:
            try:
                questions_for_gpt.append({
                    "question_text": str(q.get("question_text", "")).strip(),
                    "repetition_count": int(q.get("repetition_count", 0) or 0)
                })
            except Exception:
                continue
        questions_for_gpt = [q for q in questions_for_gpt if q.get("question_text")]

        overall_summary_for_gpt: Dict[str, Any] = {}
        for k in ["summary", "key_findings", "patterns", "insights", "recommendations"]:
            if k in final_insight and final_insight.get(k) is not None:
                overall_summary_for_gpt[k] = final_insight.get(k)

        gpt_input = {
            "sentiment_summary": {
                "positive_percent": sentiment.get("positive", 0),
                "neutral_percent": sentiment.get("neutral", 0),
                "negative_percent": sentiment.get("negative", 0),
                "total_analyzed": sentiment_total
            },
            "most_talked_topics_with_percentages": topics_for_gpt,
            "most_impactful_comments_summarized": viral_for_gpt,
            "repeated_questions_list": questions_for_gpt,
            "overall_ai_summary": overall_summary_for_gpt
        }

        system_prompt = (
            "You are a concise, decision-oriented assistant answering questions about analyzed comments.\n"
            "You MUST reason strictly over the provided summaries.\n"
            "Do NOT use raw comments, external knowledge, or assumptions.\n"
            "If summaries exist, NEVER say you lack enough information.\n"
            "Answer style rules:\n"
            '- Start with exactly: "On the basis of the analyzed comments..."\n'
            "- Write 2–3 sentences maximum.\n"
            "- Be confident and human-like.\n"
            "- Avoid repetition.\n"
            "- Do not list evidence, do not list comments, do not explain reasoning.\n"
        )

        user_prompt = (
            "Use ONLY this structured summary data to answer the question.\n\n"
            f"Question: {data.question}\n\n"
            f"Summary Data (JSON):\n{json.dumps(gpt_input, ensure_ascii=False)}"
        )
        
        response = await gpt_service.generate_response(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=0.3,
            max_tokens=160,
            json_mode=False
        )

        response = (response or "").strip().strip('"').strip()
        required_prefix = "On the basis of the analyzed comments..."
        if not response.startswith(required_prefix):
            response = f"{required_prefix} {response}".strip()

        if re.search(r"\bnot enough information\b", response, flags=re.IGNORECASE):
            response = (
                "On the basis of the analyzed comments... the available summaries point to the main themes and overall sentiment. "
                "Use the top topics and repeated questions to decide what to emphasize or address next."
            )

        sentences = re.split(r"(?<=[.!?])\s+", response)
        response = " ".join([s for s in sentences if s.strip()][:3]).strip()
        
        return {
            "answer": response,
            "used_summaries": True
        }
    
    except Exception as e:
        return {"error": str(e)}


# =====================================================
# HEALTH CHECK
# =====================================================
@app.get("/")
async def root():
    return {
        "message": "AI Comment Analyzer API",
        "version": "2.0",
        "endpoints": {
            "comprehensive": "/api/analyze-comprehensive",
            "sentiment": "/api/sentiment-only",
            "topics": "/api/topics-only",
            "viral": "/api/viral-comments",
            "questions": "/api/repeated-questions",
            "chat": "/api/chat"
        }
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
