import pytest

from mini_agent.tools import ToolError, calc, count_in_file, find_files, read_file, word_count


def test_calc_respects_precedence():
    assert calc("2+2*3") == 8


def test_calc_parentheses():
    assert calc("(2+3)*2") == 10


def test_calc_pow_and_float():
    assert calc("2^10") == 1024
    assert calc("10/4") == 2.5


def test_calc_comma_as_decimal():
    assert calc("3,5 + 1") == 4.5


def test_calc_rejects_code():
    with pytest.raises(ToolError):
        calc("__import__('os').getcwd()")


def test_calc_rejects_empty():
    with pytest.raises(ToolError):
        calc("   ")


def test_calc_zero_division():
    with pytest.raises(ToolError):
        calc("1/0")


def test_word_count():
    text = "Привет, мир!\nКак дела?"
    r = word_count(text)
    assert r == {"words": 4, "chars": len(text), "lines": 2}


def test_word_count_rejects_non_text():
    with pytest.raises(ToolError):
        word_count(42)


def test_find_files(tmp_path):
    (tmp_path / "a.py").write_text("x=1", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.py").write_text("y=2", encoding="utf-8")
    (tmp_path / "note.txt").write_text("t", encoding="utf-8")
    found = find_files(str(tmp_path), "*.py")
    assert "a.py" in found and "sub/b.py" in found
    assert "note.txt" not in found


def test_find_files_missing_dir():
    with pytest.raises(ToolError):
        find_files("нет_такой_папки_совсем", "*.py")


def test_count_in_file(tmp_path):
    p = tmp_path / "notes.txt"
    p.write_text("тест тест ТЕСТ снова тест", encoding="utf-8")
    assert count_in_file(str(p), "тест") == 4


def test_count_in_file_missing():
    with pytest.raises(ToolError):
        count_in_file("определённо_нет_такого_файла.txt", "тест")


def test_read_file_utf8(tmp_path):
    p = tmp_path / "hello.txt"
    p.write_text("привет", encoding="utf-8")
    assert read_file(str(p)) == "привет"
