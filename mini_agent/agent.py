"""Агент: цикл «цель -> план -> шаги -> ответ» с памятью и повторами.

Агент не решает задачи сам - он раскладывает цель на шаги, зовёт инструменты
и честно сообщает, где не справился. Каждое действие попадает в историю.
"""
from .brain import RuleBrain, UnknownGoalError
from .tools import TOOL_REGISTRY, run_tool, ToolError


class Agent:
    def __init__(self, brain=None, max_steps=12):
        self.brain = brain or RuleBrain()
        self.max_steps = max_steps
        self.history = []

    def run(self, goal):
        """Выполняет цель и возвращает текстовый ответ."""
        try:
            plan = self.brain.plan(goal)
        except UnknownGoalError as e:
            self.history.append({"goal": goal, "status": "unknown"})
            return self._help(str(e))

        results = []
        for step in plan.steps[:self.max_steps]:
            results.append(self._execute(step))
        return plan.render(results)

    def _execute(self, step):
        """Один шаг: пробуем, при ошибке - запасной вариант, иначе честный сбой."""
        try:
            value = run_tool(step.tool, step.args)
            self._remember(step, ok=True)
            return {"ok": True, "value": value, "via_fallback": False}
        except (ToolError, KeyError, TypeError) as err:
            if step.fallback is not None:
                try:
                    value = run_tool(step.fallback.tool, step.fallback.args)
                    self._remember(step, ok=True, fallback=True)
                    if isinstance(value, list) and not value:
                        # запасной план сработал, но файлов нет - это тоже честный ответ
                        return {"ok": False,
                                "error": (f"{step.args.get('path', '')} не найден рядом, "
                                          f"и похожих файлов тоже нет")}
                    return {"ok": True, "value": value, "via_fallback": True}
                except (ToolError, KeyError, TypeError) as err2:
                    err = err2
            self._remember(step, ok=False, error=str(err))
            return {"ok": False, "error": str(err)}

    def _remember(self, step, ok, error="", fallback=False):
        self.history.append({
            "tool": step.tool, "args": step.args, "ok": ok,
            "fallback": fallback, "error": error,
        })

    def _help(self, reason):
        lines = [f"Я пока не знаю, как решать такую задачу ({reason}).",
                 "Вот что я умею сейчас:"]
        for name, spec in TOOL_REGISTRY.items():
            lines.append(f"— {spec['description']} ({spec['args']})")
        return "\n".join(lines)
