# CriteriaGuard

Verifica se o **diff de um Pull Request** atende aos **critérios de aceitação** da história de usuário,
indica quais critérios têm teste automatizado e sugere os testes que faltam.

> Trabalho de Engenharia de Software — ferramenta com IA. Só usa a biblioteca padrão do Python.

## Problema

PRs costumam ser aprovados olhando só "o código parece bom", sem conferir se cada critério de aceitação foi
implementado e testado. Critérios esquecidos só aparecem depois, em homologação ou produção.

## Como funciona

```
história + critérios ─┐
                      ├─► [IA] julga cada critério, cita evidência literal, aponta/sugere testes
diff do PR ───────────┘            │
                                   ▼
                   [verificador determinístico]: a evidência citada existe mesmo no diff?
                                   │ (se não existe: rebaixa para "não coberto")
                                   ▼
                   relatório (Markdown/JSON) + métricas + código de saída para CI
```

| Etapa | Usa IA? |
|---|---|
| Ler história e critérios, ler o diff | não |
| Julgar cobertura, achar testes, sugerir testes, criticar critérios ambíguos | **sim (LLM)** |
| Validar o JSON e conferir as evidências no diff | não |
| Métricas e relatório | não |

## Como verificar o funcionamento

Requisitos: Python 3.9+ (`pip install pytest` só para os testes).

```bash
# 1) Testes automatizados (não usam a IA)
python -m pytest -q

# 2) Demo SEM chamar a IA (respostas simuladas) — PR com critério faltando
python criteria_guard.py --story examples/story.md --diff examples/pr_01.diff \
       --mock-file examples/mock_responses/pr_01.json

# 3) Demo de uma IA que ALUCINA: o verificador corrige
python criteria_guard.py --story examples/story.md --diff examples/pr_01.diff \
       --mock-file examples/mock_responses/pr_01_alucinacao.json

# 4) Com a IA de verdade
export ANTHROPIC_API_KEY=...        # opcional: export CG_MODEL=<modelo>
python criteria_guard.py --story examples/story.md --diff examples/pr_01.diff \
       --out report.md --save-raw raw_pr_01.json

# 5) Avaliação contra o gabarito humano (mock = só valida o pipeline; --live = mede a IA)
python evaluate.py
python evaluate.py --live
```

`--gate` faz o programa sair com código 1 se algum critério não for coberto (útil em CI).
`--save-raw` grava a resposta real da IA, que depois pode ser reutilizada como `--mock-file`.

## Estrutura

```
criteria_guard.py            ferramenta (parser, prompt, chamada à IA, verificador, relatório, CLI)
evaluate.py                  compara a saída com o gabarito (antes e depois do verificador)
examples/story.md            história de usuário com 5 critérios
examples/pr_01.diff          PR incompleto (falta CA4; CA2 e CA5 sem teste)
examples/pr_02.diff          PR completo, com testes para todos os critérios
examples/mock_responses/     respostas simuladas da IA (escritas à mão, NÃO são saídas reais)
examples/gabarito.json       julgamento humano de cada critério
tests/                       testes automatizados do código determinístico
.github/workflows/           integração com GitHub Actions (planejada, não testada)
```

## O que está implementado e o que é só planejado

- **Implementado e testado:** parser, verificador de evidências, métricas, relatório, CLI, `evaluate.py`, 14 testes.
- **Implementado, depende de chave de API:** chamada real à IA (`call_anthropic`, `--live`).
- **Planejado (não testado):** workflow do GitHub Actions que comenta o relatório no PR; ligação automática
  PR ↔ issue; suporte a outros provedores de LLM.

## Limitações

- O verificador prova que a evidência **existe** no diff, não que ela **implementa** o critério.
- O julgamento semântico continua sendo da IA e pode errar; a decisão final é humana.
- O diff e a descrição do PR são entradas não confiáveis (risco de *prompt injection*). O prompt os trata como
  dados e o verificador limita o estrago, mas isso não elimina o risco.
- Diffs acima de 60.000 caracteres são truncados. Só analisa linhas adicionadas, não o código já existente.
- A avaliação usa poucos cenários, todos sobre o mesmo domínio; os números não generalizam.
