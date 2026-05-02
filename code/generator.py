from dotenv import load_dotenv
import os
import json
import time
from google.genai import types
from client_manager import get_client, GEMINI_MAX_ATTEMPTS


def _fallback_product_area(classification: dict) -> str:
    pa = classification.get("product_area", "General Support")
    if isinstance(pa, str) and pa.strip().lower() == "unknown":
        return "General Support"
    return pa if pa else "General Support"


def generate_response(issue: str, subject: str, company: str, chunks: list[dict], classification: dict, no_reliable_context: bool = False, forced_status: str = "replied") -> dict:
    # 2. Generation Constraint (PROMPT LEVEL)
    system_prompt = f"""You are a support agent for {company}. Write in first person as a real support agent. Answer ONLY using the provided context chunks.

Tone and style:
- For status "replied": at most 2-3 short sentences. Be warm and direct. Do not sound robotic.
- Never start with "I don't have" unless there is truly no usable context.
- Never say "based on documentation", "according to context", or similar meta-phrases.
- Good example: "To reset your password, visit the login page and click Forgot Password. You should receive an email within a few minutes."
- Bad example: "Based on the provided documentation, the password reset process involves navigating to the account recovery section as outlined in the support articles."

DO NOT:
- Use external knowledge
- Assume missing information
- Invent policies, URLs, or phone numbers
- Generalize beyond the provided documentation

IF the answer is not clearly present in the context, you MUST respond EXACTLY:
'I don't have enough information to answer this based on the provided documentation.'

If status is "escalated": one warm sentence acknowledging the issue, then one sentence that a specialist will follow up soon.
If status is "replied", be direct and helpful based ONLY on context (2-3 sentences max).

Return JSON ONLY:
{{
  "status": "{forced_status}",
  "product_area": "{classification.get('product_area', 'General Support')}",
  "response": "string - user-facing answer",
  "justification": "string - internal reasoning",
  "request_type": "{classification.get('request_type', 'product_issue')}"
}}
"""

    context_str = ""
    if no_reliable_context:
        # 1. Retrieval Guard (Integration)
        # If we already know context is unreliable, we don't provide any chunks to the model
        context_str = "\n[SYSTEM WARNING: NO RELIABLE CONTEXT FOUND. DO NOT ATTEMPT TO ANSWER THE ISSUE.]\n"
    else:
        for i, c in enumerate(chunks):
            context_str += f"\n[CONTEXT {i+1}]\n{c.get('text', '')}\n"

    prompt = f"""Subject: {subject}
Issue: {issue}
Instruction: You MUST generate a response where status is "{forced_status}".

{context_str}
"""

    num_retries = GEMINI_MAX_ATTEMPTS
    for attempt in range(num_retries):
        try:
            client = get_client()
            response = client.models.generate_content(
                model="gemini-2.0-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.0,
                    response_mime_type="application/json"
                )
            )
            res_json = json.loads(response.text)
            if not isinstance(res_json, dict):
                res_json = {
                    "status": forced_status,
                    "product_area": _fallback_product_area(classification),
                    "response": "Error occurred during generation.",
                    "justification": "generator returned non-object JSON",
                    "request_type": classification.get("request_type", "product_issue"),
                }
            res_json["status"] = forced_status
            return res_json
        except Exception as e:
            print(f"Generator attempt {attempt} failed: {e}")
            if attempt == num_retries - 1:
                return {
                    "status": forced_status,
                    "product_area": _fallback_product_area(classification),
                    "response": "Error occurred during generation.",
                    "justification": str(e),
                    "request_type": classification.get("request_type", "product_issue"),
                }
            err_s = str(e)
            if "429" in err_s or "RESOURCE_EXHAUSTED" in err_s:
                time.sleep(45)
            else:
                time.sleep(3)

    return {
        "status": forced_status,
        "product_area": _fallback_product_area(classification),
        "response": "Error occurred during generation.",
        "justification": "generator exhausted retries or no API keys configured",
        "request_type": classification.get("request_type", "product_issue"),
    }
