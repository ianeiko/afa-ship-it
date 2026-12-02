"""The explainer. ISSUE-4 replaces the body of `explain` with a model."""


def explain(card: dict, question: str | None = None) -> dict:
    return {"explanation": card["reason"], "rules": card["rules"]}
