# Roteiro do vídeo (≈ 6–8 min)

Meta: cobrir as 5 etapas do enunciado. Mostre a tela e deixe claro o que é IA e o que é código determinístico.

| Tempo | Etapa | O que mostrar / dizer |
|---|---|---|
| 0:00–1:00 | 1. Problema | PRs aprovados sem conferir critérios de aceitação. Quem sofre: revisores e times ágeis. Consequência: defeitos de requisito descobertos tarde. |
| 1:00–2:00 | 2. Ferramenta | Objetivo, público (revisores/devs), entrada (história + critérios + diff), saída (relatório, métricas, testes sugeridos). Mostre o diagrama do README. |
| 2:00–3:30 | 3. Conteúdos | **Engenharia de Requisitos:** critérios de aceitação verificáveis; a IA também aponta critérios ambíguos (CA4, CA5). **Testes:** rastreia critério → teste e sugere casos de fronteira/equivalência. **DevOps/CI:** roda a cada PR como etapa do pipeline e pode barrar com `--gate` (workflow planejado). **Qualidade/Métricas:** cobertura de critérios e proporção com teste. Para cada um, explique COMO ele molda a ferramenta, não só o nome. |
| 3:30–5:30 | 4. Demo | Rode `pr_01` (mock) e depois `pr_01_alucinacao`. Mostre o prompt (`SYSTEM_PROMPT`), o trecho em que a IA entra (`call_anthropic`) e o verificador. **Se tiver chave de API, rode ao vivo com `--live`/`--out`** e diga isso explicitamente. |
| 5:30–7:00 | 5. Avaliação | `python evaluate.py` (e `--live` se possível): comparação com o gabarito, antes/depois do verificador. Discuta benefícios, falsos positivos, prompt injection, truncamento e por que a validação humana é obrigatória. |
| 7:00–7:30 | Planejado | Diga claramente: workflow do Actions não testado; PR↔issue e outros provedores são trabalho futuro. |

Dica: se rodar com a IA real, anote os erros que ela cometer. Eles rendem a melhor parte da avaliação crítica.
