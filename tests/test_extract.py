"""Unit tests for answer extraction and pricing helpers (no browser or AI calls)."""

import pytest
from pricing import DEFAULT_PRICING_PER_1M, MODEL_PRICING_PER_1M, compute_call_cost_and_credits

from turbosparx_bot import SparxBot


@pytest.fixture(scope="module")
def bot():
    # The methods under test never touch instance state, so skip __init__()
    # (which would try to start the full desktop app).
    return SparxBot.__new__(SparxBot)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ('{"answer": "42"}', {"answer": "42"}),
        ('```json\n{"answer": "42"}\n```', {"answer": "42"}),
        ('Here you go: {"answer": "7"} done', {"answer": "7"}),
        ("not json at all", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_json_response(bot, raw, expected):
    assert bot._parse_json_response(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ('{"answer": "x = 4"}', "x = 4"),
        ('```json\n{"final_answer": "12"}\n```', "12"),
        ('{"answer": ""}\nFinal answer: 9', "9"),
        ("ANSWER: 1/2\nANSWER: 3/4", "1/2 | 3/4"),
        ("**Answer:** 12", "12"),
        ("The answer is 3.5.", "3.5"),
        ("So x = 4. Answer: 4.", "4"),
        ("Some working\n\\boxed{\\frac{3}{4}}", "3/4"),
        ("Answer: \\boxed{\\frac{1}{2}}", "1/2"),
        ("42", "42"),
        ("", ""),
        (None, ""),
    ],
)
def test_extract_answer(bot, raw, expected):
    assert bot._extract_answer(raw) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("x \\boxed{1} y \\boxed{2}", "2"),
        ("\\boxed{\\frac{1}{2}}", "\\frac{1}{2}"),
        ("\\boxed{a{b}c}", "a{b}c"),
        ("no boxed payload here", ""),
        ("", ""),
        (None, ""),
    ],
)
def test_extract_latex_boxed(bot, text, expected):
    assert bot._extract_latex_boxed(text) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("$\\frac{3}{4}$", "3/4"),
        ("1\\frac{1}{2}", "3/2"),
        ("\\sqrt{16}", "sqrt(16)"),
        ("\\text{cm}", "cm"),
        ("\\left(2x\\right)", "(2x)"),
        ("**5**", "5"),
        ("  hello   world  ", "hello world"),
    ],
)
def test_clean_extracted_answer(bot, value, expected):
    assert bot._clean_extracted_answer(value) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ('{"unit": "cm"}', "cm"),
        ('{"unit": "none"}', ""),
        ("ANSWER: 5\nUNITS: kg", "kg"),
        ("ANSWER: 5", ""),
        ("", ""),
    ],
)
def test_extract_unit(bot, raw, expected):
    assert bot._extract_unit(raw) == expected


def test_pricing_known_model():
    cost, credits = compute_call_cost_and_credits("gemini-3.6-flash", 1_000, 500)
    # (1000 * 0.75 + 500 * 3.75) / 1_000_000 = 0.002625
    assert cost == pytest.approx(0.002625)
    assert credits == pytest.approx(1.5)


def test_pricing_full_million_tokens():
    assert compute_call_cost_and_credits("gemini-2.5-flash-lite", 1_000_000, 1_000_000) == (0.5, 2000.0)


def test_pricing_unknown_model_uses_default():
    cost, credits = compute_call_cost_and_credits("some-future-model", 1_000_000, 0)
    assert cost == pytest.approx(DEFAULT_PRICING_PER_1M["input"])
    assert credits == pytest.approx(1000.0)


def test_pricing_zero_tokens():
    assert compute_call_cost_and_credits("gemini-4-argon", 0, 0) == (0.0, 0.0)


def test_pricing_table_shape():
    assert {"gemini-2.5-flash-lite", "gemini-3.6-flash", "gemini-4-argon"} <= set(MODEL_PRICING_PER_1M)
    assert set(DEFAULT_PRICING_PER_1M) == {"input", "output"}
    for name, rates in MODEL_PRICING_PER_1M.items():
        assert set(rates) == {"input", "output"}, name
        assert rates["input"] > 0 and rates["output"] > 0, name
