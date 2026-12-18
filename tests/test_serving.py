"""
How the service starts when it is not run under Docker.

On Windows there is no gunicorn, so the service is run as `python encrypt_service.py`
behind a service wrapper such as NSSM. Whatever this entry point decides *is* the
production configuration there.
"""

import pytest

from encrypt_service import debug_enabled


def test_debug_is_off_when_nothing_is_set():
    """
    The default has to be off. Up to v1.4.0 it was not: `debug=True` was hardcoded here,
    which left the Werkzeug debugger serving /console on every non-Docker deployment.
    """
    assert debug_enabled({}) is False


@pytest.mark.parametrize("value", ["0", "false", "False", "no", "off", "", "   ", "anything"])
def test_only_an_explicit_affirmative_enables_debug(value):
    assert debug_enabled({"FLASK_DEBUG": value}) is False


@pytest.mark.parametrize("value", ["1", "true", "TRUE", "yes", "on", " 1 "])
def test_affirmative_values_enable_debug(value):
    assert debug_enabled({"FLASK_DEBUG": value}) is True


def test_debug_true_only_ever_reaches_app_run_under_the_opt_in_branch():
    """
    A literal `debug=True` outside the opt-in branch would silently reinstate the
    exposure, and no runtime test would catch it. Checked on the parsed tree rather
    than the raw text, so prose mentioning `debug=True` does not trip it.
    """
    import ast
    import pathlib

    tree = ast.parse((pathlib.Path(__file__).resolve().parent.parent / "encrypt_service.py").read_text())

    def run_calls_with_debug_true(node):
        for child in ast.walk(node):
            if not isinstance(child, ast.Call):
                continue
            if not (isinstance(child.func, ast.Attribute) and child.func.attr == "run"):
                continue
            for kw in child.keywords:
                if kw.arg == "debug" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    yield child

    all_debug_runs = list(run_calls_with_debug_true(tree))
    assert len(all_debug_runs) == 1, "exactly one app.run(debug=True) is expected"

    guarded = [
        call
        for node in ast.walk(tree)
        if isinstance(node, ast.If) and isinstance(node.test, ast.Name) and node.test.id == "debug"
        for call in run_calls_with_debug_true(node)
    ]
    assert guarded, "app.run(debug=True) must sit inside the `if debug:` branch"


def test_waitress_is_declared_as_a_dependency():
    """gunicorn cannot run on Windows; waitress is what serves those deployments."""
    import pathlib

    requirements = (pathlib.Path(__file__).resolve().parent.parent / "requirements.txt").read_text()

    assert "waitress" in requirements
