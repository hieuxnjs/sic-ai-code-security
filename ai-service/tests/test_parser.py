from app.parser.functions import code_hash, extract_functions, innermost_function, language_from_path

PY = '''
import os

class Repo:
    @staticmethod
    def find(name):
        return name

    def save(self, x):
        def inner(y):
            return y
        return inner(x)


def top(a):
    return os.system("ls " + a)
'''


def test_python_functions_and_class_names():
    funcs = extract_functions(PY, "python")
    names = [f.name for f in funcs]
    assert names == ["Repo.find", "Repo.save", "Repo.inner", "top"]
    find = funcs[0]
    assert find.start_line == 5  # tính cả decorator
    assert find.end_line == 7


def test_innermost_function():
    funcs = extract_functions(PY, "python")
    f = innermost_function(funcs, 11)
    assert f is not None and f.name == "Repo.inner"
    assert innermost_function(funcs, 2) is None


def test_hash_ignores_line_endings():
    assert code_hash("def f():\r\n    return 1\r\n") == code_hash("def f():\n    return 1")


def test_java_methods():
    src = "class U {\n  U() {\n  }\n  String find(String n) {\n    return n;\n  }\n}\n"
    names = [(f.name, f.start_line, f.end_line) for f in extract_functions(src, "java")]
    assert names == [("U.U", 2, 3), ("U.find", 4, 6)]


def test_js_and_ts_functions():
    src = "function a() {\n return 1\n}\nconst b = (x) => {\n return x\n}\nclass C {\n m() {\n  return 2\n }\n}\n"
    for lang in ("javascript", "typescript"):
        names = [f.name for f in extract_functions(src, lang)]
        assert names == ["a", "b", "C.m"], lang


def test_syntax_error_does_not_crash():
    funcs = extract_functions("def ok():\n    return 1\n\ndef broken(:\n", "python")
    assert any(f.name == "ok" for f in funcs)


def test_language_from_path():
    assert language_from_path("a/b.py") == "python"
    assert language_from_path("x.tsx") == "typescript"
    assert language_from_path("README.md") is None
