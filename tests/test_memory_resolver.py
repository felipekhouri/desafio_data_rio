#!/usr/bin/env python
"""Test follow-up detection heuristics."""

from src.agent.nodes.memory_resolver import is_followup, extract_replacement_value
from src.agent.state import LastIntent, IntentFilters

print("=== Follow-up Detection Tests ===\n")

tests = [
    ("E em Copacabana?", True),
    ("E ontem?", True),
    ("E na semana passada?", True),
    ("Barra da Tijuca?", True),
    ("E em 2023?", True),
    ("Quantos chamados foram abertos?", False),
    ("Olá, como vai?", False),
    ("O mesmo em Ipanema?", True),
    ("Liste os bairros", False),
    ("Agora em Botafogo?", True),
]

all_passed = True
for question, expected in tests:
    result = is_followup(question)
    status = "✅" if result == expected else "❌"
    if result != expected:
        all_passed = False
    print(f"{status} {question!r:40} → {result} (expected: {expected})")

print("\n=== Replacement Extraction Tests ===\n")

mock_intent = LastIntent(
    metric="count_calls",
    filters=IntentFilters(neighborhood_name="Copacabana", date_preset="last_7_days"),
    original_question="Quantos chamados em Copacabana na última semana?",
)

extraction_tests = [
    ("E em Ipanema?", "filters.neighborhood_name", "Ipanema"),
    ("E ontem?", "filters.date_preset", "yesterday"),
    ("E em 2023?", "filters.date_preset", "year_2023"),
    ("E no Leblon?", "filters.neighborhood_name", "Leblon"),
]

for question, expected_field, expected_value in extraction_tests:
    result = extract_replacement_value(question, mock_intent)
    if result:
        status = (
            "✅"
            if result["field"] == expected_field and result["value"] == expected_value
            else "❌"
        )
        if result["field"] != expected_field or result["value"] != expected_value:
            all_passed = False
        print(f"{status} {question!r:30} → {result}")
    else:
        status = "❌"
        all_passed = False
        print(
            f"{status} {question!r:30} → None (expected field={expected_field}, value={expected_value})"
        )

print("\n" + ("=" * 40))
print(f"Overall: {'✅ All tests passed!' if all_passed else '❌ Some tests failed'}")
