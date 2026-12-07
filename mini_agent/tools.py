"""Инструменты агента.

Каждый инструмент - обычная функция, зарегистрированная декоратором @tool.
Агент не знает деталей: он вызывает инструменты по имени и передаёт аргументы.
"""
import ast
import fnmatch
import os
import re
from datetime import datetime

TOOL_REGISTRY = {}

# каталоги, которые не имеет смысла обходить при поиске файлов
_SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", ".idea", ".vscode"}


class ToolError(Exception):
    """Ошибка инструмента: понятное описание для пользователя."""


def tool(name, description, args_hint):
    """Регистрирует функцию как инструмент агента."""
    def deco(fn):
        TOOL_REGISTRY[name] = {
            "fn": fn,
            "description": description,
            "args": args_hint,
        }
        return fn
    return deco


def run_tool(name, args):
    """Выполняет инструмент по имени. KeyError - инстру нет в реестре."""
    if name not in TOOL_REGISTRY:
        raise ToolError(f"неизвестный инструмент: {name}")
    return TOOL_REGISTRY[name]["fn"](**args)


# --- калькулятор -----------------------------------------------------------

_ALLOWED_NODES = (
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod, ast.FloorDiv,
    ast.USub, ast.UAdd,
)


@tool("calc", "вычисляет арифметическое выражение", 'expr: "2+2*3"')
def calc(expr):
    """Считает выражение из чисел и арифметики. Больше ничего не разрешено."""
    if not isinstance(expr, str) or not expr.strip():
        raise ToolError("пустое выражение")
    cleaned = expr.replace(",", ".").replace("^", "**")
    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError:
        raise ToolError(f"не понял выражение: {expr!r}")
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            raise ToolError("разрешены только числа и арифметика")
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float)):
            raise ToolError("разрешены только числа")
    try:
        return eval(compile(tree, "<calc>", "eval"))
    except ZeroDivisionError:
        raise ToolError("деление на ноль")


# --- работа с текстом ------------------------------------------------------

@tool("word_count", "считает слова, символы и строки в тексте", 'text: "любой текст"')
def word_count(text):
    if not isinstance(text, str):
        raise ToolError("нужен текст")
    words = re.findall(r"\w+", text)
    return {
        "words": len(words),
        "chars": len(text),
        "lines": len(text.splitlines()) or 1,
    }


# --- работа с файлами ------------------------------------------------------

@tool("read_file", "читает текстовый файл", 'path: "notes.txt"')
def read_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        raise ToolError(f"файл не найден: {path}")
    except IsADirectoryError:
        raise ToolError(f"это папка, а не файл: {path}")
    except UnicodeDecodeError:
        raise ToolError(f"файл не текстовый или не в UTF-8: {path}")


@tool("find_files", "ищет файлы по шаблону в папке, рекурсивно",
      'directory: ".", pattern: "*.py"')
def find_files(directory, pattern="*"):
    directory = os.path.expanduser(directory)
    if not os.path.isdir(directory):
        raise ToolError(f"папка не найдена: {directory}")
    found = []
    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if d not in _SKIP_DIRS]
        for name in files:
            if fnmatch.fnmatch(name.lower(), pattern.lower()):
                found.append(os.path.relpath(os.path.join(root, name), directory))
        if len(found) >= 100:
            break
    return sorted(found)[:100]


@tool("count_in_file", "считает вхождения слова в файл",
      'path: "notes.txt", word: "привет"')
def count_in_file(path, word):
    text = read_file(path)
    return len(re.findall(rf"\b{re.escape(word.lower())}\b", text.lower()))


@tool("today", "возвращает сегодняшнюю дату", "нет аргументов")
def today():
    return datetime.now().strftime("%d.%m.%Y")
