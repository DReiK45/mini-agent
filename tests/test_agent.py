from mini_agent.agent import Agent


def test_math_goal():
    out = Agent().run("сколько будет 2+2*3")
    assert "8" in out
    assert "не удалось" not in out


def test_multi_step_goal():
    out = Agent().run("сколько будет 7*6 и сколько слов во фразе «привет как дела»")
    assert "42" in out and "слов: 3" in out


def test_missing_file_reports_failure():
    out = Agent().run(
        "сколько раз слово тест встречается в файле нет_такого_файла.txt")
    assert "не удалось" in out


def test_history_is_recorded():
    agent = Agent()
    agent.run("сколько будет 1+1")
    assert agent.history
    assert agent.history[0]["tool"] == "calc"
    assert agent.history[0]["ok"] is True


def test_unknown_goal_gives_help():
    out = Agent().run("приготовь борщ")
    assert "не знаю" in out.lower()
    assert "вычисляет арифметическое выражение" in out


def test_max_steps_limits_plan():
    plan_steps = 1
    agent = Agent(max_steps=plan_steps)
    out = agent.run("сколько будет 1+1 и сколько слов во фразе «раз два»")
    assert "посчитать слова" not in out
