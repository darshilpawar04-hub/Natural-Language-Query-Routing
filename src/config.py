"""Configuration settings for the NLP Text Normalization & Query Routing Pipeline."""
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
STATIC_DIR = BASE_DIR / "static"

# Classification & Routing Settings
CONFIDENCE_THRESHOLD = 0.35  # If Naive Bayes max probability is below this, route to human review
HUMAN_REVIEW_DEPARTMENT = "Human Review / Triage Queue"

# Category to Department Mapping Table (Editable)
DEPARTMENT_MAPPING = {
    "Billing": "Finance & Billing Support",
    "Technical Issue": "Engineering & Technical Support",
    "Account Access": "Account Security & Identity Team",
    "Delivery": "Logistics & Fulfillment Team",
    "General Enquiry": "Customer Care & General Services"
}

# Categories
CATEGORIES = list(DEPARTMENT_MAPPING.keys())

