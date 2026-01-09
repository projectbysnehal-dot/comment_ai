"""
Prompt Templates for Comment Analysis
Structured prompts for consistent GPT responses
"""


def get_sentiment_analysis_prompt(comments: list[str]) -> tuple[str, str]:
    """
    Generate prompt for sentiment analysis
    
    Returns:
        (system_prompt, user_prompt)
    """
    system_prompt = """You are a sentiment analysis expert. Analyze comments and classify them as Positive, Neutral, or Negative. Return ONLY valid JSON."""
    
    comments_text = "\n".join([f"{i+1}. {comment}" for i, comment in enumerate(comments[:100])])  # Limit to 100 for token efficiency
    
    user_prompt = f"""Analyze the sentiment of the following comments and classify each as Positive, Neutral, or Negative.

Rules:
- Positive: Expresses approval, praise, excitement, satisfaction, love, appreciation
- Neutral: Factual statements, questions without emotion, unclear sentiment, informational
- Negative: Criticism, complaints, disappointment, anger, hate, dissatisfaction

Comments:
{comments_text}

Output ONLY a JSON object with this exact structure:
{{
  "positive": <integer count of positive comments>,
  "neutral": <integer count of neutral comments>,
  "negative": <integer count of negative comments>,
  "total": <total number of comments analyzed>
}}

Do not include any explanation, only the JSON object."""
    
    return system_prompt, user_prompt


def get_viral_comments_prompt(comments: list[str]) -> tuple[str, str]:
    """
    Generate prompt for viral comment detection
    
    Returns:
        (system_prompt, user_prompt)
    """
    system_prompt = """You are an engagement analysis expert. Identify the most impactful comments based on linguistic intensity and engagement potential. Return ONLY valid JSON."""
    
    comments_text = "\n".join([f"{i+1}. {comment}" for i, comment in enumerate(comments[:100])])
    
    user_prompt = f"""Identify the top 5 most impactful/viral comments from the list below.

Rank based on:
- Emotional intensity (strong positive/negative reactions, exclamations)
- Linguistic expressiveness (emojis, vivid language, creative expressions)
- Engagement potential (controversial, relatable, memorable, attention-grabbing)
- Uniqueness (stands out from typical comments)

Comments:
{comments_text}

Output ONLY a JSON array with this exact structure:
[
  {{
    "comment": "<exact comment text as it appears>",
    "intensity_score": <integer from 1-10>,
    "reason": "<brief 1-sentence explanation why this comment is viral/impactful>"
  }}
]

Return exactly 5 comments, ordered by intensity_score (highest first). Do not include any explanation, only the JSON array."""
    
    return system_prompt, user_prompt


def get_repeated_questions_prompt(comments: list[str]) -> tuple[str, str]:
    """
    Generate prompt for repeated question detection
    
    Returns:
        (system_prompt, user_prompt)
    """
    system_prompt = """You are a question analysis expert. Identify questions that appear multiple times or in semantically similar forms. Return ONLY valid JSON."""
    
    comments_text = "\n".join([f"{i+1}. {comment}" for i, comment in enumerate(comments[:100])])
    
    user_prompt = f"""Identify questions that appear multiple times or in semantically similar forms in the comments below.

Group similar questions together and count total occurrences.

Rules:
- Only identify actual questions (ending with ? or question words like how, what, why, when, where, is, can, etc.)
- Group semantically similar questions (e.g., "How to install?" and "How do I install?" are the same)
- Use the most common form as the canonical question
- List variations if they exist

Comments:
{comments_text}

Output ONLY a JSON array with this exact structure:
[
  {{
    "question": "<canonical question form>",
    "variations": ["<variation 1>", "<variation 2>", ...],
    "count": <integer total occurrences>
  }}
]

Return questions ordered by count (highest first). If no questions found, return empty array []. Do not include any explanation, only the JSON array."""
    
    return system_prompt, user_prompt


def get_final_insight_prompt(
    comments: list[str],
    sentiment_data: dict,
    topics_data: list[dict],
    most_talked_topics_data: list[dict],
    viral_data: list[dict],
    questions_data: list[dict]
) -> tuple[str, str]:
    """
    Generate prompt for final analytical insight
    
    Returns:
        (system_prompt, user_prompt)
    """
    system_prompt = """You are a data analyst expert. Generate structured analytical insights based on comment analysis data. Return ONLY valid JSON."""
    
    # Sample comments for context (first 20)
    sample_comments = "\n".join([f"- {comment}" for comment in comments[:20]])
    
    most_talked_str = ', '.join([f"{t['topic']} ({t['comment_count']} comments)" for t in most_talked_topics_data[:3]]) if most_talked_topics_data else "None"
    
    user_prompt = f"""Based on the comment analysis data below, generate a structured analytical summary.

Analysis Data:
- Sentiment Distribution: {sentiment_data['positive']}% Positive, {sentiment_data['neutral']}% Neutral, {sentiment_data['negative']}% Negative
- Top Topics: {', '.join([t['topic'] for t in topics_data[:3]]) if topics_data else 'None'}
- Most Talked Topics: {most_talked_str}
- Viral Comments Count: {len(viral_data)}
- Repeated Questions Count: {len(questions_data)}

Sample Comments (for context):
{sample_comments}

Generate:
1. Executive summary (2-3 sentences describing overall audience reaction)
2. Key findings (3-5 bullet points of notable observations)
3. Notable patterns or trends (2-3 patterns observed)
4. Actionable insights (2-3 insights if applicable, otherwise empty array)

Output ONLY a JSON object with this exact structure:
{{
  "summary": "<2-3 sentence executive summary>",
  "key_findings": ["<finding 1>", "<finding 2>", ...],
  "patterns": ["<pattern 1>", "<pattern 2>", ...],
  "insights": ["<insight 1>", "<insight 2>", ...]
}}

All findings, patterns, and insights must be traceable to the provided comment data. Do not hallucinate or make assumptions. Do not include any explanation, only the JSON object."""
    
    return system_prompt, user_prompt

