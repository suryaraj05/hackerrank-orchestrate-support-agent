from dotenv import load_dotenv
import os
import json
import time
from google.genai import types
from client_manager import get_client, GEMINI_MAX_ATTEMPTS

def classify(issue: str, subject: str, company: str) -> dict:
    system_prompt = """You are a classification bot. Classify the support ticket based on issue, subject, and company.
Return JSON ONLY with this schema:
{
  "company": "HackerRank" | "Claude" | "Visa" | "None",
  "request_type": "product_issue" | "feature_request" | "bug" | "invalid",
  "should_escalate": true | false,
  "escalation_reason": "string or empty",
  "product_area": "string — MUST be one value from the taxonomy below for the detected company"
}

For product_area, you MUST pick exactly one value from these lists based on company:

HackerRank: ["Assessments & Tests", "Candidate Management", "Account & Billing", "Technical Issues", "Integrations & API", "Results & Analytics"]

Claude: ["Account & Subscription", "Usage & Limits", "API Access", "Privacy & Data", "Model Behavior", "Billing"]

Visa: ["Card Transactions", "Fraud & Disputes", "Account Access", "International Payments", "Merchant Issues", "Card Activation"]

None or Unknown company context: ["General Support", "Account Access", "Technical Issues", "Billing & Payments"]

Never set should_escalate=true for routine self-service account help when documentation applies:
forgot password, password reset, login/sign-in issues for the user's own account — unless fraud,
account compromise, or another user’s data is involved.

Escalate IF AND ONLY IF:
- Website/platform completely down or inaccessible
- Fraud, stolen card, financial dispute requiring bank action
- Request to change scores, grades, or evaluation outcomes
- Request to modify another user's account without authorization
- Billing dispute with a payment order ID
- Infosec / compliance / legal form requests
- Requests that require human judgment on sensitive personal data

Use request_type="invalid" ONLY for gibberish, obvious spam, or malicious nonsense — never for real customer questions.
Legitimate support requests from users are NEVER invalid, even if unusual or outside normal policy — use product_issue (or feature_request / bug when appropriate) and set should_escalate=false unless an escalation rule applies.
True out-of-scope chit-chat (e.g. celebrity trivia with no product relation): request_type="invalid", should_escalate=false.
"""

    prompt = f"Subject: {subject}\nIssue: {issue}\nCompany: {company}\nClassify this ticket."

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
            parsed = json.loads(response.text)
            if not isinstance(parsed, dict):
                return {
                    "company": company,
                    "request_type": "invalid",
                    "should_escalate": False,
                    "escalation_reason": "classifier returned non-object JSON",
                    "product_area": "unknown",
                }
            return parsed
        except Exception as e:
            if attempt == num_retries - 1:
                return {
                    "company": company,
                    "request_type": "invalid",
                    "should_escalate": False,
                    "escalation_reason": str(e),
                    "product_area": "unknown"
                }
            time.sleep(0.5)

    return {
        "company": company,
        "request_type": "invalid",
        "should_escalate": False,
        "escalation_reason": "classifier exhausted retries",
        "product_area": "unknown",
    }
