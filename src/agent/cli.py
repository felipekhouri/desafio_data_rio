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


def run_query(question: str, verbose: bool = False) -> str:
    """
    Run a single query through the agent.

    Args:
        question: The user's question.
        verbose: If True, print debug information.

    Returns:
        The agent's response.
    """
    if verbose:
        print(f"\n{'='*60}")
        print(f"Question: {question}")
        print(f"{'='*60}\n")

    result = agent.invoke({"question": question})

    if verbose:
        print(f"\n{'='*60}")
        print(f"Graph path: {' → '.join(result.get('graph_path', []))}")
        print(f"{'='*60}\n")

    return result.get("response", "No response generated.")


def interactive_mode(verbose: bool = False) -> None:
    """
    Run the agent in interactive mode.

    Args:
        verbose: If True, print debug information.
    """
    print("\n" + "=" * 60)
    print("Data Rio Agent - Interactive Mode")
    print("=" * 60)
    print("Digite sua pergunta ou 'sair' para encerrar.\n")

    while True:
        try:
            question = input("Você: ").strip()

            if not question:
                continue

            if question.lower() in ("sair", "exit", "quit", "q"):
                print("\n👋 Até logo!")
                break

            response = run_query(question, verbose)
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
        response = run_query(args.question, args.verbose)
        print(response)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
