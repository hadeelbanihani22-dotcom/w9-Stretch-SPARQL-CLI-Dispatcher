# SPARQL CLI Dispatcher

This project is a small command-line dispatcher for the Module 9 Week A Stretch assignment.

It maps fixed natural-language intents to SPARQL queries and runs them against the publications ontology loaded in Fuseki.

The project demonstrates a minimum-viable natural-language-to-formal-query workflow:

```text
User intent → Dispatcher → SPARQL query → Fuseki → CLI output