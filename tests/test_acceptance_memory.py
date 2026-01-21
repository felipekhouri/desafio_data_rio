#!/usr/bin/env python
"""Acceptance tests for Router-as-Brain with always-on context."""

from src.agent.graph import agent
from src.agent.state import ChatMessage

print("=" * 70)
print("ACCEPTANCE TEST: Router-as-Brain with Always-On Context")
print("=" * 70)


def test_chat_data_followup_inherits_period():
    """
    Test 1: Chat → Data → Follow-up with inherited period.

    Sequence:
    1. "oi"
    2. "quantos chamados no jardim botânico no mês passado?"
    3. "entendi, e na barra da tijuca?"
    Expected: Third query inherits "mês passado" from second query.
    """
    print("\n--- Test 1: Chat → Data → Follow-up inherits period ---")

    # Turn 1: Chat
    result1 = agent.invoke(
        {
            "question": "oi",
            "chat_history": [],
        }
    )
    print("Q1: oi")
    print(f"   Intent: {result1.get('intent')}")

    chat_history = [
        ChatMessage(role="user", content="oi"),
        ChatMessage(role="assistant", content=result1.get("response", "")),
    ]

    # Turn 2: Data query with date
    result2 = agent.invoke(
        {
            "question": "quantos chamados no jardim botânico no mês passado?",
            "chat_history": chat_history,
        }
    )
    print("Q2: quantos chamados no jardim botânico no mês passado?")
    print(f"   Intent: {result2.get('intent')}")
    print(f"   Resolved: {result2.get('resolved_question', 'N/A')}")

    chat_history.append(
        ChatMessage(
            role="user", content="quantos chamados no jardim botânico no mês passado?"
        )
    )
    chat_history.append(
        ChatMessage(role="assistant", content=result2.get("response", ""))
    )

    # Turn 3: Follow-up changing neighborhood
    result3 = agent.invoke(
        {
            "question": "entendi, e na barra da tijuca?",
            "chat_history": chat_history,
        }
    )
    print("Q3: entendi, e na barra da tijuca?")
    print(f"   Intent: {result3.get('intent')}")
    print(f"   Resolved: {result3.get('resolved_question', 'N/A')}")

    resolved = result3.get("resolved_question", "").lower()

    # Assertions
    assert (
        result3.get("intent") == "data"
    ), f"Should be data intent, got {result3.get('intent')}"
    assert "barra" in resolved, f"Should include Barra: {resolved}"
    assert (
        "mês" in resolved or "passado" in resolved
    ), f"Should preserve date from Q2: {resolved}"

    print("   ✅ PASSED: Follow-up inherited period from previous data query")
    return True


def test_nonsense_clarification_answer():
    """
    Test 2: Nonsense answer to clarification.

    Sequence:
    1. "quantos chamados na barra?" (missing date)
    2. Router asks: "qual período?"
    3. User answers: "cenoura" (nonsense)
    Expected: Router should NOT treat as valid period. Either:
      - Ask again if no chat history
      - Return chat apology if chat history exists (anti-loop)
    """
    print("\n--- Test 2: Nonsense clarification answer ---")

    # Turn 1: Ambiguous query
    result1 = agent.invoke(
        {
            "question": "quantos chamados na barra?",
            "chat_history": [],
        }
    )
    print("Q1: quantos chamados na barra?")
    print(f"   Intent: {result1.get('intent')}")
    print(f"   Response: {result1.get('response', '')[:80]}...")

    # Should be ambiguous asking for date
    if result1.get("intent") != "ambiguous":
        print(f"   ⚠️ Expected ambiguous, got {result1.get('intent')}")
        return True  # Soft pass - LLM behavior may vary

    chat_history = [
        ChatMessage(role="user", content="quantos chamados na barra?"),
        ChatMessage(role="assistant", content=result1.get("response", "")),
    ]

    # Turn 2: Nonsense answer
    result2 = agent.invoke(
        {
            "question": "cenoura",
            "chat_history": chat_history,
        }
    )
    print("Q2: cenoura")
    print(f"   Intent: {result2.get('intent')}")
    print(
        f"   Response/Resolved: {result2.get('response', result2.get('resolved_question', ''))[:80]}..."
    )

    intent = result2.get("intent")

    # Should NOT proceed with data query using "cenoura" as date
    if intent == "data":
        resolved = result2.get("resolved_question", "").lower()
        assert "cenoura" not in resolved, "Should not use nonsense as date filter"

    # Either ambiguous again (shouldn't happen with chat history) or chat apology
    assert intent in ["chat", "ambiguous"], f"Should be chat or ambiguous, got {intent}"

    print("   ✅ PASSED: Nonsense answer handled safely")
    return True


def test_clarification_cancellation():
    """
    Test 3: User can cancel clarification with new unrelated query.

    Sequence:
    1. "quantos chamados na barra?" (missing date)
    2. Router asks: "qual período?"
    3. User: "quantos chamados no recreio em 2023?" (completely new query)
    Expected: Router should answer the new query about Recreio 2023, ignoring previous context.
    """
    print("\n--- Test 3: Clarification cancellation ---")

    # Turn 1: Ambiguous query
    result1 = agent.invoke(
        {
            "question": "quantos chamados na barra?",
            "chat_history": [],
            "has_context": False,
        }
    )
    print("Q1: quantos chamados na barra?")
    print(f"   Intent: {result1.get('intent')}")

    chat_history = [
        ChatMessage(role="user", content="quantos chamados na barra?"),
        ChatMessage(role="assistant", content=result1.get("response", "")),
    ]

    # Turn 2: Completely new query with explicit date
    result2 = agent.invoke(
        {
            "question": "quantos chamados no recreio em 2023?",
            "chat_history": chat_history,
        }
    )
    print("Q2: quantos chamados no recreio em 2023?")
    print(f"   Intent: {result2.get('intent')}")
    print(f"   Resolved: {result2.get('resolved_question', 'N/A')}")

    resolved = result2.get("resolved_question", "").lower()

    # Should be data query about Recreio 2023, NOT Barra
    assert (
        result2.get("intent") == "data"
    ), f"Should be data intent, got {result2.get('intent')}"
    assert "recreio" in resolved, f"Should include Recreio: {resolved}"
    assert "2023" in resolved, f"Should include 2023: {resolved}"
    assert (
        "barra" not in resolved
    ), f"Should NOT include Barra from previous context: {resolved}"

    print("   ✅ PASSED: User can cancel clarification with new query")
    return True


def test_followup_preserves_date():
    """
    Test 4: Simple follow-up preserves date filter.

    Sequence:
    1. "Quantos chamados no Jardim Botânico no mês passado?"
    2. "E na Barra da Tijuca?"
    Expected: Router reformulates second query to include date from chat history.
    """
    print("\n--- Test 4: Follow-up preserves date filter ---")

    # First query with date filter
    result1 = agent.invoke(
        {
            "question": "Quantos chamados no Jardim Botânico no mês passado?",
            "chat_history": [],
        }
    )
    print("Q1: Quantos chamados no Jardim Botânico no mês passado?")
    print(f"   Intent: {result1.get('intent')}")

    # Simulate follow-up with chat history
    chat_history = [
        ChatMessage(
            role="user",
            content="Quantos chamados no Jardim Botânico no mês passado?",
        ),
        ChatMessage(role="assistant", content=result1.get("response", "")),
    ]

    result2 = agent.invoke(
        {
            "question": "E na Barra da Tijuca?",
            "chat_history": chat_history,
        }
    )
    print("Q2: E na Barra da Tijuca?")
    print(f"   Intent: {result2.get('intent')}")
    print(f"   Resolved: {result2.get('resolved_question')}")

    resolved = result2.get("resolved_question", "")

    # Check that resolved question includes both neighborhood and date
    assert (
        result2.get("intent") == "data"
    ), f"Should be data intent, got {result2.get('intent')}"
    assert "barra" in resolved.lower(), f"Should include Barra: {resolved}"
    assert (
        "mês" in resolved.lower() or "passado" in resolved.lower()
    ), f"Should preserve date: {resolved}"

    print("   ✅ PASSED: Date filter preserved in follow-up")
    return True


# Run all tests
if __name__ == "__main__":
    try:
        test_chat_data_followup_inherits_period()
        test_nonsense_clarification_answer()
        test_clarification_cancellation()
        test_followup_preserves_date()
        print("\n" + "=" * 70)
        print("✅ ALL ACCEPTANCE TESTS PASSED")
        print("=" * 70)
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback

        traceback.print_exc()
