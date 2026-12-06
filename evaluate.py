#!/usr/bin/env python3
"""
Avaliação do CriteriaGuard contra um gabarito humano.

  python evaluate.py              # usa as respostas simuladas (mock) -> NÃO mede a IA
  python evaluate.py --live       # chama a IA de verdade (precisa de ANTHROPIC_API_KEY)

Compara, para cada critério de cada cenário:
  - status (covered / partial / not_covered)
  - has_test (somente quando o critério é implementado)
e mostra os números ANTES (resposta bruta da IA) e DEPOIS do verificador de evidências.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import criteria_guard as cg


def run_scenario(scn: dict, base: Path, live: bool, model: str) -> dict:
    story = (base / scn["story"]).read_text(encoding="utf-8")
    diff = (base / scn["diff"]).read_text(encoding="utf-8")
    if live:
        llm = lambda s, u: cg.call_anthropic(s, u, model)  # noqa: E731
        mode = f"IA real ({model})"
    else:
        mock = (base / scn["mock"]).read_text(encoding="utf-8")
        llm = lambda s, u: mock  # noqa: E731
        mode = "MOCK"
    return cg.analyze(story, diff, llm, mode)


def pct(num: int, den: int) -> str:
    return f"{num}/{den} ({num / den:.0%})" if den else "n/a"


def summarize(rows: list[dict], status_key: str, test_key: str) -> dict:
    n = len(rows)
    status_ok = sum(r["exp_status"] == r[status_key] for r in rows)
    impl = [r for r in rows if r["exp_status"] != "not_covered"]
    test_ok = sum(r["exp_test"] == r[test_key] for r in impl)
    false_pos = sum(r["exp_status"] == "not_covered" and r[status_key] != "not_covered" for r in rows)
    false_neg = sum(r["exp_status"] == "covered" and r[status_key] == "not_covered" for r in rows)
    test_fp = sum((not r["exp_test"]) and r[test_key] for r in impl)
    return {
        "status": pct(status_ok, n),
        "has_test": pct(test_ok, len(impl)),
        "falsos_positivos_de_cobertura": false_pos,
        "falsos_negativos_de_cobertura": false_neg,
        "testes_inexistentes_afirmados": test_fp,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gabarito", default="examples/gabarito.json")
    ap.add_argument("--live", action="store_true", help="chama a IA de verdade")
    ap.add_argument("--model", default=cg.DEFAULT_MODEL)
    args = ap.parse_args()

    gab_path = Path(args.gabarito)
    gab = json.loads(gab_path.read_text(encoding="utf-8"))
    base = gab_path.parent

    rows: list[dict] = []
    for scn in gab["scenarios"]:
        try:
            report = run_scenario(scn, base, args.live, args.model)
        except (ValueError, RuntimeError, OSError) as e:
            print(f"[{scn['name']}] erro: {e}", file=sys.stderr)
            return 2
        for r in report["results"]:
            exp = scn["expected"][r.id]
            rows.append({
                "scenario": scn["name"], "id": r.id,
                "exp_status": exp["status"], "exp_test": exp["has_test"],
                "raw_status": r.raw_status, "raw_test": r.raw_has_test,
                "ver_status": r.status, "ver_test": r.has_test,
            })

    if not args.live:
        print("ATENÇÃO: modo MOCK. As respostas são simuladas (escritas à mão); isto valida o")
        print("pipeline e o verificador, mas NÃO mede a qualidade da IA. Use --live para isso.\n")

    print(f"{'cenário':<18}{'crit.':<6}{'gabarito':<14}{'IA (bruto)':<14}{'após verificador':<18}")
    for r in rows:
        mark = "" if r["ver_status"] == r["exp_status"] else "  <-- diverge"
        print(f"{r['scenario']:<18}{r['id']:<6}{r['exp_status']:<14}{r['raw_status']:<14}{r['ver_status']:<18}{mark}")

    print()
    for label, sk, tk in (("IA (resposta bruta)", "raw_status", "raw_test"),
                          ("Após o verificador ", "ver_status", "ver_test")):
        s = summarize(rows, sk, tk)
        print(f"{label}: status certo {s['status']} | has_test certo {s['has_test']} | "
              f"falsos positivos de cobertura {s['falsos_positivos_de_cobertura']} | "
              f"falsos negativos {s['falsos_negativos_de_cobertura']} | "
              f"testes inexistentes afirmados {s['testes_inexistentes_afirmados']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
