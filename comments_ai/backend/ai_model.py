import re
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

# ==========================
# 🤖 MODEL CONFIG (LOCAL)
# ==========================

MODEL_ID = "google/flan-t5-large"

print("🔄 Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)

print("🔄 Loading model...")
model = AutoModelForSeq2SeqLM.from_pretrained(
    MODEL_ID,
    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
    device_map="auto"
)

model.eval()
print("✅ Model loaded successfully")

# ==========================
# 🧹 CLEAN COMMENTS
# ==========================

def clean_comments(comments):
    cleaned = []
    for c in comments:
        if not isinstance(c, str):
            continue
        c = c.lower()
        c = re.sub(r"http\S+", "", c)
        c = re.sub(r"[^a-zA-Z0-9 ?]", "", c)
        if len(c.strip()) > 5:
            cleaned.append(c)
    return cleaned

# ==========================
# 🔍 SELECT RELEVANT COMMENTS
# ==========================

def select_relevant_comments(comments, question, limit=20):
    q_words = question.lower().split()
    relevant = [c for c in comments if any(w in c for w in q_words)]

    if not relevant:
        relevant = comments[:limit]

    return relevant[:limit]

# ==========================
# 🤖 ASK AI (LOCAL INFERENCE)
# ==========================

def ask_ai(comments, question):
    context = "\n".join(f"- {c}" for c in comments)

    prompt = f"""
Answer ONLY using the comments below.
If answer is not found, say:
"Not enough information from comments."

COMMENTS:
{context}

QUESTION:
{question}

ANSWER:
"""

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=2048
    ).to(model.device)

    with torch.inference_mode():
        outputs = model.generate(
            **inputs,
            max_new_tokens=150,
            temperature=0.3
        )

    result = tokenizer.decode(outputs[0], skip_special_tokens=True)
    return result.strip()
