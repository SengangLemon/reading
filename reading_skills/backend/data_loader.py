#!/usr/bin/env python3
"""
data_loader.py — 평가원 기출 지문 JSON 데이터를 파싱하여 DB에 일괄 적재하는 CLI 스크립트

Usage:
    python backend/data_loader.py --file data/passages_sample.json
    python backend/data_loader.py --file data/passages_sample.json --reset
    python backend/data_loader.py --dir data/ --reset
    python backend/data_loader.py --file data/passages_sample.json --dry-run
"""

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any, Optional

# Ensure backend package is importable when running from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.db import (
    SessionLocal,
    engine,
    Base,
    Passage,
    PassageType,
    SolvingTechnique,
    PassageSolvingTechnique,
    ExamType,
)
from backend.analyzer import PassageAnalyzer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("data_loader")


# ---------------------------------------------------------------------------
# JSON schema validation helpers
# ---------------------------------------------------------------------------

REQUIRED_PASSAGE_KEYS = {"year", "month", "question_number", "passage_text", "question_type"}
OPTIONAL_PASSAGE_KEYS = {
    "exam_type",
    "question",
    "choices",
    "answer",
    "answer_explanation",
    "solving_techniques",
    "keywords",
    "topic",
    "difficulty",
    "source",
    "notes",
}


def validate_passage_record(record: dict[str, Any], index: int) -> list[str]:
    """Return a list of validation error messages for a single passage record."""
    errors: list[str] = []

    for key in REQUIRED_PASSAGE_KEYS:
        if key not in record:
            errors.append(f"[record {index}] Missing required field: '{key}'")

    if "year" in record:
        year = record["year"]
        if not isinstance(year, int) or not (1990 <= year <= 2100):
            errors.append(f"[record {index}] 'year' must be an integer between 1990 and 2100, got: {year!r}")

    if "month" in record:
        month = record["month"]
        if month not in (6, 9, 11):
            errors.append(f"[record {index}] 'month' must be 6, 9, or 11 (수능=11), got: {month!r}")

    if "question_number" in record:
        qn = record["question_number"]
        if not isinstance(qn, int) or qn < 1:
            errors.append(f"[record {index}] 'question_number' must be a positive integer, got: {qn!r}")

    if "passage_text" in record:
        text = record["passage_text"]
        if not isinstance(text, str) or not text.strip():
            errors.append(f"[record {index}] 'passage_text' must be a non-empty string")

    if "question_type" in record:
        qt = record["question_type"]
        valid_types = {
            "주제", "제목", "요지", "주장", "목적", "심경/분위기", "함축의미",
            "빈칸", "연결어빈칸", "무관한문장", "순서", "문장삽입",
            "요약", "장문독해", "복합지문", "어법", "어휘", "기타",
        }
        if qt not in valid_types:
            errors.append(
                f"[record {index}] 'question_type' '{qt}' is not in the recognised set. "
                f"Allowed: {sorted(valid_types)}"
            )

    if "exam_type" in record:
        et = record["exam_type"]
        valid_exam_types = {"수능", "6월", "9월"}
        if et not in valid_exam_types:
            errors.append(f"[record {index}] 'exam_type' must be one of {sorted(valid_exam_types)}, got: {et!r}")

    if "choices" in record:
        choices = record["choices"]
        if not isinstance(choices, list):
            errors.append(f"[record {index}] 'choices' must be a list")
        elif not all(isinstance(c, str) for c in choices):
            errors.append(f"[record {index}] All items in 'choices' must be strings")

    if "solving_techniques" in record:
        techniques = record["solving_techniques"]
        if not isinstance(techniques, list):
            errors.append(f"[record {index}] 'solving_techniques' must be a list")
        elif not all(isinstance(t, str) for t in techniques):
            errors.append(f"[record {index}] All items in 'solving_techniques' must be strings")

    if "keywords" in record:
        kw = record["keywords"]
        if not isinstance(kw, list) or not all(isinstance(k, str) for k in kw):
            errors.append(f"[record {index}] 'keywords' must be a list of strings")

    if "difficulty" in record:
        d = record["difficulty"]
        if d not in (None, "하", "중", "상", "최상"):
            errors.append(f"[record {index}] 'difficulty' must be one of '하','중','상','최상' or null, got: {d!r}")

    return errors


# ---------------------------------------------------------------------------
# DB upsert helpers
# ---------------------------------------------------------------------------

def _exam_type_from_month(month: int, exam_type_str: Optional[str]) -> str:
    """Resolve exam_type string from explicit value or infer from month."""
    if exam_type_str:
        return exam_type_str
    mapping = {6: "6월", 9: "9월", 11: "수능"}
    return mapping.get(month, "기타")


def _get_or_create_passage_type(session, type_name: str) -> PassageType:
    obj = session.query(PassageType).filter(PassageType.name == type_name).first()
    if obj is None:
        obj = PassageType(name=type_name)
        session.add(obj)
        session.flush()
        logger.debug("Created new PassageType: %s", type_name)
    return obj


def _get_or_create_solving_technique(session, technique_name: str) -> SolvingTechnique:
    obj = session.query(SolvingTechnique).filter(SolvingTechnique.name == technique_name).first()
    if obj is None:
        obj = SolvingTechnique(name=technique_name)
        session.add(obj)
        session.flush()
        logger.debug("Created new SolvingTechnique: %s", technique_name)
    return obj


def _upsert_passage(session, record: dict[str, Any], analyzer: PassageAnalyzer) -> tuple[Passage, bool]:
    """
    Insert or update a Passage record.
    Returns (passage_orm_object, created: bool).
    """
    year = record["year"]
    month = record["month"]
    question_number = record["question_number"]

    existing: Optional[Passage] = (
        session.query(Passage)
        .filter(
            Passage.year == year,
            Passage.month == month,
            Passage.question_number == question_number,
        )
        .first()
    )

    passage_text = record["passage_text"].strip()
    question_type_str = record["question_type"]
    exam_type_str = _exam_type_from_month(month, record.get("exam_type"))

    # Run analyzer to enrich metadata
    analysis = analyzer.analyze(
        passage_text=passage_text,
        question_type=question_type_str,
        existing_keywords=record.get("keywords"),
        existing_techniques=record.get("solving_techniques"),
    )

    choices_json = json.dumps(record["choices"], ensure_ascii=False) if "choices" in record else None
    keywords_json = json.dumps(analysis.get("keywords", []), ensure_ascii=False)

    if existing:
        # Update fields — only overwrite with incoming value when explicitly provided
        existing.passage_text = passage_text
        existing.exam_type = exam_type_str
        existing.keywords = keywords_json

        if "question" in record:
            existing.question = record["question"]
        if choices_json is not None:
            existing.choices = choices_json
        if "answer" in record:
            existing.answer = record["answer"]
        if "answer_explanation" in record:
            existing.answer_explanation = record["answer_explanation"]
        if "topic" in record and record["topic"]:
            existing.topic = record["topic"]
        elif analysis.get("topic"):
            existing.topic = analysis["topic"]
        if "difficulty" in record:
            existing.difficulty = record["difficulty"]
        if "source" in record:
            existing.source = record["source"]
        if "notes" in record:
            existing.notes = record["notes"]

        passage_obj = existing
        created = False
    else:
        passage_type_obj = _get_or_create_passage_type(session, question_type_str)

        passage_obj = Passage(
            year=year,
            month=month,
            exam_type=exam_type_str,
            question_number=question_number,
            passage_text=passage_text,
            question=record.get("question"),
            choices=choices_json,
            answer=record.get("answer"),
            answer_explanation=record.get("answer_explanation"),
            keywords=keywords_json,
            topic=record.get("topic") or analysis.get("topic"),
            difficulty=record.get("difficulty"),
            source=record.get("source"),
            notes=record.get("notes"),
            passage_type_id=passage_type_obj.id,
            exam_type_enum=exam_type_str,
        )
        session.add(passage_obj)
        session.flush()  # get passage_obj.id
        created = True

    # Sync solving techniques — always replace with freshly analysed list
    techniques_to_attach: list[str] = analysis.get("solving_techniques", [])

    if not created:
        # Remove old links before re-adding
        session.query(PassageSolvingTechnique).filter(
            PassageSolvingTechnique.passage_id == passage_obj.id
        ).delete(synchronize_session="fetch")
        session.flush()

    for tech_name in techniques_to_attach:
        tech_obj = _get_or_create_solving_technique(session, tech_name)
        link = PassageSolvingTechnique(passage_id=passage_obj.id, technique_id=tech_obj.id)
        session.add(link)

    return passage_obj, created


# ---------------------------------------------------------------------------
# Core loader
# ---------------------------------------------------------------------------

def load_json_file(
    filepath: Path,
    dry_run: bool = False,
    stop_on_error: bool = False,
) -> dict[str, int]:
    """
    Parse a JSON file and load passages into the database.

    Returns a stats dict: {"total": n, "created": n, "updated": n, "skipped": n, "errors": n}
    """
    stats = {"total": 0, "created": 0, "updated": 0, "skipped": 0, "errors": 0}

    logger.info("Loading file: %s", filepath)

    try:
        with open(filepath, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except json.JSONDecodeError as exc:
        logger.error("JSON parse error in %s: %s", filepath, exc)
        raise

    # Accept either a top-level list or {"passages": [...]} or {"data": [...]}
    if isinstance(raw, list):
        records = raw
    elif isinstance(raw, dict) and "passages" in raw:
        records = raw["passages"]
    elif isinstance(raw, dict) and "data" in raw:
        records = raw["data"]
    else:
        logger.error(
            "Unexpected JSON structure in %s. Expected a list or object with 'passages'/'data' key.", filepath
        )
        raise ValueError(f"Unsupported JSON structure in {filepath}")

    if not isinstance(records, list):
        raise ValueError(f"Expected a list of passage records in {filepath}, got {type(records).__name__}")

    logger.info("Found %d record(s) in %s", len(records), filepath)
    stats["total"] = len(records)

    # Validate all records first and collect errors
    all_errors: list[str] = []
    for idx, record in enumerate(records):
        errs = validate_passage_record(record, idx)
        all_errors.extend(errs)

    if all_errors:
        for err in all_errors:
            logger.warning("Validation: %s", err)
        if stop_on_error:
            logger.error("Aborting due to validation errors (--stop-on-error is set).")
            raise ValueError(f"{len(all_errors)} validation error(s) found in {filepath}")

    if dry_run:
        logger.info("[DRY RUN] Would attempt to load %d records from %s", len(records), filepath)
        invalid_indices = {
            idx for idx, r in enumerate(records) if validate_passage_record(r, idx)
        }
        stats["skipped"] = len(invalid_indices)
        stats["errors"] = len(all_errors)
        return stats

    analyzer = PassageAnalyzer()

    with SessionLocal() as session:
        for idx, record in enumerate(records):
            errs = validate_passage_record(record, idx)
            if errs:
                stats["errors"] += 1
                if stop_on_error:
                    stats["skipped"] += 1
                    logger.warning("Skipping record %d due to errors: %s", idx, errs)
                    continue
                else:
                    logger.warning("Record %d has validation warnings (proceeding anyway): %s", idx, errs)

            try:
                passage_obj, created = _upsert_passage(session, record, analyzer)
                label = (
                    f"{record.get('year')}-{record.get('month')}월-Q{record.get('question_number')}"
                )
                if created:
                    stats["created"] += 1
                    logger.info("[INSERT] %s | type=%s", label, record.get("question_type"))
                else:
                    stats["updated"] += 1
                    logger.info("[UPDATE] %s | type=%s", label, record.get("question_type"))
            except Exception as exc:  # pylint: disable=broad-except
                stats["errors"] += 1
                stats["skipped"] += 1
                logger.error(
                    "Failed to load record %d (question_number=%s): %s",
                    idx,
                    record.get("question_number"),
                    exc,
                    exc_info=True,
                )
                session.rollback()
                if stop_on_error:
                    raise
                continue

        try:
            session.commit()
            logger.info("Committed all changes from %s", filepath)
        except Exception as exc:
            session.rollback()
            logger.error("Commit failed for %s: %s", filepath, exc, exc_info=True)
            raise

    return stats


def load_directory(
    dirpath: Path,
    dry_run: bool = False,
    stop_on_error: bool = False,
    glob_pattern: str = "*.json",
) -> dict[str, int]:
    """Load all JSON files matching glob_pattern