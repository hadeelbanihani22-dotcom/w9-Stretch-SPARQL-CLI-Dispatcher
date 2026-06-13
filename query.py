"""SPARQL CLI Dispatcher for the publications dataset.

This command-line tool maps a small fixed vocabulary of natural-language
intents to SPARQL queries and sends the selected query to the Fuseki
publications endpoint.
"""

import argparse
import os
import sys
from typing import Dict

import requests


PUBLICATIONS_BASE = "http://aispire.example.org/publications/"

PREFIXES = f"""
PREFIX : <{PUBLICATIONS_BASE}>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
"""


SUPPORTED_INTENTS: Dict[str, str] = {
    "list authors at NeurIPS": PREFIXES
    + """
SELECT DISTINCT ?author
WHERE {
    ?paper :authoredBy ?author ;
           :publishedIn :NeurIPS .
}
""",
    "papers per topic": PREFIXES
    + """
SELECT ?topic (COUNT(?paper) AS ?n)
WHERE {
    ?paper :topic ?topic .
}
GROUP BY ?topic
ORDER BY DESC(?n)
""",
    "top 5 cited": PREFIXES
    + """
SELECT ?paper ?cc
WHERE {
    ?paper :citationCount ?cc .
}
ORDER BY DESC(?cc)
LIMIT 5
""",
    "any prolific authors": PREFIXES
    + """
ASK {
    {
        SELECT ?author
        WHERE {
            ?p :authoredBy ?author .
        }
        GROUP BY ?author
        HAVING (COUNT(?p) > 10)
    }
}
""",
    "construct 2023 graph": PREFIXES
    + """
CONSTRUCT {
    ?paper :authoredBy ?author .
}
WHERE {
    ?paper :year 2023 ;
           :authoredBy ?author .
}
""",
    "find Hinton": PREFIXES
    + """
SELECT DISTINCT ?author
WHERE {
    ?author ?label "Hinton" .
    FILTER (?label = skos:prefLabel || ?label = skos:altLabel)
}
""",
}


def supported_intents_text() -> str:
    """Return supported intents as a readable list."""
    return "\n".join(f"  - {intent}" for intent in SUPPORTED_INTENTS)


def get_query_for_intent(intent: str) -> str:
    """Return the SPARQL query for a supported intent."""
    normalized = intent.strip()

    if normalized not in SUPPORTED_INTENTS:
        raise ValueError(
            f"Unknown intent: {intent}\n\n"
            f"Supported intents:\n{supported_intents_text()}"
        )

    return SUPPORTED_INTENTS[normalized]


def query_form(sparql: str) -> str:
    """Return the SPARQL form: SELECT, ASK, or CONSTRUCT."""
    text = sparql.upper()

    if "CONSTRUCT" in text:
        return "CONSTRUCT"
    if "ASK" in text:
        return "ASK"
    return "SELECT"


def shorten(value: str) -> str:
    """Shorten publication URIs for cleaner CLI output."""
    return value.replace(PUBLICATIONS_BASE, ":")


def run_sparql(sparql: str, endpoint: str) -> None:
    """Run SPARQL against Fuseki and print CLI-friendly results."""
    form = query_form(sparql)

    if form == "CONSTRUCT":
        response = requests.get(
            endpoint,
            params={"query": sparql},
            headers={"Accept": "text/turtle"},
            timeout=30,
        )
        response.raise_for_status()
        print(response.text)
        return

    response = requests.get(
        endpoint,
        params={"query": sparql},
        headers={"Accept": "application/sparql-results+json"},
        timeout=30,
    )
    response.raise_for_status()

    data = response.json()

    if form == "ASK":
        print(str(data.get("boolean")).lower())
        return

    variables = data.get("head", {}).get("vars", [])
    rows = data.get("results", {}).get("bindings", [])

    for row in rows:
        values = []
        for variable in variables:
            cell = row.get(variable)
            if cell is None:
                values.append("unbound")
            else:
                values.append(shorten(cell.get("value", "")))
        print("\t".join(values))


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Dispatch fixed natural-language intents to SPARQL queries."
    )

    parser.add_argument(
        "intent",
        nargs="+",
        help='Supported intent, for example: "top 5 cited"',
    )

    parser.add_argument(
        "--endpoint",
        default=os.getenv(
            "FUSEKI_SPARQL_URL",
            "http://localhost:3030/publications/sparql",
        ),
        help="Fuseki SPARQL endpoint URL.",
    )

    return parser


def main(argv=None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    intent = " ".join(args.intent)

    try:
        sparql = get_query_for_intent(intent)
    except ValueError as exc:
        parser.print_usage(sys.stderr)
        print(f"\n{exc}", file=sys.stderr)
        return 2

    try:
        run_sparql(sparql, args.endpoint)
    except requests.RequestException as exc:
        print(f"SPARQL request failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())