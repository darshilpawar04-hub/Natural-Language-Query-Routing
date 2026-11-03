"""Step 7: LLM Agent for drafting customer support responses."""
import os
import json
import urllib.request
import urllib.error
from typing import Dict, Any, Optional
from src.config import GEMINI_API_KEY, LLM_MODEL_NAME


class LLMAgent:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")

    def _call_gemini_api(self, prompt: str) -> Optional[str]:
        """Calls Google Gemini REST API directly."""
        if not self.api_key:
            return None

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{LLM_MODEL_NAME}:generateContent?key={self.api_key}"
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 350,
            }
        }
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"}
        )

        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode('utf-8'))
                candidates = result.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "").strip()
        except Exception as e:
            print(f"[LLMAgent Warning] Gemini API call failed: {e}. Using smart fallback.")
            return None

    def _generate_fallback_reply(
        self,
        critical_query: str,
        category: str,
        department: str,
        is_low_confidence: bool
    ) -> str:
        """Generates a professional, realistic fallback response based on category & department."""
        if is_low_confidence:
            return (
                f"Hello,\n\n"
                f"Thank you for contacting us. We have received your query: \"{critical_query}\". "
                f"To ensure you get the most accurate assistance, your request has been routed to our "
                f"Human Review & Triage team. A senior support specialist is reviewing your case and "
                f"will respond shortly.\n\n"
                f"Ticket Reference: #HR-{abs(hash(critical_query)) % 90000 + 10000}\n"
                f"Best regards,\nCustomer Care Operations"
            )

        responses = {
            "Billing": (
                f"Hello,\n\n"
                f"Thank you for contacting Billing & Financial Support regarding: \"{critical_query}\".\n\n"
                f"Our Finance team has opened an investigation for your account. "
                f"If this involves an unauthorized charge, duplicate deduction, or refund request, "
                f"reversals typically reflect in your issuing bank within 3 to 5 business days. "
                f"Please ensure your transaction ID is attached to this thread.\n\n"
                f"Assigned Team: {department}\n"
                f"Reference Ticket: #FIN-{abs(hash(critical_query)) % 90000 + 10000}\n"
                f"Warm regards,\nFinance & Billing Team"
            ),
            "Technical Issue": (
                f"Hello,\n\n"
                f"Thank you for reaching out to Engineering & Technical Support regarding: \"{critical_query}\".\n\n"
                f"We are sorry for the disruption. Our technical team has been notified of this error. "
                f"In the meantime, please try clearing your browser/app cache or verifying you are running "
                f"the latest release. If the issue persists, our Tier-2 engineers will review server diagnostic logs.\n\n"
                f"Assigned Team: {department}\n"
                f"Reference Ticket: #ENG-{abs(hash(critical_query)) % 90000 + 10000}\n"
                f"Warm regards,\nEngineering Support Team"
            ),
            "Account Access": (
                f"Hello,\n\n"
                f"Thank you for contacting the Account Security & Identity Team regarding: \"{critical_query}\".\n\n"
                f"We take user safety and account access very seriously. For security verification, "
                f"a one-time identity confirmation link has been queued for your registered contact method. "
                f"Never share your verification codes or passwords with anyone.\n\n"
                f"Assigned Team: {department}\n"
                f"Reference Ticket: #SEC-{abs(hash(critical_query)) % 90000 + 10000}\n"
                f"Warm regards,\nAccount Security & Identity Team"
            ),
            "Delivery": (
                f"Hello,\n\n"
                f"Thank you for contacting Logistics & Fulfillment regarding: \"{critical_query}\".\n\n"
                f"We understand how important timely parcel delivery is. Our logistics team has initiated "
                f"a carrier status trace with the regional fulfillment facility. If the shipment was delayed, "
                f"damaged, or missing items, we will arrange an expedited replacement or compensation immediately.\n\n"
                f"Assigned Team: {department}\n"
                f"Reference Ticket: #LOG-{abs(hash(critical_query)) % 90000 + 10000}\n"
                f"Warm regards,\nLogistics & Fulfillment Team"
            ),
            "General Enquiry": (
                f"Hello,\n\n"
                f"Thank you for reaching out to Customer Care regarding: \"{critical_query}\".\n\n"
                f"We are delighted to assist you with our services and policies. Our customer success "
                f"specialist has reviewed your question and our full knowledge base documentation is available "
                f"at help.example.com. A team representative will follow up with complete details.\n\n"
                f"Assigned Team: {department}\n"
                f"Reference Ticket: #CARE-{abs(hash(critical_query)) % 90000 + 10000}\n"
                f"Warm regards,\nCustomer Care Team"
            ),
        }

        return responses.get(category, responses["General Enquiry"])

    def draft_reply(
        self,
        critical_query: str,
        category: str,
        department: str,
        is_low_confidence: bool
    ) -> Dict[str, Any]:
        """
        Drafts a response using LLM (Gemini) or smart fallback.
        """
        prompt = (
            f"You are an empathetic, highly professional customer support agent at an enterprise service.\n"
            f"A customer submitted the following condensed issue: \"{critical_query}\"\n"
            f"Our internal routing system has categorized this under: \"{category}\" and assigned it to: \"{department}\".\n"
            f"{'Note: This issue has low confidence and has been escalated to human review.' if is_low_confidence else ''}\n\n"
            f"Draft a warm, reassuring, concise response (2-3 paragraphs) acknowledging their specific issue, "
            f"stating the assigned department, providing immediate next steps, and signing off politely."
        )

        llm_reply = None
        source = "local_template"

        if self.api_key:
            llm_reply = self._call_gemini_api(prompt)
            if llm_reply:
                source = f"gemini ({LLM_MODEL_NAME})"

        if not llm_reply:
            llm_reply = self._generate_fallback_reply(critical_query, category, department, is_low_confidence)

        return {
            "draft_reply": llm_reply,
            "source": source,
            "prompt_used": prompt
        }
