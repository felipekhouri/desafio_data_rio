#!/usr/bin/env python
"""Test for SQL Lookup mechanism."""

from src.agent.graph import agent

print("=" * 70)
print("TEST: SQL Lookup Mechanism")
print("=" * 70)


def test_lookup_mechanism():
    """
    Test that the lookup mechanism works for categorical values.

    Query: "quantos chamados de iluminação ontem na barra da tijuca?"

    Expected flow:
    1. Router reformulates question
    2. SQL Generator may generate lookup query for "iluminação" tipo
    3. Executor runs lookup
    4. SQL Generator uses lookup result to generate final query
    5. Executor runs final query
    6. Response synthesizer creates response
    """
    print("\n--- Testing Lookup Mechanism ---")

    result = agent.invoke(
        {
            "question": "quantos chamados de iluminação ontem na barra da tijuca?",
            "chat_history": [],
        }
    )

    print(f"Graph path: {' → '.join(result.get('graph_path', []))}")
    print(f"Intent: {result.get('intent')}")
    print(f"SQL: {result.get('sql', '')[:200]}...")
    print(f"Lookup used: {result.get('lookup_used', False)}")

    if result.get("lookup_used"):
        print(f"Lookup result: {result.get('lookup_result', [])}")

    print(f"Query results count: {len(result.get('query_results', []))}")
    print(f"Response: {result.get('response', '')[:200]}...")

    # Verify we got a response
    assert result.get("response"), "Should have a response"
    assert result.get("intent") == "data", "Should be data intent"

    # Check if lookup was used (optional - depends on LLM decision)
    if result.get("lookup_used"):
        print("\n✅ Lookup mechanism was used!")
        # Verify sql_generator appears twice in path (once for lookup, once for final)
        generator_count = result.get("graph_path", []).count("sql_generator")
        assert (
            generator_count == 2
        ), f"Should have 2 sql_generator calls with lookup, got {generator_count}"
    else:
        print("\n✅ No lookup needed (LLM was confident about values)")

    print("\n✅ PASSED: Lookup mechanism working correctly")
    return True


if __name__ == "__main__":
    try:
        test_lookup_mechanism()
        print("\n" + "=" * 70)
        print("✅ LOOKUP TEST PASSED")
        print("=" * 70)
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback

        traceback.print_exc()
