#!/usr/bin/env python3
"""
Command-Line Interface for the Persona-Adaptive Customer Support Agent
Run: python cli.py
"""

import sys
import os
from pathlib import Path

# Ensure src is on path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.rule import Rule
from rich import box

from agent import SupportAgent

console = Console()

PERSONA_COLORS = {
    "Technical Expert": "cyan",
    "Frustrated User": "red",
    "Business Executive": "gold1"
}

BANNER = """
[bold blue]
 ╔═══════════════════════════════════════════════════╗
 ║     Persona-Adaptive Customer Support Agent       ║
 ║              Powered by Gemini + RAG              ║
 ╚═══════════════════════════════════════════════════╝
[/bold blue]
"""


def print_result(result: dict, turn: int):
    persona = result["persona"]
    color = PERSONA_COLORS.get(persona, "white")

    console.print(Rule(f"[dim]Turn {turn}[/dim]", style="dim"))

    # Persona detection info
    persona_table = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
    persona_table.add_column("Key", style="dim")
    persona_table.add_column("Value")
    persona_table.add_row("Detected Persona", f"[bold {color}]{persona}[/bold {color}]")
    persona_table.add_row("Persona Confidence", f"{result['persona_confidence']:.2%}")
    persona_table.add_row("Retrieval Confidence", f"{result['retrieval_confidence']:.2%}")
    console.print(Panel(persona_table, title="[bold]Persona Detection[/bold]", border_style=color))

    # Retrieved sources
    if result["sources"]:
        src_table = Table(box=box.SIMPLE, show_header=True, padding=(0, 1))
        src_table.add_column("Source", style="cyan")
        src_table.add_column("Section", style="white")
        src_table.add_column("Relevance", style="green")
        for s in result["sources"][:3]:
            src_table.add_row(s["source"], s["section"], f"{s['score']:.2%}")
        console.print(Panel(src_table, title="[bold]Retrieved Sources[/bold]", border_style="blue"))

    # Response
    if result["escalated"]:
        console.print(Panel(
            f"[yellow]{result['response']}[/yellow]",
            title="[bold red] ESCALATED TO HUMAN SUPPORT[/bold red]",
            border_style="red"
        ))
        if result["handoff_summary"]:
            console.print(Panel(
                result["handoff_summary"],
                title="[bold]Human Handoff Summary (JSON)[/bold]",
                border_style="yellow"
            ))
    else:
        console.print(Panel(
            result["response"],
            title=f"[bold {color}]Support Agent Response[/bold {color}]",
            border_style=color
        ))


def main():
    console.print(BANNER)
    console.print("[dim]Type 'quit' or 'exit' to end. Type 'reset' to start a new session.[/dim]\n")

    agent = SupportAgent()

    try:
        agent.initialize()
    except Exception as e:
        console.print(f"[red]Error initializing agent: {e}[/red]")
        console.print("[yellow]Make sure GEMINI_API_KEY is set in your .env file.[/yellow]")
        sys.exit(1)

    console.print("[green]Agent ready. Ask your support question![/green]\n")

    turn = 0
    while True:
        try:
            user_input = console.input("[bold green]You:[/bold green] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye![/dim]")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "q"):
            console.print("[dim]Goodbye![/dim]")
            break

        if user_input.lower() == "reset":
            agent.reset_session()
            turn = 0
            console.print("[green]Session reset. Starting fresh conversation.[/green]\n")
            continue

        if user_input.lower() == "help":
            console.print(Panel(
                "Commands:\n"
                "  [cyan]reset[/cyan]  - Start a new conversation session\n"
                "  [cyan]quit[/cyan]   - Exit the application\n"
                "  [cyan]help[/cyan]   - Show this help message\n\n"
                "Example queries:\n"
                "  'I'm getting a 401 error on all API calls'\n"
                "  'I can't reset my password and nothing works!!!'\n"
                "  'What is the business impact of the current outage?'\n"
                "  'How do I set up SSO with Okta?'\n"
                "  'I need a refund for my last charge'",
                title="Help", border_style="blue"
            ))
            continue

        turn += 1
        with console.status("[bold yellow]Processing your message...[/bold yellow]"):
            result = agent.process_message(user_input)

        print_result(result, turn)

        if agent.is_escalated:
            console.print("\n[bold red]This conversation has been escalated. "
                          "A human agent will follow up shortly.[/bold red]")
            cont = console.input("\nStart a new session? (y/n): ").strip().lower()
            if cont == "y":
                agent.reset_session()
                turn = 0
                console.print("[green]New session started.[/green]\n")
            else:
                break


if __name__ == "__main__":
    main()
