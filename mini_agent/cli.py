"""Консольный интерфейс: разовый запрос или режим вопросов и ответов."""
import sys

from .agent import Agent

_BANNER = """Мини-агент: цель -> план -> инструменты -> ответ.
Введите цель (например: сколько будет 2+2*3) или «выход»."""


def main(argv=None):
    argv = list(sys.argv[1:]) if argv is None else list(argv)
    agent = Agent()
    if argv:
        print(agent.run(" ".join(argv)))
        return 0
    print(_BANNER)
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if line.lower() in ("выход", "exit", "q", "quit"):
            return 0
        if not line:
            continue
        print(agent.run(line))


if __name__ == "__main__":
    raise SystemExit(main())
