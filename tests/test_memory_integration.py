#!/usr/bin/env python
"""Integration test for memory resolver with full agent flow."""

from src.agent.graph import agent
from src.agent.state import ChatMessage, LastIntent, IntentFilters

# Simulate first query (full context)
print("=== First Query (standalone) ===")
result1 = agent.invoke({"question": "Quantos chamados foram abertos na última semana?"})
print(f"Path: {' → '.join(result1.get('graph_path', []))}")
print(f"Response: {result1.get('response', 'No response')[:100]}...")
print(f"Is followup: {result1.get('is_followup', False)}")
print()

# Get the last_intent for the next query
last_intent = result1.get("last_intent")
print(f"Saved last_intent: {last_intent}")
print()

# Simulate follow-up query
print("=== Second Query (follow-up) ===")
result2 = agent.invoke(
    {
        "question": "E em Copacabana?",
        "last_intent": last_intent,
        "chat_history": [
            {"role": "user", "content": "Quantos chamados na última semana?"},
            {"role": "assistant", "content": "Foram abertos 1.500 chamados."},
        ],
    }
)
print(f"Path: {' → '.join(result2.get('graph_path', []))}")
print(f"Is followup: {result2.get('is_followup', False)}")
print(f"Resolved question: {result2.get('resolved_question', 'N/A')}")
print(f"Response: {result2.get('response', 'No response')[:100]}...")

# Test clarification flow (no previous context)
print()
print("=== Third Query (follow-up without context) ===")
result3 = agent.invoke(
    {
        "question": "E em Ipanema?",
        # No last_intent or chat_history
    }
)
print(f"Path: {' → '.join(result3.get('graph_path', []))}")
print(f"Is followup: {result3.get('is_followup', False)}")
print(f"Needs clarification: {result3.get('needs_clarification', False)}")
print(f"Response: {result3.get('response', 'No response')[:150]}...")
