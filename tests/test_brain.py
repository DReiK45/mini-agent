import pytest

from mini_agent.brain import RuleBrain, UnknownGoalError


def test_calc_intent():
    steps = RuleBrain().plan("сколько будет 2+2*3").steps
    assert len(steps) == 1
    assert steps[0].tool == "calc"
    assert steps[0].args == {"expr": "2+2*3"}


def test_calc_intent_alt_phrasing():
    steps = RuleBrain().plan("вычисли (2+3)*2").steps
    assert steps[0].tool == "calc"
    assert steps[0].args["expr"] == "(2+3)*2"


def test_word_count_intent():
    steps = RuleBrain().plan("сколько слов во фразе «привет как дела»").steps
    assert steps[0].tool == "word_count"
    assert steps[0].args["text"] == "привет как дела"


def test_find_intent():
    steps = RuleBrain().plan("найди все *.py файлы в папке mini_agent").steps
    assert steps[0].tool == "find_files"
    assert steps[0].args["directory"] == "mini_agent"
    assert steps[0].args["pattern"] == "*.py"


def test_count_in_file_intent_has_fallback():
    steps = RuleBrain().plan("сколько раз слово тест встречается в файле notes.txt").steps
    s = steps[0]
    assert s.tool == "count_in_file"
    assert s.args == {"path": "notes.txt", "word": "тест"}
    assert s.fallback is not None
    assert s.fallback.tool == "find_files"


def test_multi_step_goal():
    plan = RuleBrain().plan("сколько будет 7*6 и сколько слов во фразе «привет как дела»")
    assert [s.tool for s in plan.steps] == ["calc", "word_count"]


def test_unknown_goal():
    with pytest.raises(UnknownGoalError):
        RuleBrain().plan("приготовь борщ")


def test_empty_goal():
    with pytest.raises(UnknownGoalError):
        RuleBrain().plan("   ")
