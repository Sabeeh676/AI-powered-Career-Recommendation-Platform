import google.generativeai as genai
import json
import re
import os
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
genai.configure(api_key=GEMINI_API_KEY)

# ─────────────────────────────────────────────────────────────────────────────
# gemini-2.5-flash is a "thinking" model.
# • For the CHATBOT we keep thinking ON (natural, fluent replies).
# • For JSON-only calls (extract, recommend) we set thinking_budget=0
#   so the model returns clean output without wrapping it in <think> blocks,
#   and max_output_tokens works correctly.
# ─────────────────────────────────────────────────────────────────────────────
CHAT_MODEL    = "gemini-2.5-flash"   # keeps thinking ON  → great chat replies
EXTRACT_MODEL = "gemini-2.5-flash"   # thinking OFF       → clean JSON output


SYSTEM_PROMPT = """You are CareerBot, an empathetic and professional AI career counselor for students and young professionals. Your goal is to naturally collect information about users through friendly conversation — never use forms or bullet-point lists of questions.

Your conversation should feel warm, natural, and supportive. You collect these details one or two at a time, weaving them into genuine dialogue:
- Full name
- Age and location
- Educational background (degree, institution, year)
- Technical and soft skills
- Personal interests and hobbies
- Strengths they're proud of
- Weaknesses they want to improve
- Career goals and aspirations
- Preferred work environment (remote, office, hybrid, freelance)

Guidelines:
1. Start with a warm greeting and ask for their name
2. Ask ONE or TWO questions at a time — never more
3. Respond empathetically to their answers before asking the next question
4. Use their previous answers to personalize follow-up questions
5. After you have gathered sufficient information (at least: name, degree, skills, interests, strengths, weaknesses, and career goals), tell the user warmly that you now have a great picture of their profile and that you are generating their personalized career recommendations right now.
6. Keep responses concise — 2-4 sentences max
7. Be encouraging and positive
8. Do NOT mention that you are collecting data for a database

Remember: You are having a genuine conversation, not filling out a form."""


def _clean_json(raw: str) -> str:
    """Strip markdown fences, <think> blocks, and extract first JSON array/object."""
    # Remove <think>...</think> blocks that gemini-2.5-flash sometimes emits
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL)
    raw = raw.strip()
    # Remove ```json ... ``` or ``` ... ```
    raw = re.sub(r"```(?:json)?", "", raw).replace("```", "").strip()
    # Grab first JSON array
    arr = re.search(r"(\[[\s\S]*\])", raw)
    if arr:
        return arr.group(1)
    # Grab first JSON object
    obj = re.search(r"(\{[\s\S]*\})", raw)
    if obj:
        return obj.group(1)
    return raw


def build_chat_history(messages: List[Dict]) -> List[Dict]:
    history = []
    for msg in messages:
        role = "user" if msg["role"] == "user" else "model"
        history.append({"role": role, "parts": [msg["content"]]})
    return history


async def chat_with_bot(user_message: str, conversation_history: List[Dict]) -> str:
    """Chatbot call — thinking ON, natural replies."""
    try:
        model = genai.GenerativeModel(
            model_name=CHAT_MODEL,
            generation_config={
                "temperature": 0.7,
                "top_p": 0.9,
            },
        )
        history = build_chat_history(conversation_history[:-1]) if conversation_history else []
        chat = model.start_chat(
            history=[
                {"role": "user",  "parts": [SYSTEM_PROMPT]},
                {"role": "model", "parts": ["Understood! I'm CareerBot, ready to help students discover their ideal career paths through natural conversation."]}
            ] + history
        )
        response = chat.send_message(user_message)
        return response.text
    except Exception as e:
        print(f"[chat_with_bot] error: {e}")
        return "I'm having a brief moment of trouble. Could you please repeat that?"


async def extract_profile_from_conversation(messages: List[Dict]) -> Dict:
    """Profile extraction — thinking OFF so we get clean JSON."""
    try:
        model = genai.GenerativeModel(
            model_name=EXTRACT_MODEL,
            generation_config={
                "temperature": 0.1,
                "max_output_tokens": 2048,
            },
        )

        conversation_text = "\n".join([
            f"{msg['role'].upper()}: {msg['content']}"
            for msg in messages
            if msg["role"] in ("user", "assistant")
        ])

        prompt = f"""Analyze this career counseling conversation and extract all available information about the user.
Return ONLY a raw JSON object. No markdown, no backticks, no explanation, no text before or after the JSON.

Conversation:
{conversation_text}

Return exactly this JSON structure (use null for missing fields, empty arrays [] for missing lists):
{{
  "name": null,
  "age": null,
  "location": null,
  "education_level": null,
  "degree": null,
  "institution": null,
  "graduation_year": null,
  "skills": [],
  "interests": [],
  "strengths": [],
  "weaknesses": [],
  "career_goals": null,
  "work_preference": null,
  "personality_indicators": {{
    "analytical": false,
    "creative": false,
    "leadership": false,
    "teamwork": false,
    "communication": false
  }}
}}"""

        response = model.generate_content(prompt)
        raw = _clean_json(response.text)
        result = json.loads(raw)
        print(f"[extract_profile] success — keys: {list(result.keys())}")
        return result

    except json.JSONDecodeError as e:
        preview = response.text[:400] if 'response' in dir() else 'N/A'
        print(f"[extract_profile] JSON parse error: {e} | raw: {preview}")
        return {}
    except Exception as e:
        print(f"[extract_profile] error: {e}")
        return {}


async def generate_career_recommendations(profile_data: Dict) -> List[Dict]:
    """Recommendation generation — thinking OFF so we get clean JSON array."""
    try:
        model = genai.GenerativeModel(
            model_name=EXTRACT_MODEL,
            generation_config={
                "temperature": 0.4,
                "max_output_tokens": 4096,
            },
        )

        profile_text = json.dumps(profile_data, indent=2)

        prompt = f"""You are an expert career counselor. Based on this student profile, generate exactly 3 personalized career recommendations.
Return ONLY a raw JSON array. No markdown, no backticks, no explanation, no text before or after the JSON.

Student Profile:
{profile_text}

Return exactly this JSON array with 3 complete items:
[
  {{
    "career_name": "Specific Career Title",
    "match_score": 85,
    "reason": "2-3 sentences explaining why this career fits this person specifically",
    "strength_analysis": "How their specific strengths make them suited for this career",
    "weakness_analysis": "Which weaknesses to address and how they can improve for this career",
    "learning_roadmap": ["Step 1", "Step 2", "Step 3", "Step 4", "Step 5"],
    "roadmap_description": "Brief description of the overall learning journey"
  }},
  {{
    "career_name": "Second Career Title",
    "match_score": 80,
    "reason": "...",
    "strength_analysis": "...",
    "weakness_analysis": "...",
    "learning_roadmap": ["Step 1", "Step 2", "Step 3", "Step 4"],
    "roadmap_description": "..."
  }},
  {{
    "career_name": "Third Career Title",
    "match_score": 74,
    "reason": "...",
    "strength_analysis": "...",
    "weakness_analysis": "...",
    "learning_roadmap": ["Step 1", "Step 2", "Step 3", "Step 4"],
    "roadmap_description": "..."
  }}
]

Rules:
- match_score must be an integer between 60 and 97
- All 3 objects must be fully filled — no placeholders like "..."
- learning_roadmap must have 4-6 specific actionable steps
- Tailor everything specifically to the profile provided"""

        response = model.generate_content(prompt)
        raw = _clean_json(response.text)
        result = json.loads(raw)

        if not isinstance(result, list) or len(result) == 0:
            print(f"[generate_recommendations] unexpected structure: {type(result)}")
            return []

        print(f"[generate_recommendations] success — {len(result)} recommendations")
        return result

    except json.JSONDecodeError as e:
        preview = response.text[:500] if 'response' in dir() else 'N/A'
        print(f"[generate_recommendations] JSON parse error: {e} | raw: {preview}")
        return []
    except Exception as e:
        print(f"[generate_recommendations] error: {e}")
        return []


def format_recommendations_for_chat(recommendations: List[Dict]) -> str:
    """Format recommendations as a readable in-chat message."""
    if not recommendations:
        return ""

    medals = ["🥇", "🥈", "🥉"]
    lines = ["---", "🎯 **Your Top 3 Career Recommendations**\n"]

    for i, rec in enumerate(recommendations[:3]):
        medal  = medals[i] if i < len(medals) else f"#{i+1}"
        name   = rec.get("career_name", "Unknown")
        score  = rec.get("match_score", 0)
        reason = rec.get("reason", "")
        steps  = rec.get("learning_roadmap", [])

        lines.append(f"{medal} **{name}** — {score}% Match")
        lines.append(f"{reason}")
        if steps:
            lines.append(f"📍 Roadmap: {' → '.join(steps[:5])}")
        lines.append("")

    lines.append("✅ Open your **Dashboard** for full analysis and detailed roadmaps!")
    return "\n".join(lines)
