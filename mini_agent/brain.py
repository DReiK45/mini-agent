"""Планировщик: цель на естественном языке -> план шагов.

Планировщик намеренно детерминированный: он разбирает цель правилами,
собирает план из шагов и при ошибке заготовил запасной вариант.
Интерфейс plan() достаточно общий, чтобы позже подключить другой "мозг".
"""
import os
import re
from dataclasses import dataclass, field
from typing import List, Optional


class UnknownGoalError(ValueError):
    """Планировщик не понял цель."""


@dataclass
class Step:
    """Один шаг плана: вызов инструмента с аргументами."""
    tool: str
    args: dict
    summary: str                      # как шаг звучит по-человечески
    fallback: Optional["Step"] = None # запасной вариант при ошибке

    def with_fallback(self, tool_, args, summary):
        self.fallback = Step(tool_, args, summary)
        return self


@dataclass
class Plan:
    """План решения цели."""
    steps: List[Step] = field(default_factory=list)
    goal: str = ""

    def render(self, results):
        """Собирает финальный ответ из результатов шагов.

        results - список словарей: {"ok": bool, "value"|"error": ...}.
        """
        lines = [f"Задача: {self.goal}"]
        for step, res in zip(self.steps, results):
            if res["ok"]:
                lines.append(f"• {step.summary} -> {_fmt(res['value'])}")
            else:
                lines.append(f"• {step.summary} -> не удалось: {res['error']}")
        return "\n".join(lines)


def _fmt(value):
    if isinstance(value, float) and value == int(value):
        return str(int(value))
    if isinstance(value, dict) and set(value) == {"words", "chars", "lines"}:
        return (f"слов: {value['words']}, символов: {value['chars']}, "
                f"строк: {value['lines']}")
    if isinstance(value, list):
        if not value:
            return "ничего не найдено"
        return (f"найдено {len(value)}: " + ", ".join(value[:5])
                + ("..." if len(value) > 5 else ""))
    return str(value)


def _intent_calc(g):
    m = re.search(r"(?:сколько (?:будет|составит)|посчитай|вычисли)\s+"
                  r"(?P<expr>[0-9(][0-9\s()+\-*/.,^%]*)$", g, re.I)
    if not m:
        return None
    expr = m.group("expr").strip().rstrip("?!. ")
    return [Step("calc", {"expr": expr}, f"вычислить {expr}")]


def _intent_word_count(g):
    m = re.search(r"(?:сколько слов|посчитай слова)"
                  r"(?:\s+(?:в|во)\s+(?:фразе|тексте|строке))?\s+"
                  r"[«']?(?P<text>[^«']+?)[»']?[?!.]*$", g, re.I)
    if not m:
        return None
    text = m.group("text").strip()
    return [Step("word_count", {"text": text}, f"посчитать слова во фразе «{text}»")]


def _intent_find(g):
    m = re.search(r"найд(?:и|ите)\s+(?:все\s+)?"
                  r"(?:(?P<pat>[\w*?.\-]+)\s+(?:файлы\s+)?)?"
                  r"(?:в|во)\s+(?:папке|каталоге)\s+"
                  r"(?P<dir>[\w\-./\\]+)[?!.]*$", g, re.I)
    if not m:
        return None
    pat, dir_ = m.group("pat") or "*", m.group("dir").rstrip("/")
    return [Step("find_files", {"directory": dir_, "pattern": pat},
                 f"найти файлы «{pat}» в папке {dir_}")]


def _intent_count_in_file(g):
    m = re.search(r"сколько раз\s+(?:слово\s+)?[«']?(?P<word>[\wа-яё\-]+)[»']?"
                  r"\s+(?:встречается|упоминается)\s+(?:в\s+)?файле\s+"
                  r"(?P<path>[\wа-яё.\-\\/]+)[?!.]*$", g, re.I)
    if not m:
        return None
    word, path = m.group("word"), m.group("path")
    step = Step("count_in_file", {"path": path, "word": word},
                f"посчитать слово «{word}» в файле {path}")
    basename = os.path.basename(path)
    step.with_fallback(
        "find_files",
        {"directory": os.path.dirname(path) or ".", "pattern": f"*{basename}*"},
        f"поиск похожего файла рядом: *{basename}*")
    return [step]


_INTENTS = [_intent_calc, _intent_word_count, _intent_find, _intent_count_in_file]


def _plan_one(goal):
    for intent in _INTENTS:
        steps = intent(goal)
        if steps:
            return steps
    return None


class RuleBrain:
    """Детерминированный планировщик на правилах."""

    def plan(self, goal):
        if not goal or not goal.strip():
            raise UnknownGoalError("пустая цель")
        goal = goal.strip()
        # многошаговая цель: «... и ...» - только если обе половины понятны
        parts = re.split(r"\s+и\s+", goal, maxsplit=3)
        if len(parts) > 1:
            chunks = [_plan_one(p) for p in parts]
            if all(chunks):
                steps = [s for chunk in chunks for s in chunk]
                return Plan(steps=steps, goal=goal)
        steps = _plan_one(goal)
        if not steps:
            raise UnknownGoalError(f"не понял цель: {goal}")
        return Plan(steps=steps, goal=goal)
