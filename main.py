#!/usr/bin/env python3
"""The research agents in the terminal."""
import argparse
import asyncio
import sys

from dotenv import load_dotenv

load_dotenv()

from src.agents.writer_agent import CITATION_STYLES
from src.orchestration.orchestrator import DEPTHS, LimitReached, Orchestrator


def research(orchestrator: Orchestrator, topic: str, subtopics: list, depth: str, style: str) -> bool:
    def on_step(name: str, text: str) -> None:
        if text:
            print(f"  {name} {text}")

    print(f"\nResearching: {topic}")
    try:
        run = asyncio.run(orchestrator.run(topic, subtopics, depth, style, on_step))
    except (ValueError, LimitReached) as error:
        print(error)
        return False
    if run["status"] == "no_sources":
        print(run["message"])
        return False
    if run["overview"]:
        print(f"\n{run['overview']}")
    print("\nKey insights:")
    for number, insight in enumerate(run["insights"], 1):
        print(f"  {number}. {insight['text']} {insight['sources']}" + (f" (Check this: {insight['problem']})" if insight["problem"] else ""))
    for note in run["notes"]:
        print(f"Note: {note}")
    print(f"\nQuality check: {run['validation']['score']} of 100\nFiles: {run['folder']}")
    return True


def interactive(orchestrator: Orchestrator, style: str) -> None:
    print("AI Research Orchestrator. Press Enter without a topic to stop.")
    while True:
        topic = input("\nTopic: ").strip()
        if not topic:
            return
        subtopics = input("Subtopics, separated by commas (optional): ").split(",")
        depth = input(f"Depth {'/'.join(DEPTHS)} (Enter for Standard): ").strip().capitalize()
        research(orchestrator, topic, subtopics, depth if depth in DEPTHS else "Standard", style)


def main() -> int:
    parser = argparse.ArgumentParser(description="Five agents research a topic and write a report.")
    parser.add_argument("--topic", help="what to research")
    parser.add_argument("--subtopics", default="", help="up to 4, separated by commas")
    parser.add_argument("--depth", choices=DEPTHS, default="Standard")
    parser.add_argument("--quick", action="store_true", help="the same as --depth Quick")
    parser.add_argument("--style", choices=CITATION_STYLES, default="APA", help="how sources are written")
    parser.add_argument("--interactive", "-i", action="store_true", help="ask for topics one after the other")
    parser.add_argument("--info", action="store_true", help="show the agents and the AI in use")
    args = parser.parse_args()

    sys.stdout.reconfigure(errors="replace")        # old Windows terminals can't show every letter
    orchestrator = Orchestrator()
    if args.info:
        model = orchestrator.language_model
        print(f"AI: {model.provider if model else 'none (no key is set)'}")
        for agent in orchestrator.agents:
            print(f"{agent.name}: {agent.role}")
        return 0
    if args.topic:
        depth = "Quick" if args.quick else args.depth
        return 0 if research(orchestrator, args.topic, args.subtopics.split(","), depth, args.style) else 1
    interactive(orchestrator, args.style)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")
