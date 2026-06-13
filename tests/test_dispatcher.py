import subprocess
import sys

import pytest

from query import SUPPORTED_INTENTS, get_query_for_intent, query_form


def test_supports_at_least_five_intents():
    assert len(SUPPORTED_INTENTS) >= 5


@pytest.mark.parametrize(
    "intent, expected_form",
    [
        ("list authors at NeurIPS", "SELECT"),
        ("papers per topic", "SELECT"),
        ("top 5 cited", "SELECT"),
        ("any prolific authors", "ASK"),
        ("construct 2023 graph", "CONSTRUCT"),
    ],
)
def test_dispatch_returns_expected_sparql_structure(intent, expected_form):
    sparql = get_query_for_intent(intent)

    assert isinstance(sparql, str)
    assert sparql.strip()
    assert query_form(sparql) == expected_form
    assert "PREFIX : <http://aispire.example.org/publications/>" in sparql


def test_authors_neurips_query_contains_required_patterns():
    sparql = get_query_for_intent("list authors at NeurIPS")

    assert "SELECT DISTINCT ?author" in sparql
    assert ":authoredBy ?author" in sparql
    assert ":publishedIn :NeurIPS" in sparql


def test_papers_per_topic_query_groups_and_counts():
    sparql = get_query_for_intent("papers per topic")

    assert "COUNT(?paper) AS ?n" in sparql
    assert "GROUP BY ?topic" in sparql


def test_top_5_cited_query_orders_and_limits():
    sparql = get_query_for_intent("top 5 cited")

    assert ":citationCount ?cc" in sparql
    assert "ORDER BY DESC(?cc)" in sparql
    assert "LIMIT 5" in sparql


def test_ask_query_uses_having_count():
    sparql = get_query_for_intent("any prolific authors")

    assert query_form(sparql) == "ASK"
    assert "HAVING (COUNT(?p) > 10)" in sparql


def test_construct_query_emits_authoredby_triples():
    sparql = get_query_for_intent("construct 2023 graph")

    assert query_form(sparql) == "CONSTRUCT"
    assert "?paper :authoredBy ?author" in sparql
    assert "?paper :year 2023" in sparql


def test_unknown_intent_raises_value_error():
    with pytest.raises(ValueError) as exc:
        get_query_for_intent("unknown intent")

    message = str(exc.value)
    assert "Unknown intent" in message
    assert "Supported intents" in message
    assert "top 5 cited" in message


def test_unknown_intent_exits_nonzero_with_usage_banner():
    result = subprocess.run(
        [sys.executable, "query.py", "unknown intent"],
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert "usage:" in result.stderr.lower()
    assert "Unknown intent" in result.stderr
    assert "Supported intents" in result.stderr