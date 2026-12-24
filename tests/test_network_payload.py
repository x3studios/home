"""Tests for captured Sparx network payload parsing, formatting and selection."""

from __future__ import annotations

import asyncio
import json
import struct

from turbosparx_bot import (
    SparxBot,
    _sparx_question_key_from_text,
    _sparx_question_key_from_url,
    extract_sparx_question_payload,
    format_sparx_question_payload,
)

PKG = "15ae5ec0-1aee-43a1-bc90-9d0951ee4f17"
TASK = "a46f4f8c-a0c9-4721-8bd2-59663ad32ce2"
KEY_1 = f"packages/{PKG}/tasks/{TASK}/items/1"
KEY_2 = f"packages/{PKG}/tasks/{TASK}/items/2"
ITEM_URL = f"https://maths.sparx-learning.com/student/package/{PKG}/task/{TASK}/item/2"
PRACTICE_URL = "https://maths.sparx-learning.com/student/personalpractice"


def _grpc_frame(payload: bytes, flags: int = 0) -> bytes:
    return bytes([flags]) + struct.pack(">I", len(payload)) + payload


def _free_answer_layout(text: str, ref: str = "KGC") -> list[dict]:
    return [
        {
            "layout": {
                "element": "group",
                "type": ["free-answer"],
                "content": [
                    {
                        "element": "group",
                        "type": ["question"],
                        "content": [
                            {
                                "element": "group",
                                "type": ["question-text"],
                                "content": [{"element": "text", "text": text}],
                            }
                        ],
                    },
                    {
                        "element": "group",
                        "type": ["answer"],
                        "content": [{"element": "number-field", "ref": ref}],
                    },
                ],
            },
            "input": {"number_fields": {ref: {}}, "choices": {}, "choice_groups": {}},
            "marks": 0,
        }
    ]


def _choice_layout(choices: list[str], choice_group: dict | None = None, with_figure: bool = False) -> list[dict]:
    question_content = [
        {
            "element": "group",
            "type": ["question-text"],
            "content": [{"element": "text", "text": "Fully simplify the expression."}],
        }
    ]
    if with_figure:
        question_content.append(
            {
                "element": "figure-ref",
                "type": ["question-image"],
                "ref": "FIG",
                "figure": {"image": "073b7252-9e6e-451e-b957-a58edd52540e", "description": "triangle"},
            }
        )
    choice_content = [
        {"element": "choice", "ref": f"C{i}", "content": [{"element": "text", "text": text}]}
        for i, text in enumerate(choices)
    ]
    group = choice_group or {"min_choices": 1, "max_choices": 1, "shuffle": True, "num_choice_answers": 0}
    return [
        {
            "layout": {
                "element": "group",
                "type": ["multiple-choice"],
                "content": [
                    {"element": "group", "type": ["question"], "content": question_content},
                    {
                        "element": "group",
                        "type": ["answer"],
                        "content": [
                            {
                                "element": "group",
                                "type": ["choices"],
                                "content": choice_content,
                            }
                        ],
                    },
                ],
            },
            "input": {
                "choices": {f"C{i}": {} for i in range(len(choices))},
                "choice_groups": {"choice_group": group},
                "number_fields": {},
            },
            "marks": 0,
        }
    ]


def _protobuf_body(key: str, layouts: list[dict], trailing: bytes = b"") -> bytes:
    layout_json = json.dumps(layouts, ensure_ascii=False).encode("utf-8")
    proto = b"\n/activities/test\x12`" + key.encode("utf-8") + b'"' + layout_json + trailing
    return _grpc_frame(proto) + _grpc_frame(b"grpc-status: 0\r\n", flags=0x80)


def test_extract_from_grpc_web_response_ignores_surrounding_state():
    layouts = _free_answer_layout(r"Convert $3.81 \times 10^{-4}$ to an ordinary number.")
    # Prior response data in the protobuf is not part of the layout payload.
    raw = _protobuf_body(KEY_1, layouts, trailing=b"\x1a\x080.000381")
    items = extract_sparx_question_payload(raw)
    assert items == layouts
    text = raw.decode("utf-8", errors="ignore")
    assert _sparx_question_key_from_text(text) == KEY_1


def test_extract_from_plain_put_body():
    layouts = _free_answer_layout("Work out $2 + 3$.")
    raw = json.dumps(layouts).encode("utf-8")
    assert extract_sparx_question_payload(raw) == layouts


def test_activity_action_key_is_the_one_before_the_layout():
    layouts = _free_answer_layout("Current question.")
    layout_json = json.dumps(layouts)
    text = f"activities/x{KEY_2}{layout_json} trailing package state {KEY_1} {KEY_2}"
    assert _sparx_question_key_from_text(text) == KEY_2


def test_question_keys_from_url_and_payload_are_normalised():
    url = f"https://maths.sparx-learning.com/student/package/{PKG.upper()}/task/{TASK.upper()}/item/07"
    assert _sparx_question_key_from_url(url) == KEY_1.replace("items/1", "items/7")
    assert _sparx_question_key_from_url(PRACTICE_URL) == ""


def test_format_free_answer_preserves_latex_and_literal_breaks():
    layouts = _free_answer_layout(r"Solve $x \neq 3$.\n \n Then evaluate $a=\dfrac{5x+3}{2y}$.")
    evidence = format_sparx_question_payload(layouts)
    assert evidence["source"] == "network"
    assert evidence["visual"] is False
    assert "QUESTION: Solve $x \\neq 3$.\nThen evaluate $a=\\dfrac{5x+3}{2y}$." in evidence["text"]
    assert "INPUTS: 1 answer input in order: number-field KGC" in evidence["text"]


def test_format_multiple_choice_and_multi_select_rule():
    layouts = _choice_layout(
        ["$6k^{9}$", "$\\frac{7k^{9}}{2}$", "$20k^{9}$"],
        choice_group={"min_choices": 1, "max_choices": 6, "shuffle": False, "num_choice_answers": 2},
    )
    evidence = format_sparx_question_payload(layouts)
    assert "CHOICES: 6k^{9} | \\frac{7k^{9}}{2} | 20k^{9}" in evidence["text"]
    assert "CHOICE RULE: select exactly 2 choices; separate multiple selected option texts with ' | '" in evidence["text"]
    assert evidence["visual"] is False


def test_format_single_choice_with_figure_sets_visual():
    layouts = _choice_layout(["$3(2k+1)$", "$6k+1$"], with_figure=True)
    evidence = format_sparx_question_payload(layouts)
    assert evidence["visual"] is True
    assert "VISUAL: ref FIG; triangle; image 073b7252-9e6e-451e-b957-a58edd52540e" in evidence["text"]
    assert "CHOICE RULE: select exactly 1 choice; copy the exact option text from CHOICES as the answer" in evidence["text"]


def test_format_multipart_fixed_prefix_and_mixed_breaks():
    layouts = [
        {
            "layout": {
                "element": "group",
                "type": ["multi-part"],
                "content": [
                    {
                        "element": "group",
                        "type": ["question"],
                        "content": [
                            {
                                "element": "group",
                                "type": ["question-text"],
                                "content": [
                                    {
                                        "element": "text",
                                        "text": "Line one.\\n \\n Line two.\n\\n\\n Line three.",
                                    }
                                ],
                            }
                        ],
                    },
                    {
                        "element": "group",
                        "type": ["answer"],
                        "content": [
                            {
                                "element": "group",
                                "type": ["answer-screen"],
                                "content": [
                                    {
                                        "element": "group",
                                        "type": ["answer-part"],
                                        "content": [
                                            {"element": "text", "text": "$\\pound$"},
                                            {"element": "number-field", "ref": "YAF"},
                                        ],
                                    }
                                ],
                            }
                        ],
                    },
                ],
            },
            "input": {"number_fields": {"YAF": {}}, "choices": {}, "choice_groups": {}},
            "marks": 0,
        }
    ]
    evidence = format_sparx_question_payload(layouts)
    assert "QUESTION: Line one.\nLine two.\nLine three." in evidence["text"]
    assert "INPUTS: 1 answer input in order: number-field YAF; fixed prefix before input: '£'" in evidence["text"]


class _FakePage:
    def __init__(self, url: str, closed: bool = False):
        self.url = url
        self._closed = closed

    def is_closed(self) -> bool:
        return self._closed


def _bot() -> SparxBot:
    bot = SparxBot.__new__(SparxBot)
    bot._network_question_payloads = {}
    bot._network_question_by_page = {}
    bot._network_question_latest = None
    bot._network_capture_tasks = set()
    bot.terminate_requested = False
    return bot


def test_capture_records_payload_under_payload_key_and_selects_it_for_page():
    bot = _bot()
    layouts = _free_answer_layout("Captured live question.")
    raw = _protobuf_body(KEY_2, layouts)
    recorded = bot._record_network_question_payload(
        "https://api.sparx-learning.com/maths/sparx.packageactivity.v1.Activities/GetActivity",
        raw,
        "POST response",
        ITEM_URL,
    )
    assert recorded is True
    assert KEY_2 in bot._network_question_payloads
    evidence = asyncio.run(bot._network_question_evidence_for_page(_FakePage(ITEM_URL)))
    assert evidence is not None
    assert "QUESTION: Captured live question." in evidence["text"]


def test_capture_uses_latest_payload_for_personal_practice_scope():
    bot = _bot()
    raw = _protobuf_body(KEY_1, _free_answer_layout("Personal practice question."))
    assert bot._record_network_question_payload(
        "https://api.sparx-learning.com/maths/sparx.packageactivity.v1.Activities/GetActivity",
        raw,
        "POST response",
        PRACTICE_URL,
    )
    evidence = asyncio.run(bot._network_question_evidence_for_page(_FakePage(PRACTICE_URL)))
    assert evidence is not None
    assert "Personal practice question." in evidence["text"]


def test_activity_action_race_does_not_mislabel_payload_as_new_page_item():
    bot = _bot()
    other_item_url = f"https://maths.sparx-learning.com/student/package/{PKG}/task/{TASK}/item/3"
    layouts = _free_answer_layout("Question two layout.")
    text = f"activities/x{KEY_2}{json.dumps(layouts)} trailing {KEY_1} {KEY_2}"
    raw = _grpc_frame(b"\n/" + text.encode("utf-8")) + _grpc_frame(b"grpc-status: 0\r\n", flags=0x80)
    # Response finishes after SPA navigation has already moved page.url to item/3.
    assert bot._record_network_question_payload(
        "https://api.sparx-learning.com/maths/sparx.packageactivity.v1.Activities/ActivityAction",
        raw,
        "POST response",
        other_item_url,
    )
    assert KEY_2 in bot._network_question_payloads
    assert _sparx_question_key_from_url(other_item_url) not in bot._network_question_payloads
    bot.terminate_requested = True
    assert asyncio.run(bot._network_question_evidence_for_page(_FakePage(other_item_url))) is None


def test_activity_action_capture_selects_live_key_not_package_state_keys():
    bot = _bot()
    layouts = _free_answer_layout("Perimeter question.")
    text = f"activities/x{KEY_2}{json.dumps(layouts)} package {KEY_1} {KEY_2}"
    raw = _grpc_frame(b"\n/" + text.encode("utf-8")) + _grpc_frame(b"grpc-status: 0\r\n", flags=0x80)
    assert bot._record_network_question_payload(
        "https://api.sparx-learning.com/maths/sparx.packageactivity.v1.Activities/ActivityAction",
        raw,
        "POST response",
        ITEM_URL,
    )
    evidence = asyncio.run(bot._network_question_evidence_for_page(_FakePage(ITEM_URL)))
    assert evidence is not None
    assert "Perimeter question." in evidence["text"]
    assert KEY_1 not in bot._network_question_payloads
