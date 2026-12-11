"""Minimal pytest-free runner for the grantscout suite (CI has pytest).

pytest is not installed on this 1 GB node and pip is unavailable, so this
loads each tests/test_*.py module, collects test_* functions and runs them,
supplying tempfile dirs for tmp_path and a recorder for monkeypatch. Fails
loudly on the first assertion so failures are visible.

Use while shipping a change locally; CI still runs real pytest.
"""

import importlib.util
import inspect
import pathlib
import shutil
import sys
import tempfile
import traceback


def make_tmp_path():
    d = tempfile.mkdtemp()
    return [d, pathlib.Path(d)]


def run(qt=True):
    root = pathlib.Path(__file__).resolve().parent
    total = failures = 0
    for path in sorted((root / "tests").glob("test_*.py")):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[path.stem] = mod
        spec.loader.exec_module(mod)
        for name in sorted(n for n in dir(mod) if n.startswith("test_")):
            fn = getattr(mod, name)
            params = list(inspect.signature(fn).parameters)
            total += 1
            args = []
            tmp = None
            try:
                for p in params:
                    if p == "tmp_path":
                        tmp = make_tmp_path()
                        args.append(tmp[1])
                    elif p == "monkeypatch":
                        args.append(_MonkeyPatch())
                    else:
                        raise RuntimeError(f"unknown fixture {p}")
                fn(*args)
            except Exception:
                failures += 1
                print(f"FAIL {path.name}::{name}")
                traceback.print_exc()
            finally:
                if tmp:
                    shutil.rmtree(tmp[0], ignore_errors=True)

    print(f"{total - failures}/{total} python tests pass")
    return 1 if failures else 0


class _MonkeyPatch:
    def chdir(self, d):
        import os

        self._cwd = os.getcwd()
        os.chdir(d)

    def setattr(self, obj, name, value):
        if not hasattr(self, "_saved"):
            self._saved = []
        self._saved.append((obj, name, getattr(obj, name)))
        setattr(obj, name, value)

    def undo(self):
        import os

        if hasattr(self, "_cwd"):
            os.chdir(self._cwd)
        for obj, name, old in reversed(getattr(self, "_saved", [])):
            setattr(obj, name, old)


if __name__ == "__main__":
    sys.exit(run())