"""FastAPI Application: REST & WebSocket endpoints for the NLP Text Normalization & Routing Pipeline."""
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import json
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

from src.pipeline.coordinator import PipelineCoordinator
from src.config import STATIC_DIR, MODELS_DIR, DEPARTMENT_MAPPING, CONFIDENCE_THRESHOLD

app = FastAPI(
    title="NLP Query Normalization & Routing Engine",
    description="Statistical NLP pipeline for text normalization, context-aware spelling correction, POS/lemmatization, critical clause extraction, and Naive Bayes query routing.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize coordinator
coordinator = PipelineCoordinator()

@app.on_event("startup")
async def startup_event():
    """Load vocabulary, n-grams, and ML models into memory once at startup."""
    coordinator.load_artifacts()


class ProcessRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Raw customer support query message")


class UpdateMappingRequest(BaseModel):
    mapping: Optional[Dict[str, str]] = None
    threshold: Optional[float] = None


@app.get("/")
async def get_index():
    """Serve the NLP pipeline web interface."""
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend index.html not found.")
    return FileResponse(index_file)


@app.get("/style.css")
async def get_style():
    """Serve stylesheet at root for parity with static hosting."""
    css_file = STATIC_DIR / "style.css"
    if not css_file.exists():
        raise HTTPException(status_code=404, detail="Stylesheet not found.")
    return FileResponse(css_file)


@app.get("/app.js")
async def get_script():
    """Serve client script at root for parity with static hosting."""
    js_file = STATIC_DIR / "app.js"
    if not js_file.exists():
        raise HTTPException(status_code=404, detail="Script not found.")
    return FileResponse(js_file)


@app.post("/api/process")
async def process_query(request: ProcessRequest):
    """
    REST endpoint to process a raw text query through the 6-step statistical NLP pipeline.
    """
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    
    result = coordinator.process_message(request.message)
    return result


@app.get("/api/metrics")
async def get_metrics():
    """Returns evaluation metrics, cross-validation scores, and confusion matrix."""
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


@app.get("/api/config")
async def get_config():
    """Returns the active department routing table and confidence threshold."""
    return {
        "department_mapping": coordinator.classifier.department_mapping if coordinator.classifier else DEPARTMENT_MAPPING,
        "confidence_threshold": coordinator.classifier.confidence_threshold if coordinator.classifier else CONFIDENCE_THRESHOLD,
        "categories": list(DEPARTMENT_MAPPING.keys())
    }


@app.post("/api/config")
async def update_config(req: UpdateMappingRequest):
    """Dynamically update department mapping and confidence threshold."""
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


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time chat with progressive step-by-step pipeline updates.
    """
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
                raw_message = payload.get("message", "").strip()
            except Exception:
                raw_message = data.strip()

            if not raw_message:
                await websocket.send_json({"error": "Empty message received."})
                continue

            # Stream progressive status
            await websocket.send_json({
                "type": "stage_update",
                "stage": "step_1_clean",
                "message": "Step 1: Normalizing text and handling symbols/emojis..."
            })
            await asyncio.sleep(0.05)

            await websocket.send_json({
                "type": "stage_update",
                "stage": "step_2_spelling",
                "message": "Step 2: Detecting typos and calculating context-aware edit distance..."
            })
            await asyncio.sleep(0.05)

            await websocket.send_json({
                "type": "stage_update",
                "stage": "step_3_linguistics",
                "message": "Step 3: Lemmatizing words & extracting nouns/verbs POS tags..."
            })
            await asyncio.sleep(0.05)

            await websocket.send_json({
                "type": "stage_update",
                "stage": "step_4_clauses",
                "message": "Step 4: Computing N-gram typicality & extracting critical clauses..."
            })
            await asyncio.sleep(0.05)

            await websocket.send_json({
                "type": "stage_update",
                "stage": "step_5_6_routing",
                "message": "Step 5 & 6: Running Naive Bayes classifier & department routing..."
            })

            # Process full message
            result = coordinator.process_message(raw_message)

            await websocket.send_json({
                "type": "stage_update",
                "stage": "step_7_response",
                "message": "Step 7: Generating deterministic template response..."
            })
            await asyncio.sleep(0.05)

            # Send complete result payload
            await websocket.send_json({
                "type": "pipeline_complete",
                "result": result
            })

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({"type": "error", "error": str(e)})


# Mount static assets directory
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
