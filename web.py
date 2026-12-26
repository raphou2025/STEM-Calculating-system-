"""Koorii Koorii — Web Application Backend (Flask).

Reuses the pure-Python STEM curriculum engine in `koorii_core.py` with zero
PyQt6 dependencies so it runs locally and deploys seamlessly on Vercel.

Run locally:
    python web.py
Then open http://127.0.0.1:5000
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Dict, List, Optional

from flask import Flask, Response, jsonify, render_template, request

from koorii_core import (
    ALL_TOPICS_KEY,
    BRAND_NAME,
    BRAND_TAGLINE,
    CURRICULUM,
    GRID_SIZES,
    SUBJECT_META,
    GameSnapshot,
    display_expression,
    export_snapshot_to_text,
    extract_and_solve_expressions,
    fmt_minus,
    format_number,
    generate_problems,
    parse_numeric_answer,
    recommended_seconds,
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB upload limit


def _format_unit_suffix(unit: str) -> str:
    if not unit:
        return ""
    return unit if unit in ("%", "×") else f" {unit}"


def _serialize_curriculum() -> Dict[str, Any]:
    subjects: List[Dict[str, Any]] = []
    for key, meta in SUBJECT_META.items():
        grades_map = CURRICULUM[key]
        grades: List[Dict[str, Any]] = []
        for g in range(meta.min_grade, meta.max_grade + 1):
            cfg = grades_map[g]
            grades.append({
                "grade": g,
                "stage": cfg.stage,
                "baseSeconds": cfg.base_seconds,
                "summary": cfg.summary,
                "topics": list(cfg.topics.keys()),
            })
        subjects.append({
            "key": meta.key,
            "label": meta.label,
            "minGrade": meta.min_grade,
            "maxGrade": meta.max_grade,
            "accent": meta.accent,
            "softBg": meta.soft_bg,
            "description": meta.description,
            "grades": grades,
        })
    return {
        "brand": BRAND_NAME,
        "tagline": BRAND_TAGLINE,
        "gridSizes": list(GRID_SIZES),
        "allTopicsKey": ALL_TOPICS_KEY,
        "subjects": subjects,
    }


@app.get("/")
def index() -> str:
    return render_template(
        "index.html",
        brand_name=BRAND_NAME,
        brand_tagline=BRAND_TAGLINE,
    )


@app.get("/api/curriculum")
def api_curriculum() -> Response:
    return jsonify(_serialize_curriculum())


@app.post("/api/generate")
def api_generate() -> Response:
    body = request.get_json(silent=True) or {}
    subject = str(body.get("subject", "math")).lower()
    if subject not in SUBJECT_META:
        subject = "math"
    meta = SUBJECT_META[subject]

    try:
        grade = int(body.get("grade", meta.min_grade))
    except (TypeError, ValueError):
        grade = meta.min_grade
    grade = max(meta.min_grade, min(meta.max_grade, grade))

    try:
        size = int(body.get("size", 3))
    except (TypeError, ValueError):
        size = 3
    if size not in GRID_SIZES:
        size = 3

    topic = str(body.get("topic", ALL_TOPICS_KEY))
    cfg = CURRICULUM[subject][grade]
    if topic != ALL_TOPICS_KEY and topic not in cfg.topics:
        topic = ALL_TOPICS_KEY

    grid = generate_problems(size=size, grade=grade, topic=topic, subject=subject)
    problems_payload: List[List[Dict[str, Any]]] = []
    for row in grid:
        problems_payload.append([
            {
                "expression": p.expression,
                "displayExpression": display_expression(p.expression),
                "answer": p.answer,
                "formattedAnswer": fmt_minus(p.answer),
                "topic": p.topic,
                "hint": p.hint,
                "solution": p.solution,
                "unit": p.unit,
                "unitSuffix": _format_unit_suffix(p.unit),
            }
            for p in row
        ])

    return jsonify({
        "subject": subject,
        "grade": grade,
        "stage": cfg.stage,
        "topic": topic,
        "size": size,
        "summary": cfg.summary,
        "recommendedSeconds": recommended_seconds(grade, size, subject),
        "problems": problems_payload,
        "timestamp": datetime.now().isoformat(),
    })


@app.post("/api/parse-answer")
def api_parse_answer() -> Response:
    body = request.get_json(silent=True) or {}
    raw = str(body.get("value", "")).strip()
    if not raw:
        return jsonify({"ok": True, "cleared": True, "value": None, "formatted": None})
    try:
        val = parse_numeric_answer(raw)
        return jsonify({
            "ok": True,
            "cleared": False,
            "value": val,
            "formatted": fmt_minus(val),
        })
    except (ValueError, ZeroDivisionError):
        return jsonify({
            "ok": False,
            "error": "Invalid number. Try e.g. 12, −3.5, or 3/4.",
        }), 400


@app.post("/api/check")
def api_check() -> Response:
    body = request.get_json(silent=True) or {}
    problems = body.get("problems") or []
    user_grid = body.get("userGrid") or []

    score = 0
    total = 0
    results: List[List[bool]] = []
    for i, row in enumerate(problems):
        r_res: List[bool] = []
        for j, prob in enumerate(row):
            total += 1
            expected = float(prob["answer"])
            u_val: Optional[float] = None
            if i < len(user_grid) and j < len(user_grid[i]) and user_grid[i][j] is not None:
                try:
                    u_val = float(user_grid[i][j])
                except (TypeError, ValueError):
                    u_val = None
            is_ok = u_val is not None and math.isclose(
                u_val, expected, rel_tol=1e-5, abs_tol=0.01
            )
            if is_ok:
                score += 1
            r_res.append(is_ok)
        results.append(r_res)

    accuracy = (score / total * 100.0) if total else 0.0
    if accuracy == 100:
        grade_letter, verdict, tone = "S+", "Flawless Mastery!", "success"
    elif accuracy >= 80:
        grade_letter, verdict, tone = "A", "Excellent Work!", "accent"
    elif accuracy >= 50:
        grade_letter, verdict, tone = "B", "Solid Progress", "warning"
    else:
        grade_letter, verdict, tone = "C", "Keep Practicing", "error"

    return jsonify({
        "score": score,
        "total": total,
        "accuracy": round(accuracy, 1),
        "gradeLetter": grade_letter,
        "verdict": verdict,
        "tone": tone,
        "results": results,
    })


@app.post("/api/solve-file")
def api_solve_file() -> Response:
    content = ""
    filename = "pasted_text.txt"

    if request.files and "file" in request.files:
        uploaded = request.files["file"]
        filename = uploaded.filename or "uploaded.txt"
        try:
            content = uploaded.read().decode("utf-8", errors="replace")
        except Exception as exc:
            return jsonify({"ok": False, "error": f"Could not read file: {exc}"}), 400
    else:
        body = request.get_json(silent=True) or {}
        content = str(body.get("content", ""))
        filename = str(body.get("filename", filename))

    rows = []
    for expr, value, status in extract_and_solve_expressions(content):
        rows.append({
            "expression": display_expression(expr),
            "rawExpression": expr,
            "result": value,
            "formattedResult": fmt_minus(value) if value is not None else "—",
            "status": status,
            "ok": value is not None,
        })

    return jsonify({
        "ok": True,
        "filename": filename,
        "content": content,
        "results": rows,
    })


@app.post("/api/parse-snapshot")
def api_parse_snapshot() -> Response:
    body = request.get_json(silent=True) or {}
    raw_data = body.get("snapshot")
    if not isinstance(raw_data, dict):
        return jsonify({"ok": False, "error": "Invalid JSON snapshot object."}), 400
    try:
        snap = GameSnapshot.from_dict(raw_data)
    except Exception as exc:
        return jsonify({"ok": False, "error": f"Could not parse snapshot: {exc}"}), 400

    cfg = CURRICULUM[snap.subject].get(snap.grade) or next(iter(CURRICULUM[snap.subject].values()))
    problems_payload = []
    for i in range(snap.size):
        row = []
        for j in range(snap.size):
            expr = snap.expressions[i][j]
            ans = snap.answers[i][j]
            unit = snap.units[i][j] if i < len(snap.units) and j < len(snap.units[i]) else ""
            row.append({
                "expression": expr,
                "displayExpression": display_expression(expr),
                "answer": ans,
                "formattedAnswer": fmt_minus(ans),
                "topic": snap.topics[i][j],
                "hint": snap.hints[i][j],
                "solution": snap.solutions[i][j],
                "unit": unit,
                "unitSuffix": _format_unit_suffix(unit),
            })
        problems_payload.append(row)

    return jsonify({
        "ok": True,
        "snapshot": {
            "timestamp": snap.timestamp,
            "subject": snap.subject,
            "grade": snap.grade,
            "stage": cfg.stage,
            "topic": snap.topic,
            "size": snap.size,
            "summary": cfg.summary,
            "recommendedSeconds": recommended_seconds(snap.grade, snap.size, snap.subject),
            "problems": problems_payload,
            "userGrid": snap.user_grid,
            "score": snap.score,
            "elapsedSeconds": snap.elapsed_seconds,
        },
    })


@app.post("/api/export-txt")
def api_export_txt() -> Response:
    body = request.get_json(silent=True) or {}
    try:
        snap = GameSnapshot.from_dict(body)
        text = export_snapshot_to_text(snap)
        return jsonify({
            "ok": True,
            "filename": f"koorii_{snap.subject}_grade{snap.grade}.txt",
            "text": text,
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
