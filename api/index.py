"""Vercel Serverless Function entry point for FastAPI."""
import sys
from pathlib import Path

# Add project root to sys.path so modules and models are found in Vercel runtime
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

from src.pipeline.coordinator import PipelineCoordinator
from src.config import DEPARTMENT_MAPPING, CONFIDENCE_THRESHOLD, MODELS_DIR

app = FastAPI(
    title="Intelligent Customer Support Agent API",
    description="Vercel Serverless Backend for NLP Auto-Correct and Query Routing",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load artifacts into memory
coordinator = PipelineCoordinator()
coordinator.load_artifacts()


class ProcessRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Customer message")


class UpdateMappingRequest(BaseModel):
    mapping: Optional[Dict[str, str]] = None
    threshold: Optional[float] = None


@app.get("/api")
@app.get("/api/health")
def health():
    return {
        "status": "online",
        "service": "customer-support-agent",
        "version": "1.0.0"
    }


@app.post("/api/process")
def process_message(request: ProcessRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    return coordinator.process_message(request.message)


@app.get("/api/config")
def get_config():
    return {
        "department_mapping": coordinator.classifier.department_mapping if coordinator.classifier else DEPARTMENT_MAPPING,
        "confidence_threshold": coordinator.classifier.confidence_threshold if coordinator.classifier else CONFIDENCE_THRESHOLD,
        "categories": list(DEPARTMENT_MAPPING.keys())
    }


@app.post("/api/config")
def update_config(req: UpdateMappingRequest):
    if coordinator.classifier:
        if req.mapping:
            coordinator.classifier.department_mapping.update(req.mapping)
        if req.threshold is not None:
            coordinator.classifier.confidence_threshold = float(req.threshold)
    return {
        "status": "success",
        "department_mapping": coordinator.classifier.department_mapping,
        "confidence_threshold": coordinator.classifier.confidence_threshold
    }


@app.get("/api/metrics")
def get_metrics():
    metrics_path = MODELS_DIR / "evaluation_report.json"
    cv_metrics_path = MODELS_DIR / "metrics.json"

    data = {}
    if metrics_path.exists():
        with open(metrics_path, "r", encoding="utf-8") as f:
            data["evaluation_report"] = json.load(f)
    if cv_metrics_path.exists():
        with open(cv_metrics_path, "r", encoding="utf-8") as f:
            data["training_metrics"] = json.load(f)

    return data
