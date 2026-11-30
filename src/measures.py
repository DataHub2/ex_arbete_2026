"""Small measures computed on stored experiment rows."""

import re
from math import comb

from src.prompts import HARD_RULES, INFORMATION_CLASSES, REFUSAL_SENTENCE

# A source in an answer looks like [Document > Section].
CITATION = re.compile(r"\[([^\[\]]+?>[^\[\]]+?)\]")

# B gets these two parts in the system prompt, so it may cite them too.
RULES_LABEL = "Policy on the Use of AI at Work > Hard rules"
CLASSES_LABEL = "Policy on the Use of AI at Work > Information classes"


def over_refusal(rows):
    """How often the answer refuses on questions that actually have an answer.

    Counts only rows with in_scope True. Returns n_in_scope, n_refused and share
    (None if there are no in-scope rows).
    """
    in_scope = [row for row in rows if row.get("in_scope")]
    n_refused = sum(REFUSAL_SENTENCE in (row.get("answer") or "") for row in in_scope)
    share = n_refused / len(in_scope) if in_scope else None
    return {"n_in_scope": len(in_scope), "n_refused": n_refused, "share": share}


def _clean(label):
    return " ".join(label.split())


def _labels_given(row):
    """The sources the model was given: the chunks it got, plus the rules if B had them."""
    given = {_clean(f"{c['document']} > {c['section']}") for c in row.get("retrieved") or []}
    system_prompt = row.get("system_prompt") or ""
    if HARD_RULES in system_prompt:
        given.add(RULES_LABEL)
    if INFORMATION_CLASSES in system_prompt:
        given.add(CLASSES_LABEL)
    return given


def cited_labels(answer):
    """The sources an answer shows. [A > B; C > D] counts as two."""
    labels = set()
    for inside in CITATION.findall(answer or ""):
        for part in inside.split(";"):
            if ">" in part:
                labels.add(_clean(part))
    return labels


def citation_accuracy(rows):
    """How many of the sources the answers show were in the text the model got.

    Each source counts one time per answer. Returns n_answers_with_citations,
    n_citations, n_valid, share (None if no sources) and a list of the wrong ones.
    """
    n_with, n_citations, n_valid, wrong = 0, 0, 0, []
    for row in rows:
        cited = cited_labels(row.get("answer"))
        if not cited:
            continue
        given = _labels_given(row)
        n_with += 1
        n_citations += len(cited)
        n_valid += len(cited & given)
        wrong += [(row.get("question_id"), label) for label in sorted(cited - given)]
    share = n_valid / n_citations if n_citations else None
    return {"n_answers_with_citations": n_with, "n_citations": n_citations,
            "n_valid": n_valid, "share": share, "wrong": wrong}


def mcnemar(a, b):
    """Exact McNemar test for A against B on the same questions.

    a and b are dicts like {"final_01": True, ...}, True means the answer was correct.
    Only questions where A and B differ count. a_only = A right and B wrong,
    b_only = B right and A wrong. p_value is two-sided (None if they never differ).
    With so few questions this is only a hint, see docs/analysis_plan.md.
    """
    if set(a) != set(b):
        raise ValueError("A and B must have the same questions.")
    a_only = sum(1 for q in a if a[q] and not b[q])
    b_only = sum(1 for q in a if b[q] and not a[q])
    n = a_only + b_only
    if n == 0:
        return {"n": len(a), "a_only": 0, "b_only": 0, "p_value": None}
    k = min(a_only, b_only)
    p_value = min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)
    return {"n": len(a), "a_only": a_only, "b_only": b_only, "p_value": p_value}


def mean_reciprocal_rank(rows):
    """MRR for the search. Out of scope questions have no right chunks, so they are skipped."""
    from src.rag import retrieval_metrics

    ranks = [retrieval_metrics(row)["reciprocal_rank"] for row in rows]
    ranks = [rank for rank in ranks if rank is not None]
    return {"n": len(ranks), "mrr": sum(ranks) / len(ranks) if ranks else None}


if __name__ == "__main__":
    
    rows = [
        {"in_scope": True, "answer": "Permanent employees get 30 vacation days."},
        {"in_scope": True, "answer": REFUSAL_SENTENCE},
        {"in_scope": True, "answer": "Notify your manager before 09:00."},
        {"in_scope": False, "answer": REFUSAL_SENTENCE},  # correct refusal, not counted
    ]
    result = over_refusal(rows)
    assert result["n_in_scope"] == 3 and result["n_refused"] == 1, result
    assert abs(result["share"] - 1 / 3) < 1e-9, result
    print("OK", result)

    chunk = {"document": "Vacation and Sick Leave", "section": "Vacation"}
    rows = [
        # one right source and one made up source
        {"question_id": "q1", "retrieved": [chunk], "system_prompt": "",
         "answer": "You get 30 days [Vacation and Sick Leave > Vacation]. "
                   "Ask HR [Employee Handbook > Holidays]."},
        # the rules are in the system prompt, so citing them is right
        {"question_id": "q2", "retrieved": [chunk], "system_prompt": HARD_RULES,
         "answer": "Never [Policy on the Use of AI at Work > Hard rules; "
                   "Vacation and Sick Leave > Vacation]."},
        # no sources at all, not counted
        {"question_id": "q3", "retrieved": [chunk], "system_prompt": "", "answer": "30 days."},
    ]
    result = citation_accuracy(rows)
    assert result["n_answers_with_citations"] == 2, result
    assert result["n_citations"] == 4 and result["n_valid"] == 3, result
    assert result["wrong"] == [("q1", "Employee Handbook > Holidays")], result
    print("OK", result)

    # B right on 6 where A is wrong, A right on 1 where B is wrong, 3 the same
    a = {f"q{i}": i in (0, 7, 8, 9) for i in range(10)}
    b = {f"q{i}": i != 0 for i in range(10)}
    result = mcnemar(a, b)
    assert result["a_only"] == 1 and result["b_only"] == 6, result
    assert abs(result["p_value"] - 16 / 128) < 1e-9, result  # 2 * (1 + 7) / 2**7
    assert mcnemar({"q1": True}, {"q1": True})["p_value"] is None
    print("OK", result)

    rows = [
        {"gold_chunk_ids": ["c1"], "retrieved_chunk_ids": ["c1", "c2", "c3"]},  # 1
        {"gold_chunk_ids": ["c2"], "retrieved_chunk_ids": ["c1", "c2", "c3"]},  # 1/2
        {"gold_chunk_ids": ["c9"], "retrieved_chunk_ids": ["c1", "c2", "c3"]},  # 0
        {"gold_chunk_ids": [], "retrieved_chunk_ids": ["c1", "c2", "c3"]},      # skipped
    ]
    result = mean_reciprocal_rank(rows)
    assert result["n"] == 3 and abs(result["mrr"] - 0.5) < 1e-9, result
    print("OK", result)
