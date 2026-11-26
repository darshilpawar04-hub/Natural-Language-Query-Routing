"""Step 7: Deterministic Template-Based Response Generator (Rule-Based NLG)."""
import zlib
from typing import Dict, Any


class ResponseGenerator:
    """Generates structured support responses from extracted NLP features without external LLMs."""

    def _ticket_number(self, critical_query: str) -> int:
        # Stable deterministic 5-digit reference across runs
        return (zlib.crc32(critical_query.encode("utf-8")) % 90000) + 10000

    def generate(
        self,
        critical_query: str,
        category: str,
        department: str,
        is_low_confidence: bool,
    ) -> Dict[str, Any]:
        """Generates a deterministic template response from the condensed query, category, and routing queue."""
        ref_num = self._ticket_number(critical_query)

        if is_low_confidence:
            ticket_ref = f"#HR-{ref_num}"
            reply = (
                f"Hello,\n\n"
                f"Thank you for contacting us. We have received your query: \"{critical_query}\". "
                f"To ensure you get the most accurate assistance, your request has been routed to our "
                f"Human Review & Triage team. A senior support specialist is reviewing your case and "
                f"will respond shortly.\n\n"
                f"Ticket Reference: {ticket_ref}\n"
                f"Best regards,\nCustomer Care Operations"
            )
            return {
                "generated_response": reply,
                "ticket_reference": ticket_ref,
                "template_category": "Human Review",
            }

        prefix_map = {
            "Billing": "FIN",
            "Technical Issue": "ENG",
            "Account Access": "SEC",
            "Delivery": "LOG",
            "General Enquiry": "CARE",
        }
        prefix = prefix_map.get(category, "CARE")
        ticket_ref = f"#{prefix}-{ref_num}"

        templates = {
            "Billing": (
                f"Hello,\n\n"
                f"Thank you for contacting Billing & Financial Support regarding: \"{critical_query}\".\n\n"
                f"Our Finance team has opened an investigation for your account. "
                f"If this involves an unauthorized charge, duplicate deduction, or refund request, "
                f"reversals typically reflect in your issuing bank within 3 to 5 business days. "
                f"Please ensure your transaction ID is attached to this thread.\n\n"
                f"Assigned Team: {department}\n"
                f"Ticket Reference: {ticket_ref}\n"
                f"Best regards,\nFinance & Billing Team"
            ),
            "Technical Issue": (
                f"Hello,\n\n"
                f"Thank you for reaching out to Engineering & Technical Support regarding: \"{critical_query}\".\n\n"
                f"We are sorry for the disruption. Our technical team has been notified of this error. "
                f"In the meantime, please try clearing your browser/app cache or verifying you are running "
                f"the latest release. If the issue persists, our Tier-2 engineers will review server diagnostic logs.\n\n"
                f"Assigned Team: {department}\n"
                f"Ticket Reference: {ticket_ref}\n"
                f"Best regards,\nEngineering Support Team"
            ),
            "Account Access": (
                f"Hello,\n\n"
                f"Thank you for contacting the Account Security & Identity Team regarding: \"{critical_query}\".\n\n"
                f"We take user safety and account access very seriously. For security verification, "
                f"a one-time identity confirmation link has been queued for your registered contact method. "
                f"Never share your verification codes or passwords with anyone.\n\n"
                f"Assigned Team: {department}\n"
                f"Ticket Reference: {ticket_ref}\n"
                f"Best regards,\nAccount Security & Identity Team"
            ),
            "Delivery": (
                f"Hello,\n\n"
                f"Thank you for contacting Logistics & Fulfillment regarding: \"{critical_query}\".\n\n"
                f"We understand how important timely parcel delivery is. Our logistics team has initiated "
                f"a carrier status trace with the regional fulfillment facility. If the shipment was delayed, "
                f"damaged, or missing items, we will arrange an expedited replacement or compensation immediately.\n\n"
                f"Assigned Team: {department}\n"
                f"Ticket Reference: {ticket_ref}\n"
                f"Best regards,\nLogistics & Fulfillment Team"
            ),
            "General Enquiry": (
                f"Hello,\n\n"
                f"Thank you for reaching out to Customer Care regarding: \"{critical_query}\".\n\n"
                f"We have reviewed your question and routed it to a customer care specialist "
                f"for follow-up with full policy and service details.\n\n"
                f"Assigned Team: {department}\n"
                f"Ticket Reference: {ticket_ref}\n"
                f"Best regards,\nCustomer Care Team"
            ),
        }

        reply = templates.get(category, templates["General Enquiry"])
        return {
            "generated_response": reply,
            "ticket_reference": ticket_ref,
            "template_category": category,
        }
