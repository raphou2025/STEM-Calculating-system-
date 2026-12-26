"""Koorii Koorii — Multi-Subject STEM Calculation Trainer (PyQt6).

An interactive practice platform covering:
- Mathematics  : Grades 1–12 (Elementary, Middle School, High School)
- Physics      : Grades 7–12 (Mechanics, Energy, Electricity, Waves, Modern)
- Chemistry    : Grades 7–12 (Stoichiometry, Solutions, Gas Laws, Thermo, pH)
- Biology      : Grades 7–12 (Cells, Genetics, Ecology, Hardy-Weinberg, Bio-Stats)

Includes balanced topic mixing, proper math/science typography, interactive hints,
worked step-by-step solutions, fraction/decimal parsing, timed & untimed practice,
a custom Koorii Koorii vector logo, and backward-compatible JSON/TXT snapshots.
"""

from __future__ import annotations

import json
import math
import operator
import os
import random
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QKeyEvent,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QShortcut,
)
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


# ---------------------------------------------------------------------------
# Typography & Formatting Helpers
# ---------------------------------------------------------------------------

_SUP_MAP = str.maketrans("0123456789+-()", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁽⁾")
_SUB_MAP = str.maketrans("0123456789+-()", "₀₁₂₃₄₅₆₇₈₉₊₋₍₎")


def to_sup(value: object) -> str:
    return str(value).translate(_SUP_MAP)


def to_sub(value: object) -> str:
    return str(value).translate(_SUB_MAP)


def fmt_minus(num: float | int) -> str:
    """Format a number using typographic minus sign for display."""
    s = format_number(num)
    return s.replace("-", "−")


def fmt_poly(coeffs: List[Tuple[int, str]]) -> str:
    """Format polynomial terms like [(2, 'x²'), (-3, 'x'), (5, '')] -> '2x² − 3x + 5'."""
    parts: List[str] = []
    for coef, var in coeffs:
        if coef == 0:
            continue
        abs_c = abs(coef)
        if not parts:
            sign = "−" if coef < 0 else ""
        else:
            sign = " − " if coef < 0 else " + "
        coef_str = "" if (abs_c == 1 and var) else str(abs_c)
        parts.append(f"{sign}{coef_str}{var}")
    return "".join(parts) if parts else "0"


def format_number(num: Optional[float | int], max_decimals: int = 3) -> str:
    """Format a number cleanly without trailing '.0' for whole values."""
    if num is None:
        return "—"
    if isinstance(num, int):
        return str(num)
    if isinstance(num, float):
        if math.isfinite(num) and num.is_integer():
            return str(int(num))
        rounded = round(num, max_decimals)
        text = f"{rounded:.{max_decimals}f}".rstrip("0").rstrip(".")
        return text if text != "-0" else "0"
    return str(num)


def format_clock(seconds: int) -> str:
    minutes, secs = divmod(max(0, int(seconds)), 60)
    return f"{minutes:02d}:{secs:02d}"


def format_timestamp(iso_str: str) -> str:
    try:
        return datetime.fromisoformat(iso_str).strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return iso_str


def parse_numeric_answer(raw: str) -> float:
    """Parse an integer, decimal, or fraction string (e.g. '3/4', '−2.5')."""
    cleaned = raw.strip().replace("−", "-").replace(" ", "")
    if not cleaned:
        raise ValueError("Empty input")
    if "/" in cleaned:
        parts = cleaned.split("/")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValueError("Invalid fraction format")
        frac = Fraction(float(parts[0]).__str__()) / Fraction(float(parts[1]).__str__())
        value = float(frac)
    else:
        value = float(cleaned)
    if not math.isfinite(value):
        raise ValueError("Non-finite value")
    return value


def display_expression(expr: str) -> str:
    """Convert ASCII operators in simple expressions ('a * b') to math symbols."""
    parts = expr.split()
    if len(parts) == 3 and parts[1] in DISPLAY_OPERATORS:
        return f"{parts[0]} {DISPLAY_OPERATORS[parts[1]]} {parts[2]}"
    return expr


# ---------------------------------------------------------------------------
# Design System & Curriculum Metadata
# ---------------------------------------------------------------------------

GRID_SIZES: Tuple[int, ...] = (2, 3, 4)

DISPLAY_OPERATORS: Dict[str, str] = {
    "+": "+",
    "-": "−",
    "*": "×",
    "/": "÷",
    "//": "÷÷",
    "%": "mod",
}

SAFE_OPERATORS: Dict[str, Callable[[float, float], float]] = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "//": operator.floordiv,
    "%": operator.mod,
    "/": operator.truediv,
    "**": operator.pow,
}

STATUS_STYLES: Dict[str, Tuple[str, str, str]] = {
    "info": ("#EFF6FF", "#BFDBFE", "#1E40AF"),
    "success": ("#ECFDF5", "#A7F3D0", "#065F46"),
    "warning": ("#FFFBEB", "#FDE68A", "#92400E"),
    "error": ("#FEF2F2", "#FECACA", "#991B1B"),
}

BRAND_NAME = "Koorii Koorii"
BRAND_TAGLINE = "STEM Calculation Trainer"


@dataclass(frozen=True)
class SubjectMeta:
    key: str
    label: str
    min_grade: int
    max_grade: int
    accent: str
    soft_bg: str
    description: str


SUBJECT_META: Dict[str, SubjectMeta] = {
    "math": SubjectMeta("math", "Math", 1, 12, "#4F46E5", "#EEF2FF", "Arithmetic to Calculus"),
    "physics": SubjectMeta("physics", "Physics", 7, 12, "#0284C7", "#E0F2FE", "Mechanics, Circuits & Modern"),
    "chemistry": SubjectMeta("chemistry", "Chemistry", 7, 12, "#0D9488", "#CCFBF1", "Stoichiometry, Gas & pH"),
    "biology": SubjectMeta("biology", "Biology", 7, 12, "#16A34A", "#DCFCE7", "Genetics, Ecology & Lab Stats"),
}

STAGE_COLORS: Dict[str, Tuple[str, str]] = {
    # stage -> (accent_hex, soft_bg_hex)
    "Elementary": ("#10B981", "#ECFDF5"),
    "Middle School": ("#3B82F6", "#EFF6FF"),
    "High School": ("#4F46E5", "#EEF2FF"),
}

APP_FONT_FAMILY = "Segoe UI"

APP_STYLESHEET = f"""
QWidget {{
    font-family: "{APP_FONT_FAMILY}", "Inter", "Arial", sans-serif;
    color: #0F172A;
    font-size: 13px;
}}

QMainWindow {{
    background: qlineargradient(
        x1: 0, y1: 0, x2: 0, y2: 1,
        stop: 0 #F8FAFC,
        stop: 1 #EEF2FF
    );
}}

QDialog {{
    background-color: #F8FAFC;
}}

QFrame#Card {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
}}

QFrame#BoardCard {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
}}

QFrame#StatPill {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}}

QLabel#TitleLabel {{
    font-size: 22px;
    font-weight: 700;
    color: #0F172A;
}}

QLabel#SubtitleLabel {{
    font-size: 12px;
    color: #64748B;
}}

QLabel#LogoBadge {{
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 1,
        stop: 0 #4F46E5,
        stop: 1 #7C3AED
    );
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 700;
    border-radius: 12px;
}}

QLabel#FieldLabel {{
    font-size: 10px;
    font-weight: 700;
    color: #64748B;
    letter-spacing: 0.5px;
}}

QLabel#StatTitle {{
    font-size: 10px;
    font-weight: 600;
    color: #64748B;
    letter-spacing: 0.5px;
}}

QLabel#StatValue {{
    font-size: 16px;
    font-weight: 700;
    color: #0F172A;
}}

QLabel#TimerValue {{
    font-family: "Cascadia Mono", "Consolas", "{APP_FONT_FAMILY}", monospace;
    font-size: 20px;
    font-weight: 700;
    color: #0F172A;
}}

QComboBox {{
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 6px 10px;
    min-height: 22px;
    font-weight: 600;
    color: #0F172A;
}}
QComboBox:hover {{
    border-color: #4F46E5;
    background-color: #FFFFFF;
}}
QComboBox:focus {{
    border-color: #4F46E5;
}}
QComboBox QAbstractItemView {{
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 4px;
    selection-background-color: #EEF2FF;
    selection-color: #3730A3;
    outline: 0;
}}

QPushButton {{
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 9px;
    font-weight: 600;
    min-height: 22px;
    padding: 7px 14px;
}}
QPushButton:hover {{
    background-color: #F1F5F9;
    border-color: #94A3B8;
}}
QPushButton:pressed {{
    background-color: #E2E8F0;
}}
QPushButton:disabled {{
    background-color: #F1F5F9;
    color: #94A3B8;
    border-color: #E2E8F0;
}}

QPushButton#PrimaryBtn {{
    background-color: #4F46E5;
    color: #FFFFFF;
    border: 1px solid #4F46E5;
}}
QPushButton#PrimaryBtn:hover {{
    background-color: #4338CA;
    border-color: #4338CA;
}}
QPushButton#PrimaryBtn:pressed {{
    background-color: #3730A3;
}}
QPushButton#PrimaryBtn:disabled {{
    background-color: #C7D2FE;
    border-color: #C7D2FE;
    color: #FFFFFF;
}}

QPushButton#SuccessBtn {{
    background-color: #10B981;
    color: #FFFFFF;
    border: 1px solid #10B981;
}}
QPushButton#SuccessBtn:hover {{
    background-color: #059669;
    border-color: #059669;
}}
QPushButton#SuccessBtn:pressed {{
    background-color: #047857;
}}
QPushButton#SuccessBtn:disabled {{
    background-color: #A7F3D0;
    border-color: #A7F3D0;
    color: #FFFFFF;
}}

QPushButton#AccentOutlineBtn {{
    background-color: #EEF2FF;
    color: #4338CA;
    border: 1px solid #C7D2FE;
}}
QPushButton#AccentOutlineBtn:hover {{
    background-color: #E0E7FF;
    border-color: #A5B4FC;
}}
QPushButton#AccentOutlineBtn:disabled {{
    background-color: #F1F5F9;
    color: #94A3B8;
    border-color: #E2E8F0;
}}

QPushButton#ToggleBtn {{
    padding: 5px 10px;
    font-size: 11px;
    min-height: 18px;
}}
QPushButton#ToggleBtn:checked {{
    background-color: #EEF2FF;
    color: #4338CA;
    border-color: #818CF8;
}}

QPushButton#IconBtn {{
    padding: 5px 12px;
    font-size: 12px;
}}

QPushButton#MenuBtn::menu-indicator {{
    image: none;
    width: 0px;
}}

QMenu {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 6px;
}}
QMenu::item {{
    padding: 8px 18px;
    border-radius: 6px;
    color: #1E293B;
}}
QMenu::item:selected {{
    background-color: #EEF2FF;
    color: #3730A3;
}}
QMenu::separator {{
    height: 1px;
    background-color: #E2E8F0;
    margin: 4px 8px;
}}

QGraphicsView {{
    background-color: #F8FAFC;
    border: none;
    border-radius: 12px;
}}

QProgressBar#TimerBar {{
    background-color: #E2E8F0;
    border: none;
    border-radius: 4px;
    height: 7px;
}}
QProgressBar#TimerBar::chunk {{
    background-color: #10B981;
    border-radius: 4px;
}}

QLineEdit {{
    background-color: #FFFFFF;
    border: 2px solid #CBD5E1;
    border-radius: 10px;
    padding: 8px 12px;
    font-size: 18px;
    font-weight: 600;
    color: #0F172A;
}}
QLineEdit:focus {{
    border-color: #4F46E5;
}}

QTextEdit {{
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 8px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 12px;
}}

QTableWidget {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    gridline-color: #F1F5F9;
    selection-background-color: #EEF2FF;
    selection-color: #3730A3;
}}
QHeaderView::section {{
    background-color: #F8FAFC;
    color: #475569;
    font-weight: 700;
    font-size: 11px;
    border: none;
    border-bottom: 1px solid #E2E8F0;
    padding: 8px;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #CBD5E1;
    border-radius: 4px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: #94A3B8;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
"""


# ---------------------------------------------------------------------------
# Grade 1–12 Math Curriculum Engine
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MathProblem:
    expression: str
    answer: float
    topic: str
    hint: str
    solution: str
    unit: str = ""


ProblemGenerator = Callable[[], MathProblem]


@dataclass(frozen=True)
class GradeConfig:
    grade: int
    stage: str
    base_seconds: int
    summary: str
    topics: Dict[str, ProblemGenerator]


# --- Elementary (Grades 1–6) -----------------------------------------------

def _g1_add() -> MathProblem:
    a, b = random.randint(1, 10), random.randint(1, 10)
    ans = a + b
    return MathProblem(f"{a} + {b}", float(ans), "Addition", f"Start at {max(a,b)} and count up {min(a,b)}.", f"{a} + {b} = {ans}")


def _g1_sub() -> MathProblem:
    a = random.randint(2, 16)
    b = random.randint(1, a)
    ans = a - b
    return MathProblem(f"{a} − {b}", float(ans), "Subtraction", f"Count back {b} steps from {a}.", f"{a} − {b} = {ans}")


def _g1_missing() -> MathProblem:
    a = random.randint(1, 10)
    ans = random.randint(1, 10)
    total = a + ans
    return MathProblem(f"□ + {a} = {total}", float(ans), "Missing Number", "Subtract the known number from the total.", f"{total} − {a} = {ans}")


def _g2_add_sub() -> MathProblem:
    if random.random() < 0.5:
        a, b = random.randint(12, 60), random.randint(10, 39)
        ans = a + b
        return MathProblem(f"{a} + {b}", float(ans), "Two-Digit +/−", "Add tens first, then add ones.", f"{a} + {b} = {ans}")
    a = random.randint(30, 99)
    b = random.randint(10, a - 1)
    ans = a - b
    return MathProblem(f"{a} − {b}", float(ans), "Two-Digit +/−", "Subtract tens first, then subtract ones.", f"{a} − {b} = {ans}")


def _g2_mul() -> MathProblem:
    a = random.choice([2, 3, 4, 5, 10])
    b = random.randint(1, 10)
    ans = a * b
    return MathProblem(f"{a} × {b}", float(ans), "Intro Multiply", f"Skip-count by {a}, {b} times.", f"{a} × {b} = {ans}")


def _g2_missing() -> MathProblem:
    a = random.randint(14, 45)
    ans = random.randint(3, a - 2)
    b = a - ans
    return MathProblem(f"{a} − □ = {b}", float(ans), "Missing Number", "Subtract the result from the starting number.", f"{a} − {b} = {ans}")


def _g3_mul() -> MathProblem:
    a, b = random.randint(2, 12), random.randint(2, 12)
    ans = a * b
    return MathProblem(f"{a} × {b}", float(ans), "Times Tables", f"Break it down if helpful (e.g. {a} × 10).", f"{a} × {b} = {ans}")


def _g3_div() -> MathProblem:
    b, q = random.randint(2, 12), random.randint(2, 12)
    a = b * q
    return MathProblem(f"{a} ÷ {b}", float(q), "Exact Division", f"Ask: {b} × ? = {a}.", f"{b} × {q} = {a}, so {a} ÷ {b} = {q}")


def _g3_add_sub() -> MathProblem:
    if random.random() < 0.5:
        a, b = random.randint(105, 490), random.randint(45, 390)
        ans = a + b
        return MathProblem(f"{a} + {b}", float(ans), "Multi-Digit +/−", "Add hundreds, tens, and ones carefully.", f"{a} + {b} = {ans}")
    a = random.randint(250, 790)
    b = random.randint(50, a - 40)
    ans = a - b
    return MathProblem(f"{a} − {b}", float(ans), "Multi-Digit +/−", "Check your answer by adding back.", f"{a} − {b} = {ans}")


def _g4_order_ops() -> MathProblem:
    kind = random.choice([1, 2, 3])
    if kind == 1:
        a, b, c = random.randint(2, 20), random.randint(2, 9), random.randint(2, 9)
        ans = a + b * c
        return MathProblem(f"{a} + {b} × {c}", float(ans), "Order of Ops", "Multiply before adding (PEMDAS).", f"{b} × {c} = {b*c}; {a} + {b*c} = {ans}")
    if kind == 2:
        a, b, c = random.randint(2, 10), random.randint(2, 10), random.randint(2, 9)
        ans = (a + b) * c
        return MathProblem(f"({a} + {b}) × {c}", float(ans), "Order of Ops", "Evaluate inside parentheses first.", f"({a} + {b}) = {a+b}; {a+b} × {c} = {ans}")
    b, c = random.randint(3, 10), random.randint(3, 9)
    a = random.randint(1, b * c)
    ans = b * c - a
    return MathProblem(f"{b} × {c} − {a}", float(ans), "Order of Ops", "Multiply before subtracting.", f"{b} × {c} = {b*c}; {b*c} − {a} = {ans}")


def _g4_div() -> MathProblem:
    b, q = random.randint(3, 15), random.randint(6, 28)
    a = b * q
    return MathProblem(f"{a} ÷ {b}", float(q), "Multi-Digit ÷", f"Estimate how many groups of {b} fit in {a}.", f"{a} ÷ {b} = {q} (since {b} × {q} = {a})")


def _g4_fractions() -> MathProblem:
    d = random.choice([2, 4, 5, 8, 10])
    n1 = random.randint(1, d - 1)
    n2 = random.randint(1, d - 1)
    if random.random() < 0.65:
        total = Fraction(n1, d) + Fraction(n2, d)
        return MathProblem(
            f"{n1}/{d} + {n2}/{d}",
            float(total),
            "Like Fractions",
            "Add numerators and keep the common denominator. You may type a fraction like 3/4.",
            f"({n1} + {n2})/{d} = {n1+n2}/{d} = {total} ({format_number(float(total))})",
        )
    hi, lo = max(n1, n2), min(n1, n2)
    if hi == lo:
        hi = min(d, hi + 1)
    diff = Fraction(hi, d) - Fraction(lo, d)
    return MathProblem(
        f"{hi}/{d} − {lo}/{d}",
        float(diff),
        "Like Fractions",
        "Subtract numerators over the same denominator.",
        f"({hi} − {lo})/{d} = {hi-lo}/{d} = {diff} ({format_number(float(diff))})",
    )


def _g4_geometry() -> MathProblem:
    w, h = random.randint(3, 16), random.randint(3, 16)
    if random.random() < 0.5:
        ans = w * h
        return MathProblem(f"Rect {w}×{h}\nArea = ?", float(ans), "Area & Perimeter", "Rectangle Area = length × width.", f"Area = {w} × {h} = {ans}")
    ans = 2 * (w + h)
    return MathProblem(f"Rect {w}×{h}\nPerimeter = ?", float(ans), "Area & Perimeter", "Rectangle Perimeter = 2 × (length + width).", f"P = 2 × ({w} + {h}) = {ans}")


def _g5_decimals() -> MathProblem:
    op = random.choice(["+", "−", "×"])
    if op == "+":
        a = random.randint(12, 95) / 10
        b = random.randint(11, 65) / 10
        ans = round(a + b, 2)
        return MathProblem(f"{a} + {b}", float(ans), "Decimals", "Line up decimal points before adding.", f"{a} + {b} = {format_number(ans)}")
    if op == "−":
        a = random.randint(35, 99) / 10
        b = random.randint(11, int(a * 10) - 5) / 10
        ans = round(a - b, 2)
        return MathProblem(f"{a} − {b}", float(ans), "Decimals", "Line up decimal points before subtracting.", f"{a} − {b} = {format_number(ans)}")
    a = random.randint(12, 48) / 10
    b = random.randint(2, 9)
    ans = round(a * b, 2)
    return MathProblem(f"{a} × {b}", float(ans), "Decimals", "Multiply ignoring the decimal, then place 1 decimal digit.", f"{a} × {b} = {format_number(ans)}")


def _g5_unlike_frac() -> MathProblem:
    d1, d2 = random.choice([(2, 4), (2, 8), (4, 8), (2, 5), (2, 10), (5, 10), (3, 6), (4, 5)])
    n1 = random.randint(1, d1 - 1)
    n2 = random.randint(1, d2 - 1)
    f1, f2 = Fraction(n1, d1), Fraction(n2, d2)
    ans = f1 + f2
    lcd = math.lcm(d1, d2)
    return MathProblem(
        f"{n1}/{d1} + {n2}/{d2}",
        float(ans),
        "Unlike Fractions",
        f"Convert both to denominator {lcd}, then add. Fractions like {ans} are accepted!",
        f"{n1*(lcd//d1)}/{lcd} + {n2*(lcd//d2)}/{lcd} = {ans} ({format_number(float(ans))})",
    )


def _g5_percent() -> MathProblem:
    p = random.choice([10, 20, 25, 50, 75])
    base = random.choice([20, 40, 60, 80, 100, 120, 160, 200])
    ans = p * base / 100
    return MathProblem(f"{p}% of {base}", float(ans), "Percentages", f"{p}% = {Fraction(p, 100)}. Multiply by {base}.", f"({p}/100) × {base} = {format_number(ans)}")


def _g5_volume() -> MathProblem:
    l, w, h = random.randint(2, 9), random.randint(2, 8), random.randint(2, 7)
    ans = l * w * h
    return MathProblem(f"Box {l}×{w}×{h}\nVolume = ?", float(ans), "Volume", "Cuboid Volume = length × width × height.", f"V = {l} × {w} × {h} = {ans}")


def _g6_integers() -> MathProblem:
    a = random.choice([x for x in range(-15, 16) if x != 0])
    b = random.choice([x for x in range(-12, 13) if x != 0])
    op = random.choice(["+", "−", "×"])
    b_disp = f"({fmt_minus(b)})" if b < 0 else str(b)
    if op == "+":
        ans = a + b
    elif op == "−":
        ans = a - b
    else:
        ans = a * b
    hint = "Same signs give positive; different signs give negative." if op == "×" else "Think of moving left (−) or right (+) on the number line."
    return MathProblem(f"{fmt_minus(a)} {op} {b_disp}", float(ans), "Signed Integers", hint, f"{fmt_minus(a)} {op} {b_disp} = {fmt_minus(ans)}")


def _g6_ratio() -> MathProblem:
    q = random.randint(3, 18)
    b = random.randint(2, 9)
    a = q * b
    return MathProblem(f"{a} : {b} = ? : 1", float(q), "Ratios & Rates", "Divide both sides of the ratio by the second number.", f"{a} ÷ {b} = {q}, so ratio is {q} : 1")


def _g6_percent() -> MathProblem:
    p = random.choice([5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 80, 90])
    base = random.randrange(20, 221, 20)
    ans = p * base / 100
    return MathProblem(f"{p}% of {base}", float(ans), "Percentages", "Find 10% first (÷10) and scale to the target percent.", f"0.{p:02d} × {base} = {format_number(ans)}")


def _g6_powers() -> MathProblem:
    if random.random() < 0.65:
        a = random.randint(2, 15)
        ans = a ** 2
        return MathProblem(f"{a}{to_sup(2)}", float(ans), "Exponents", f"Multiply {a} by itself.", f"{a} × {a} = {ans}")
    a = random.randint(2, 6)
    ans = a ** 3
    return MathProblem(f"{a}{to_sup(3)}", float(ans), "Exponents", f"Multiply {a} × {a} × {a}.", f"{a} × {a} × {a} = {ans}")


# --- Middle School (Grades 7–9) --------------------------------------------

def _g7_linear_eq() -> MathProblem:
    m = random.randint(2, 9)
    x = random.choice([v for v in range(-6, 12) if v != 0])
    b = random.randint(-15, 15)
    c = m * x + b
    lhs = fmt_poly([(m, "x"), (b, "")])
    return MathProblem(
        f"{lhs} = {fmt_minus(c)}\nx = ?",
        float(x),
        "Linear Equations",
        "Undo addition/subtraction first, then divide by the coefficient of x.",
        f"{m}x = {fmt_minus(c - b)} → x = {fmt_minus(c - b)} ÷ {m} = {fmt_minus(x)}",
    )


def _g7_signed_ops() -> MathProblem:
    a = random.randint(-12, 12)
    b = random.randint(2, 6)
    c = random.choice([v for v in range(-7, 8) if v != 0])
    op = random.choice(["+", "−"])
    ans = (a + b * c) if op == "+" else (a - b * c)
    c_str = f"({fmt_minus(c)})" if c < 0 else str(c)
    return MathProblem(
        f"{fmt_minus(a)} {op} {b}×{c_str}",
        float(ans),
        "Signed Order Ops",
        "Multiply first, paying close attention to negative signs.",
        f"{b}×{c_str} = {fmt_minus(b*c)}; {fmt_minus(a)} {op} {fmt_minus(b*c)} = {fmt_minus(ans)}",
    )


def _g7_percent_change() -> MathProblem:
    base = random.randrange(20, 201, 20)
    p = random.choice([10, 15, 20, 25, 30, 50])
    delta = base * p / 100
    if random.random() < 0.5:
        ans = base + delta
        return MathProblem(f"{base} + {p}%", float(ans), "Percent Change", f"Add {p}% of {base} ({format_number(delta)}) to {base}.", f"{base} + {format_number(delta)} = {format_number(ans)}")
    ans = base - delta
    return MathProblem(f"{base} − {p}%", float(ans), "Percent Change", f"Subtract {p}% of {base} ({format_number(delta)}) from {base}.", f"{base} − {format_number(delta)} = {format_number(ans)}")


def _g7_proportion() -> MathProblem:
    a = random.randint(2, 9)
    b = random.randint(2, 9)
    while math.gcd(a, b) != 1:
        b = random.randint(2, 9)
    k = random.randint(2, 7)
    x = a * k
    c = b * k
    return MathProblem(
        f"{a}/{b} = x/{c}\nx = ?",
        float(x),
        "Proportions",
        "Cross-multiply or notice the scale factor between denominators.",
        f"Scale factor = {c}/{b} = {k} → x = {a} × {k} = {x}",
    )


def _g8_roots() -> MathProblem:
    if random.random() < 0.68:
        r = random.randint(2, 20)
        return MathProblem(f"√{r*r}", float(r), "Square & Cube Roots", f"Which positive integer squared equals {r*r}?", f"{r}² = {r*r}, so √{r*r} = {r}")
    r = random.randint(2, 8)
    return MathProblem(f"³√{r**3}", float(r), "Square & Cube Roots", f"Which integer cubed equals {r**3}?", f"{r}³ = {r**3}, so ³√{r**3} = {r}")


def _g8_exp_laws() -> MathProblem:
    base = random.choice([2, 3, 4, 5])
    m = random.randint(2, 4)
    n = random.randint(1, 3)
    k = random.randint(1, m + n - 1)
    net = m + n - k
    while base ** net > 1000:
        k = min(m + n - 1, k + 1)
        net = m + n - k
    ans = base ** net
    return MathProblem(
        f"{base}{to_sup(m)}·{base}{to_sup(n)} ÷ {base}{to_sup(k)}",
        float(ans),
        "Exponent Laws",
        "Same base: add exponents when multiplying, subtract when dividing.",
        f"Exponent = {m}+{n}−{k} = {net} → {base}{to_sup(net)} = {ans}",
    )


def _g8_pythagoras() -> MathProblem:
    a, b, c = random.choice([(3, 4, 5), (5, 12, 13), (6, 8, 10), (8, 15, 17), (9, 12, 15), (12, 16, 20), (7, 24, 25)])
    if random.random() < 0.55:
        return MathProblem(f"Legs {a}, {b}\nhypot c = ?", float(c), "Pythagorean", "Use c = √(a² + b²).", f"√({a*a} + {b*b}) = √{c*c} = {c}")
    return MathProblem(f"a={a}, c={c}\nleg b = ?", float(b), "Pythagorean", "Use b = √(c² − a²).", f"√({c*c} − {a*a}) = √{b*b} = {b}")


def _g8_linear_fn() -> MathProblem:
    m = random.choice([v for v in range(-5, 7) if v != 0])
    b = random.randint(-12, 12)
    k = random.randint(-5, 8)
    ans = m * k + b
    poly = fmt_poly([(m, "x"), (b, "")])
    return MathProblem(
        f"f(x) = {poly}\nf({fmt_minus(k)}) = ?",
        float(ans),
        "Linear Functions",
        f"Substitute x = {fmt_minus(k)} into the formula.",
        f"f({fmt_minus(k)}) = {fmt_minus(m)}({fmt_minus(k)}) + ({fmt_minus(b)}) = {fmt_minus(ans)}",
    )


def _g9_quadratic() -> MathProblem:
    kind = random.choice(["root", "vertex", "eval"])
    if kind == "root":
        r_pos = random.randint(1, 9)
        r_neg = random.randint(-7, 0)
        b = -(r_pos + r_neg)
        c = r_pos * r_neg
        poly = fmt_poly([(1, "x²"), (b, "x"), (c, "")])
        return MathProblem(
            f"{poly} = 0\nPositive x = ?",
            float(r_pos),
            "Quadratics",
            f"Factor into (x − r₁)(x − r₂) = 0 where r₁ + r₂ = {fmt_minus(-b)} and r₁r₂ = {fmt_minus(c)}.",
            f"Roots are {fmt_minus(r_pos)} and {fmt_minus(r_neg)} → positive root is {r_pos}",
        )
    if kind == "vertex":
        a = random.choice([1, 2])
        vx = random.randint(-6, 6)
        b = -2 * a * vx
        c = random.randint(-10, 10)
        poly = fmt_poly([(a, "x²"), (b, "x"), (c, "")])
        return MathProblem(
            f"Vertex x of\n{poly}",
            float(vx),
            "Quadratics",
            "Axis of symmetry / vertex x-coordinate is x = −b / (2a).",
            f"x = −({fmt_minus(b)}) / (2×{a}) = {fmt_minus(vx)}",
        )
    a = random.randint(1, 3)
    b = random.randint(-5, 5)
    c = random.randint(-8, 8)
    k = random.randint(-3, 5)
    ans = a * k * k + b * k + c
    poly = fmt_poly([(a, "x²"), (b, "x"), (c, "")])
    return MathProblem(
        f"f(x)={poly}\nf({fmt_minus(k)}) = ?",
        float(ans),
        "Quadratics",
        f"Plug x = {fmt_minus(k)} into each term carefully.",
        f"{a}({k*k}) + ({b})({fmt_minus(k)}) + ({fmt_minus(c)}) = {fmt_minus(ans)}",
    )


def _g9_systems() -> MathProblem:
    x = random.randint(-5, 9)
    y = random.randint(-5, 9)
    if random.random() < 0.55:
        s, d = x + y, x - y
        target = random.choice(["x", "y"])
        ans = x if target == "x" else y
        hint = "Add the two equations to eliminate y, or subtract to eliminate x."
        sol = f"2x = {fmt_minus(s+d)} → x = {fmt_minus(x)}, y = {fmt_minus(y)}"
        return MathProblem(f"x+y={fmt_minus(s)}, x−y={fmt_minus(d)}\n{target} = ?", float(ans), "Systems", hint, sol)
    s1 = 2 * x + y
    s2 = x + y
    return MathProblem(
        f"2x+y={fmt_minus(s1)}, x+y={fmt_minus(s2)}\nx = ?",
        float(x),
        "Systems",
        "Subtract the second equation from the first to eliminate y.",
        f"(2x+y) − (x+y) = {fmt_minus(s1)} − ({fmt_minus(s2)}) → x = {fmt_minus(x)}",
    )


def _g9_radicals() -> MathProblem:
    r1, r2 = random.randint(2, 10), random.randint(2, 9)
    k = random.randint(1, 3)
    op = random.choice(["+", "−", "×"])
    k_str = "" if k == 1 else str(k)
    if op == "+":
        ans = k * r1 + r2
    elif op == "−":
        ans = k * r1 - r2
    else:
        ans = k * r1 * r2
    return MathProblem(
        f"{k_str}√{r1*r1} {op} √{r2*r2}",
        float(ans),
        "Radicals",
        "Evaluate each square root first, then combine.",
        f"{k}×{r1} {op} {r2} = {fmt_minus(ans)}",
    )


def _g9_coord() -> MathProblem:
    if random.random() < 0.5:
        x1, y1 = random.randint(-5, 5), random.randint(-5, 5)
        dx, dy, dist = random.choice([(3, 4, 5), (6, 8, 10), (5, 12, 13)])
        x2, y2 = x1 + dx, y1 + dy
        return MathProblem(
            f"d(({fmt_minus(x1)},{fmt_minus(y1)}),({fmt_minus(x2)},{fmt_minus(y2)}))",
            float(dist),
            "Coord Geometry",
            "Use d = √((x₂−x₁)² + (y₂−y₁)²).",
            f"√({dx}² + {dy}²) = √{dist*dist} = {dist}",
        )
    x1 = random.randint(-10, 10)
    x2 = x1 + random.randrange(-10, 11, 2)
    y1, y2 = random.randint(-8, 8), random.randint(-8, 8)
    mx = (x1 + x2) // 2
    return MathProblem(
        f"Midpoint x of\n({fmt_minus(x1)},{fmt_minus(y1)}), ({fmt_minus(x2)},{fmt_minus(y2)})",
        float(mx),
        "Coord Geometry",
        "Average the two x-coordinates: (x₁ + x₂) / 2.",
        f"({fmt_minus(x1)} + {fmt_minus(x2)}) / 2 = {fmt_minus(mx)}",
    )


# --- High School (Grades 10–12) --------------------------------------------

def _g10_discriminant() -> MathProblem:
    a = random.randint(1, 4)
    b = random.randint(-9, 9)
    c = random.randint(-8, 8)
    disc = b * b - 4 * a * c
    poly = fmt_poly([(a, "x²"), (b, "x"), (c, "")])
    nature = "2 real roots" if disc > 0 else ("1 double root" if disc == 0 else "2 complex roots")
    return MathProblem(
        f"Δ = b²−4ac of\n{poly}",
        float(disc),
        "Discriminant",
        "Identify a, b, c from ax² + bx + c, then compute b² − 4ac.",
        f"({fmt_minus(b)})² − 4({a})({fmt_minus(c)}) = {b*b} − ({fmt_minus(4*a*c)}) = {fmt_minus(disc)} ({nature})",
    )


def _g10_trig() -> MathProblem:
    table = [
        ("sin 0°", 0.0), ("sin 30°", 0.5), ("sin 90°", 1.0), ("sin 150°", 0.5), ("sin 180°", 0.0), ("sin 270°", -1.0),
        ("cos 0°", 1.0), ("cos 60°", 0.5), ("cos 90°", 0.0), ("cos 120°", -0.5), ("cos 180°", -1.0), ("cos 360°", 1.0),
        ("tan 0°", 0.0), ("tan 45°", 1.0), ("tan 135°", -1.0), ("tan 180°", 0.0),
    ]
    if random.random() < 0.65:
        label, val = random.choice(table)
        return MathProblem(label, val, "Special Trig", "Recall the unit circle coordinates (cos θ, sin θ).", f"{label} = {fmt_minus(val)}")
    (l1, v1), (l2, v2) = random.sample(table, 2)
    ans = v1 + v2
    return MathProblem(f"{l1} + {l2}", ans, "Special Trig", "Evaluate each special angle ratio, then add.", f"{fmt_minus(v1)} + ({fmt_minus(v2)}) = {fmt_minus(ans)}")


def _g10_arith_seq() -> MathProblem:
    a1 = random.randint(-5, 15)
    d = random.choice([v for v in range(-5, 9) if v != 0])
    n = random.randint(5, 15)
    ans = a1 + (n - 1) * d
    return MathProblem(
        f"a{to_sub(1)}={fmt_minus(a1)}, d={fmt_minus(d)}\nFind a{to_sub(n)}",
        float(ans),
        "Arith Sequences",
        "Use aₙ = a₁ + (n − 1)d.",
        f"{fmt_minus(a1)} + ({n}−1)×({fmt_minus(d)}) = {fmt_minus(ans)}",
    )


def _g10_poly_eval() -> MathProblem:
    a = random.choice([1, 2, -1])
    b = random.randint(-4, 4)
    c = random.randint(-6, 6)
    d = random.randint(-8, 8)
    k = random.randint(-3, 3)
    ans = a * k**3 + b * k**2 + c * k + d
    poly = fmt_poly([(a, "x³"), (b, "x²"), (c, "x"), (d, "")])
    div = f"(x − {k})" if k >= 0 else f"(x + {abs(k)})"
    return MathProblem(
        f"({poly})\n÷ {div} rem = ?",
        float(ans),
        "Remainder Thm",
        f"Remainder Theorem: dividing P(x) by {div} gives remainder P({fmt_minus(k)}).",
        f"P({fmt_minus(k)}) = {fmt_minus(ans)}",
    )


def _g11_logs() -> MathProblem:
    if random.random() < 0.7:
        base = random.choice([2, 3, 4, 5, 10])
        max_exp = {2: 9, 3: 5, 4: 4, 5: 4, 10: 5}[base]
        exp = random.randint(0, max_exp)
        val = base ** exp
        return MathProblem(
            f"log{to_sub(base)}({val})",
            float(exp),
            "Logarithms",
            f"Ask: {base} to what power equals {val}?",
            f"{base}{to_sup(exp)} = {val} → log{to_sub(base)}({val}) = {exp}",
        )
    b1, e1 = random.choice([(2, 2), (2, 3), (2, 4), (3, 2), (3, 3), (10, 2)])
    b2, e2 = random.choice([(2, 1), (2, 3), (3, 1), (5, 2), (10, 1)])
    ans = e1 + e2
    return MathProblem(
        f"log{to_sub(b1)}({b1**e1}) + log{to_sub(b2)}({b2**e2})",
        float(ans),
        "Logarithms",
        "Evaluate each logarithm separately, then add.",
        f"{e1} + {e2} = {ans}",
    )


def _g11_geom_seq() -> MathProblem:
    a1 = random.randint(1, 5)
    r = random.choice([2, 3, -2])
    n = random.randint(3, 6 if abs(r) == 2 else 5)
    ans = a1 * (r ** (n - 1))
    return MathProblem(
        f"a{to_sub(1)}={a1}, r={fmt_minus(r)}\nFind a{to_sub(n)}",
        float(ans),
        "Geom Sequences",
        "Use aₙ = a₁ · rⁿ⁻¹.",
        f"{a1} × ({fmt_minus(r)}){to_sup(n-1)} = {a1} × {fmt_minus(r**(n-1))} = {fmt_minus(ans)}",
    )


def _g11_combinatorics() -> MathProblem:
    kind = random.choice(["fact", "perm", "comb"])
    if kind == "fact":
        n = random.randint(0, 6)
        ans = math.factorial(n)
        return MathProblem(f"{n}!", float(ans), "Combinatorics", "Multiply all integers from 1 to n (0! = 1).", f"{n}! = {ans}")
    if kind == "perm":
        n = random.randint(4, 7)
        r = random.randint(2, 3)
        ans = math.perm(n, r)
        return MathProblem(f"P({n}, {r})", float(ans), "Combinatorics", "Use P(n, r) = n! / (n − r)! (order matters).", f"P({n},{r}) = {n}!/{n-r}! = {ans}")
    n = random.randint(4, 9)
    r = random.randint(2, 3)
    ans = math.comb(n, r)
    return MathProblem(f"C({n}, {r})", float(ans), "Combinatorics", "Use C(n, r) = n! / (r!(n − r)!) (order does NOT matter).", f"C({n},{r}) = {ans}")


def _g11_exp_eq() -> MathProblem:
    base = random.choice([2, 3, 5])
    max_k = {2: 7, 3: 5, 5: 4}[base]
    k = random.randint(1, max_k)
    shift = random.randint(-3, 3)
    x = k - shift
    exp_str = "x" if shift == 0 else (f"x+{shift}" if shift > 0 else f"x−{abs(shift)}")
    rhs = base ** k
    return MathProblem(
        f"{base}{to_sup(f'({exp_str})')} = {rhs}\nx = ?",
        float(x),
        "Exp Equations",
        f"Rewrite {rhs} as a power of {base}, then equate exponents.",
        f"{rhs} = {base}{to_sup(k)} → {exp_str} = {k} → x = {fmt_minus(x)}",
    )


def _g12_derivative() -> MathProblem:
    a = random.choice([0, 1, 2, -1])
    b = random.randint(-4, 5)
    c = random.randint(-6, 6)
    d = random.randint(-9, 9)
    if a == 0 and b == 0:
        b = random.choice([2, 3, -2])
    k = random.randint(-2, 3)
    ans = 3 * a * k * k + 2 * b * k + c
    f_str = fmt_poly([(a, "x³"), (b, "x²"), (c, "x"), (d, "")])
    fp_str = fmt_poly([(3 * a, "x²"), (2 * b, "x"), (c, "")])
    return MathProblem(
        f"f(x)={f_str}\nf′({fmt_minus(k)}) = ?",
        float(ans),
        "Derivatives",
        "Use power rule: d/dx(xⁿ) = n·xⁿ⁻¹.",
        f"f′(x) = {fp_str} → f′({fmt_minus(k)}) = {fmt_minus(ans)}",
    )


def _g12_integral() -> MathProblem:
    kind = random.choice(["linear", "quad"])
    if kind == "linear":
        m = random.choice([2, 4, 6, -2])
        c = random.randint(-4, 5)
        lo = random.randint(0, 2)
        hi = lo + random.randint(1, 3)
        ans = (m * hi * hi / 2 + c * hi) - (m * lo * lo / 2 + c * lo)
        integrand = fmt_poly([(m, "x"), (c, "")])
        anti = fmt_poly([(m // 2, "x²"), (c, "x")])
        return MathProblem(
            f"∫{to_sub(lo)}{to_sup(hi)} ({integrand}) dx",
            float(ans),
            "Integrals",
            "Find the antiderivative F(x), then compute F(b) − F(a).",
            f"F(x) = {anti} → F({hi}) − F({lo}) = {fmt_minus(ans)}",
        )
    a = random.choice([3, 6, -3])
    hi = random.randint(1, 3)
    ans = (a // 3) * (hi ** 3)
    integrand = fmt_poly([(a, "x²")])
    anti = fmt_poly([(a // 3, "x³")])
    return MathProblem(
        f"∫{to_sub(0)}{to_sup(hi)} {integrand} dx",
        float(ans),
        "Integrals",
        "Power rule for integration: ∫ ax² dx = (a/3)x³.",
        f"F(x) = {anti} → {a//3}·{hi}³ − 0 = {fmt_minus(ans)}",
    )


def _g12_limit() -> MathProblem:
    kind = random.choice(["diff_sq", "diff_cube"])
    a = random.randint(1, 7)
    if kind == "diff_sq":
        ans = 2 * a
        return MathProblem(
            f"lim x→{a}\n(x² − {a*a})/(x − {a})",
            float(ans),
            "Limits",
            "Factor numerator: x² − a² = (x − a)(x + a), cancel (x − a), then plug in x = a.",
            f"Simplifies to (x + {a}) → {a} + {a} = {ans}",
        )
    a = random.randint(1, 5)
    ans = 3 * a * a
    return MathProblem(
        f"lim x→{a}\n(x³ − {a**3})/(x − {a})",
        float(ans),
        "Limits",
        "Factor x³ − a³ = (x − a)(x² + ax + a²) or apply L'Hôpital's rule.",
        f"3x² evaluated at x = {a} gives 3({a*a}) = {ans}",
    )


def _g12_determinant() -> MathProblem:
    a, b = random.randint(-5, 8), random.randint(-5, 8)
    c, d = random.randint(-5, 8), random.randint(-5, 8)
    ans = a * d - b * c
    return MathProblem(
        f"det | {fmt_minus(a):>2}  {fmt_minus(b):>2} |\n    | {fmt_minus(c):>2}  {fmt_minus(d):>2} |",
        float(ans),
        "Determinants",
        "For a 2×2 matrix, det = ad − bc.",
        f"({fmt_minus(a)})({fmt_minus(d)}) − ({fmt_minus(b)})({fmt_minus(c)}) = {fmt_minus(a*d)} − ({fmt_minus(b*c)}) = {fmt_minus(ans)}",
    )


GRADE_CURRICULUM: Dict[int, GradeConfig] = {
    1: GradeConfig(1, "Elementary", 60, "Add, subtract & missing numbers (0–20)", {
        "Addition": _g1_add,
        "Subtraction": _g1_sub,
        "Missing Number": _g1_missing,
    }),
    2: GradeConfig(2, "Elementary", 75, "Two-digit +/−, intro multiply & missing values", {
        "Two-Digit +/−": _g2_add_sub,
        "Intro Multiply": _g2_mul,
        "Missing Number": _g2_missing,
    }),
    3: GradeConfig(3, "Elementary", 90, "Times tables, exact division & multi-digit +/−", {
        "Times Tables": _g3_mul,
        "Exact Division": _g3_div,
        "Multi-Digit +/−": _g3_add_sub,
    }),
    4: GradeConfig(4, "Elementary", 105, "Order of ops, fractions & rectangle geometry", {
        "Order of Ops": _g4_order_ops,
        "Multi-Digit ÷": _g4_div,
        "Like Fractions": _g4_fractions,
        "Area & Perimeter": _g4_geometry,
    }),
    5: GradeConfig(5, "Elementary", 120, "Decimals, unlike fractions, % & volume", {
        "Decimals": _g5_decimals,
        "Unlike Fractions": _g5_unlike_frac,
        "Percentages": _g5_percent,
        "Volume": _g5_volume,
    }),
    6: GradeConfig(6, "Elementary", 135, "Signed integers, ratios, % & exponents", {
        "Signed Integers": _g6_integers,
        "Ratios & Rates": _g6_ratio,
        "Percentages": _g6_percent,
        "Exponents": _g6_powers,
    }),
    7: GradeConfig(7, "Middle School", 150, "Linear equations, signed ops & proportions", {
        "Linear Equations": _g7_linear_eq,
        "Signed Order Ops": _g7_signed_ops,
        "Percent Change": _g7_percent_change,
        "Proportions": _g7_proportion,
    }),
    8: GradeConfig(8, "Middle School", 180, "Roots, exponent laws, Pythagoras & functions", {
        "Square & Cube Roots": _g8_roots,
        "Exponent Laws": _g8_exp_laws,
        "Pythagorean": _g8_pythagoras,
        "Linear Functions": _g8_linear_fn,
    }),
    9: GradeConfig(9, "Middle School", 180, "Quadratics, systems, radicals & coordinates", {
        "Quadratics": _g9_quadratic,
        "Systems": _g9_systems,
        "Radicals": _g9_radicals,
        "Coord Geometry": _g9_coord,
    }),
    10: GradeConfig(10, "High School", 210, "Discriminant, trig angles, sequences & poly", {
        "Discriminant": _g10_discriminant,
        "Special Trig": _g10_trig,
        "Arith Sequences": _g10_arith_seq,
        "Remainder Thm": _g10_poly_eval,
    }),
    11: GradeConfig(11, "High School", 240, "Logs, geometric series, combinatorics & exp", {
        "Logarithms": _g11_logs,
        "Geom Sequences": _g11_geom_seq,
        "Combinatorics": _g11_combinatorics,
        "Exp Equations": _g11_exp_eq,
    }),
    12: GradeConfig(12, "High School", 270, "Derivatives, integrals, limits & determinants", {
        "Derivatives": _g12_derivative,
        "Integrals": _g12_integral,
        "Limits": _g12_limit,
        "Determinants": _g12_determinant,
    }),
}

# ---------------------------------------------------------------------------
# Physics Curriculum (Grades 7–12)
# ---------------------------------------------------------------------------

def _p7_speed() -> MathProblem:
    mode = random.choice(["v", "d", "t"])
    v = random.randint(2, 18)
    t = random.randint(2, 12)
    d = v * t
    if mode == "v":
        return MathProblem(f"d={d} m, t={t} s\nSpeed v = ? m/s", float(v), "Speed & Motion", "Use v = d ÷ t.", f"v = {d} / {t} = {v} m/s", "m/s")
    if mode == "d":
        return MathProblem(f"v={v} m/s, t={t} s\nDist d = ? m", float(d), "Speed & Motion", "Use d = v × t.", f"d = {v} × {t} = {d} m", "m")
    return MathProblem(f"d={d} m, v={v} m/s\nTime t = ? s", float(t), "Speed & Motion", "Use t = d ÷ v.", f"t = {d} / {v} = {t} s", "s")


def _p7_density() -> MathProblem:
    rho = random.randint(2, 12)
    vol = random.randint(2, 10)
    mass = rho * vol
    return MathProblem(f"m={mass} g, V={vol} cm³\nDensity ρ = ?", float(rho), "Density", "Use ρ = m ÷ V.", f"ρ = {mass} / {vol} = {rho} g/cm³", "g/cm³")


def _p7_weight() -> MathProblem:
    m = random.randint(2, 25)
    w = m * 10
    return MathProblem(f"m={m} kg (g=10)\nWeight W = ? N", float(w), "Weight Force", "Use W = m × g with g = 10 m/s².", f"W = {m} × 10 = {w} N", "N")


def _p8_newton() -> MathProblem:
    a = random.randint(2, 12)
    m = random.randint(2, 15)
    f = m * a
    if random.random() < 0.6:
        return MathProblem(f"m={m} kg, a={a} m/s²\nForce F = ? N", float(f), "Newton's 2nd Law", "Use F = m × a.", f"F = {m} × {a} = {f} N", "N")
    return MathProblem(f"F={f} N, m={m} kg\na = ? m/s²", float(a), "Newton's 2nd Law", "Rearrange to a = F ÷ m.", f"a = {f} / {m} = {a} m/s²", "m/s²")


def _p8_work_power() -> MathProblem:
    if random.random() < 0.5:
        f, d = random.randint(5, 40), random.randint(2, 15)
        w = f * d
        return MathProblem(f"F={f} N, d={d} m\nWork W = ? J", float(w), "Work & Power", "Use W = F × d.", f"W = {f} × {d} = {w} J", "J")
    p = random.randint(10, 90)
    t = random.randint(2, 10)
    w = p * t
    return MathProblem(f"W={w} J, t={t} s\nPower P = ? W", float(p), "Work & Power", "Use P = W ÷ t.", f"P = {w} / {t} = {p} W", "W")


def _p8_pressure() -> MathProblem:
    p = random.randint(5, 40)
    a = random.randint(2, 8)
    f = p * a
    return MathProblem(f"F={f} N, A={a} m²\nPressure = ? Pa", float(p), "Pressure", "Use P = F ÷ A.", f"P = {f} / {a} = {p} Pa", "Pa")


def _p9_energy() -> MathProblem:
    if random.random() < 0.5:
        m = random.choice([2, 4, 6, 8, 10])
        v = random.randint(2, 9)
        ke = 0.5 * m * v * v
        return MathProblem(f"m={m} kg, v={v} m/s\nKE = ? J", float(ke), "Energy", "Use KE = ½mv².", f"½ × {m} × {v}² = {format_number(ke)} J", "J")
    m = random.randint(2, 12)
    h = random.randint(2, 15)
    pe = m * 10 * h
    return MathProblem(f"m={m} kg, h={h} m\nPE = ? J (g=10)", float(pe), "Energy", "Use PE = mgh with g = 10 m/s².", f"PE = {m} × 10 × {h} = {pe} J", "J")


def _p9_ohm() -> MathProblem:
    i = random.randint(1, 10)
    r = random.randint(2, 15)
    v = i * r
    mode = random.choice(["V", "I", "R"])
    if mode == "V":
        return MathProblem(f"I={i} A, R={r} Ω\nVoltage V = ? V", float(v), "Ohm's Law", "Use V = I × R.", f"V = {i} × {r} = {v} V", "V")
    if mode == "I":
        return MathProblem(f"V={v} V, R={r} Ω\nCurrent I = ? A", float(i), "Ohm's Law", "Use I = V ÷ R.", f"I = {v} / {r} = {i} A", "A")
    return MathProblem(f"V={v} V, I={i} A\nResist R = ? Ω", float(r), "Ohm's Law", "Use R = V ÷ I.", f"R = {v} / {i} = {r} Ω", "Ω")


def _p9_wave() -> MathProblem:
    f = random.randint(2, 20)
    lam = random.randint(2, 12)
    v = f * lam
    return MathProblem(f"f={f} Hz, λ={lam} m\nWave v = ? m/s", float(v), "Waves", "Use v = f × λ.", f"v = {f} × {lam} = {v} m/s", "m/s")


def _p10_kinematics() -> MathProblem:
    if random.random() < 0.55:
        v0 = random.randint(0, 15)
        a = random.randint(2, 8)
        t = random.randint(2, 8)
        v = v0 + a * t
        return MathProblem(f"v{to_sub(0)}={v0}, a={a}, t={t} s\nv = ? m/s", float(v), "Kinematics", "Use v = v₀ + at.", f"v = {v0} + {a}×{t} = {v} m/s", "m/s")
    v0 = random.randint(0, 10)
    a = random.choice([2, 4, 6])
    t = random.randint(2, 6)
    s = v0 * t + (a * t * t) // 2
    return MathProblem(f"v{to_sub(0)}={v0}, a={a}, t={t} s\ndisp s = ? m", float(s), "Kinematics", "Use s = v₀t + ½at².", f"s = {v0}({t}) + ½({a})({t*t}) = {s} m", "m")


def _p10_momentum() -> MathProblem:
    m, v = random.randint(2, 15), random.randint(2, 14)
    p = m * v
    return MathProblem(f"m={m} kg, v={v} m/s\np = ? kg·m/s", float(p), "Momentum", "Use p = m × v.", f"p = {m} × {v} = {p} kg·m/s", "kg·m/s")


def _p10_elec_power() -> MathProblem:
    if random.random() < 0.55:
        v = random.choice([6, 12, 24, 120, 220])
        i = random.randint(2, 8)
        p = v * i
        return MathProblem(f"V={v} V, I={i} A\nPower P = ? W", float(p), "Electric Power", "Use P = V × I.", f"P = {v} × {i} = {p} W", "W")
    i = random.randint(2, 6)
    r = random.randint(2, 10)
    p = i * i * r
    return MathProblem(f"I={i} A, R={r} Ω\nPower P = ? W", float(p), "Electric Power", "Use P = I²R.", f"P = {i}² × {r} = {p} W", "W")


def _p11_resistors() -> MathProblem:
    if random.random() < 0.45:
        r1, r2 = random.randint(3, 30), random.randint(3, 30)
        req = r1 + r2
        return MathProblem(f"Series: {r1}Ω, {r2}Ω\nR{to_sub('eq')} = ? Ω", float(req), "Circuits", "Series resistors add: R_eq = R₁ + R₂.", f"R_eq = {r1} + {r2} = {req} Ω", "Ω")
    r1, r2, req = random.choice([(6, 6, 3), (4, 4, 2), (6, 3, 2), (12, 4, 3), (10, 10, 5), (12, 6, 4), (20, 5, 4), (15, 10, 6)])
    return MathProblem(f"Parallel: {r1}Ω, {r2}Ω\nR{to_sub('eq')} = ? Ω", float(req), "Circuits", "Parallel: R_eq = (R₁×R₂) ÷ (R₁+R₂).", f"({r1}×{r2})/({r1}+{r2}) = {req} Ω", "Ω")


def _p11_centripetal() -> MathProblem:
    r = random.choice([2, 3, 4, 5])
    v = random.choice([r * 2, r * 3, 2, 4, 6])
    m = random.choice([2, 4, 5, 10])
    while (m * v * v) % r != 0:
        m = r
    f = (m * v * v) // r
    return MathProblem(f"m={m}, v={v}, r={r} m\nF{to_sub('c')} = ? N", float(f), "Circular Motion", "Use centripetal force F_c = mv² ÷ r.", f"F_c = ({m}×{v*v}) / {r} = {f} N", "N")


def _p11_hooke() -> MathProblem:
    k = random.choice([50, 100, 150, 200, 250, 400])
    x = random.choice([0.1, 0.2, 0.3, 0.4, 0.5])
    f = k * x
    return MathProblem(f"k={k} N/m, x={x} m\nF = ? N", float(f), "Hooke's Law", "Use F = k × x.", f"F = {k} × {x} = {format_number(f)} N", "N")


def _p12_capacitor() -> MathProblem:
    c = random.randint(2, 12)
    v = random.choice([2, 4, 5, 6, 10])
    if random.random() < 0.5:
        q = c * v
        return MathProblem(f"C={c} μF, V={v} V\nCharge Q = ? μC", float(q), "Capacitors", "Use Q = C × V.", f"Q = {c} × {v} = {q} μC", "μC")
    u = 0.5 * c * v * v
    return MathProblem(f"C={c} F, V={v} V\nEnergy U = ? J", float(u), "Capacitors", "Use U = ½CV².", f"½ × {c} × {v}² = {format_number(u)} J", "J")


def _p12_halflife() -> MathProblem:
    n = random.randint(1, 4)
    m0 = random.choice([80, 100, 120, 160, 200, 240, 320])
    ans = m0 / (2 ** n)
    t_half = random.choice([2, 3, 5, 10])
    t = t_half * n
    return MathProblem(f"m{to_sub(0)}={m0}g, T½={t_half}y\nLeft after {t}y = ? g", float(ans), "Nuclear Decay", "Find half-lives n = t/T½, then m = m₀ ÷ 2ⁿ.", f"n = {t}/{t_half} = {n} → {m0}/2{to_sup(n)} = {format_number(ans)} g", "g")


def _p12_photon() -> MathProblem:
    # Use h ≈ 4 eV·fs (clean unit scaling: E(eV) = 4 × f(PHz))
    f = random.randint(1, 12)
    phi = random.randint(1, f * 2)
    if random.random() < 0.5:
        e = 4 * f
        return MathProblem(f"f={f} (h=4 eV·s)\nE = ? eV", float(e), "Quantum / Photo", "Use E = h × f.", f"E = 4 × {f} = {e} eV", "eV")
    e = 4 * f
    kmax = e - phi
    return MathProblem(f"E={e} eV, φ={phi} eV\nK{to_sub('max')} = ? eV", float(kmax), "Quantum / Photo", "Photoelectric: K_max = E_photon − φ.", f"K_max = {e} − {phi} = {kmax} eV", "eV")


PHYSICS_CURRICULUM: Dict[int, GradeConfig] = {
    7: GradeConfig(7, "Middle School", 150, "Speed, density & weight force", {
        "Speed & Motion": _p7_speed,
        "Density": _p7_density,
        "Weight Force": _p7_weight,
    }),
    8: GradeConfig(8, "Middle School", 165, "Newton's 2nd law, work, power & pressure", {
        "Newton's 2nd Law": _p8_newton,
        "Work & Power": _p8_work_power,
        "Pressure": _p8_pressure,
    }),
    9: GradeConfig(9, "Middle School", 180, "KE/PE energy, Ohm's law & wave speed", {
        "Energy": _p9_energy,
        "Ohm's Law": _p9_ohm,
        "Waves": _p9_wave,
    }),
    10: GradeConfig(10, "High School", 210, "Kinematics, momentum & electric power", {
        "Kinematics": _p10_kinematics,
        "Momentum": _p10_momentum,
        "Electric Power": _p10_elec_power,
    }),
    11: GradeConfig(11, "High School", 225, "Resistors, centripetal force & Hooke's law", {
        "Circuits": _p11_resistors,
        "Circular Motion": _p11_centripetal,
        "Hooke's Law": _p11_hooke,
    }),
    12: GradeConfig(12, "High School", 255, "Capacitors, half-life & photoelectric effect", {
        "Capacitors": _p12_capacitor,
        "Nuclear Decay": _p12_halflife,
        "Quantum / Photo": _p12_photon,
    }),
}


# ---------------------------------------------------------------------------
# Chemistry Curriculum (Grades 7–12)
# ---------------------------------------------------------------------------

def _c7_subatomic() -> MathProblem:
    elem, z, a = random.choice([
        ("C", 6, 12), ("N", 7, 14), ("O", 8, 16), ("Na", 11, 23),
        ("Mg", 12, 24), ("Al", 13, 27), ("P", 15, 31), ("S", 16, 32), ("Cl", 17, 35), ("K", 19, 39),
    ])
    neutrons = a - z
    return MathProblem(f"{to_sup(a)}{to_sub(z)}{elem}\nNeutrons = ?", float(neutrons), "Atomic Structure", "Neutrons = Mass number (A) − Atomic number (Z).", f"{a} − {z} = {neutrons} neutrons")


def _c7_density() -> MathProblem:
    rho = random.choice([1, 2, 3, 4, 5, 8, 10])
    v = random.randint(2, 12)
    m = rho * v
    return MathProblem(f"m={m} g, V={v} mL\nρ = ? g/mL", float(rho), "Density", "Use ρ = mass ÷ volume.", f"ρ = {m} / {v} = {rho} g/mL", "g/mL")


def _c7_percent_mass() -> MathProblem:
    solute = random.choice([5, 10, 15, 20, 25, 30, 40])
    total = random.choice([100, 200])
    pct = solute * 100 / total
    return MathProblem(f"{solute}g in {total}g soln\n% by mass = ?", float(pct), "Mass Percent", "% mass = (solute ÷ total solution) × 100.", f"({solute} / {total}) × 100 = {format_number(pct)}%", "%")


def _c8_molar_mass() -> MathProblem:
    comp, mm, breakdown = random.choice([
        ("H₂O", 18, "2(1)+16"), ("CO₂", 44, "12+2(16)"), ("CH₄", 16, "12+4(1)"),
        ("NH₃", 17, "14+3(1)"), ("O₂", 32, "2(16)"), ("NaOH", 40, "23+16+1"),
        ("CaCO₃", 100, "40+12+3(16)"), ("H₂SO₄", 98, "2(1)+32+4(16)"), ("HCl", 36.5, "1+35.5"), ("NaCl", 58.5, "23+35.5"),
    ])
    return MathProblem(f"Molar mass of {comp}\nM = ? g/mol", float(mm), "Molar Mass", "Sum atomic masses (H=1, C=12, N=14, O=16, Na=23, S=32, Cl=35.5, Ca=40).", f"{breakdown} = {format_number(mm)} g/mol", "g/mol")


def _c8_conc_pct() -> MathProblem:
    pct = random.choice([5, 10, 15, 20, 25, 40])
    vol = random.choice([100, 200, 500])
    mass = pct * vol / 100
    return MathProblem(f"{pct}% m/v in {vol} mL\nSolute = ? g", float(mass), "Concentration", "Mass (g) = (% ÷ 100) × Volume (mL).", f"({pct}/100) × {vol} = {format_number(mass)} g", "g")


def _c8_balance() -> MathProblem:
    eq, ans, sol = random.choice([
        ("?H₂ + O₂ → 2H₂O", 2, "2H₂ + O₂ → 2H₂O (4 H each side)"),
        ("N₂ + ?H₂ → 2NH₃", 3, "N₂ + 3H₂ → 2NH₃ (6 H each side)"),
        ("CH₄ + ?O₂ → CO₂ + 2H₂O", 2, "CH₄ + 2O₂ → CO₂ + 2H₂O (4 O each side)"),
        ("2H₂ + O₂ → ?H₂O", 2, "2H₂ + O₂ → 2H₂O (4 H, 2 O)"),
        ("4Fe + ?O₂ → 2Fe₂O₃", 3, "4Fe + 3O₂ → 2Fe₂O₃ (6 O each side)"),
        ("2Na + Cl₂ → ?NaCl", 2, "2Na + Cl₂ → 2NaCl"),
    ])
    return MathProblem(eq, float(ans), "Balancing Eq", "Balance the number of atoms on both sides.", sol)


def _c9_moles() -> MathProblem:
    comp, mm = random.choice([("H₂O", 18), ("CO₂", 44), ("CH₄", 16), ("NaOH", 40), ("O₂", 32), ("CaCO₃", 100)])
    n = random.choice([0.5, 1, 2, 3, 4, 5])
    mass = mm * n
    return MathProblem(f"{format_number(mass)}g of {comp}\nn = ? mol", float(n), "Moles", f"Use n = m ÷ M (M({comp}) = {mm} g/mol).", f"n = {format_number(mass)} / {mm} = {format_number(n)} mol", "mol")


def _c9_molarity() -> MathProblem:
    c = random.choice([0.5, 1, 2, 3, 4])
    v = random.choice([0.5, 1, 2, 4])
    n = c * v
    return MathProblem(f"{format_number(n)} mol in {format_number(v)} L\nMolarity = ? M", float(c), "Molarity", "Use M = moles ÷ liters of solution.", f"M = {format_number(n)} / {format_number(v)} = {format_number(c)} M", "M")


def _c9_dilution() -> MathProblem:
    c2 = random.choice([1, 2, 3])
    v2 = random.choice([4, 6, 8, 10])
    v1 = random.choice([1, 2])
    c1 = (c2 * v2) // v1
    return MathProblem(f"{c1}M×{v1}L → ?M×{v2}L\nC{to_sub(2)} = ? M", float(c2), "Dilution", "Use C₁V₁ = C₂V₂.", f"C₂ = ({c1}×{v1}) / {v2} = {c2} M", "M")


def _c10_stp_gas() -> MathProblem:
    n = random.choice([0.5, 1, 2, 3, 4, 5])
    vol = n * 22.4
    if random.random() < 0.5:
        return MathProblem(f"{format_number(n)} mol gas (STP)\nV = ? L", float(vol), "STP Gases", "At STP, 1 mol of ideal gas occupies 22.4 L.", f"V = {format_number(n)} × 22.4 = {format_number(vol)} L", "L")
    return MathProblem(f"{format_number(vol)} L gas (STP)\nn = ? mol", float(n), "STP Gases", "At STP, n = V ÷ 22.4 L/mol.", f"n = {format_number(vol)} / 22.4 = {format_number(n)} mol", "mol")


def _c10_ph() -> MathProblem:
    ph = random.randint(1, 13)
    if random.random() < 0.65:
        return MathProblem(f"[H⁺] = 10{to_sup(f'−{ph}')} M\npH = ?", float(ph), "pH & pOH", "Use pH = −log₁₀[H⁺].", f"−log₁₀(10⁻{to_sup(ph)}) = {ph}")
    poh = 14 - ph
    return MathProblem(f"pH = {ph} (25°C)\npOH = ?", float(poh), "pH & pOH", "At 25°C, pH + pOH = 14.", f"pOH = 14 − {ph} = {poh}")


def _c10_stoich() -> MathProblem:
    n = random.randint(1, 8)
    rxn, mult, target, sol = random.choice([
        (f"N₂+3H₂→2NH₃\n{n} mol N₂ → ? NH₃", 2, "NH₃", f"1:2 ratio → {n}×2 = {n*2} mol"),
        (f"2H₂+O₂→2H₂O\n{n} mol O₂ → ? H₂O", 2, "H₂O", f"1:2 ratio → {n}×2 = {n*2} mol"),
        (f"CH₄+2O₂→CO₂+2H₂O\n{n} mol CH₄ → ? H₂O", 2, "H₂O", f"1:2 ratio → {n}×2 = {n*2} mol"),
        (f"N₂+3H₂→2NH₃\n{n} mol N₂ → ? H₂", 3, "H₂", f"1:3 ratio → {n}×3 = {n*3} mol"),
    ])
    return MathProblem(rxn, float(n * mult), "Stoichiometry", "Multiply moles by the balanced mole ratio.", sol, "mol")


def _c11_enthalpy() -> MathProblem:
    m = random.choice([10, 20, 50, 100])
    dt = random.randint(5, 30)
    c = 4  # J/g·°C (rounded water heat capacity stated clearly)
    q = m * c * dt
    return MathProblem(f"m={m}g, ΔT={dt}°C\nq=? J (c=4)", float(q), "Thermochem", "Use q = m × c × ΔT (with c = 4 J/g·°C).", f"q = {m} × 4 × {dt} = {q} J", "J")


def _c11_boyle() -> MathProblem:
    p1 = random.choice([2, 3, 4, 6])
    v1 = random.choice([4, 6, 8, 10, 12])
    v2 = random.choice([2, 3, 4])
    while (p1 * v1) % v2 != 0:
        v2 = 2
    p2 = (p1 * v1) // v2
    return MathProblem(f"P{to_sub(1)}={p1}, V{to_sub(1)}={v1}, V{to_sub(2)}={v2}\nP{to_sub(2)} = ? atm", float(p2), "Boyle's Law", "At constant T, P₁V₁ = P₂V₂.", f"P₂ = ({p1}×{v1}) / {v2} = {p2} atm", "atm")


def _c11_kc() -> MathProblem:
    a = random.choice([1, 2, 4])
    b = random.choice([1, 2])
    c = random.choice([2, 4, 6])
    kc = (c * c) / (a * b)
    return MathProblem(f"A+B ↔ 2C\n[A]={a},[B]={b},[C]={c} → K{to_sub('c')}", float(kc), "Equilibrium", "K_c = [C]² / ([A][B]).", f"K_c = {c}² / ({a}×{b}) = {format_number(kc)}")


def _c12_gibbs() -> MathProblem:
    dh = random.randint(-80, 120)
    t = random.choice([200, 300, 400, 500])
    ds_j = random.choice([-200, -100, 100, 200, 300])  # J/K -> ds_j/1000 kJ/K
    dg = dh - t * (ds_j / 1000.0)
    return MathProblem(f"ΔH={dh} kJ, T={t}K\nΔS={ds_j} J/K → ΔG?", float(dg), "Gibbs Energy", "Use ΔG = ΔH − TΔS (convert ΔS to kJ/K by ÷1000!).", f"{dh} − {t}×({ds_j/1000:g}) = {format_number(dg)} kJ", "kJ")


def _c12_buffer() -> MathProblem:
    pka = random.choice([3.8, 4.7, 6.4, 7.2, 9.2])
    ratio, log_r = random.choice([(0.1, -1), (1, 0), (10, 1), (100, 2)])
    ph = round(pka + log_r, 2)
    return MathProblem(f"pK{to_sub('a')}={pka}\n[A⁻]/[HA]={ratio} → pH", float(ph), "Buffers", "Henderson-Hasselbalch: pH = pKₐ + log₁₀([A⁻]/[HA]).", f"pH = {pka} + ({log_r}) = {format_number(ph)}")


def _c12_hess() -> MathProblem:
    prod = random.randint(-400, -50)
    react = random.randint(-300, 50)
    ans = prod - react
    return MathProblem(f"ΣΔH(prod)={prod}\nΣΔH(react)={react} → ΔH", float(ans), "Hess's Law", "Use ΔH°_rxn = ΣΔH°f(products) − ΣΔH°f(reactants).", f"({prod}) − ({react}) = {ans} kJ", "kJ")


CHEMISTRY_CURRICULUM: Dict[int, GradeConfig] = {
    7: GradeConfig(7, "Middle School", 150, "Atomic structure, density & mass percent", {
        "Atomic Structure": _c7_subatomic,
        "Density": _c7_density,
        "Mass Percent": _c7_percent_mass,
    }),
    8: GradeConfig(8, "Middle School", 165, "Molar mass, concentration & balancing", {
        "Molar Mass": _c8_molar_mass,
        "Concentration": _c8_conc_pct,
        "Balancing Eq": _c8_balance,
    }),
    9: GradeConfig(9, "Middle School", 180, "Moles, molarity & solution dilution", {
        "Moles": _c9_moles,
        "Molarity": _c9_molarity,
        "Dilution": _c9_dilution,
    }),
    10: GradeConfig(10, "High School", 210, "STP gases, pH/pOH & stoichiometry", {
        "STP Gases": _c10_stp_gas,
        "pH & pOH": _c10_ph,
        "Stoichiometry": _c10_stoich,
    }),
    11: GradeConfig(11, "High School", 225, "Thermochemistry, Boyle's law & equilibrium", {
        "Thermochem": _c11_enthalpy,
        "Boyle's Law": _c11_boyle,
        "Equilibrium": _c11_kc,
    }),
    12: GradeConfig(12, "High School", 255, "Gibbs energy, buffers & Hess's law", {
        "Gibbs Energy": _c12_gibbs,
        "Buffers": _c12_buffer,
        "Hess's Law": _c12_hess,
    }),
}


# ---------------------------------------------------------------------------
# Biology Curriculum (Grades 7–12)
# ---------------------------------------------------------------------------

def _b7_magnification() -> MathProblem:
    eye = random.choice([5, 10, 15])
    obj = random.choice([4, 10, 40, 100])
    ans = eye * obj
    return MathProblem(f"Eyepiece {eye}×\nObj {obj}× → Total?", float(ans), "Microscopy", "Total magnification = eyepiece × objective.", f"{eye} × {obj} = {ans}×", "×")


def _b7_pulse() -> MathProblem:
    bpm = random.choice([60, 68, 72, 75, 80, 90, 100])
    mins = random.choice([2, 3, 4, 5])
    beats = bpm * mins
    return MathProblem(f"{bpm} bpm for {mins} min\nTotal beats = ?", float(beats), "Heart Rate", "Multiply beats per minute by total minutes.", f"{bpm} × {mins} = {beats} beats", "beats")


def _b7_energy_pyramid() -> MathProblem:
    steps = random.choice([1, 2])
    base = random.choice([1000, 2000, 5000, 10000])
    ans = base / (10 ** steps)
    lbl = "Primary" if steps == 1 else "Secondary"
    return MathProblem(f"Prod={base} kcal\n{lbl} consumer?", float(ans), "Energy Pyramid", "10% rule: only 10% of energy transfers up each trophic level.", f"{base} ÷ 10{to_sup(steps)} = {format_number(ans)} kcal", "kcal")


def _b8_mitosis() -> MathProblem:
    n = random.randint(2, 7)
    ans = 2 ** n
    return MathProblem(f"1 cell, {n} mitoses\nTotal cells = ?", float(ans), "Cell Division", "Each mitosis doubles cell count: N = 2ⁿ.", f"2{to_sup(n)} = {ans} cells", "cells")


def _b8_chargaff() -> MathProblem:
    a = random.choice([15, 18, 20, 22, 24, 28, 30, 32, 35])
    target = random.choice(["T", "G"])
    if target == "T":
        return MathProblem(f"DNA has {a}% A\n% T = ?", float(a), "DNA Base Rules", "Chargaff's rule: %A = %T and %G = %C.", f"%T = %A = {a}%", "%")
    g = 50 - a
    return MathProblem(f"DNA has {a}% A\n% G = ?", float(g), "DNA Base Rules", "%A + %T = 2(%A), remaining is split equally between G and C (%G = 50 − %A).", f"50% − {a}% = {g}%", "%")


def _b8_sav_ratio() -> MathProblem:
    s = random.choice([1, 2, 3, 4, 6])
    ans = 6.0 / s
    return MathProblem(f"Cell cube side {s}\nSA ÷ V ratio = ?", float(ans), "SA/V Ratio", "For a cube: SA = 6s², V = s³ → SA/V = 6/s.", f"6 ÷ {s} = {format_number(ans)}")


def _b9_punnett() -> MathProblem:
    cross, q, pct, sol = random.choice([
        ("Aa × Aa", "% aa", 25, "AA:Aa:aa = 1:2:1 → 1/4 = 25%"),
        ("Aa × Aa", "% A_ (dom)", 75, "AA + Aa = 3/4 = 75%"),
        ("Aa × Aa", "% Aa (het)", 50, "Aa = 2/4 = 50%"),
        ("Aa × aa", "% aa", 50, "Aa:aa = 1:1 → 50%"),
        ("AA × Aa", "% aa", 0, "Only AA and Aa produced → 0%"),
        ("AA × aa", "% Aa", 100, "All offspring are Aa → 100%"),
    ])
    return MathProblem(f"{cross}\n{q} = ?", float(pct), "Genetics", "Draw a 2×2 Punnett square and count matching genotypes.", sol, "%")


def _b9_codons() -> MathProblem:
    aa = random.randint(4, 30)
    bases = aa * 3
    if random.random() < 0.55:
        return MathProblem(f"mRNA: {bases} bases\nCodons/AA = ?", float(aa), "Translation", "Each codon has 3 nucleotide bases.", f"{bases} ÷ 3 = {aa} codons/amino acids")
    return MathProblem(f"{aa} amino acids\nmRNA bases = ?", float(bases), "Translation", "Multiply amino acids by 3 bases per codon.", f"{aa} × 3 = {bases} bases", "bases")


def _b9_osmosis() -> MathProblem:
    m0 = random.choice([10, 20, 40, 50])
    pct = random.choice([-20, -10, 10, 20, 25, 50])
    m1 = m0 * (1 + pct / 100)
    return MathProblem(f"{format_number(m0)}g → {format_number(m1)}g\n% mass Δ = ?", float(pct), "Osmosis", "% change = ((final − initial) ÷ initial) × 100.", f"({format_number(m1)}−{format_number(m0)})/{format_number(m0)} × 100 = {pct}%", "%")


def _b10_atp() -> MathProblem:
    gluc = random.randint(1, 8)
    if random.random() < 0.55:
        ans = gluc * 36
        return MathProblem(f"{gluc} glucose (aerobic)\nATP (36/gluc) = ?", float(ans), "Respiration", "Multiply glucose molecules by 36 ATP each.", f"{gluc} × 36 = {ans} ATP", "ATP")
    ans = gluc * 2
    return MathProblem(f"{gluc} glucose (anaerobic)\nNet ATP (2/gluc) = ?", float(ans), "Respiration", "Glycolysis alone nets 2 ATP per glucose.", f"{gluc} × 2 = {ans} ATP", "ATP")


def _b10_pop_density() -> MathProblem:
    d = random.randint(5, 45)
    area = random.randint(2, 12)
    n = d * area
    return MathProblem(f"N={n} in {area} km²\nDensity = ? /km²", float(d), "Pop Ecology", "Population density D = N ÷ Area.", f"{n} ÷ {area} = {d} /km²", "/km²")


def _b10_trophic() -> MathProblem:
    levels = random.choice([1, 2, 3])
    top = random.choice([1, 2, 5, 10])
    base = top * (10 ** levels)
    return MathProblem(f"Level {levels+1} = {top} J\nProducers = ? J", float(base), "Ecology", "Reverse the 10% rule: multiply by 10 for each level down.", f"{top} × 10{to_sup(levels)} = {base} J", "J")


def _b11_hardy() -> MathProblem:
    q = random.choice([0.1, 0.2, 0.3, 0.4, 0.5])
    p = round(1.0 - q, 2)
    mode = random.choice(["p", "het", "hom_rec"])
    if mode == "p":
        return MathProblem(f"q = {q}\nFind p (p+q=1)", float(p), "Hardy-Weinberg", "Allele frequencies sum to 1: p = 1 − q.", f"p = 1 − {q} = {p}")
    if mode == "het":
        ans = round(2 * p * q, 4)
        return MathProblem(f"q = {q}\nHet freq 2pq = ?", float(ans), "Hardy-Weinberg", "First find p = 1 − q, then compute 2pq.", f"2 × {p} × {q} = {format_number(ans)}")
    ans = round(q * q, 4)
    return MathProblem(f"q = {q}\nRecessive q² = ?", float(ans), "Hardy-Weinberg", "Homozygous recessive frequency is q².", f"({q})² = {format_number(ans)}")


def _b11_water_pot() -> MathProblem:
    psi_s = random.randint(-12, -1)
    psi_p = random.randint(0, 8)
    ans = psi_s + psi_p
    return MathProblem(f"Ψ{to_sub('s')}={psi_s}, Ψ{to_sub('p')}={psi_p} bar\nΨ = ? bar", float(ans), "Water Potential", "Use Ψ = Ψ_s + Ψ_p.", f"({psi_s}) + {psi_p} = {ans} bar", "bar")


def _b11_bacteria() -> MathProblem:
    n0 = random.choice([10, 20, 50, 100])
    gen_t = random.choice([15, 20, 30])
    gens = random.randint(2, 4)
    total_t = gen_t * gens
    ans = n0 * (2 ** gens)
    return MathProblem(f"N{to_sub(0)}={n0}, T={gen_t}m\nAfter {total_t}m = ?", float(ans), "Exp Growth", "Find generations n = t/T, then N = N₀ × 2ⁿ.", f"{n0} × 2{to_sup(gens)} = {ans}", "cells")


def _b12_chisquare() -> MathProblem:
    e = random.choice([10, 20, 25, 50])
    diff = random.choice([-10, -5, 5, 10])
    o = e + diff
    chi = (diff * diff) / e
    return MathProblem(f"O={o}, E={e}\n(O−E)²/E = ?", float(chi), "Chi-Square", "Compute ((Observed − Expected)²) ÷ Expected.", f"({diff})² / {e} = {format_number(chi)}")


def _b12_recomb() -> MathProblem:
    total = random.choice([100, 200, 400, 500])
    rf = random.choice([5, 10, 12, 15, 20, 25, 30])
    recomb = int(total * rf / 100)
    return MathProblem(f"{recomb}/{total} recomb\nRF = ? %", float(rf), "Linkage & RF", "Recombination Frequency = (recombinants ÷ total) × 100%.", f"({recomb}/{total}) × 100 = {rf}%", "%")


def _b12_logistic() -> MathProblem:
    r = random.choice([0.1, 0.2, 0.5])
    k = random.choice([100, 200, 400])
    frac = random.choice([0.25, 0.5, 0.75])
    n = int(k * frac)
    ans = r * n * (1 - n / k)
    return MathProblem(f"r={r}, N={n}, K={k}\ndN/dt = ?", float(ans), "Logistic Growth", "Use dN/dt = rN(1 − N/K).", f"{r}×{n}×(1−{n}/{k}) = {format_number(ans)}")


BIOLOGY_CURRICULUM: Dict[int, GradeConfig] = {
    7: GradeConfig(7, "Middle School", 150, "Microscopy, heart rate & energy pyramids", {
        "Microscopy": _b7_magnification,
        "Heart Rate": _b7_pulse,
        "Energy Pyramid": _b7_energy_pyramid,
    }),
    8: GradeConfig(8, "Middle School", 165, "Mitosis, DNA base rules & SA/V ratio", {
        "Cell Division": _b8_mitosis,
        "DNA Base Rules": _b8_chargaff,
        "SA/V Ratio": _b8_sav_ratio,
    }),
    9: GradeConfig(9, "Middle School", 180, "Punnett squares, codons & osmosis %", {
        "Genetics": _b9_punnett,
        "Translation": _b9_codons,
        "Osmosis": _b9_osmosis,
    }),
    10: GradeConfig(10, "High School", 210, "ATP respiration, population density & trophic", {
        "Respiration": _b10_atp,
        "Pop Ecology": _b10_pop_density,
        "Ecology": _b10_trophic,
    }),
    11: GradeConfig(11, "High School", 225, "Hardy-Weinberg, water potential & growth", {
        "Hardy-Weinberg": _b11_hardy,
        "Water Potential": _b11_water_pot,
        "Exp Growth": _b11_bacteria,
    }),
    12: GradeConfig(12, "High School", 255, "Chi-square, gene linkage & logistic growth", {
        "Chi-Square": _b12_chisquare,
        "Linkage & RF": _b12_recomb,
        "Logistic Growth": _b12_logistic,
    }),
}


# ---------------------------------------------------------------------------
# Unified Subject Curriculum Registry
# ---------------------------------------------------------------------------

CURRICULUM: Dict[str, Dict[int, GradeConfig]] = {
    "math": GRADE_CURRICULUM,
    "physics": PHYSICS_CURRICULUM,
    "chemistry": CHEMISTRY_CURRICULUM,
    "biology": BIOLOGY_CURRICULUM,
}

LEGACY_LEVEL_TO_GRADE: Dict[str, int] = {
    "easy": 2,
    "medium": 4,
    "hard": 6,
    "expert": 10,
}

ALL_TOPICS_KEY = "__all__"


def recommended_seconds(grade: int, grid_size: int, subject: str = "math") -> int:
    """Scale recommended timer by subject/grade complexity and grid size."""
    subj_map = CURRICULUM.get(subject, GRADE_CURRICULUM)
    cfg = subj_map.get(grade) or next(iter(subj_map.values()))
    multiplier = {2: 0.65, 3: 1.0, 4: 1.45}.get(grid_size, 1.0)
    return max(30, int(round((cfg.base_seconds * multiplier) / 15.0) * 15))


def generate_problems(
    size: int = 3,
    grade: int = 1,
    topic: str = ALL_TOPICS_KEY,
    subject: str = "math",
) -> List[List[MathProblem]]:
    """Generate a balanced size x size matrix of problems for any subject/grade."""
    subj_map = CURRICULUM.get(subject, GRADE_CURRICULUM)
    cfg = subj_map.get(grade) or next(iter(subj_map.values()))
    total = size * size
    if topic != ALL_TOPICS_KEY and topic in cfg.topics:
        gen = cfg.topics[topic]
        flat = [gen() for _ in range(total)]
    else:
        gens = list(cfg.topics.values())
        random.shuffle(gens)
        flat = [gens[i % len(gens)]() for i in range(total)]
        random.shuffle(flat)

    return [flat[r * size:(r + 1) * size] for r in range(size)]


# ---------------------------------------------------------------------------
# Snapshot & File Expression Solver
# ---------------------------------------------------------------------------

@dataclass
class GameSnapshot:
    timestamp: str
    grade: int
    topic: str
    size: int
    expressions: List[List[str]]
    answers: List[List[float]]
    user_grid: List[List[Optional[float]]]
    subject: str = "math"
    topics: List[List[str]] = field(default_factory=list)
    hints: List[List[str]] = field(default_factory=list)
    solutions: List[List[str]] = field(default_factory=list)
    units: List[List[str]] = field(default_factory=list)
    score: Optional[int] = None
    elapsed_seconds: Optional[int] = None

    def to_dict(self) -> Dict:
        data: Dict = {
            "timestamp": self.timestamp,
            "subject": self.subject,
            "grade": self.grade,
            "level": f"{self.subject}_grade_{self.grade}",
            "topic": self.topic,
            "size": self.size,
            "expressions": self.expressions,
            "answers": self.answers,
            "user_grid": self.user_grid,
            "topics": self.topics,
            "hints": self.hints,
            "solutions": self.solutions,
            "units": self.units,
        }
        if self.score is not None:
            data["score"] = self.score
        if self.elapsed_seconds is not None:
            data["elapsed_seconds"] = self.elapsed_seconds
        return data

    @classmethod
    def from_dict(cls, data: Dict) -> "GameSnapshot":
        expressions = [[str(c) for c in row] for row in data["expressions"]]
        answers = [[float(c) for c in row] for row in data["answers"]]
        size = int(data.get("size", len(expressions)))

        subject = str(data.get("subject", "math")).lower()
        if subject not in SUBJECT_META:
            subject = "math"
        meta = SUBJECT_META[subject]

        if "grade" in data:
            grade = max(meta.min_grade, min(meta.max_grade, int(data["grade"])))
        else:
            legacy = str(data.get("level", "easy")).lower()
            if "grade_" in legacy:
                grade = max(meta.min_grade, min(meta.max_grade, int(legacy.rsplit("_", 1)[1])))
            else:
                grade = LEGACY_LEVEL_TO_GRADE.get(legacy, 3)

        topic = str(data.get("topic", ALL_TOPICS_KEY))
        user_grid = data.get("user_grid")
        if not user_grid or len(user_grid) != size:
            user_grid = [[None for _ in range(size)] for _ in range(size)]
        else:
            user_grid = [[float(c) if c is not None else None for c in row] for row in user_grid]

        blank = [["" for _ in range(size)] for _ in range(size)]
        return cls(
            timestamp=str(data.get("timestamp", datetime.now().isoformat())),
            grade=grade,
            topic=topic,
            size=size,
            expressions=expressions,
            answers=answers,
            user_grid=user_grid,
            subject=subject,
            topics=data.get("topics") or [[f"{meta.label} G{grade}" for _ in range(size)] for _ in range(size)],
            hints=data.get("hints") or blank,
            solutions=data.get("solutions") or [
                [f"{expressions[i][j]} = {format_number(answers[i][j])}" for j in range(size)]
                for i in range(size)
            ],
            units=data.get("units") or blank,
            score=data.get("score"),
            elapsed_seconds=data.get("elapsed_seconds"),
        )


def safe_eval(expr: str) -> float:
    """Safely evaluate binary expressions of the form 'a op b'."""
    parts = expr.split()
    if len(parts) != 3:
        raise ValueError(f"Unsupported expression format: '{expr}'")
    a_s, op, b_s = parts
    if op not in SAFE_OPERATORS:
        raise ValueError(f"Unsupported operator: '{op}'")
    a = float(a_s)
    b = float(b_s)
    if b == 0 and op in ("/", "//", "%"):
        raise ZeroDivisionError("Division or modulo by zero")
    return float(SAFE_OPERATORS[op](a, b))


_FILE_EXPR_PATTERN = re.compile(
    r"sqrt\(\s*(-?\d+(?:\.\d+)?)\s*\)"
    r"|(-?\d+)\s*!"
    r"|(-?\d+(?:\.\d+)?)\s*(\^|\*\*|//|[+\-*/%])\s*(\d+(?:\.\d+)?)"
)


def extract_and_solve_expressions(content: str) -> List[Tuple[str, Optional[float], str]]:
    """Detect and safely evaluate math expressions in uploaded text files."""
    results: List[Tuple[str, Optional[float], str]] = []
    for match in _FILE_EXPR_PATTERN.finditer(content):
        sqrt_arg, fact_arg, left, op, right = match.groups()
        try:
            if sqrt_arg is not None:
                val = float(sqrt_arg)
                if val < 0:
                    raise ValueError("Negative square root")
                results.append((f"√({sqrt_arg})", math.sqrt(val), "Solved"))
            elif fact_arg is not None:
                n = int(fact_arg)
                if n < 0 or n > 20:
                    raise ValueError("Out of range (0–20)")
                results.append((f"{n}!", float(math.factorial(n)), "Solved"))
            else:
                norm_op = "**" if op == "^" else op
                display_op = "^" if op == "^" else op
                norm = f"{left} {norm_op} {right}"
                value = safe_eval(norm)
                results.append((f"{left} {display_op} {right}", value, "Solved"))
        except Exception as exc:
            results.append((match.group(0).strip(), None, str(exc)))
    return results


def add_card_shadow(widget: QWidget, blur: int = 20, offset_y: int = 4, alpha: int = 16) -> None:
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, offset_y)
    shadow.setColor(QColor(15, 23, 42, alpha))
    widget.setGraphicsEffect(shadow)


def export_snapshot_to_text(snap: GameSnapshot) -> str:
    meta = SUBJECT_META.get(snap.subject, SUBJECT_META["math"])
    cfg = CURRICULUM[meta.key].get(snap.grade) or next(iter(CURRICULUM[meta.key].values()))
    topic_label = "All Topics (Mixed)" if snap.topic == ALL_TOPICS_KEY else snap.topic
    lines = [
        f"{BRAND_NAME} — {meta.label} Grade {snap.grade} ({cfg.stage})",
        "=" * 52,
        f"Timestamp : {format_timestamp(snap.timestamp)}",
        f"Subject   : {meta.label}",
        f"Topic     : {topic_label}",
        f"Grid Size : {snap.size} × {snap.size}",
    ]
    if snap.score is not None:
        lines.append(f"Score     : {snap.score} / {snap.size * snap.size}")
    if snap.elapsed_seconds is not None:
        lines.append(f"Elapsed   : {format_clock(snap.elapsed_seconds)}")
    lines.extend(["", "Problems & Solutions:"])
    for i in range(snap.size):
        for j in range(snap.size):
            expr = snap.expressions[i][j].replace("\n", " ")
            unit = snap.units[i][j] if i < len(snap.units) and j < len(snap.units[i]) else ""
            u_sfx = f" {unit}" if unit else ""
            ans = f"{format_number(snap.answers[i][j])}{u_sfx}"
            user = snap.user_grid[i][j]
            u_str = f"{format_number(user)}{u_sfx}" if user is not None else "—"
            sol = snap.solutions[i][j] if i < len(snap.solutions) and j < len(snap.solutions[i]) else ""
            lines.append(f"  ({i+1},{j+1}) {expr}  |  Ans: {ans}  |  You: {u_str}  |  {sol}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Custom Graphics Board Item
# ---------------------------------------------------------------------------

class MathCellItem(QGraphicsItem):
    """Interactive board tile supporting multi-line math, hints, and grading badges."""

    STATE_DEFAULT = "default"
    STATE_CORRECT = "correct"
    STATE_WRONG = "wrong"

    def __init__(
        self,
        problem: MathProblem,
        row: int,
        col: int,
        cell_size: float,
        on_activate: Callable[[int, int], None],
        stage_accent: str = "#4F46E5",
        user_answer: Optional[float] = None,
    ):
        super().__init__()
        self.problem = problem
        self.user_answer: Optional[float] = user_answer
        self.row = row
        self.col = col
        self.cell_size = cell_size
        self.stage_accent = QColor(stage_accent)
        self._on_activate = on_activate

        self.state = self.STATE_DEFAULT
        self.is_focused_cell = False
        self.is_hovered = False
        self.is_masked = False
        self._pulse_phase = False

        self.setAcceptHoverEvents(True)
        self.setAcceptedMouseButtons(Qt.MouseButton.LeftButton)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def boundingRect(self) -> QRectF:
        pad = 6.0
        half = self.cell_size / 2.0
        return QRectF(-half - pad, -half - pad, self.cell_size + pad * 2, self.cell_size + pad * 2)

    def tile_rect(self) -> QRectF:
        half = self.cell_size / 2.0
        return QRectF(-half, -half, self.cell_size, self.cell_size)

    def set_pulse(self, phase: bool) -> None:
        if self.state == self.STATE_WRONG and self._pulse_phase != phase:
            self._pulse_phase = phase
            self.update()

    def set_answer(self, value: Optional[float]) -> None:
        self.user_answer = value
        self.state = self.STATE_DEFAULT
        self._pulse_phase = False
        self.update()

    def evaluate(self) -> bool:
        if self.user_answer is None:
            self.state = self.STATE_WRONG
            self.update()
            return False
        is_ok = math.isclose(
            float(self.user_answer),
            float(self.problem.answer),
            rel_tol=1e-5,
            abs_tol=0.01,
        )
        self.state = self.STATE_CORRECT if is_ok else self.STATE_WRONG
        self._pulse_phase = False
        self.update()
        return is_ok

    def hoverEnterEvent(self, event) -> None:
        self.is_hovered = True
        self.update()
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event) -> None:
        self.is_hovered = False
        self.update()
        super().hoverLeaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_activate(self.row, self.col)

    def _fit_font(self, text: str, max_w: float, max_h: float, start_pt: int, min_pt: int = 7) -> QFont:
        is_matrix = "det |" in text
        family = "Cascadia Mono" if is_matrix else APP_FONT_FAMILY
        lines = text.split("\n")
        pt = max(min_pt, start_pt)
        font = QFont(family, pt, QFont.Weight.Bold)
        while pt > min_pt:
            fm = QFontMetrics(font)
            widest = max(fm.horizontalAdvance(line) for line in lines)
            total_h = fm.height() * len(lines)
            if widest <= max_w and total_h <= max_h:
                break
            pt -= 1
            font.setPointSize(pt)
        return font

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        rect = self.tile_rect()
        radius = max(10.0, min(18.0, self.cell_size * 0.11))

        if self.state == self.STATE_CORRECT:
            bg_color, border_color, border_w = QColor("#ECFDF5"), QColor("#10B981"), 2.2
        elif self.state == self.STATE_WRONG:
            bg_color = QColor("#FEE2E2" if self._pulse_phase else "#FEF2F2")
            border_color = QColor("#EF4444" if self._pulse_phase else "#F87171")
            border_w = 2.2
        elif self.is_focused_cell:
            bg_color, border_color, border_w = QColor("#F5F7FF"), self.stage_accent, 2.4
        elif self.is_hovered:
            bg_color, border_color, border_w = QColor("#F8FAFC"), QColor("#818CF8"), 1.8
        else:
            bg_color = QColor("#FFFFFF")
            border_color = QColor("#CBD5E1" if self.user_answer is not None else "#E2E8F0")
            border_w = 1.5

        # Soft elevation shadow
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(15, 23, 42, 24 if self.is_hovered else 14))
        painter.drawRoundedRect(rect.translated(0, 3.5 if self.is_hovered else 2.5), radius, radius)

        # Body
        painter.setBrush(bg_color)
        painter.setPen(QPen(border_color, border_w))
        painter.drawRoundedRect(rect, radius, radius)

        # Top accent stripe when answered (ungraded)
        if self.state == self.STATE_DEFAULT and self.user_answer is not None and not self.is_masked:
            clip = QPainterPath()
            clip.addRoundedRect(rect, radius, radius)
            painter.save()
            painter.setClipPath(clip)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self.stage_accent)
            painter.drawRect(QRectF(rect.left(), rect.top(), rect.width(), 4.0))
            painter.restore()

        if self.is_masked:
            p_font = QFont(APP_FONT_FAMILY, max(10, int(self.cell_size * 0.14)), QFont.Weight.Bold)
            painter.setFont(p_font)
            painter.setPen(QColor("#94A3B8"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "• • •")
            return

        # Topic micro-tag (top-left)
        tag_font = QFont(APP_FONT_FAMILY, max(6, int(self.cell_size * 0.062)), QFont.Weight.DemiBold)
        painter.setFont(tag_font)
        painter.setPen(QColor("#94A3B8"))
        tag_w = rect.width() - (38.0 if self.state != self.STATE_DEFAULT else 18.0)
        elided_tag = QFontMetrics(tag_font).elidedText(self.problem.topic, Qt.TextElideMode.ElideRight, int(max(20, tag_w)))
        painter.drawText(
            QRectF(rect.left() + 9.0, rect.top() + 7.0, tag_w, 15.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            elided_tag,
        )

        # Graded vector badge (top-right)
        if self.state in (self.STATE_CORRECT, self.STATE_WRONG):
            badge_size = max(17.0, self.cell_size * 0.165)
            badge_rect = QRectF(rect.right() - badge_size - 7.0, rect.top() + 7.0, badge_size, badge_size)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#10B981") if self.state == self.STATE_CORRECT else QColor("#EF4444"))
            painter.drawEllipse(badge_rect)

            pen_w = max(1.7, badge_size * 0.13)
            painter.setPen(QPen(QColor("#FFFFFF"), pen_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            cx, cy = badge_rect.center().x(), badge_rect.center().y()
            d = badge_size * 0.22
            if self.state == self.STATE_CORRECT:
                painter.drawLine(QPointF(cx - d * 1.1, cy + d * 0.05), QPointF(cx - d * 0.2, cy + d * 0.9))
                painter.drawLine(QPointF(cx - d * 0.2, cy + d * 0.9), QPointF(cx + d * 1.15, cy - d * 0.75))
            else:
                painter.drawLine(QPointF(cx - d, cy - d), QPointF(cx + d, cy + d))
                painter.drawLine(QPointF(cx + d, cy - d), QPointF(cx - d, cy + d))

        # Expression zone (adapts dynamically for single-line vs multi-line & answered/graded states)
        expr_text = display_expression(self.problem.expression)
        is_multiline = "\n" in expr_text
        top_zone = rect.top() + max(22.0, self.cell_size * 0.18)

        if self.state == self.STATE_WRONG and self.user_answer is not None:
            bottom_zone = rect.center().y() + self.cell_size * 0.01
        elif self.user_answer is not None or self.state == self.STATE_WRONG:
            bottom_zone = rect.center().y() + self.cell_size * 0.08
        else:
            bottom_zone = rect.bottom() - self.cell_size * 0.22

        expr_rect = QRectF(rect.left() + 8.0, top_zone, rect.width() - 16.0, max(20.0, bottom_zone - top_zone))
        start_pt = int(self.cell_size * (0.115 if is_multiline else 0.16))
        expr_font = self._fit_font(expr_text, expr_rect.width() - 4.0, expr_rect.height(), start_pt, min_pt=7)
        painter.setFont(expr_font)
        painter.setPen(QColor("#0F172A"))
        painter.drawText(expr_rect, Qt.AlignmentFlag.AlignCenter, expr_text)

        # User answer pill
        if self.user_answer is not None:
            ans_text = f"= {fmt_minus(self.user_answer)}"
            ans_font = self._fit_font(ans_text, rect.width() - 28.0, self.cell_size * 0.18, int(self.cell_size * 0.115), min_pt=7)
            painter.setFont(ans_font)
            fm = QFontMetrics(ans_font)
            pill_w = min(rect.width() - 16.0, fm.horizontalAdvance(ans_text) + 16.0)
            pill_h = fm.height() + 5.0
            pill_top = (
                rect.center().y() + self.cell_size * 0.06
                if self.state == self.STATE_WRONG
                else rect.center().y() + self.cell_size * 0.12
            )
            pill_rect = QRectF(rect.center().x() - pill_w / 2.0, pill_top, pill_w, pill_h)

            if self.state == self.STATE_CORRECT:
                pill_bg, pill_fg = QColor("#D1FAE5"), QColor("#065F46")
            elif self.state == self.STATE_WRONG:
                pill_bg, pill_fg = QColor("#FEE2E2"), QColor("#991B1B")
            else:
                pill_bg, pill_fg = QColor("#EEF2FF"), QColor("#4338CA")

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(pill_bg)
            painter.drawRoundedRect(pill_rect, pill_h / 2.0, pill_h / 2.0)
            painter.setPen(pill_fg)
            painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, ans_text)
        elif self.state == self.STATE_DEFAULT:
            hint_font = QFont(APP_FONT_FAMILY, max(6, int(self.cell_size * 0.075)))
            painter.setFont(hint_font)
            painter.setPen(QColor("#94A3B8"))
            hint_rect = QRectF(rect.left() + 6, rect.bottom() - self.cell_size * 0.19, rect.width() - 12, self.cell_size * 0.14)
            painter.drawText(hint_rect, Qt.AlignmentFlag.AlignCenter, "Click to answer")

        # Expected answer hint on wrong tiles
        if self.state == self.STATE_WRONG:
            unit_sfx = f" {self.problem.unit}" if self.problem.unit and len(self.problem.unit) <= 4 else ""
            exp_text = f"Ans: {fmt_minus(self.problem.answer)}{unit_sfx}"
            exp_font = self._fit_font(exp_text, rect.width() - 14.0, self.cell_size * 0.14, int(self.cell_size * 0.085), min_pt=6)
            painter.setFont(exp_font)
            painter.setPen(QColor("#B91C1C"))
            exp_rect = QRectF(rect.left() + 6, rect.bottom() - self.cell_size * 0.16, rect.width() - 12, self.cell_size * 0.13)
            painter.drawText(exp_rect, Qt.AlignmentFlag.AlignCenter, exp_text)


# ---------------------------------------------------------------------------
# Brand Identity — Koorii Koorii Custom Vector Logo
# ---------------------------------------------------------------------------

def render_brand_pixmap(size: int = 96, accent_hex: str = "#4F46E5") -> QPixmap:
    """Render the Koorii Koorii geometric atom-monogram emblem cleanly at any size."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    s = float(size)
    margin = s * 0.04
    rect = QRectF(margin, margin, s - margin * 2, s - margin * 2)
    radius = s * 0.25

    # Multi-stop vibrant gradient squircle
    grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    grad.setColorAt(0.0, QColor(accent_hex))
    grad.setColorAt(0.55, QColor("#6366F1"))
    grad.setColorAt(1.0, QColor("#06B6D4"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(grad))
    painter.drawRoundedRect(rect, radius, radius)

    # Subtle glossy inner rim
    rim_pen = QPen(QColor(255, 255, 255, 65), max(1.0, s * 0.025))
    painter.setPen(rim_pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(rect.adjusted(s * 0.02, s * 0.02, -s * 0.02, -s * 0.02), radius * 0.92, radius * 0.92)

    # Subtle science orbital ring behind monogram
    cx, cy = s / 2.0, s / 2.0
    painter.save()
    painter.translate(cx, cy)
    painter.rotate(-26)
    orbit_pen = QPen(QColor(255, 255, 255, 95), max(1.2, s * 0.032))
    painter.setPen(orbit_pen)
    painter.drawEllipse(QPointF(0, 0), s * 0.37, s * 0.14)
    # Orbiting spark dot
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#FDE047"))
    painter.drawEllipse(QPointF(s * 0.33, -s * 0.055), s * 0.052, s * 0.052)
    painter.restore()

    # Stylized interlocking geometric "K" monogram
    stroke = QPen(QColor("#FFFFFF"), max(2.2, s * 0.095), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(stroke)
    # Vertical stem
    painter.drawLine(QPointF(s * 0.34, s * 0.28), QPointF(s * 0.34, s * 0.72))
    # Upper & lower arms
    painter.drawLine(QPointF(s * 0.64, s * 0.29), QPointF(s * 0.38, s * 0.50))
    painter.drawLine(QPointF(s * 0.40, s * 0.50), QPointF(s * 0.67, s * 0.72))

    painter.end()
    return pm


def create_brand_icon(accent_hex: str = "#4F46E5") -> QIcon:
    icon = QIcon()
    for sz in (32, 64, 128):
        icon.addPixmap(render_brand_pixmap(sz, accent_hex))
    return icon


class BrandLogoWidget(QWidget):
    """High-DPI crisp vector widget displaying the Koorii Koorii emblem."""

    def __init__(self, size: int = 48, accent_hex: str = "#4F46E5", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._size = size
        self._accent = accent_hex
        self.setFixedSize(size, size)

    def set_accent(self, accent_hex: str) -> None:
        if self._accent != accent_hex:
            self._accent = accent_hex
            self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        # Render at 2x for sharp HiDPI output
        pm = render_brand_pixmap(self._size * 2, self._accent)
        painter.drawPixmap(self.rect(), pm)
        painter.end()


# ---------------------------------------------------------------------------
# Reusable UI Components & Dialogs
# ---------------------------------------------------------------------------

class StatPill(QFrame):
    def __init__(self, title: str, value: str = "—", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("StatPill")
        self.setMinimumWidth(88)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(1)

        title_lbl = QLabel(title.upper())
        title_lbl.setObjectName("StatTitle")
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.value_lbl = QLabel(value)
        self.value_lbl.setObjectName("StatValue")
        self.value_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title_lbl)
        layout.addWidget(self.value_lbl)

    def set_value(self, value: str, color: Optional[str] = None) -> None:
        self.value_lbl.setText(value)
        fg = color or "#0F172A"
        self.value_lbl.setStyleSheet(f"color: {fg}; font-size: 16px; font-weight: 700;")


class StatusBanner(QLabel):
    def __init__(self, message: str = "", level: str = "info", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWordWrap(True)
        self.set_status(message, level)

    def set_status(self, message: str, level: str = "info") -> None:
        bg, border, fg = STATUS_STYLES.get(level, STATUS_STYLES["info"])
        icons = {"info": "●", "success": "✓", "warning": "!", "error": "×"}
        self.setText(f"  {icons.get(level, '●')}  {message}")
        self.setStyleSheet(
            f"background-color: {bg}; border: 1px solid {border}; color: {fg}; "
            f"border-radius: 10px; padding: 8px 12px; font-weight: 600; font-size: 12px;"
        )


class GameTimer:
    def __init__(
        self,
        label: QLabel,
        progress_bar: QProgressBar,
        total_seconds: int,
        untimed: bool,
        on_timeout: Callable[[], None],
        parent: Optional[QWidget] = None,
    ):
        self.label = label
        self.progress_bar = progress_bar
        self.total_seconds = max(1, total_seconds)
        self.remaining = self.total_seconds
        self.elapsed = 0
        self.untimed = untimed
        self.on_timeout = on_timeout
        self.paused = False

        self.timer = QTimer(parent)
        self.timer.timeout.connect(self._tick)
        if untimed:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100)
        else:
            self.progress_bar.setRange(0, self.total_seconds)
        self._render()

    def start(self) -> None:
        self.paused = False
        self.timer.start(1000)

    def stop(self) -> None:
        self.timer.stop()

    def toggle_pause(self) -> bool:
        self.paused = not self.paused
        if self.paused:
            self.timer.stop()
            self.label.setStyleSheet(
                'font-family: "Cascadia Mono", "Consolas", monospace; '
                "font-size: 20px; font-weight: 700; color: #64748B;"
            )
        else:
            self.timer.start(1000)
            self._render()
        return self.paused

    @property
    def elapsed_seconds(self) -> int:
        return self.elapsed

    def _tick(self) -> None:
        self.elapsed += 1
        if not self.untimed and self.remaining > 0:
            self.remaining -= 1
        self._render()
        if not self.untimed and self.remaining <= 0:
            self.timer.stop()
            self.on_timeout()

    def _render(self) -> None:
        if self.untimed:
            self.label.setText(format_clock(self.elapsed))
            self.label.setStyleSheet(
                'font-family: "Cascadia Mono", "Consolas", monospace; '
                "font-size: 20px; font-weight: 700; color: #4338CA;"
            )
            self.progress_bar.setStyleSheet(
                "QProgressBar#TimerBar { background-color: #E2E8F0; border: none; border-radius: 4px; height: 7px; }"
                "QProgressBar#TimerBar::chunk { background-color: #818CF8; border-radius: 4px; }"
            )
            return

        ratio = self.remaining / self.total_seconds
        self.progress_bar.setValue(self.remaining)
        self.label.setText(format_clock(self.remaining))
        color = "#DC2626" if self.remaining <= 0 else ("#EF4444" if ratio <= 0.2 else ("#F59E0B" if ratio <= 0.45 else "#10B981"))
        text_color = "#DC2626" if ratio <= 0.2 else "#0F172A"
        self.label.setStyleSheet(
            f'font-family: "Cascadia Mono", "Consolas", monospace; '
            f"font-size: 20px; font-weight: 700; color: {text_color};"
        )
        self.progress_bar.setStyleSheet(
            f"QProgressBar#TimerBar {{ background-color: #E2E8F0; border: none; border-radius: 4px; height: 7px; }}"
            f"QProgressBar#TimerBar::chunk {{ background-color: {color}; border-radius: 4px; }}"
        )


class AnswerDialog(QDialog):
    """Modal input dialog supporting fractions, decimals, and toggleable hints."""

    def __init__(
        self,
        problem: MathProblem,
        current_value: Optional[float],
        grade: int,
        row: int,
        col: int,
        parent: Optional[QWidget] = None,
        subject: str = "math",
    ):
        super().__init__(parent)
        s_meta = SUBJECT_META.get(subject, SUBJECT_META["math"])
        self.setWindowTitle(f"{s_meta.label} G{grade}  •  {problem.topic}")
        self.setFixedWidth(410)
        self.setModal(True)
        self.parsed_value: Optional[float] = None
        self.cleared = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)

        meta = QLabel(f"{s_meta.label.upper()}  •  GRADE {grade}  •  {problem.topic.upper()}")
        meta.setObjectName("FieldLabel")
        meta.setAlignment(Qt.AlignmentFlag.AlignCenter)

        expr_lbl = QLabel(display_expression(problem.expression))
        expr_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        expr_lbl.setWordWrap(True)
        is_matrix = "det |" in problem.expression
        expr_font_family = '"Cascadia Mono", "Consolas", monospace' if is_matrix else f'"{APP_FONT_FAMILY}", sans-serif'
        expr_lbl.setStyleSheet(
            f"font-family: {expr_font_family}; font-size: 21px; font-weight: 700; "
            f"color: {s_meta.accent}; background-color: {s_meta.soft_bg}; border: 1px solid {s_meta.accent}; "
            f"border-radius: 12px; padding: 14px 12px;"
        )

        self.input_edit = QLineEdit()
        self.input_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        unit_hint = f" ({problem.unit})" if problem.unit else ""
        self.input_edit.setPlaceholderText(f"Enter numeric answer{unit_hint}")
        self.input_edit.setStyleSheet("font-size: 17px; padding: 9px 12px;")
        if current_value is not None:
            self.input_edit.setText(format_number(current_value, max_decimals=6))
            self.input_edit.selectAll()

        tip_text = (
            f"Expected unit: {problem.unit}  •  Enter number only (e.g. 12, −2.5, or 3/4)."
            if problem.unit
            else "Tip: Accepts integers, decimals (−2.5), and fractions (3/4)."
        )
        hint_note = QLabel(tip_text)
        hint_note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint_note.setStyleSheet("font-size: 11px; color: #64748B;")

        self.hint_btn = QPushButton("Show Hint")
        self.hint_btn.setObjectName("AccentOutlineBtn")
        self.hint_btn.setEnabled(bool(problem.hint))
        self.hint_btn.clicked.connect(self._toggle_hint)

        self.hint_box = QLabel(f"Hint: {problem.hint}")
        self.hint_box.setWordWrap(True)
        self.hint_box.setVisible(False)
        self.hint_box.setStyleSheet(
            "background-color: #FFFBEB; border: 1px solid #FDE68A; color: #92400E; "
            "border-radius: 9px; padding: 8px 10px; font-size: 12px; font-weight: 500;"
        )

        self.error_label = QLabel("")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setStyleSheet("color: #DC2626; font-size: 12px; font-weight: 600;")

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        clear_btn = QPushButton("Clear")
        cancel_btn = QPushButton("Cancel")
        save_btn = QPushButton("Save")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.setDefault(True)

        clear_btn.clicked.connect(self._on_clear)
        cancel_btn.clicked.connect(self.reject)
        save_btn.clicked.connect(self._on_submit)
        self.input_edit.returnPressed.connect(self._on_submit)

        btn_row.addWidget(clear_btn)
        btn_row.addWidget(self.hint_btn)
        btn_row.addStretch()
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)

        layout.addWidget(meta)
        layout.addWidget(expr_lbl)
        layout.addWidget(self.input_edit)
        layout.addWidget(hint_note)
        layout.addWidget(self.hint_box)
        layout.addWidget(self.error_label)
        layout.addLayout(btn_row)

        self.input_edit.setFocus()

    def _toggle_hint(self) -> None:
        visible = not self.hint_box.isVisible()
        self.hint_box.setVisible(visible)
        self.hint_btn.setText("Hide Hint" if visible else "Show Hint")
        self.adjustSize()

    def _on_clear(self) -> None:
        self.cleared = True
        self.parsed_value = None
        self.accept()

    def _on_submit(self) -> None:
        raw = self.input_edit.text().strip()
        if not raw:
            self._on_clear()
            return
        try:
            self.parsed_value = parse_numeric_answer(raw)
            self.accept()
        except (ValueError, ZeroDivisionError):
            self.error_label.setText("Invalid number. Try e.g. 12, −3.5, or 3/4.")
            self.input_edit.selectAll()
            self.input_edit.setFocus()


class SolutionsDialog(QDialog):
    """Detailed step-by-step solution walkthrough table for the current board."""

    def __init__(
        self,
        problems: List[List[MathProblem]],
        user_grid: List[List[Optional[float]]],
        grade: int,
        parent: Optional[QWidget] = None,
        subject: str = "math",
    ):
        super().__init__(parent)
        s_meta = SUBJECT_META.get(subject, SUBJECT_META["math"])
        self.setWindowTitle(f"{BRAND_NAME} — {s_meta.label} Grade {grade} Solutions")
        self.resize(880, 510)

        rows: List[Tuple[str, str, str, str, str, bool]] = []
        for i, row_p in enumerate(problems):
            for j, prob in enumerate(row_p):
                user_val = user_grid[i][j]
                is_ok = user_val is not None and math.isclose(
                    float(user_val), float(prob.answer), rel_tol=1e-5, abs_tol=0.01
                )
                pretty_expr = display_expression(prob.expression)
                if "det |" in pretty_expr:
                    pretty_expr = re.sub(r"\s*\n\s*", " ; ", pretty_expr)
                else:
                    pretty_expr = pretty_expr.replace("\n", "  ")
                u_sfx = "" if not prob.unit else (prob.unit if prob.unit in ("%", "×") else f" {prob.unit}")
                rows.append((
                    prob.topic,
                    pretty_expr,
                    f"{fmt_minus(user_val)}{u_sfx}" if user_val is not None else "—",
                    f"{fmt_minus(prob.answer)}{u_sfx}",
                    prob.solution,
                    is_ok,
                ))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        correct_count = sum(1 for r in rows if r[5])
        title = QLabel(f"{s_meta.label}  •  Grade {grade}  •  Step-by-Step Solutions ({correct_count} / {len(rows)} correct)")
        title.setStyleSheet("font-size: 16px; font-weight: 700; color: #0F172A;")
        layout.addWidget(title)

        table = QTableWidget(len(rows), 5)
        table.setHorizontalHeaderLabels(["Topic", "Problem", "Your Answer", "Correct", "Solution Method"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)

        for idx, (topic, expr, u_ans, c_ans, sol, is_ok) in enumerate(rows):
            table.setItem(idx, 0, QTableWidgetItem(topic))
            table.setItem(idx, 1, QTableWidgetItem(expr))

            u_item = QTableWidgetItem(u_ans)
            u_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            u_item.setForeground(QColor("#059669" if is_ok else "#DC2626"))
            f = u_item.font()
            f.setBold(True)
            u_item.setFont(f)
            table.setItem(idx, 2, u_item)

            c_item = QTableWidgetItem(c_ans)
            c_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            c_item.setForeground(QColor("#065F46"))
            c_item.setFont(f)
            table.setItem(idx, 3, c_item)

            table.setItem(idx, 4, QTableWidgetItem(sol))

        table.resizeRowsToContents()
        layout.addWidget(table, 1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setObjectName("PrimaryBtn")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)


class ResultDialog(QDialog):
    def __init__(
        self,
        score: int,
        total: int,
        elapsed_seconds: int,
        grade: int,
        parent: Optional[QWidget] = None,
        subject: str = "math",
    ):
        super().__init__(parent)
        s_meta = SUBJECT_META.get(subject, SUBJECT_META["math"])
        self.setWindowTitle(f"{BRAND_NAME} — Quiz Summary")
        self.setFixedWidth(440)
        self.action = "review"  # "review" | "solutions" | "new"

        accuracy = (score / total * 100.0) if total else 0.0
        if accuracy == 100:
            bg, fg, verdict, grade_ltr = "#ECFDF5", "#059669", "Flawless Mastery!", "S+"
        elif accuracy >= 80:
            bg, fg, verdict, grade_ltr = "#EEF2FF", "#4F46E5", "Excellent Work!", "A"
        elif accuracy >= 50:
            bg, fg, verdict, grade_ltr = "#FFFBEB", "#D97706", "Solid Progress", "B"
        else:
            bg, fg, verdict, grade_ltr = "#FEF2F2", "#DC2626", "Keep Practicing", "C"

        cfg = CURRICULUM[s_meta.key].get(grade) or next(iter(CURRICULUM[s_meta.key].values()))
        stage = cfg.stage
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        badge = QLabel(grade_ltr)
        badge.setFixedSize(68, 68)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border: 2px solid {fg}; "
            f"border-radius: 34px; font-size: 26px; font-weight: 800;"
        )
        bw = QHBoxLayout()
        bw.addStretch()
        bw.addWidget(badge)
        bw.addStretch()

        title = QLabel(verdict)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: 700; color: #0F172A;")

        subtitle = QLabel(f"{s_meta.label}  •  Grade {grade} ({stage})  •  {format_clock(elapsed_seconds)}")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("font-size: 12px; color: #64748B;")

        stats = QHBoxLayout()
        stats.setSpacing(10)
        stats.addWidget(StatPill("Score", f"{score} / {total}"))
        stats.addWidget(StatPill("Accuracy", f"{accuracy:.0f}%"))
        stats.addWidget(StatPill("Time", format_clock(elapsed_seconds)))

        bar = QProgressBar()
        bar.setRange(0, max(1, total))
        bar.setValue(score)
        bar.setTextVisible(False)
        bar.setFixedHeight(8)
        bar.setStyleSheet(
            f"QProgressBar {{ background-color: #E2E8F0; border-radius: 4px; border: none; }}"
            f"QProgressBar::chunk {{ background-color: {fg}; border-radius: 4px; }}"
        )

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        sol_btn = QPushButton("View Solutions")
        sol_btn.setObjectName("AccentOutlineBtn")
        review_btn = QPushButton("Review Board")
        new_btn = QPushButton("New Game")
        new_btn.setObjectName("PrimaryBtn")
        new_btn.setDefault(True)

        sol_btn.clicked.connect(lambda: self._finish("solutions"))
        review_btn.clicked.connect(lambda: self._finish("review"))
        new_btn.clicked.connect(lambda: self._finish("new"))

        btn_row.addWidget(sol_btn)
        btn_row.addWidget(review_btn)
        btn_row.addWidget(new_btn)

        layout.addLayout(bw)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(stats)
        layout.addWidget(bar)
        layout.addLayout(btn_row)

    def _finish(self, action: str) -> None:
        self.action = action
        self.accept()


class FileSolverDialog(QDialog):
    def __init__(self, file_path: str, content: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle(f"File Solver — {os.path.basename(file_path)}")
        self.resize(760, 480)
        self._solved_rows = extract_and_solve_expressions(content)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        header = QLabel(f"Source: {os.path.basename(file_path)}")
        header.setStyleSheet("font-size: 15px; font-weight: 700; color: #0F172A;")
        sub = QLabel(f"Detected {len(self._solved_rows)} expression(s) — supports +, −, ×, ÷, //, %, ^, sqrt(), and !")
        sub.setStyleSheet("font-size: 12px; color: #64748B;")
        layout.addWidget(header)
        layout.addWidget(sub)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left_box = QWidget()
        left_layout = QVBoxLayout(left_box)
        left_layout.setContentsMargins(0, 0, 6, 0)
        l_lbl = QLabel("FILE CONTENT")
        l_lbl.setObjectName("FieldLabel")
        raw_edit = QTextEdit()
        raw_edit.setReadOnly(True)
        raw_edit.setPlainText(content)
        left_layout.addWidget(l_lbl)
        left_layout.addWidget(raw_edit)

        right_box = QWidget()
        right_layout = QVBoxLayout(right_box)
        right_layout.setContentsMargins(6, 0, 0, 0)
        r_lbl = QLabel("EVALUATED RESULTS")
        r_lbl.setObjectName("FieldLabel")

        table = QTableWidget(len(self._solved_rows), 3)
        table.setHorizontalHeaderLabels(["Expression", "Result", "Status"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)

        for idx, (expr, value, status) in enumerate(self._solved_rows):
            table.setItem(idx, 0, QTableWidgetItem(display_expression(expr)))
            r_item = QTableWidgetItem(fmt_minus(value) if value is not None else "—")
            r_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            f = r_item.font()
            f.setBold(True)
            r_item.setFont(f)
            table.setItem(idx, 1, r_item)
            s_item = QTableWidgetItem(status)
            s_item.setForeground(QColor("#059669" if value is not None else "#DC2626"))
            table.setItem(idx, 2, s_item)

        right_layout.addWidget(r_lbl)
        right_layout.addWidget(table)

        splitter.addWidget(left_box)
        splitter.addWidget(right_box)
        splitter.setSizes([340, 400])
        layout.addWidget(splitter, 1)

        btn_row = QHBoxLayout()
        copy_btn = QPushButton("Copy Results")
        copy_btn.setEnabled(bool(self._solved_rows))
        copy_btn.clicked.connect(self._copy_results)
        close_btn = QPushButton("Close")
        close_btn.setObjectName("PrimaryBtn")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(copy_btn)
        btn_row.addStretch()
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _copy_results(self) -> None:
        lines = [
            f"{expr} = {format_number(val)}" if val is not None else f"{expr} [Error: {status}]"
            for expr, val, status in self._solved_rows
        ]
        QApplication.clipboard().setText("\n".join(lines))


class HistoryDialog(QDialog):
    def __init__(
        self,
        snapshots: List[GameSnapshot],
        on_restore: Callable[[GameSnapshot], None],
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Session History")
        self.resize(740, 480)
        self._snapshots = snapshots
        self._on_restore = on_restore

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        title = QLabel(f"Saved Snapshots ({len(snapshots)})")
        title.setStyleSheet("font-size: 15px; font-weight: 700; color: #0F172A;")
        layout.addWidget(title)

        if not snapshots:
            empty = QLabel("No snapshots saved yet.\nUse Save & History → Save Snapshot to Memory during a game.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: #64748B; padding: 36px;")
            layout.addWidget(empty, 1)
            row = QHBoxLayout()
            row.addStretch()
            close_btn = QPushButton("Close")
            close_btn.setObjectName("PrimaryBtn")
            close_btn.clicked.connect(self.accept)
            row.addWidget(close_btn)
            layout.addLayout(row)
            return

        splitter = QSplitter(Qt.Orientation.Vertical)
        self.table = QTableWidget(len(snapshots), 6)
        self.table.setHorizontalHeaderLabels(["Saved At", "Subject", "Grade", "Topic", "Grid", "Score"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in (1, 2, 3, 4, 5):
            self.table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)

        for idx, snap in enumerate(snapshots):
            s_label = SUBJECT_META.get(snap.subject, SUBJECT_META["math"]).label
            t_lbl = "All Topics" if snap.topic == ALL_TOPICS_KEY else snap.topic
            score_txt = f"{snap.score}/{snap.size*snap.size}" if snap.score is not None else "In progress"
            self.table.setItem(idx, 0, QTableWidgetItem(format_timestamp(snap.timestamp)))
            self.table.setItem(idx, 1, QTableWidgetItem(s_label))
            self.table.setItem(idx, 2, QTableWidgetItem(f"Grade {snap.grade}"))
            self.table.setItem(idx, 3, QTableWidgetItem(t_lbl))
            self.table.setItem(idx, 4, QTableWidgetItem(f"{snap.size}×{snap.size}"))
            self.table.setItem(idx, 5, QTableWidgetItem(score_txt))

        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        splitter.addWidget(self.table)
        splitter.addWidget(self.preview)
        splitter.setSizes([190, 220])
        layout.addWidget(splitter, 1)

        self.table.itemSelectionChanged.connect(self._update_preview)
        self.table.selectRow(len(snapshots) - 1)

        row = QHBoxLayout()
        restore_btn = QPushButton("Restore Selected")
        restore_btn.setObjectName("PrimaryBtn")
        restore_btn.clicked.connect(self._restore_selected)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        row.addStretch()
        row.addWidget(close_btn)
        row.addWidget(restore_btn)
        layout.addLayout(row)

    def _update_preview(self) -> None:
        r = self.table.currentRow()
        if 0 <= r < len(self._snapshots):
            self.preview.setPlainText(export_snapshot_to_text(self._snapshots[r]))

    def _restore_selected(self) -> None:
        r = self.table.currentRow()
        if 0 <= r < len(self._snapshots):
            self._on_restore(self._snapshots[r])
            self.accept()


# ---------------------------------------------------------------------------
# Main Application Window
# ---------------------------------------------------------------------------

class MathQuizWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{BRAND_NAME} — {BRAND_TAGLINE}")
        self.setWindowIcon(create_brand_icon())
        self.setMinimumSize(880, 740)
        self.resize(1020, 840)

        self.subject = "math"
        self.grade = 1
        self.topic = ALL_TOPICS_KEY
        self.grid_size = 3
        self.untimed = False

        self.problems: List[List[MathProblem]] = []
        self.user_grid: List[List[Optional[float]]] = []
        self.cells: List[List[Optional[MathCellItem]]] = []
        self.history_data: List[GameSnapshot] = []
        self.game_active = False
        self.game_paused = False
        self.is_graded = False
        self.last_score: Optional[int] = None
        self.best_accuracy: Optional[float] = None
        self.focused_pos: Tuple[int, int] = (0, 0)

        self._pulse_phase = False
        self._pulse_timer = QTimer(self)
        self._pulse_timer.timeout.connect(self._on_pulse_tick)
        self.game_timer: Optional[GameTimer] = None

        self._build_ui()
        self._populate_grades(self.subject, preferred_grade=self.grade)
        self._populate_topics(self.subject, self.grade)
        self._update_stage_badge()
        self._bind_shortcuts()
        self._show_welcome_state()

    # -- UI Construction ----------------------------------------------------

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(22, 16, 22, 16)
        root.setSpacing(12)

        root.addLayout(self._build_header())
        root.addWidget(self._build_controls_card())
        root.addWidget(self._build_board_card(), 1)
        root.addLayout(self._build_action_bar())

        self.status_banner = StatusBanner(
            f"Welcome to {BRAND_NAME}! Pick Math (G1–12) or Physics / Chemistry / Biology (G7–12), then click New Game.",
            "info",
        )
        root.addWidget(self.status_banner)

    def _build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setSpacing(12)

        self.logo_widget = BrandLogoWidget(48, SUBJECT_META[self.subject].accent)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        title = QLabel(BRAND_NAME)
        title.setObjectName("TitleLabel")
        self.stage_badge = QLabel("MATH • ELEMENTARY")
        self.stage_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_row.addWidget(title)
        title_row.addWidget(self.stage_badge)
        title_row.addStretch()

        self.subtitle_label = QLabel(f"{BRAND_TAGLINE}  •  Math (G1–12), Physics, Chemistry & Biology (G7–12)")
        self.subtitle_label.setObjectName("SubtitleLabel")
        title_col.addLayout(title_row)
        title_col.addWidget(self.subtitle_label)

        self.progress_pill = StatPill("Answered", "0 / 0")
        self.score_pill = StatPill("Score", "—")
        self.best_pill = StatPill("Best", "—")

        header.addWidget(self.logo_widget)
        header.addLayout(title_col)
        header.addStretch()
        header.addWidget(self.progress_pill)
        header.addWidget(self.score_pill)
        header.addWidget(self.best_pill)
        return header

    def _build_controls_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        add_card_shadow(card, blur=18, offset_y=3, alpha=14)

        outer = QVBoxLayout(card)
        outer.setContentsMargins(16, 12, 16, 12)
        outer.setSpacing(10)

        top = QHBoxLayout()
        top.setSpacing(10)

        # Subject selector (Math G1–12; Physics/Chemistry/Biology G7–12)
        subj_col = QVBoxLayout()
        subj_col.setSpacing(4)
        subj_lbl = QLabel("SUBJECT")
        subj_lbl.setObjectName("FieldLabel")
        self.subject_selector = QComboBox()
        for key, meta in SUBJECT_META.items():
            self.subject_selector.addItem(f"{meta.label}  (G{meta.min_grade}–{meta.max_grade})", userData=key)
        self.subject_selector.setMinimumWidth(164)
        self.subject_selector.currentIndexChanged.connect(self._on_subject_changed)
        subj_col.addWidget(subj_lbl)
        subj_col.addWidget(self.subject_selector)

        # Grade selector (dynamically 1–12 for Math, 7–12 for Sciences)
        g_col = QVBoxLayout()
        g_col.setSpacing(4)
        g_lbl = QLabel("GRADE LEVEL")
        g_lbl.setObjectName("FieldLabel")
        self.grade_selector = QComboBox()
        self.grade_selector.setMinimumWidth(196)
        self.grade_selector.currentIndexChanged.connect(self._on_grade_changed)
        g_col.addWidget(g_lbl)
        g_col.addWidget(self.grade_selector)

        # Topic selector
        t_col = QVBoxLayout()
        t_col.setSpacing(4)
        t_lbl = QLabel("TOPIC FOCUS")
        t_lbl.setObjectName("FieldLabel")
        self.topic_selector = QComboBox()
        self.topic_selector.setMinimumWidth(162)
        self.topic_selector.currentIndexChanged.connect(self._on_topic_changed)
        t_col.addWidget(t_lbl)
        t_col.addWidget(self.topic_selector)

        # Grid size selector
        s_col = QVBoxLayout()
        s_col.setSpacing(4)
        s_lbl = QLabel("GRID")
        s_lbl.setObjectName("FieldLabel")
        self.size_selector = QComboBox()
        for s in GRID_SIZES:
            self.size_selector.addItem(f"{s} × {s}", userData=s)
        self.size_selector.setCurrentIndex(GRID_SIZES.index(self.grid_size))
        self.size_selector.setMinimumWidth(78)
        self.size_selector.currentIndexChanged.connect(self._on_size_changed)
        s_col.addWidget(s_lbl)
        s_col.addWidget(self.size_selector)

        # Timer readout + mode toggle + pause
        timer_col = QVBoxLayout()
        timer_col.setSpacing(1)
        self.timer_title_lbl = QLabel("TIME LEFT")
        self.timer_title_lbl.setObjectName("FieldLabel")
        self.timer_title_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.time_label = QLabel(format_clock(recommended_seconds(self.grade, self.grid_size, self.subject)))
        self.time_label.setObjectName("TimerValue")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        timer_col.addWidget(self.timer_title_lbl)
        timer_col.addWidget(self.time_label)

        btn_stack = QVBoxLayout()
        btn_stack.setSpacing(4)
        self.untimed_btn = QPushButton("Practice (∞)")
        self.untimed_btn.setObjectName("ToggleBtn")
        self.untimed_btn.setCheckable(True)
        self.untimed_btn.setToolTip("Toggle untimed practice mode")
        self.untimed_btn.toggled.connect(self._on_untimed_toggled)

        self.pause_btn = QPushButton("Pause")
        self.pause_btn.setObjectName("IconBtn")
        self.pause_btn.setEnabled(False)
        self.pause_btn.clicked.connect(self.toggle_pause)
        btn_stack.addWidget(self.untimed_btn)
        btn_stack.addWidget(self.pause_btn)

        top.addLayout(subj_col)
        top.addLayout(g_col)
        top.addLayout(t_col)
        top.addLayout(s_col)
        top.addStretch()
        top.addLayout(timer_col)
        top.addLayout(btn_stack)

        self.timer_bar = QProgressBar()
        self.timer_bar.setObjectName("TimerBar")
        self.timer_bar.setTextVisible(False)
        self.timer_bar.setRange(0, 100)
        self.timer_bar.setValue(100)

        outer.addLayout(top)
        outer.addWidget(self.timer_bar)
        return card

    def _build_board_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("BoardCard")
        add_card_shadow(card, blur=24, offset_y=6, alpha=16)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 10, 10, 10)

        self.scene = QGraphicsScene(self)
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.view.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.view.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        layout.addWidget(self.view)
        return card

    def _build_action_bar(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)

        self.new_game_btn = QPushButton("New Game")
        self.new_game_btn.setObjectName("PrimaryBtn")
        self.new_game_btn.setMinimumHeight(40)
        self.new_game_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.check_btn = QPushButton("Check Answers")
        self.check_btn.setObjectName("SuccessBtn")
        self.check_btn.setMinimumHeight(40)
        self.check_btn.setEnabled(False)
        self.check_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.solutions_btn = QPushButton("Solutions")
        self.solutions_btn.setObjectName("AccentOutlineBtn")
        self.solutions_btn.setMinimumHeight(40)
        self.solutions_btn.setEnabled(False)

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setMinimumHeight(40)
        self.clear_btn.setEnabled(False)

        self.upload_btn = QPushButton("Upload && Solve")
        self.upload_btn.setMinimumHeight(40)

        self.save_menu_btn = QPushButton("Save && History  ▾")
        self.save_menu_btn.setObjectName("MenuBtn")
        self.save_menu_btn.setMinimumHeight(40)
        menu = QMenu(self)
        menu.addAction("Save Snapshot to Memory", self.save_to_memory)
        menu.addAction("Export Snapshot (JSON / TXT)…", self.save_to_file)
        menu.addSeparator()
        menu.addAction("Load Game Snapshot (JSON)…", self.load_snapshot_from_file)
        menu.addAction("View Saved File…", self.view_saved_file)
        menu.addSeparator()
        menu.addAction("Session History…", self.view_history)
        self.save_menu_btn.setMenu(menu)

        self.new_game_btn.clicked.connect(self.new_game)
        self.check_btn.clicked.connect(self.check_answers)
        self.solutions_btn.clicked.connect(self.show_solutions)
        self.clear_btn.clicked.connect(self.clear_grid)
        self.upload_btn.clicked.connect(self.upload_file)

        row.addWidget(self.new_game_btn)
        row.addWidget(self.check_btn)
        row.addWidget(self.solutions_btn)
        row.addStretch()
        row.addWidget(self.clear_btn)
        row.addWidget(self.upload_btn)
        row.addWidget(self.save_menu_btn)
        return row

    def _bind_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+N"), self, self.new_game)
        QShortcut(QKeySequence("Ctrl+Return"), self, self.check_answers)
        QShortcut(QKeySequence("Ctrl+L"), self, self.clear_grid)
        QShortcut(QKeySequence("Ctrl+P"), self, self.toggle_pause)
        QShortcut(QKeySequence("Ctrl+S"), self, self.save_to_file)
        QShortcut(QKeySequence("Ctrl+O"), self, self.load_snapshot_from_file)
        QShortcut(QKeySequence("Ctrl+U"), self, self.upload_file)

    # -- Events -------------------------------------------------------------

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.cells:
            self._layout_cells()
        elif not self.problems:
            self._show_welcome_state()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if not (self.game_active and not self.game_paused and self.cells):
            super().keyPressEvent(event)
            return
        row, col = self.focused_pos
        key = event.key()
        if key == Qt.Key.Key_Left:
            self._set_focused_cell(row, (col - 1) % self.grid_size)
        elif key == Qt.Key.Key_Right:
            self._set_focused_cell(row, (col + 1) % self.grid_size)
        elif key == Qt.Key.Key_Up:
            self._set_focused_cell((row - 1) % self.grid_size, col)
        elif key == Qt.Key.Key_Down:
            self._set_focused_cell((row + 1) % self.grid_size, col)
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._open_cell_dialog(row, col)
        elif key in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            self._apply_cell_answer(row, col, None)
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        self._stop_timers()
        super().closeEvent(event)

    # -- Curriculum Controls ------------------------------------------------

    def _populate_grades(self, subject: str, preferred_grade: Optional[int] = None) -> int:
        meta = SUBJECT_META[subject]
        subj_map = CURRICULUM[subject]
        target = preferred_grade if preferred_grade is not None else meta.min_grade
        target = max(meta.min_grade, min(meta.max_grade, target))

        self.grade_selector.blockSignals(True)
        self.grade_selector.clear()
        for g in range(meta.min_grade, meta.max_grade + 1):
            cfg = subj_map[g]
            self.grade_selector.addItem(f"Grade {g}  •  {cfg.stage}", userData=g)
        idx = self.grade_selector.findData(target)
        self.grade_selector.setCurrentIndex(max(0, idx))
        self.grade_selector.blockSignals(False)
        return int(self.grade_selector.currentData())

    def _populate_topics(self, subject: str, grade: int) -> None:
        subj_map = CURRICULUM[subject]
        cfg = subj_map.get(grade) or next(iter(subj_map.values()))
        self.topic_selector.blockSignals(True)
        self.topic_selector.clear()
        self.topic_selector.addItem("All Topics (Mixed)", userData=ALL_TOPICS_KEY)
        for topic_name in cfg.topics:
            self.topic_selector.addItem(topic_name, userData=topic_name)
        self.topic_selector.setCurrentIndex(0)
        self.topic_selector.blockSignals(False)

    def _update_stage_badge(self) -> None:
        s_key = self.subject_selector.currentData() or self.subject
        s_meta = SUBJECT_META[s_key]
        g = int(self.grade_selector.currentData() or s_meta.min_grade)
        cfg = CURRICULUM[s_key].get(g) or next(iter(CURRICULUM[s_key].values()))
        self.logo_widget.set_accent(s_meta.accent)
        self.stage_badge.setText(f"{s_meta.label.upper()} • {cfg.stage.upper()}")
        self.stage_badge.setStyleSheet(
            f"background-color: {s_meta.soft_bg}; color: {s_meta.accent}; border: 1px solid {s_meta.accent}; "
            f"border-radius: 6px; padding: 2px 8px; font-size: 10px; font-weight: 800; letter-spacing: 0.5px;"
        )
        self.subtitle_label.setText(f"{s_meta.label} Grade {g}: {cfg.summary}")

    def _on_subject_changed(self) -> None:
        new_subj = self.subject_selector.currentData()
        old_g = int(self.grade_selector.currentData() or self.grade)
        clamped_g = self._populate_grades(new_subj, preferred_grade=old_g)
        self._populate_topics(new_subj, clamped_g)
        self._update_stage_badge()
        meta = SUBJECT_META[new_subj]
        if not self.game_active:
            self.subject = new_subj
            self.grade = clamped_g
            self.topic = ALL_TOPICS_KEY
            secs = recommended_seconds(clamped_g, int(self.size_selector.currentData()), new_subj)
            if not self.untimed:
                self.time_label.setText(format_clock(secs))
            self._show_welcome_state()

        if new_subj != "math" and old_g < 7:
            self.status_banner.set_status(
                f"{meta.label} is available for Grades 7–12 — switched to Grade {clamped_g}. Click New Game to start.",
                "info",
            )
        elif not self.game_active:
            self.status_banner.set_status(
                f"{meta.label} (Grade {clamped_g}) selected — {CURRICULUM[new_subj][clamped_g].summary}.",
                "info",
            )
        else:
            self.status_banner.set_status(
                f"Next game will switch to {meta.label} Grade {clamped_g}.",
                "info",
            )

    def _on_grade_changed(self) -> None:
        s_key = self.subject_selector.currentData() or self.subject
        g = int(self.grade_selector.currentData())
        self._populate_topics(s_key, g)
        self._update_stage_badge()
        cfg = CURRICULUM[s_key][g]
        s_label = SUBJECT_META[s_key].label
        if not self.game_active:
            self.subject = s_key
            self.grade = g
            self.topic = ALL_TOPICS_KEY
            secs = recommended_seconds(g, int(self.size_selector.currentData()), s_key)
            if not self.untimed:
                self.time_label.setText(format_clock(secs))
            self.status_banner.set_status(
                f"{s_label} Grade {g} selected — {cfg.summary}. Click New Game to start.",
                "info",
            )
            self._show_welcome_state()
        else:
            self.status_banner.set_status(
                f"Next game will switch to {s_label} Grade {g} ({cfg.stage}).",
                "info",
            )

    def _on_topic_changed(self) -> None:
        t = self.topic_selector.currentData() or ALL_TOPICS_KEY
        if not self.game_active:
            self.topic = t
            self._show_welcome_state()

    def _on_size_changed(self) -> None:
        new_size = int(self.size_selector.currentData())
        if not self.game_active:
            self.grid_size = new_size
            s_key = self.subject_selector.currentData() or self.subject
            g = int(self.grade_selector.currentData())
            if not self.untimed:
                self.time_label.setText(format_clock(recommended_seconds(g, new_size, s_key)))
            self._show_welcome_state()

    def _on_untimed_toggled(self, checked: bool) -> None:
        self.untimed = checked
        self.timer_title_lbl.setText("ELAPSED" if checked else "TIME LEFT")
        if not self.game_active:
            if checked:
                self.time_label.setText("00:00")
            else:
                s_key = self.subject_selector.currentData() or self.subject
                g = int(self.grade_selector.currentData())
                s = int(self.size_selector.currentData())
                self.time_label.setText(format_clock(recommended_seconds(g, s, s_key)))

    # -- Game Lifecycle -----------------------------------------------------

    def _stop_timers(self) -> None:
        self._pulse_timer.stop()
        if self.game_timer:
            self.game_timer.stop()

    def _show_welcome_state(self) -> None:
        self.scene.clear()
        self.cells = []
        vw = max(280, self.view.viewport().width())
        vh = max(240, self.view.viewport().height())
        self.scene.setSceneRect(0, 0, vw, vh)

        s_key = self.subject_selector.currentData() or self.subject
        s_meta = SUBJECT_META[s_key]
        g = int(self.grade_selector.currentData() or s_meta.min_grade)
        cfg = CURRICULUM[s_key].get(g) or next(iter(CURRICULUM[s_key].values()))

        heading = self.scene.addText(
            f"{s_meta.label}  •  Grade {g}  ({cfg.stage})",
            QFont(APP_FONT_FAMILY, 20, QFont.Weight.Bold),
        )
        heading.setDefaultTextColor(QColor(s_meta.accent))
        hr = heading.boundingRect()
        heading.setPos((vw - hr.width()) / 2, vh / 2 - 44)

        topics_line = "  •  ".join(cfg.topics.keys())
        sub = self.scene.addText(topics_line, QFont(APP_FONT_FAMILY, 11, QFont.Weight.DemiBold))
        sub.setDefaultTextColor(QColor("#334155"))
        sr = sub.boundingRect()
        sub.setPos((vw - sr.width()) / 2, vh / 2 - 6)

        cta = self.scene.addText(
            f"Click  New Game  (Ctrl+N)  to launch a fresh {BRAND_NAME} {s_meta.label.lower()} challenge",
            QFont(APP_FONT_FAMILY, 10),
        )
        cta.setDefaultTextColor(QColor("#64748B"))
        cr = cta.boundingRect()
        cta.setPos((vw - cr.width()) / 2, vh / 2 + 24)

    def new_game(self) -> None:
        self.subject = self.subject_selector.currentData()
        self.grade = int(self.grade_selector.currentData())
        self.topic = self.topic_selector.currentData() or ALL_TOPICS_KEY
        self.grid_size = int(self.size_selector.currentData())
        self.problems = generate_problems(self.grid_size, self.grade, self.topic, self.subject)
        self.user_grid = [[None for _ in range(self.grid_size)] for _ in range(self.grid_size)]
        self.last_score = None
        self.is_graded = False
        self.game_paused = False
        self.game_active = True

        self._start_board_session()
        s_label = SUBJECT_META[self.subject].label
        t_lbl = "All Topics" if self.topic == ALL_TOPICS_KEY else self.topic
        mode_lbl = "untimed practice" if self.untimed else format_clock(recommended_seconds(self.grade, self.grid_size, self.subject))
        self.status_banner.set_status(
            f"{s_label} Grade {self.grade} ({t_lbl}) — {self.grid_size}×{self.grid_size} board ready ({mode_lbl}).",
            "info",
        )

    def _start_board_session(self) -> None:
        self._stop_timers()
        self.pause_btn.setText("Pause")
        self.pause_btn.setEnabled(True)
        self.check_btn.setEnabled(True)
        self.clear_btn.setEnabled(True)
        self.solutions_btn.setEnabled(self.is_graded)
        self.score_pill.set_value("—")

        secs = recommended_seconds(self.grade, self.grid_size, self.subject)
        self.game_timer = GameTimer(
            self.time_label, self.timer_bar, secs, self.untimed, self._on_time_up, parent=self
        )
        self.game_timer.start()

        self._build_scene_cells()
        self._set_focused_cell(0, 0)
        self._update_progress_pill()

    def _build_scene_cells(self) -> None:
        self.scene.clear()
        self.cells = [[None for _ in range(self.grid_size)] for _ in range(self.grid_size)]
        accent = SUBJECT_META[self.subject].accent

        for i in range(self.grid_size):
            for j in range(self.grid_size):
                cell = MathCellItem(
                    problem=self.problems[i][j],
                    row=i,
                    col=j,
                    cell_size=120,
                    on_activate=self._open_cell_dialog,
                    stage_accent=accent,
                    user_answer=self.user_grid[i][j],
                )
                self.scene.addItem(cell)
                self.cells[i][j] = cell

        self._layout_cells()

    def _layout_cells(self) -> None:
        if not self.cells:
            return
        vw = max(220, self.view.viewport().width())
        vh = max(220, self.view.viewport().height())
        size = self.grid_size

        padding = 14.0
        spacing = max(10.0, min(16.0, min(vw, vh) * 0.024))
        available = min(vw, vh) - padding * 2 - spacing * (size - 1)
        cell_size = max(62.0, available / size)

        total_span = size * cell_size + (size - 1) * spacing
        start_x = (vw - total_span) / 2.0 + cell_size / 2.0
        start_y = (vh - total_span) / 2.0 + cell_size / 2.0

        for i in range(size):
            for j in range(size):
                cell = self.cells[i][j]
                if cell:
                    cell.prepareGeometryChange()
                    cell.cell_size = cell_size
                    cell.setPos(start_x + j * (cell_size + spacing), start_y + i * (cell_size + spacing))
                    cell.update()

        self.scene.setSceneRect(0, 0, vw, vh)

    def _set_focused_cell(self, row: int, col: int) -> None:
        pr, pc = self.focused_pos
        if 0 <= pr < len(self.cells) and 0 <= pc < len(self.cells[pr]) and self.cells[pr][pc]:
            self.cells[pr][pc].is_focused_cell = False
            self.cells[pr][pc].update()
        self.focused_pos = (row, col)
        if 0 <= row < len(self.cells) and 0 <= col < len(self.cells[row]) and self.cells[row][col]:
            self.cells[row][col].is_focused_cell = True
            self.cells[row][col].update()

    def _open_cell_dialog(self, row: int, col: int) -> None:
        if not self.game_active or self.game_paused:
            return
        self._set_focused_cell(row, col)
        cell = self.cells[row][col]
        if not cell:
            return
        dlg = AnswerDialog(cell.problem, cell.user_answer, self.grade, row, col, self, subject=self.subject)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._apply_cell_answer(row, col, None if dlg.cleared else dlg.parsed_value)

    def _apply_cell_answer(self, row: int, col: int, value: Optional[float]) -> None:
        cell = self.cells[row][col]
        if not cell:
            return
        self.user_grid[row][col] = value
        cell.set_answer(value)
        self._update_progress_pill()
        if not any(c is not None and c.state == MathCellItem.STATE_WRONG for r in self.cells for c in r):
            self._pulse_timer.stop()

    def _update_progress_pill(self) -> None:
        total = self.grid_size * self.grid_size if self.problems else 0
        answered = sum(1 for row in self.user_grid for val in row if val is not None)
        self.progress_pill.set_value(f"{answered} / {total}", "#4F46E5" if total and answered == total else None)

    def toggle_pause(self) -> None:
        if not self.game_active or not self.game_timer:
            return
        self.game_paused = self.game_timer.toggle_pause()
        self.pause_btn.setText("Resume" if self.game_paused else "Pause")
        for row in self.cells:
            for cell in row:
                if cell:
                    cell.is_masked = self.game_paused
                    cell.update()
        if self.game_paused:
            self._pulse_timer.stop()
            self.status_banner.set_status("Paused — problems hidden. Press Ctrl+P or Resume to continue.", "warning")
        else:
            if any(c is not None and c.state == MathCellItem.STATE_WRONG for r in self.cells for c in r):
                self._pulse_timer.start(650)
            self.status_banner.set_status("Game resumed. Keep going!", "info")

    def _on_time_up(self) -> None:
        self.game_active = False
        self.game_paused = False
        self.is_graded = True
        self.pause_btn.setEnabled(False)
        self.check_btn.setEnabled(False)
        self.clear_btn.setEnabled(False)
        self.solutions_btn.setEnabled(True)
        for row in self.cells:
            for cell in row:
                if cell:
                    cell.is_masked = False
                    cell.evaluate()
        self._pulse_timer.start(650)
        score = sum(1 for r in self.cells for c in r if c and c.state == MathCellItem.STATE_CORRECT)
        total = self.grid_size * self.grid_size
        self.last_score = score
        self.score_pill.set_value(f"{score} / {total}", "#DC2626")
        self.status_banner.set_status(
            f"Time's up! Final score: {score}/{total}. Click Solutions to review step-by-step methods.",
            "error",
        )

    def _on_pulse_tick(self) -> None:
        self._pulse_phase = not self._pulse_phase
        for row in self.cells:
            for cell in row:
                if cell and cell.state == MathCellItem.STATE_WRONG:
                    cell.set_pulse(self._pulse_phase)

    def clear_grid(self) -> None:
        if not self.game_active or self.game_paused:
            return
        self._pulse_timer.stop()
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                self.user_grid[i][j] = None
                if self.cells[i][j]:
                    self.cells[i][j].set_answer(None)
        self.last_score = None
        self.score_pill.set_value("—")
        self._update_progress_pill()
        self.status_banner.set_status("All answers cleared.", "info")

    def check_answers(self) -> None:
        if not self.game_active or self.game_paused:
            return
        total = self.grid_size * self.grid_size
        score = sum(1 for r in self.cells for c in r if c and c.evaluate())
        wrong = total - score
        self.is_graded = True
        self.solutions_btn.setEnabled(True)

        if wrong > 0:
            self._pulse_timer.start(650)
        else:
            self._pulse_timer.stop()
            if self.game_timer:
                self.game_timer.stop()
            self.pause_btn.setEnabled(False)

        elapsed = self.game_timer.elapsed_seconds if self.game_timer else 0
        self.last_score = score
        accuracy = (score / total * 100.0) if total else 0.0
        color = "#059669" if score == total else ("#D97706" if accuracy >= 50 else "#DC2626")
        self.score_pill.set_value(f"{score} / {total}", color)

        if self.best_accuracy is None or accuracy > self.best_accuracy:
            self.best_accuracy = accuracy
            self.best_pill.set_value(f"{accuracy:.0f}%", "#4F46E5")

        s_label = SUBJECT_META[self.subject].label
        if score == total:
            self.status_banner.set_status(
                f"Perfect {s_label} Grade {self.grade} run! {score}/{total} in {format_clock(elapsed)}.",
                "success",
            )
        else:
            self.status_banner.set_status(
                f"{s_label} Grade {self.grade}: {score}/{total} ({accuracy:.0f}%). Click Solutions for worked steps.",
                "warning",
            )

        dlg = ResultDialog(score, total, elapsed, self.grade, self, subject=self.subject)
        dlg.exec()
        if dlg.action == "solutions":
            self.show_solutions()
        elif dlg.action == "new":
            self.new_game()

    def show_solutions(self) -> None:
        if not self.problems:
            return
        SolutionsDialog(self.problems, self.user_grid, self.grade, self, subject=self.subject).exec()

    # -- Persistence & File Tools -------------------------------------------

    def _make_snapshot(self) -> GameSnapshot:
        return GameSnapshot(
            timestamp=datetime.now().isoformat(),
            grade=self.grade,
            topic=self.topic,
            size=self.grid_size,
            expressions=[[p.expression for p in row] for row in self.problems],
            answers=[[p.answer for p in row] for row in self.problems],
            user_grid=[row[:] for row in self.user_grid],
            subject=self.subject,
            topics=[[p.topic for p in row] for row in self.problems],
            hints=[[p.hint for p in row] for row in self.problems],
            solutions=[[p.solution for p in row] for row in self.problems],
            units=[[p.unit for p in row] for row in self.problems],
            score=self.last_score,
            elapsed_seconds=self.game_timer.elapsed_seconds if self.game_timer else None,
        )

    def _require_board(self) -> bool:
        if self.problems:
            return True
        QMessageBox.information(self, "No Active Game", "Start a new game first before saving a snapshot.")
        return False

    def save_to_memory(self) -> None:
        if not self._require_board():
            return
        self.history_data.append(self._make_snapshot())
        s_label = SUBJECT_META[self.subject].label
        self.status_banner.set_status(
            f"Saved {s_label} Grade {self.grade} snapshot #{len(self.history_data)} to session memory.",
            "success",
        )

    def save_to_file(self) -> None:
        if not self._require_board():
            return
        default_name = f"koorii_{self.subject}_grade{self.grade}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Game Snapshot", default_name, "JSON Files (*.json);;Text Files (*.txt)"
        )
        if not file_path:
            return
        snap = self._make_snapshot()
        try:
            path = Path(file_path)
            if path.suffix.lower() == ".json":
                path.write_text(json.dumps(snap.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
            else:
                path.write_text(export_snapshot_to_text(snap), encoding="utf-8")
            self.status_banner.set_status(f"Exported snapshot to '{path.name}'.", "success")
        except OSError as exc:
            QMessageBox.critical(self, "Save Error", f"Could not save file:\n{exc}")

    def load_snapshot_from_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(self, "Load Game Snapshot", "", "JSON Files (*.json)")
        if not file_path:
            return
        try:
            data = json.loads(Path(file_path).read_text(encoding="utf-8"))
            snap = GameSnapshot.from_dict(data)
            self._restore_snapshot(snap)
            s_label = SUBJECT_META[snap.subject].label
            self.status_banner.set_status(
                f"Loaded snapshot from '{os.path.basename(file_path)}' ({s_label} Grade {snap.grade}).",
                "success",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Load Error", f"Invalid snapshot file:\n{exc}")

    def _restore_snapshot(self, snap: GameSnapshot) -> None:
        self.subject = snap.subject
        self.grade = snap.grade
        self.topic = snap.topic
        self.grid_size = snap.size
        self.problems = [
            [
                MathProblem(
                    expression=snap.expressions[i][j],
                    answer=snap.answers[i][j],
                    topic=snap.topics[i][j],
                    hint=snap.hints[i][j],
                    solution=snap.solutions[i][j],
                    unit=snap.units[i][j] if i < len(snap.units) and j < len(snap.units[i]) else "",
                )
                for j in range(snap.size)
            ]
            for i in range(snap.size)
        ]
        self.user_grid = [row[:] for row in snap.user_grid]
        self.last_score = snap.score
        self.is_graded = snap.score is not None
        self.game_active = True
        self.game_paused = False

        self.subject_selector.blockSignals(True)
        subj_idx = self.subject_selector.findData(self.subject)
        if subj_idx >= 0:
            self.subject_selector.setCurrentIndex(subj_idx)
        self.subject_selector.blockSignals(False)

        self._populate_grades(self.subject, preferred_grade=self.grade)
        self._populate_topics(self.subject, self.grade)
        self.topic_selector.blockSignals(True)
        t_idx = self.topic_selector.findData(self.topic)
        if t_idx >= 0:
            self.topic_selector.setCurrentIndex(t_idx)
        self.topic_selector.blockSignals(False)

        self.size_selector.blockSignals(True)
        s_idx = self.size_selector.findData(self.grid_size)
        if s_idx >= 0:
            self.size_selector.setCurrentIndex(s_idx)
        self.size_selector.blockSignals(False)

        self._update_stage_badge()
        self._start_board_session()
        if snap.score is not None:
            self.score_pill.set_value(f"{snap.score} / {snap.size * snap.size}")

    def view_saved_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Saved File", "", "JSON Files (*.json);;Text Files (*.txt);;All Files (*)"
        )
        if not file_path:
            return
        try:
            content = Path(file_path).read_text(encoding="utf-8")
            if file_path.lower().endswith(".json"):
                try:
                    content = json.dumps(json.loads(content), indent=2, ensure_ascii=False)
                except json.JSONDecodeError:
                    pass
        except OSError as exc:
            QMessageBox.critical(self, "Read Error", f"Could not open file:\n{exc}")
            return

        dlg = QDialog(self)
        dlg.setWindowTitle(f"Viewing — {os.path.basename(file_path)}")
        dlg.resize(580, 440)
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(16, 16, 16, 16)
        viewer = QTextEdit()
        viewer.setReadOnly(True)
        viewer.setPlainText(content)
        btn = QPushButton("Close")
        btn.setObjectName("PrimaryBtn")
        btn.clicked.connect(dlg.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(btn)
        layout.addWidget(viewer, 1)
        layout.addLayout(row)
        dlg.exec()

    def view_history(self) -> None:
        HistoryDialog(self.history_data, self._restore_snapshot, self).exec()

    def upload_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Upload File to Solve", "", "Text Files (*.txt);;JSON Files (*.json);;All Files (*)"
        )
        if not file_path:
            return
        try:
            content = Path(file_path).read_text(encoding="utf-8")
        except OSError as exc:
            QMessageBox.critical(self, "Upload Error", f"Could not read file:\n{exc}")
            return
        FileSolverDialog(file_path, content, self).exec()
        self.status_banner.set_status(
            f"Processed '{os.path.basename(file_path)}' with the expression solver.",
            "success",
        )


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName(BRAND_NAME)
    app.setWindowIcon(create_brand_icon())
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)

    window = MathQuizWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
