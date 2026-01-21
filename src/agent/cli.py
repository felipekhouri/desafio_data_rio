"""
CLI Entrypoint for the Data Rio Agent.

Usage:
    python -m src.agent.cli "Sua pergunta aqui"
    python -m src.agent.cli --interactive
"""

import argparse
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from src.agent.graph import agent
from src.agent.state import ChatMessage

# History window: number of recent messages to keep and pass to Router
HISTORY_WINDOW = 6


def run_query(
    question: str,
    verbose: bool = False,
    chat_history: list[ChatMessage] | None = None,
) -> tuple[str, list[ChatMessage]]:
    """
    Run a single query through the agent.

    Args:
        question: The user's question.
        verbose: If True, print debug information.
        chat_history: Previous conversation history (for follow-ups).

    Returns:
        Tuple of (response, updated_chat_history).
    """
    if verbose:
        print(f"\n{'='*60}")
        print(f"Question: {question}")
        if chat_history:
            print(f"History length: {len(chat_history)} messages")
        print(f"{'='*60}\n")

    # Always pass chat_history to Router (even if empty)
    # Trim to last N messages before passing to keep prompt manageable
    trimmed_history = (chat_history or [])[-HISTORY_WINDOW:] if chat_history else []

    # Build initial state with memory context
    initial_state = {
        "question": question,
        "chat_history": trimmed_history,
    }

    result = agent.invoke(initial_state)

    if verbose:
        print(f"\n{'='*60}")
        print(f"Graph path: {' → '.join(result.get('graph_path', []))}")
        print(f"Intent: {result.get('intent', 'unknown')}")
        if result.get("resolved_question"):
            print(f"Resolved question: {result.get('resolved_question')}")
        print(f"{'='*60}\n")

    response = result.get("response", "No response generated.")

    # Update chat history (keep full history, trim before passing to Router)
    new_history = list(chat_history or [])
    new_history.append(ChatMessage(role="user", content=question))
    new_history.append(ChatMessage(role="assistant", content=response))

    # Keep last HISTORY_WINDOW messages in storage
    if len(new_history) > HISTORY_WINDOW:
        new_history = new_history[-HISTORY_WINDOW:]

    return response, new_history


def interactive_mode(verbose: bool = False) -> None:
    """
    Run the agent in interactive mode with conversation memory.

    Args:
        verbose: If True, print debug information.
    """
    print("\n" + "=" * 60)
    print("Data Rio Agent - Interactive Mode")
    print("=" * 60)
    print("Digite sua pergunta ou 'sair' para encerrar.")
    print("Dica: Você pode fazer perguntas de acompanhamento como 'E em Copacabana?'\n")

    # Persistent memory across turns
    chat_history: list[ChatMessage] = []

    while True:
        try:
            question = input("Você: ").strip()

            if not question:
                continue

            if question.lower() in ("sair", "exit", "quit", "q"):
                print("\n👋 Até logo!")
                break

            if question.lower() in ("limpar", "clear", "reset"):
                chat_history = []
                print("\n🔄 Memória limpa. Começando nova conversa.\n")
                continue

            response, chat_history = run_query(question, verbose, chat_history)
            print(f"\n🤖 Agente: {response}\n")

        except KeyboardInterrupt:
            print("\n\n👋 Até logo!")
            break
        except Exception as e:
            print(f"\n❌ Erro: {e}\n")


def main() -> None:
    """Main CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Data Rio Agent - Consulte dados do sistema 1746",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  python -m src.agent.cli "Olá, como você pode me ajudar?"
  python -m src.agent.cli "Quantos chamados foram abertos na última semana?"
  python -m src.agent.cli --interactive
        """,
    )

    parser.add_argument(
        "question",
        nargs="?",
        help="Pergunta para o agente",
    )

    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Modo interativo",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Modo verbose (mostra debug info)",
    )

    args = parser.parse_args()

    if args.interactive:
        interactive_mode(args.verbose)
    elif args.question:
        response, _ = run_query(args.question, args.verbose)
        print(response)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
