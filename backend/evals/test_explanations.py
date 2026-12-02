"""Does the real explainer stick to Ruff's text? A judge model decides.

Run on demand: `uv run deepeval test run evals`. Costs a few model calls.
"""

import json
import os

import pytest
from deepeval import assert_test
from deepeval.metrics import FaithfulnessMetric
from deepeval.models import OpenRouterModel
from deepeval.test_case import LLMTestCase

import settings  # loads backend/.env
from agent import build_explainer, lookup_rule
from main import DATA

if not os.environ.get("OPENROUTER_API_KEY"):
    pytest.skip("OPENROUTER_API_KEY is not set", allow_module_level=True)

CARDS = {c["id"]: c for c in json.loads((DATA / "cards.json").read_text())["cards"]}
JUDGE = OpenRouterModel(
    model="openai/gpt-6-luna",
    api_key=settings.openrouter_api_key(),
    temperature=0,
)


@pytest.mark.parametrize("card_id", ["print", "security", "call-in-defaults"])
def test_explanation_is_faithful(card_id):
    card = CARDS[card_id]
    answer = build_explainer()(card, None, [])
    test_case = LLMTestCase(
        input=card["question"],
        actual_output=answer["explanation"],
        retrieval_context=[lookup_rule.invoke(code) for code in answer["rules"]],
    )
    assert_test(test_case, [FaithfulnessMetric(threshold=0.7, model=JUDGE)])
