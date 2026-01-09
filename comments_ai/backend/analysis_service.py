"""
Analysis Service
Orchestrates all comment analysis tasks using GPT
"""

import asyncio
import json
import re
import numpy as np
from collections import defaultdict
from typing import Dict, Any, List, Union
from transformers import pipeline
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
 
from gpt_service import get_gpt_service
from topic_clustering import TopicClusterer
from prompts import (
    get_sentiment_analysis_prompt,
    get_viral_comments_prompt,
    get_final_insight_prompt,
)


class AnalysisService:
    """Service for comprehensive comment analysis"""

    # Basic stopword list for keyword extraction from clusters
    _STOPWORDS = {
        "the", "a", "an", "and", "or", "but", "if", "then", "than",
        "this", "that", "these", "those",
        "is", "am", "are", "was", "were", "be", "been", "being",
        "i", "you", "he", "she", "it", "we", "they", "me", "him", "her", "them",
        "to", "for", "of", "in", "on", "at", "with", "by", "from", "as", "about",
        "so", "just", "very", "really", "can", "could", "should", "would", "will",
        "do", "does", "did", "have", "has", "had", "not", "no", "yes",
        "up", "down", "out", "over", "under",
    }

    def __init__(self):
        self.gpt_service = get_gpt_service()
        if self.gpt_service is None:
            print("GPT service not available. Please configure OPENROUTER_API_KEY in .env file.")
        
        # Max comments per batch for GPT processing (to handle context limits)
        self.MAX_COMMENTS_PER_BATCH = 100
        
        # Initialize local clusterer
        self.topic_clusterer = TopicClusterer()
        print("Loading local sentiment model...")
        self.sentiment_analyzer = pipeline(
            "sentiment-analysis",
            model="nlptown/bert-base-multilingual-uncased-sentiment",
            truncation=True
        )
        print("Local sentiment model loaded.")

        self._question_model: SentenceTransformer | None = None
        self._question_words = {
            "how","what","why","can","does","is","are","will","where","when","explain","tell","guide",
            "kaise","kya","kyun","batao",
            "कसे","काय","का"
        }
        # Load multilingual embedding model once for retrieval tasks
        print("Loading multilingual embedding model for retrieval...")
        # Reuse model from TopicClusterer to save memory
        if self.topic_clusterer._model:
            self._embed_model = self.topic_clusterer._model
            print("Embedding model reused from TopicClusterer.")
        else:
            self._embed_model = SentenceTransformer("all-MiniLM-L6-v2")
            print("Embedding model loaded (fallback).")
        self._embedding_cache: dict[str, np.ndarray] = {}
    
    def _extract_texts(self, comments: List[Union[Dict[str, Any], str]]) -> List[str]:
        """Helper to extract just text from comment objects or strings"""
        texts = []
        for c in comments:
            if isinstance(c, dict):
                texts.append(str(c.get("text", "")))
            else:
                texts.append(str(c))
        return texts

    def analyze_sentiment_in_batches(self, comments: List[str]) -> Dict[str, Any]:
        """
        Analyze sentiment of ALL comments in batches using local HF model.
        Returns aggregated stats and per-comment sentiment.
        """
        batch_size = 80
        total_comments = len(comments)
        results = []
        
        print(f"Starting batch sentiment analysis for {total_comments} comments...")
        
        for i in range(0, total_comments, batch_size):
            batch = comments[i : i + batch_size]
            print(f"Processing batch {i//batch_size + 1}/{(total_comments + batch_size - 1)//batch_size}...")
            
            try:
                # Process batch with local model
                # The pipeline handles list input
                batch_results = self.sentiment_analyzer(batch)
                
                for text, res in zip(batch, batch_results):
                    # res is like {'label': '5 stars', 'score': 0.9}
                    label = res['label']
                    stars = int(label.split()[0])
                    
                    sentiment_type = "neutral"
                    if stars <= 2:
                        sentiment_type = "negative"
                    elif stars >= 4:
                        sentiment_type = "positive"
                        
                    results.append({
                        "text": text,
                        "stars": stars,
                        "sentiment": sentiment_type,
                        "score": res['score']
                    })
            except Exception as e:
                print(f"Error processing batch {i}: {e}")
                # Fallback for failed batch items
                for text in batch:
                    results.append({
                        "text": text,
                        "stars": 3,
                        "sentiment": "neutral",
                        "score": 0.0
                    })

        # Aggregation
        positive_count = sum(1 for r in results if r['sentiment'] == 'positive')
        negative_count = sum(1 for r in results if r['sentiment'] == 'negative')
        neutral_count = sum(1 for r in results if r['sentiment'] == 'neutral')
        
        return {
            "total_comments": total_comments,
            "positive": positive_count,
            "neutral": neutral_count,
            "negative": negative_count,
            "total": total_comments, # For compatibility
            "per_comment_sentiment": results
        }

    async def analyze_sentiment(self, comments: List[Union[Dict[str, Any], str]]) -> Dict[str, Any]:
        """
        Analyze sentiment distribution of comments using Local Batch Processing
        """
        texts = self._extract_texts(comments)
        if not texts:
            return {"positive": 0, "neutral": 0, "negative": 0, "total": 0}
        
        # Run synchronous batch analysis in thread pool to not block async loop
        return await asyncio.to_thread(self.analyze_sentiment_in_batches, texts)
    
    async def extract_topics(self, comments: List[Union[Dict[str, Any], str]]) -> List[Dict[str, Any]]:
        """
        Extract discussed topics using OpenAI GPT-based semantic analysis.

        Groups comments by meaning and identifies dominant themes.
        """
        texts = self._extract_texts(comments)
        if not texts:
            return []

        topics = await self.extract_topics_via_openai(texts)
        return topics
    
    async def detect_viral_comments(self, comments: List[Union[Dict[str, Any], str]]) -> List[Dict[str, Any]]:
        """
        Detect most viral/impactful comments using Engagement Metrics + AI
        
        Algorithm:
        1. Calculate Impact Score = (Likes * 1.0) + (Replies * 0.5) + (Shares * 1.0)
        2. Sort by Impact Score
        3. Select top 5
        4. Use AI to generate "Reason" and break ties if needed
        """
        if not comments:
            return []
            
        # Normalize input
        normalized_comments = []
        for c in comments:
            if isinstance(c, dict):
                normalized_comments.append(c)
            else:
                normalized_comments.append({
                    "text": str(c),
                    "likes": 0, "replies": 0, "shares": 0
                })

        # Step 1: Calculate Scores
        scored_comments = []
        for c in normalized_comments:
            likes = c.get("likes", 0)
            replies = c.get("replies", 0)
            shares = c.get("shares", 0)
            
            # Impact Score Formula
            score = (likes * 1.0) + (replies * 0.5) + (shares * 1.0)
            
            scored_comments.append({
                **c,
                "score": score
            })
            
        # Step 2: Sort descending
        scored_comments.sort(key=lambda x: x["score"], reverse=True)
        
        # Step 3: Top 5
        top_comments = scored_comments[:5]
        
        # Check if we have engagement data at all
        has_engagement = any(c["score"] > 0 for c in top_comments)
        
        if not has_engagement:
            # Fallback to pure AI if no metrics available
            print("No engagement metrics found. Falling back to AI-based viral detection.")
            texts = self._extract_texts(comments)
            system_prompt, user_prompt = get_viral_comments_prompt(texts)
            try:
                result = await self.gpt_service.generate_json_response(
                    prompt=user_prompt,
                    system_prompt=system_prompt,
                    temperature=0.6
                )
                viral = result.get("viral_comments", []) if isinstance(result, dict) else result
                
                # Format to match new structure
                return [
                    {
                        "comment": str(item.get("comment", "")),
                        "engagement": {"likes": 0, "replies": 0, "shares": 0},
                        "score": int(item.get("intensity_score", 0)),
                        "reason": str(item.get("reason", "")) + " (Estimated by AI)"
                    }
                    for item in viral[:5]
                    if isinstance(item, dict)
                ]
            except Exception as e:
                print(f"Fallback viral detection error: {e}")
                return []

        # Step 4: AI Context for Top Comments with Metrics
        # We want to ask AI specifically about THESE top comments
        final_results = []
        
        # Prepare a mini-prompt for these specific top comments to get the "reason"
        top_texts = [c["text"] for c in top_comments]
        system_prompt = "You are an expert social media analyst. Explain WHY these comments are impactful based on their content."
        user_prompt = f"""Analyze these high-engagement comments and provide a 1-sentence reason for their impact.
        
        Comments:
        {json.dumps(top_texts, indent=2)}
        
        Return JSON format:
        {{
            "analysis": [
                {{"text": "...", "reason": "..."}},
                ...
            ]
        }}
        """
        
        try:
            # Quick AI call to get reasons
            ai_reasons = {}
            try:
                result = await self.gpt_service.generate_json_response(
                    prompt=user_prompt,
                    system_prompt=system_prompt,
                    temperature=0.7
                )
                if isinstance(result, dict) and "analysis" in result:
                    for item in result["analysis"]:
                        ai_reasons[item.get("text")] = item.get("reason", "High engagement comment.")
            except Exception as e:
                print(f"Error generating reasons: {e}")
                
            # Construct final response
            for c in top_comments:
                reason = ai_reasons.get(c["text"], "High engagement comment detected.")
                final_results.append({
                    "comment": c["text"],
                    "engagement": {
                        "likes": c["likes"],
                        "replies": c["replies"],
                        "shares": c["shares"]
                    },
                    "score": c["score"],
                    "reason": reason
                })
                
        except Exception as e:
            print(f"Viral processing error: {e}")
            # Fallback return without AI reasons
            for c in top_comments:
                final_results.append({
                    "comment": c["text"],
                    "engagement": {
                        "likes": c["likes"],
                        "replies": c["replies"],
                        "shares": c["shares"]
                    },
                    "score": c["score"],
                    "reason": "High engagement detected based on likes and replies."
                })
                
        return final_results
    
    async def detect_repeated_questions(self, comments: List[Union[Dict[str, Any], str]]) -> List[Dict[str, Any]]:
        texts = self._extract_texts(comments)
        if not texts:
            return []
        emoji_pattern = re.compile(
            "[\U0001F300-\U0001F6FF\U0001F900-\U0001FAFF\U0001F1E6-\U0001F1FF\U00002700-\U000027BF]+",
            flags=re.UNICODE,
        )
        timestamp_pattern = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
        praise_words = {
            "nice","good","great","awesome","epic","amazing","wow","super","fantastic","cool","love",
            "mast","badhiya","superb"
        }
        filler_words = {"please","plz","sir","bro","dear","guys","thanks","thank","video"}
        profanity_words = {"fuck","shit","bitch","asshole","bastard"}
        emotional_words = {"love","hate","angry","sad","happy","wow","lol","haha"}
        opinion_phrases = {"i think","in my opinion","this is","it is","i feel"}
        political_words = {"modi","bjp","congress","trump","biden","election","left","right","government","policy","politics"}
        def preprocess(t: str) -> str:
            x = emoji_pattern.sub(" ", t)
            x = re.sub(r"http\S+", " ", x)
            x = x.lower()
            x = re.sub(r"[^a-z0-9\u0900-\u097f\?\s]", " ", x)
            x = re.sub(r"\s+", " ", x).strip()
            toks = [w for w in x.split() if w not in profanity_words and w not in filler_words]
            return " ".join(toks).strip()
        def has_interrogative_intent(x: str) -> bool:
            if "?" in x:
                return True
            for w in self._question_words:
                if f" {w} " in f" {x} " or x.startswith(w + " "):
                    return True
            return False
        info_verbs = {"mean","use","work","change","translate","install","setup","configure","available","price","cost","free","support","feature","difference"}
        explain_terms = {"explain","reason","why","how","kaise","kyun","कसे","का"}
        permission_structures = {"can you","could you","may i","is it","are there","does it","do i","will it","kya","क्या"}
        def intent_is_accepted(x: str) -> bool:
            if any(ph in x for ph in opinion_phrases):
                return False
            if any(w in x for w in emotional_words):
                return False
            if any(w in x for w in political_words):
                return False
            if any(term in x for term in explain_terms):
                return True
            if any(v in x for v in info_verbs):
                return True
            if any(struct in x for struct in permission_structures):
                return True
            starts = ("can ","could ","may ","is ","are ","does ","do ","will ")
            if x.startswith(starts):
                return True
            return False
        def is_valid_question(t: str) -> bool:
            if not t or not t.strip():
                return False
            if timestamp_pattern.search(t):
                return False
            if emoji_pattern.sub("", t).strip() == "":
                return False
            x = preprocess(t)
            if not x:
                return False
            def is_structural_spam(s: str) -> bool:
                s2 = s.lower().strip()
                if re.search(r'(?:\b\d+\b\s+\w+(?:\s+|[,;])){3,}', s2):
                    return True
                toks2 = s2.split()
                promo = {"subscribe","follow","like","channel"}
                if any(p in s2 for p in promo):
                    return True
                if len(toks2) > 10 and "?" not in s2:
                    verbs = {"is","are","am","be","do","does","did","can","will","should","could","hai"}
                    if not any(v in toks2 for v in verbs):
                        return True
                return False
            if is_structural_spam(x):
                return False
            toks = x.split()
            if len([w for w in toks if w not in praise_words]) < 3:
                return False
            if set(toks).issubset(praise_words):
                return False
            if not has_interrogative_intent(x):
                return False
            if not intent_is_accepted(x):
                return False
            return True
        validated = []
        for t in texts:
            if is_valid_question(t):
                validated.append(preprocess(t))
        if not validated:
            return []
        if self._question_model is None:
            self._question_model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
        if not hasattr(self, "_embedding_cache"):
            self._embedding_cache = {}
        vecs = []
        for q in validated:
            if q in self._embedding_cache:
                vecs.append(self._embedding_cache[q])
            else:
                v = self._question_model.encode([q], convert_to_numpy=True, normalize_embeddings=True)[0]
                self._embedding_cache[q] = v
                vecs.append(v)
        clusters: list[list[int]] = []
        centroids: list[np.ndarray] = []
        thr = 0.80
        for i, v in enumerate(vecs):
            if not centroids:
                centroids.append(v.copy())
                clusters.append([i])
                continue
            sims = [float(np.dot(v, c)) for c in centroids]
            j = int(np.argmax(sims)) if sims else -1
            if sims and sims[j] >= thr:
                clusters[j].append(i)
                c = centroids[j]
                c = (c * (len(clusters[j]) - 1) + v) / float(len(clusters[j]))
                c = c / (np.linalg.norm(c) + 1e-12)
                centroids[j] = c
            else:
                centroids.append(v.copy())
                clusters.append([i])
        total_questions = len(validated)
        rep_infos = []
        for idxs in clusters:
            cluster_texts = [validated[i] for i in idxs]
            rep = min(cluster_texts, key=lambda x: len(x.strip()))
            count = len(cluster_texts)
            rep_infos.append((rep, count, idxs))
        rep_infos.sort(key=lambda x: (-x[1], x[0]))
        top_n = min(10, len(rep_infos))
        top_reps = rep_infos[:top_n]
        def is_hard_reject(s: str) -> bool:
            x = s.lower().strip()
            if "what a " in x:
                return True
            if "wow what " in x:
                return True
            if "kya baat hai" in x:
                return True
            if "such a " in x:
                return True
            if ("kitna " in x) and (" hai" in x):
                return True
            return False
        top_reps = [(r, c, idxs) for (r, c, idxs) in top_reps if not is_hard_reject(r)]
        validated_set = set()
        cleaned_map = {}
        if self.gpt_service is not None and top_reps:
            system_prompt = "Decide if each text is INFORMATION_SEEKING_QUESTION, PRAISE_OR_REACTION, or STATEMENT_OR_OPINION. Return ONLY JSON with items [{input, label, cleaned}]."
            items = [{"input": r[0]} for r in top_reps]
            user_prompt = json.dumps({"items": items}, ensure_ascii=False)
            try:
                result = await self.gpt_service.generate_json_response(
                    prompt=user_prompt,
                    system_prompt=system_prompt,
                    temperature=0.0
                )
                arr = result.get("items", []) if isinstance(result, dict) else []
                for it in arr:
                    inp = str(it.get("input", "")).strip()
                    label = str(it.get("label", "")).strip().upper()
                    cleaned = str(it.get("cleaned", "")).strip()
                    if label == "INFORMATION_SEEKING_QUESTION" and inp:
                        validated_set.add(inp)
                        if cleaned:
                            cleaned_map[inp] = cleaned
            except Exception:
                pass
        results = []
        if validated_set:
            for rep, count, idxs in top_reps:
                if rep in validated_set:
                    q = cleaned_map.get(rep, rep)
                    def logically_answerable(t: str) -> bool:
                        y = t.lower().strip()
                        if is_hard_reject(y):
                            return False
                        if "?" in y:
                            return True
                        starts = ("how ","why ","what ","can ","does ","is ","are ","will ","kaise ","kya ","kyun ","कसे ","काय ","का ")
                        if y.startswith(starts):
                            return True
                        if any(term in y for term in ["explain","reason","setup","install","configure","available","price","cost","free","support","feature","difference"]):
                            return True
                        return False
                    if not logically_answerable(q):
                        continue
                    percentage = round((count / total_questions) * 100, 1)
                    results.append({
                        "question_text": q,
                        "repetition_count": count,
                        "percentage": percentage
                    })
        else:
            for rep, count, idxs in top_reps:
                percentage = round((count / total_questions) * 100, 1)
                results.append({
                    "question_text": rep,
                    "repetition_count": count,
                    "percentage": percentage
                })
        results.sort(key=lambda x: (-x["repetition_count"], x["question_text"]))
        return results
    
    async def extract_most_talked_topics(self, comments: List[Union[Dict[str, Any], str]]) -> List[Dict[str, Any]]:
        """
        Identify most talked topics using OpenAI GPT-based semantic analysis.

        Returns top 10 topics for display in the UI.
        """
        texts = self._extract_texts(comments)
        if not texts:
            return []

        topics = await self.extract_topics_via_openai(texts)
        return topics[:10]  # Return top 10 for frontend

    async def extract_topics_via_openai(self, texts: List[str]) -> List[Dict[str, Any]]:
        """
        Extract topics using OpenAI GPT-based semantic analysis.
        
        Groups comments by meaning and identifies dominant themes.
        Handles large datasets by batching.
        """
        if not texts:
            return []
        
        if self.gpt_service is None:
            return [{
                "topic": "General Discussion",
                "comment_count": len(texts),
                "percentage": 100.0,
                "explanation": "GPT service not available. Please configure API key."
            }]
        
        # Filter out empty comments
        filtered_texts = [t.strip() for t in texts if t and len(t.strip()) > 3]
        if not filtered_texts:
            return [{
                "topic": "General Discussion",
                "comment_count": len(texts),
                "percentage": 100.0,
                "explanation": "Comments are too short or empty to extract meaningful topics."
            }]
        
        total_comments = len(filtered_texts)
        
        # STRATEGY SELECTION:
        # If we have local clustering available, use it (Scalable Option 2)
        # Otherwise fall back to GPT batching
        if self.topic_clusterer and self.topic_clusterer._model:
            return await self._extract_topics_using_clustering(filtered_texts, total_comments)
        
        # Handle large datasets by batching
        if total_comments > self.MAX_COMMENTS_PER_BATCH:
            return await self._extract_topics_batched(filtered_texts, total_comments)
        
        # Single batch processing
        return await self._extract_topics_single_batch(filtered_texts, total_comments)
    
    async def _extract_topics_using_clustering(self, texts: List[str], total_comments: int) -> List[Dict[str, Any]]:
        """
        Extract topics using local Transformer embeddings + Clustering (Option 2)
        Then send only representative comments to GPT for labeling.
        """
        try:
            print(f"Clustering {len(texts)} comments locally...")
            clusters = self.topic_clusterer.cluster_comments(texts)
            
            if not clusters:
                print("Clustering returned empty, falling back to GPT.")
                return await self._extract_topics_single_batch(texts[:100], total_comments)
                
            # Step 2: Prepare prompt for GPT with representative comments
            # We only take top 8 clusters to keep it focused
            top_clusters = clusters[:8]
            
            clusters_desc = []
            for i, cluster in enumerate(top_clusters):
                # Take top 5 representative comments
                reps = cluster["representative_comments"][:5]
                reps_text = "\n".join([f"    - {c}" for c in reps])
                clusters_desc.append(f"Group {i+1} (Size: {cluster['count']} comments):\n{reps_text}")
                
            clusters_text = "\n\n".join(clusters_desc)
            
            system_prompt = "You are an expert topic analyst. Label the provided comment groups with concise, descriptive topic titles."
            
            user_prompt = f"""I have grouped {total_comments} comments into clusters based on semantic similarity. 
Here are the top {len(top_clusters)} groups with their representative comments.

{clusters_text}

Task:
1. Analyze the representative comments for each group.
2. Assign a specific, descriptive Topic Title (2-5 words) to each group.
3. Provide a 1-sentence insight about what people are saying in this group.

Return ONLY a JSON object:
{{
  "topics": [
    {{
      "group_id": <1 to {len(top_clusters)}>,
      "topic": "<Title>",
      "insight": "<Explanation>"
    }}
  ]
}}"""

            result = await self.gpt_service.generate_json_response(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.3
            )
            
            gpt_topics = result.get("topics", [])
            
            formatted_topics = []
            for item in gpt_topics:
                group_id = int(item.get("group_id", 0))
                if 1 <= group_id <= len(top_clusters):
                    cluster = top_clusters[group_id-1]
                    count = cluster["count"]
                    percentage = round((count / total_comments * 100), 1)
                    
                    formatted_topics.append({
                        "topic": item.get("topic", f"Topic {group_id}"),
                        "comment_count": count,
                        "percentage": percentage,
                        "explanation": item.get("insight", "Identified via semantic clustering.")
                    })
            
            # Sort by count
            formatted_topics.sort(key=lambda t: (-t["comment_count"], t["topic"]))
            
            if formatted_topics:
                 # Update top topic explanation
                top = formatted_topics[0]
                top["explanation"] = (
                    f"This is the most talked topic, mentioned in {top['comment_count']} out of {total_comments} comments "
                    f"(~{top['percentage']}%). {top.get('explanation', '')}"
                )
                return formatted_topics
            
            print("GPT returned no topics, falling back.")
            return await self._extract_topics_single_batch(texts[:100], total_comments)

        except Exception as e:
            print(f"Clustered topic labeling error: {e}")
            # Fallback to single batch
            return await self._extract_topics_single_batch(texts[:100], total_comments)

    async def _extract_topics_single_batch(self, texts: List[str], total_comments: int) -> List[Dict[str, Any]]:
        """Extract topics from a single batch of comments"""
        system_prompt = """You are an expert topic analyst. Analyze comments and identify the most discussed themes based on semantic meaning, not just keywords. Group similar comments together and return structured topic data."""
        
        comments_text = "\n".join([f"{i+1}. {comment}" for i, comment in enumerate(texts)])
        
        user_prompt = f"""Analyze the following comments and identify the most discussed topics based on their semantic meaning.

Comments:
{comments_text}

Instructions:
1. Group comments that discuss similar themes or ideas (even if they use different words)
2. Identify 5-15 distinct topics
3. For each topic, provide:
   - A clear, concise topic name (2-4 words)
   - Count of comments that belong to this topic
   - A 1-2 sentence insight explaining what this topic is about

Return ONLY a JSON object with this exact structure:
{{
  "topics": [
    {{
      "topic": "<topic name>",
      "comment_count": <integer count>,
      "insight": "<1-2 sentence explanation>"
    }}
  ]
}}

Topics should be ordered by comment_count (highest first). Ensure all comment counts sum to approximately {total_comments}."""
        
        try:
            result = await self.gpt_service.generate_json_response(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.4
            )
            
            topics_data = result.get("topics", [])
            if not topics_data:
                return [{
                    "topic": "General Discussion",
                    "comment_count": total_comments,
                    "percentage": 100.0,
                    "explanation": "No distinct topics identified from the comments."
                }]
            
            # Format and validate topics
            formatted_topics = []
            for topic in topics_data:
                if isinstance(topic, dict):
                    comment_count = int(topic.get("comment_count", 0))
                    if comment_count > 0:
                        percentage = round((comment_count / total_comments * 100), 1) if total_comments > 0 else 0.0
                        formatted_topics.append({
                            "topic": str(topic.get("topic", "Unknown Topic")),
                            "comment_count": comment_count,
                            "percentage": percentage,
                            "explanation": str(topic.get("insight", "Topic identified through semantic analysis."))
                        })
            
            # Sort by comment_count descending
            formatted_topics.sort(key=lambda t: (-t["comment_count"], t["topic"]))
            
            # Update top topic explanation
            if formatted_topics:
                top = formatted_topics[0]
                top["explanation"] = (
                    f"This is the most talked topic, mentioned in {top['comment_count']} out of {total_comments} comments "
                    f"(~{top['percentage']}%). {top.get('explanation', '')}"
                )
            
            return formatted_topics if formatted_topics else [{
                "topic": "General Discussion",
                "comment_count": total_comments,
                "percentage": 100.0,
                "explanation": "No valid topics extracted from GPT analysis."
            }]
        
        except Exception as e:
            print(f"GPT topic extraction error: {e}")
            return [{
                "topic": "General Discussion",
                "comment_count": total_comments,
                "percentage": 100.0,
                "explanation": f"Error during topic analysis: {str(e)}"
            }]
    
    async def _extract_topics_batched(self, texts: List[str], total_comments: int) -> List[Dict[str, Any]]:
        """Extract topics from large datasets by processing in batches"""
        # Split into batches
        batches = [
            texts[i:i + self.MAX_COMMENTS_PER_BATCH]
            for i in range(0, len(texts), self.MAX_COMMENTS_PER_BATCH)
        ]
        
        # Process batches in parallel
        batch_results = await asyncio.gather(
            *[self._extract_topics_single_batch(batch, len(batch)) for batch in batches],
            return_exceptions=True
        )
        
        # Combine results
        all_topics: Dict[str, Dict[str, Any]] = {}
        
        for batch_result in batch_results:
            if isinstance(batch_result, Exception):
                continue
            
            for topic in batch_result:
                topic_name = topic["topic"]
                if topic_name in all_topics:
                    # Merge: add comment counts
                    all_topics[topic_name]["comment_count"] += topic["comment_count"]
                else:
                    all_topics[topic_name] = {
                        "topic": topic_name,
                        "comment_count": topic["comment_count"],
                        "explanation": topic["explanation"]
                    }
        
        # Recalculate percentages
        formatted_topics = []
        for topic_data in all_topics.values():
            percentage = round((topic_data["comment_count"] / total_comments * 100), 1)
            formatted_topics.append({
                "topic": topic_data["topic"],
                "comment_count": topic_data["comment_count"],
                "percentage": percentage,
                "explanation": topic_data["explanation"]
            })
        
        # Sort by comment_count descending
        formatted_topics.sort(key=lambda t: (-t["comment_count"], t["topic"]))
        
        return formatted_topics if formatted_topics else [{
            "topic": "General Discussion",
            "comment_count": total_comments,
            "percentage": 100.0,
            "explanation": "No topics identified from batched analysis."
        }]
    
    async def summarize_comments_via_openai(self, texts: List[str]) -> str:
        """Summarize comments using OpenAI GPT"""
        if not texts or self.gpt_service is None:
            return "Unable to generate summary."
        
        # Limit to first 200 comments for summary
        sample_texts = texts[:200]
        comments_text = "\n".join([f"- {comment}" for comment in sample_texts])
        
        system_prompt = "You are an expert summarizer. Create concise summaries of comment discussions."
        user_prompt = f"""Summarize the main themes and discussions from these comments in 2-3 sentences:

{comments_text}

Summary:"""
        
        try:
            summary = await self.gpt_service.generate_response(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.5,
                max_tokens=200,
                json_mode=False
            )
            return summary.strip()
        except Exception as e:
            return f"Summary generation error: {str(e)}"
    
    async def cluster_by_prompt_analysis(self, texts: List[str], cluster_prompt: str) -> List[Dict[str, Any]]:
        """Cluster comments based on a custom prompt/analysis criteria"""
        if not texts or self.gpt_service is None:
            return []
        
        comments_text = "\n".join([f"{i+1}. {comment}" for i, comment in enumerate(texts[:100])])
        
        system_prompt = "You are an expert comment analyst. Group comments based on the specified criteria."
        user_prompt = f"""{cluster_prompt}

Comments:
{comments_text}

Return a JSON object with clusters:
{{
  "clusters": [
    {{
      "name": "<cluster name>",
      "comments": [<list of comment indices>],
      "description": "<brief description>"
    }}
  ]
}}"""
        
        try:
            result = await self.gpt_service.generate_json_response(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.4
            )
            return result.get("clusters", [])
        except Exception as e:
            print(f"Cluster analysis error: {e}")
            return []
    
    async def generate_final_insight(
        self,
        comments: List[Union[Dict[str, Any], str]],
        sentiment_data: Dict[str, Any],
        topics_data: List[Dict[str, Any]],
        most_talked_topics_data: List[Dict[str, Any]],
        viral_data: List[Dict[str, Any]],
        questions_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate final analytical insight
        """
        texts = self._extract_texts(comments)
        
        system_prompt, user_prompt = get_final_insight_prompt(
            texts, sentiment_data, topics_data, most_talked_topics_data, viral_data, questions_data
        )
        
        try:
            result = await self.gpt_service.generate_json_response(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.7
            )
            
            return {
                "summary": str(result.get("summary", "")),
                "key_findings": [str(f) for f in result.get("key_findings", [])],
                "patterns": [str(p) for p in result.get("patterns", [])],
                "insights": [str(i) for i in result.get("insights", [])]
            }
        
        except Exception as e:
            print(f"Final insight generation error: {e}")
            return {
                "summary": "Analysis completed.",
                "key_findings": [],
                "patterns": [],
                "insights": []
            }
    
    async def analyze_comprehensive(self, comments: List[Union[Dict[str, Any], str]]) -> Dict[str, Any]:
        """
        Perform comprehensive analysis
        """
        if not comments:
            return {
                "error": "No comments provided",
                "sentiment": {"positive": 0, "neutral": 0, "negative": 0, "total": 0},
                "topics": [],
                "most_talked_topics": [],
                "viral_comments": [],
                "repeated_questions": [],
                "final_insight": {}
            }
        
        # Run in parallel
        sentiment_task = self.analyze_sentiment(comments)
        topics_task = self.extract_topics(comments)
        most_talked_topics_task = self.extract_most_talked_topics(comments)
        viral_task = self.detect_viral_comments(comments)
        questions_task = self.detect_repeated_questions(comments)
        
        sentiment_data, topics_data, most_talked_topics_data, viral_data, questions_data = await asyncio.gather(
            sentiment_task,
            topics_task,
            most_talked_topics_task,
            viral_task,
            questions_task,
            return_exceptions=True
        )
        
        # Error handling
        if isinstance(sentiment_data, Exception): sentiment_data = {}
        if isinstance(topics_data, Exception): topics_data = []
        if isinstance(most_talked_topics_data, Exception): most_talked_topics_data = []
        if isinstance(viral_data, Exception): viral_data = []
        if isinstance(questions_data, Exception): questions_data = []
        
        # Calculate sentiment stats
        total = sentiment_data.get("total", len(comments))
        if total > 0:
            sentiment_percentages = {
                "positive": round((sentiment_data.get("positive", 0) / total) * 100, 1),
                "neutral": round((sentiment_data.get("neutral", 0) / total) * 100, 1),
                "negative": round((sentiment_data.get("negative", 0) / total) * 100, 1),
                "total": total
            }
        else:
            sentiment_percentages = {"positive": 0, "neutral": 0, "negative": 0, "total": 0}
        
        # Final Insight
        final_insight = await self.generate_final_insight(
            comments, sentiment_percentages, topics_data, most_talked_topics_data, viral_data, questions_data
        )
        
        # Sample comments (text only)
        texts = self._extract_texts(comments)
        
        return {
            "sentiment": sentiment_percentages,
            "topics": topics_data,
            "most_talked_topics": most_talked_topics_data,
            "viral_comments": viral_data,
            "repeated_questions": questions_data,
            "final_insight": final_insight,
            "total_comments_analyzed": len(comments),
            "sample_comments": texts[:50]
        }

    def _embed_text(self, text: str) -> np.ndarray:
        key = text.strip()
        if key in self._embedding_cache:
            return self._embedding_cache[key]
        vec = self._embed_model.encode([key], convert_to_numpy=True, normalize_embeddings=True)[0]
        self._embedding_cache[key] = vec
        return vec

    def _preprocess_for_embedding(self, t: str) -> str:
        x = re.sub(r"[\U0001F300-\U0001F6FF\U0001F900-\U0001FAFF\U0001F1E6-\U0001F1FF\U00002700-\U000027BF]+", " ", t)
        x = re.sub(r"\s+", " ", x)
        return x.strip()

    async def answer_question_from_comments(self, question: str, comments: List[Union[Dict[str, Any], str]]) -> Dict[str, Any]:
        texts = self._extract_texts(comments)
        texts = [self._preprocess_for_embedding(t) for t in texts if t and t.strip()]
        if not texts or not question or not str(question).strip():
            return {
                "question": str(question),
                "answer": "Comments do not provide enough information to answer this question.",
                "evidence_comments": []
            }
        q_clean = self._preprocess_for_embedding(str(question))
        analytical_terms = [
            "most important topic","most discussed","mainly discussing","main topic",
            "dominant theme","top topic","popular topic","what are people talking",
            "which topic should i make a new video","trend","trending","commonly discussed"
        ]
        def is_analytical_question(q: str) -> bool:
            ql = q.lower()
            for t in analytical_terms:
                if t in ql:
                    return True
            if ql.startswith(("what are people","what people","which topic","most topic","most important","most discussed")):
                return True
            return False
        if is_analytical_question(q_clean):
            clusters = self.topic_clusterer.cluster_comments(texts)
            if not clusters:
                return {
                    "question": str(question),
                    "answer": "Comments do not provide enough information to answer this question.",
                    "evidence_comments": []
                }
            top_cluster = clusters[0]
            count = int(top_cluster.get("count", 0))
            reps = top_cluster.get("representative_comments", []) or top_cluster.get("all_comments", [])
            coverage = round((count / max(1, len(texts))) * 100, 1)
            rep = reps[0] if reps else ""
            answer = f"Based on the comments, the most discussed topic appears to be reflected by: {rep} (covering ~{coverage}% of comments)."
            return {
                "question": str(question),
                "answer": answer,
                "evidence_comments": reps[:5]
            }
        q_vec = self._embed_text(q_clean)
        vecs = [self._embed_text(t) for t in texts]
        sims = [float(np.dot(q_vec, v)) for v in vecs]
        indexed = list(enumerate(sims))
        indexed.sort(key=lambda x: x[1], reverse=True)
        top_k = min(10, len(indexed))
        top = indexed[:top_k]
        evidence = []
        for idx, sim in top:
            if sim < 0.45:
                continue
            evidence.append(texts[idx])
        if not evidence:
            return {
                "question": str(question),
                "answer": "Comments do not provide enough information to answer this question.",
                "evidence_comments": []
            }
        rep = min(evidence, key=lambda x: len(x.strip()))
        answer = f"Based on the comments, {rep}"
        return {
            "question": str(question),
            "answer": answer,
            "evidence_comments": evidence[:5]
        }

    async def analyze_comprehensive_batched(self, comments: List[Union[Dict[str, Any], str]], batch_size: int = 250) -> Dict[str, Any]:
        if not comments:
            return {
                "error": "No comments provided",
                "sentiment": {"positive": 0, "neutral": 0, "negative": 0, "total": 0},
                "topics": [],
                "most_talked_topics": [],
                "viral_comments": [],
                "repeated_questions": [],
                "final_insight": {}
            }
        texts_all = self._extract_texts(comments)
        batches = []
        batch = []
        for c in comments:
            batch.append(c)
            if len(batch) >= batch_size:
                batches.append(batch)
                batch = []
        if batch:
            batches.append(batch)
        pos_sum = 0
        neu_sum = 0
        neg_sum = 0
        total_sum = 0
        topics_agg: Dict[str, Dict[str, Any]] = {}
        viral_all: List[Dict[str, Any]] = []
        questions_all_texts: List[str] = []
        for b in batches:
            sentiment_data = await self.analyze_sentiment(b)
            pos_sum += int(sentiment_data.get("positive", 0))
            neu_sum += int(sentiment_data.get("neutral", 0))
            neg_sum += int(sentiment_data.get("negative", 0))
            total_sum += int(sentiment_data.get("total", len(b)))
            topics_list = await self.extract_topics(b)
            for t in topics_list:
                name = str(t.get("topic", "General")).strip()
                count = int(t.get("comment_count", 0))
                if name not in topics_agg:
                    topics_agg[name] = {"topic": name, "comment_count": count, "explanation": str(t.get("explanation", ""))}
                else:
                    topics_agg[name]["comment_count"] += count
            viral_batch = await self.detect_viral_comments(b)
            viral_all.extend(viral_batch)
            questions_batch = await self.detect_repeated_questions(b)
            for q in questions_batch:
                qt = str(q.get("question_text", "")).strip()
                rc = int(q.get("repetition_count", 0))
                if qt and rc > 0:
                    for _ in range(rc):
                        questions_all_texts.append(qt)
        sentiment_percentages = {"positive": 0, "neutral": 0, "negative": 0, "total": 0}
        if total_sum > 0:
            sentiment_percentages = {
                "positive": round((pos_sum / total_sum) * 100, 1),
                "neutral": round((neu_sum / total_sum) * 100, 1),
                "negative": round((neg_sum / total_sum) * 100, 1),
                "total": total_sum
            }
        merged_topics = []
        for t in topics_agg.values():
            pct = round((t["comment_count"] / total_sum * 100), 1) if total_sum > 0 else 0.0
            merged_topics.append({
                "topic": t["topic"],
                "comment_count": t["comment_count"],
                "percentage": pct,
                "explanation": t.get("explanation", "")
            })
        merged_topics.sort(key=lambda x: (-x["comment_count"], x["topic"]))
        most_talked_topics = merged_topics[:10]
        viral_all.sort(key=lambda v: float(v.get("score", 0)), reverse=True)
        questions_merged = await self.detect_repeated_questions(questions_all_texts) if questions_all_texts else []
        final_insight = await self.generate_final_insight(
            comments[:200],
            sentiment_percentages,
            merged_topics,
            most_talked_topics,
            viral_all[:20],
            questions_merged
        )
        return {
            "sentiment": sentiment_percentages,
            "topics": merged_topics,
            "most_talked_topics": most_talked_topics,
            "viral_comments": viral_all[:20],
            "repeated_questions": questions_merged,
            "final_insight": final_insight,
            "total_comments_analyzed": len(texts_all),
            "sample_comments": texts_all[:50]
        }

    async def analyze_comprehensive_full_batched(self, comments: List[Union[Dict[str, Any], str]], batch_size: int = 250) -> Dict[str, Any]:
        if not comments:
            return {
                "error": "No comments provided",
                "sentiment": {"positive": 0, "neutral": 0, "negative": 0, "total": 0},
                "topics": [],
                "most_talked_topics": [],
                "viral_comments": [],
                "repeated_questions": [],
                "final_insight": {}
            }

        total_comments = len(comments)
        sample_comments = self._extract_texts(comments[:50])
        total_batches = (total_comments + batch_size - 1) // batch_size if batch_size > 0 else 0

        pos_sum = 0
        neu_sum = 0
        neg_sum = 0
        sentiment_total_sum = 0

        topics_agg: Dict[str, Dict[str, Any]] = {}
        viral_all: List[Dict[str, Any]] = []
        questions_all_texts: List[str] = []
        warnings: List[Dict[str, Any]] = []

        processed_batches = 0
        for batch_start in range(0, total_comments, batch_size):
            processed_batches += 1
            b = comments[batch_start:batch_start + batch_size]

            try:
                sentiment_data = await self.analyze_sentiment(b)
                pos_sum += int(sentiment_data.get("positive", 0))
                neu_sum += int(sentiment_data.get("neutral", 0))
                neg_sum += int(sentiment_data.get("negative", 0))
                sentiment_total_sum += int(sentiment_data.get("total", len(b)))
            except Exception as e:
                warnings.append({
                    "stage": "sentiment",
                    "batch_index": processed_batches,
                    "error": str(e)
                })

            try:
                topics_list = await self.extract_topics(b)
                for t in topics_list:
                    name = str(t.get("topic", "General")).strip()
                    count = int(t.get("comment_count", 0))
                    if name not in topics_agg:
                        topics_agg[name] = {
                            "topic": name,
                            "comment_count": count,
                            "explanation": str(t.get("explanation", ""))
                        }
                    else:
                        topics_agg[name]["comment_count"] += count
            except Exception as e:
                warnings.append({
                    "stage": "topics",
                    "batch_index": processed_batches,
                    "error": str(e)
                })

            try:
                viral_batch = await self.detect_viral_comments(b)
                viral_all.extend(viral_batch)
            except Exception as e:
                warnings.append({
                    "stage": "viral",
                    "batch_index": processed_batches,
                    "error": str(e)
                })

            try:
                questions_batch = await self.detect_repeated_questions(b)
                for q in questions_batch:
                    qt = str(q.get("question_text", "")).strip()
                    rc = int(q.get("repetition_count", 0))
                    if qt and rc > 0:
                        for _ in range(rc):
                            questions_all_texts.append(qt)
            except Exception as e:
                warnings.append({
                    "stage": "questions",
                    "batch_index": processed_batches,
                    "error": str(e)
                })

        sentiment_percentages = {"positive": 0, "neutral": 0, "negative": 0, "total": 0}
        if sentiment_total_sum > 0:
            sentiment_percentages = {
                "positive": round((pos_sum / sentiment_total_sum) * 100, 1),
                "neutral": round((neu_sum / sentiment_total_sum) * 100, 1),
                "negative": round((neg_sum / sentiment_total_sum) * 100, 1),
                "total": sentiment_total_sum
            }

        merged_topics = []
        for t in topics_agg.values():
            pct = round((t["comment_count"] / total_comments * 100), 1) if total_comments > 0 else 0.0
            merged_topics.append({
                "topic": t["topic"],
                "comment_count": t["comment_count"],
                "percentage": pct,
                "explanation": t.get("explanation", "")
            })
        merged_topics.sort(key=lambda x: (-x["comment_count"], x["topic"]))

        most_talked_topics = merged_topics[:10]

        viral_all.sort(key=lambda v: float(v.get("score", 0)), reverse=True)
        viral_top = viral_all[:20]

        questions_merged = await self.detect_repeated_questions(questions_all_texts) if questions_all_texts else []

        final_insight = await self.generate_final_insight(
            [],
            sentiment_percentages,
            merged_topics,
            most_talked_topics,
            viral_top,
            questions_merged
        )

        return {
            "sentiment": sentiment_percentages,
            "topics": merged_topics,
            "most_talked_topics": most_talked_topics,
            "viral_comments": viral_top,
            "repeated_questions": questions_merged,
            "final_insight": final_insight,
            "total_comments_analyzed": total_comments,
            "sample_comments": sample_comments,
            "partial": bool(warnings),
            "analysis_warnings": warnings,
            "progress": {
                "total_comments": total_comments,
                "processed_batches": processed_batches,
                "total_batches": total_batches,
                "batch_size": batch_size
            }
        }
