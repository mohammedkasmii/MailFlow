"""Evaluate the Phase 4.2.1 screen-level test cases against another copy of security_candidate.py.

Usage (repository root):
    python -X utf8 benchmarks/tools/compare_screen_versions.py PATH/TO/old/security_candidate.py

The case lists come from benchmarks/tests/test_phase421_security_corrections.py; the screen
under test is loaded from the given file. Output is content-free: case IDs and outcomes.
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
import test_phase421_security_corrections as t  # noqa: E402

spec = importlib.util.spec_from_file_location("screen_under_test", sys.argv[1])
assert spec is not None and spec.loader is not None, "cannot load the screen module"
screen_module = importlib.util.module_from_spec(spec)
sys.modules["screen_under_test"] = screen_module  # dataclasses need the module registered
spec.loader.exec_module(screen_module)
screen = screen_module.screen_authentication


def outcome(fn):
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001
        return f"FAIL raised {type(exc).__name__}"


results = {}
for case_id, message, secrets, keep in t.CREDENTIAL_CASES:
    def check(message=message, secrets=secrets, keep=keep):
        r = screen(message)
        text = json.dumps(r.email, ensure_ascii=False)
        if r.route != "redact" or any(s in text for s in secrets) or not all(k in text for k in keep):
            return f"FAIL route={r.route} secret_survives={any(s in text for s in secrets)}"
        return "pass"
    results[f"credential/{case_id}"] = outcome(check)
for case_id, message in t.PRESERVED_REFERENCES:
    results[f"reference/{case_id}"] = outcome(
        lambda m=message: "pass" if (r := screen(m)).route == "pass" and r.email == m else f"FAIL route={r.route}")
for name, message in (("unlabelled_body_run", t.mail(f"Voici {t.OPAQUE} pour le devis D700230.")),
                      ("attachment_filename_run", t.mail("Merci de traiter le devis D700208.",
                                                         attachment=f"Rapport_{t.OPAQUE}.pdf"))):
    results[f"opaque_hold/{name}"] = outcome(
        lambda m=message: "pass" if (r := screen(m)).route == "review" and t.OPAQUE in json.dumps(r.email)
        else f"FAIL route={r.route} preserved={t.OPAQUE in json.dumps(r.email)}")
for name, value in (("none", None), ("list", ["Votre code de connexion est 604817"]), ("int", 604817)):
    results[f"malformed_message/{name}"] = outcome(
        lambda v=value: "pass" if (r := screen(v)).route == "review" and "604817" not in repr(r) else "FAIL")
for field, value in (("subject", ["Code de connexion 604817"]), ("body", {"text": "Code 604817"}),
                     ("sender", b"604817@exemple.invalid"), ("attachment_name", ["code_604817.pdf"])):
    results[f"malformed_field/{field}"] = outcome(
        lambda f=field, v=value: "pass" if (r := screen({**t.mail("devis D700232."), f: v})).route == "review"
        and "604817" not in repr(r) else f"FAIL route={r.route} content_retained={'604817' in repr(r)}")
failed = {k: v for k, v in results.items() if v != "pass"}
print(json.dumps({"screen": sys.argv[1], "cases": len(results), "failed": len(failed), "results": results},
                 ensure_ascii=False, indent=2))
