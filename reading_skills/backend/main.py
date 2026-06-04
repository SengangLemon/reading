"""
CSAT English Reading Analyzer — FastAPI server
"""
import os
import logging
from typing import Optional, List

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.db import (
    init_db, create_passage, get_passage_by_id,
    get_passages_by_filters, update_passage, delete_passage,
    save_analysis, get_analysis,
)
from backend.analyzer import PassageAnalyzer, QUESTION_TYPES, SOLVING_TECHNIQUES

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="CSAT English Reading Analyzer",
    description="수능/평가원 영어 독해 지문 분석 & 풀이기법 튜토링 API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()
    logger.info("DB ready.")


# ── Schemas ───────────────────────────────────────────────────────────────────

class PassageIn(BaseModel):
    year:                int
    month:               int
    question_number:     int
    question_type:       str
    passage_text:        str
    question_text:       Optional[str] = None
    options:             Optional[List[str]] = None
    answer:              Optional[int] = None
    korean_explanation:  Optional[str] = None
    source:              Optional[str] = None

class AnalyzeIn(BaseModel):
    passage_text:   str
    question_type:  Optional[str] = None
    question_text:  Optional[str] = None
    options:        Optional[List[str]] = None

class SubmitIn(BaseModel):
    passage_id:       int
    submitted_answer: int


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
def root():
    return {"status": "running", "service": "CSAT English Reading Analyzer"}


# ── Metadata ──────────────────────────────────────────────────────────────────

@app.get("/question-types", tags=["Meta"])
def list_question_types():
    return [{"code": k, **v} for k, v in QUESTION_TYPES.items()]

@app.get("/solving-techniques", tags=["Meta"])
def list_solving_techniques():
    return [{"code": k, **v} for k, v in SOLVING_TECHNIQUES.items()]


# ── Passages CRUD ─────────────────────────────────────────────────────────────

@app.post("/passages", status_code=201, tags=["Passages"])
def add_passage(p: PassageIn):
    if p.question_type not in QUESTION_TYPES:
        raise HTTPException(400, f"유효하지 않은 유형: {p.question_type}. 사용 가능: {list(QUESTION_TYPES)}")
    row = create_passage(**p.model_dump())
    return row

@app.get("/passages", tags=["Passages"])
def list_passages(
    year:          Optional[int] = Query(None),
    month:         Optional[int] = Query(None),
    question_type: Optional[str] = Query(None),
    keyword:       Optional[str] = Query(None),
    page:          int = Query(1, ge=1),
    page_size:     int = Query(10, ge=1, le=50),
):
    total, items = get_passages_by_filters(year, month, question_type, keyword, page, page_size)
    return {"total": total, "page": page, "page_size": page_size, "items": items}

@app.get("/passages/{passage_id}", tags=["Passages"])
def get_passage(passage_id: int):
    row = get_passage_by_id(passage_id)
    if not row:
        raise HTTPException(404, f"지문 ID {passage_id} 없음")
    return row

@app.put("/passages/{passage_id}", tags=["Passages"])
def edit_passage(passage_id: int, p: PassageIn):
    if not get_passage_by_id(passage_id):
        raise HTTPException(404, f"지문 ID {passage_id} 없음")
    return update_passage(passage_id, **p.model_dump(exclude_unset=True))

@app.delete("/passages/{passage_id}", status_code=204, tags=["Passages"])
def remove_passage(passage_id: int):
    if not get_passage_by_id(passage_id):
        raise HTTPException(404, f"지문 ID {passage_id} 없음")
    delete_passage(passage_id)


# ── Analysis ──────────────────────────────────────────────────────────────────

@app.post("/analyze", tags=["Analysis"])
def analyze_text(req: AnalyzeIn):
    analyzer = PassageAnalyzer()
    return analyzer.analyze(
        passage_text=req.passage_text,
        question_type=req.question_type,
        question_text=req.question_text,
        options=req.options,
    )

@app.post("/passages/{passage_id}/analyze", tags=["Analysis"])
def analyze_saved(passage_id: int):
    row = get_passage_by_id(passage_id)
    if not row:
        raise HTTPException(404, f"지문 ID {passage_id} 없음")
    analyzer = PassageAnalyzer()
    result = analyzer.analyze(
        passage_text=row["passage_text"],
        question_type=row["question_type"],
    )
    save_analysis(passage_id, result)
    return {"passage_id": passage_id, **result}

@app.get("/passages/{passage_id}/analysis", tags=["Analysis"])
def get_saved_analysis(passage_id: int):
    result = get_analysis(passage_id)
    if not result:
        raise HTTPException(404, "분석 결과 없음. 먼저 /analyze 호출 필요.")
    return {"passage_id": passage_id, **result}


# ── Practice ──────────────────────────────────────────────────────────────────

@app.post("/submit", tags=["Practice"])
def submit_answer(req: SubmitIn):
    row = get_passage_by_id(req.passage_id)
    if not row:
        raise HTTPException(404, f"지문 ID {req.passage_id} 없음")
    is_correct = (row.get("answer") == req.submitted_answer) if row.get("answer") else None
    type_info  = QUESTION_TYPES.get(row["question_type"], {})
    tip = type_info.get("key_techniques", ["지문에서 근거를 찾아 검증하세요."])[0]
    return {
        "passage_id":       req.passage_id,
        "submitted_answer": req.submitted_answer,
        "correct_answer":   row.get("answer"),
        "is_correct":       is_correct,
        "explanation":      row.get("korean_explanation"),
        "solving_tip":      tip,
    }


# ── Frontend ──────────────────────────────────────────────────────────────────

_frontend = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(_frontend):
    app.mount("/static", StaticFiles(directory=_frontend), name="static")

    @app.get("/ui", include_in_schema=False)
    def ui():
        return FileResponse(os.path.join(_frontend, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
