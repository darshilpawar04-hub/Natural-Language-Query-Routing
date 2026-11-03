"""Steps 5 & 6: Naive Bayes Classification and Routing module."""
from typing import Dict, Any, List, Optional
import numpy as np
from src.config import DEPARTMENT_MAPPING, CONFIDENCE_THRESHOLD, HUMAN_REVIEW_DEPARTMENT


class SupportClassifier:
    def __init__(
        self,
        model: Any = None,
        tfidf_vectorizer: Any = None,
        confidence_threshold: float = CONFIDENCE_THRESHOLD,
        department_mapping: Optional[Dict[str, str]] = None
    ):
        self.model = model
        self.tfidf_vectorizer = tfidf_vectorizer
        self.confidence_threshold = confidence_threshold
        self.department_mapping = department_mapping or DEPARTMENT_MAPPING
        self.human_review_dept = HUMAN_REVIEW_DEPARTMENT

    def predict_and_route(self, text: str) -> Dict[str, Any]:
        """
        Classifies the text and routes to the appropriate department.
        If confidence is below threshold, routes to human review queue.
        """
        if not self.model or not self.tfidf_vectorizer:
            return {
                "category": "Unknown",
                "confidence": 0.0,
                "target_department": self.human_review_dept,
                "is_low_confidence": True,
                "routing_reason": "Classifier model not initialized.",
                "all_probabilities": {}
            }

        # Transform features
        features = self.tfidf_vectorizer.transform([text])
        probabilities = self.model.predict_proba(features)[0]
        classes = self.model.classes_

        # Map class to probability
        prob_dict = {str(c): float(round(p, 4)) for c, p in zip(classes, probabilities)}
        # Sort descending
        sorted_probs = dict(sorted(prob_dict.items(), key=lambda item: item[1], reverse=True))

        top_category = max(prob_dict, key=prob_dict.get)
        confidence = float(prob_dict[top_category])

        # Routing decision
        is_low_confidence = confidence < self.confidence_threshold

        if is_low_confidence:
            target_department = self.human_review_dept
            routing_reason = (
                f"Confidence ({confidence:.1%}) is below threshold ({self.confidence_threshold:.1%}). "
                f"Query escalated to {self.human_review_dept}."
            )
            route_status = "Escalated to Human Review"
        else:
            target_department = self.department_mapping.get(top_category, "General Support")
            routing_reason = (
                f"Classified as '{top_category}' with {confidence:.1%} confidence. "
                f"Routed directly to {target_department}."
            )
            route_status = "Directly Routed"

        return {
            "category": top_category,
            "confidence": round(confidence, 4),
            "confidence_percentage": f"{confidence * 100:.1f}%",
            "target_department": target_department,
            "route_status": route_status,
            "is_low_confidence": is_low_confidence,
            "routing_reason": routing_reason,
            "all_probabilities": sorted_probs
        }
