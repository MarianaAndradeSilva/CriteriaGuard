import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import criteria_guard as cg  # noqa: E402

STORY = """# História
Como cliente, quero X.

## Critérios de aceitação
- CA1: Faz A.
- CA2: Faz B.
"""

DIFF = """diff --git a/app/mod.py b/app/mod.py
new file mode 100644
--- /dev/null
+++ b/app/mod.py
@@ -0,0 +1,3 @@
+def faz_a():
+    return "resultado A"
+
diff --git a/tests/test_mod.py b/tests/test_mod.py
new file mode 100644
--- /dev/null
+++ b/tests/test_mod.py
@@ -0,0 +1,2 @@
+def test_faz_a_retorna_resultado():
+    assert faz_a() == "resultado A"
"""


def llm_returning(payload: dict):
    return lambda system, user: json.dumps(payload)


def item(cid, status, ev=None, has_test=False, test=None):
    return {"id": cid, "status": status, "evidence_snippet": ev, "has_test": has_test, "test_snippet": test}


def test_parse_story_extracts_criteria():
    story, criteria = cg.parse_story(STORY)
    assert "quero X" in story
    assert [c.id for c in criteria] == ["CA1", "CA2"]


def test_parse_story_without_criteria_raises():
    with pytest.raises(ValueError):
        cg.parse_story("# Só uma história, sem critérios")


def test_parse_story_numbers_bullets_without_ids():
    _, criteria = cg.parse_story("## Critérios de aceitação\n- Faz A\n- Faz B\n")
    assert [c.id for c in criteria] == ["CA1", "CA2"]


def test_parse_diff_collects_added_lines_per_file():
    files = cg.parse_diff(DIFF)
    assert set(files) == {"app/mod.py", "tests/test_mod.py"}
    assert 'return "resultado A"' in files["app/mod.py"][1]


def test_verified_evidence_is_kept():
    payload = {"criteria": [
        item("CA1", "covered", 'return "resultado A"', True, "def test_faz_a_retorna_resultado"),
        item("CA2", "not_covered"),
    ]}
    report = cg.analyze(STORY, DIFF, llm_returning(payload))
    r1, r2 = report["results"]
    assert r1.status == "covered" and r1.has_test and not r1.flags
    assert r2.status == "not_covered"
    assert report["metrics"]["corrected_by_verifier"] == 0


def test_hallucinated_evidence_is_downgraded():
    payload = {"criteria": [
        item("CA1", "covered", 'return "resultado A"'),
        item("CA2", "covered", "def faz_b(): return 42", True, "def test_faz_b"),
    ]}
    report = cg.analyze(STORY, DIFF, llm_returning(payload))
    r2 = report["results"][1]
    assert r2.status == "not_covered" and r2.raw_status == "covered"
    assert not r2.has_test
    assert "evidencia_nao_encontrada_no_diff" in r2.flags
    assert report["metrics"]["corrected_by_verifier"] == 1


def test_implementation_evidence_cannot_come_from_test_file():
    payload = {"criteria": [
        item("CA1", "covered", 'assert faz_a() == "resultado A"'),
        item("CA2", "not_covered"),
    ]}
    report = cg.analyze(STORY, DIFF, llm_returning(payload))
    assert report["results"][0].status == "not_covered"


def test_test_evidence_must_come_from_test_file():
    payload = {"criteria": [
        item("CA1", "covered", 'return "resultado A"', True, 'return "resultado A"'),
        item("CA2", "not_covered"),
    ]}
    report = cg.analyze(STORY, DIFF, llm_returning(payload))
    assert report["results"][0].status == "covered"
    assert report["results"][0].has_test is False


def test_trivial_snippet_is_not_accepted():
    assert cg.find_snippet("if", cg.parse_diff(DIFF), tests=False) is None


def test_missing_criterion_is_marked_not_evaluated():
    payload = {"criteria": [item("CA1", "covered", 'return "resultado A"')]}
    report = cg.analyze(STORY, DIFF, llm_returning(payload))
    assert report["results"][1].flags == ["nao_avaliado_pela_ia"]


def test_invalid_status_raises():
    payload = {"criteria": [item("CA1", "talvez"), item("CA2", "not_covered")]}
    with pytest.raises(ValueError):
        cg.analyze(STORY, DIFF, llm_returning(payload))


def test_json_inside_code_fence_is_accepted():
    payload = {"criteria": [item("CA1", "not_covered"), item("CA2", "not_covered")]}
    llm = lambda s, u: "```json\n" + json.dumps(payload) + "\n```"
    assert cg.analyze(STORY, DIFF, llm)["metrics"]["not_covered"] == 2


def test_metrics_and_gate_exit_code(tmp_path):
    story = tmp_path / "story.md"
    diff = tmp_path / "pr.diff"
    mock = tmp_path / "mock.json"
    story.write_text(STORY, encoding="utf-8")
    diff.write_text(DIFF, encoding="utf-8")
    mock.write_text(json.dumps({"criteria": [
        item("CA1", "covered", 'return "resultado A"'), item("CA2", "not_covered")]}), encoding="utf-8")
    args = ["--story", str(story), "--diff", str(diff), "--mock-file", str(mock), "--out", str(tmp_path / "r.md")]
    assert cg.main(args) == 0
    assert cg.main(args + ["--gate"]) == 1


def test_example_scenarios_run_end_to_end():
    ex = ROOT / "examples"
    story = (ex / "story.md").read_text(encoding="utf-8")
    diff = (ex / "pr_01.diff").read_text(encoding="utf-8")
    mock = (ex / "mock_responses" / "pr_01_alucinacao.json").read_text(encoding="utf-8")
    report = cg.analyze(story, diff, lambda s, u: mock)
    ca4 = next(r for r in report["results"] if r.id == "CA4")
    assert ca4.raw_status == "covered" and ca4.status == "not_covered"
