# ARGUS USV — ensaios de 23 e 26 de dezembro de 2026

Análise dos ensaios do *unmanned surface vehicle* com firmware **`ArduRover V4.7.3 (d9c5097c)`**
sobre ChibiOS em Pixhawk 6C, *skid-steer* (`SERVO1_FUNCTION=73` / `SERVO3_FUNCTION=74`,
`MOT_THR_MAX=50 %`, `CRUISE_SPEED=0.18 m/s`). Cinco corridas, dois dias, uma só cadeia de
ferramentas: o `.BIN` do autopiloto → cache CSV → métricas em JSON → figuras → notebook → relatório.

O documento que sintetiza a campanha é [`reports/2026-12-29_USV_campaign_synthesis.md`](reports/2026-12-29_USV_campaign_synthesis.md):
o que fica estabelecido, o que foi retirado e o que falta medir.

---

## 1. Estrutura

Uma **identidade por corrida** — `run_id = <data>_<hora UTC do arming>`, ex. `2026-12-26_1637` — e
cinco pastas indexadas por ela. Não há prefixos `fig1_`, `3wp_`, `17h02_` a repetir a mesma informação
em sítios diferentes: o nome da pasta já diz de que voo se trata.

```
argus_v1/
├── README.md · Makefile · pyproject.toml · uv.lock · requirements.lock.txt · .python-version
│
├── data/
│   ├── README.md                    proveniência: sha256, tamanhos, janelas horárias
│   ├── raw/2026-12-23/              pixhawk_6c_00000073.BIN + 5 × .tlog      (170 MB, versionado)
│   ├── raw/2026-12-26/              pixhawk_6c_00000074.BIN + 1 × .tlog      (227 MB, versionado)
│   └── cache/2026-12-23, 2026-12-26 um CSV por tipo de mensagem              (141 MB, gitignored)
│
├── analysis/
│   ├── paths.py                     todos os caminhos, resolvidos a partir deste ficheiro
│   ├── usvlib.py                    âncoras UTC, geometria, cache e TODAS as métricas
│   ├── plotutil.py                  o único sítio que escreve PNG
│   ├── metrics.py                   CLI: --list | --run <id> | --all
│   ├── check.py                     validador: links, tabelas, cobertura de run_id
│   ├── runs/<run_id>.py             o que é específico do voo: timeline, plano, chaves, figuras
│   ├── builders/build_<run_id>.py   gera E executa notebooks/<run_id>.ipynb
│   ├── builders/nbk.py              o plumbing comum: ids estáveis, kernel, sem timings
│   └── _archive/                    três scripts de uso único, já cumpridos
│
├── metrics/<run_id>.json            os números que os relatórios citam
├── figures/<run_id>/1..n_*.png      as figuras que os relatórios embebem
├── notebooks/<run_id>.ipynb         a narrativa executável (outputs incluídos)
├── reports/<run_id>_USV_<nome>.md   o documento que uma pessoa lê
└── templates/                       report.md · notebook.ipynb
```

## 2. As cinco corridas

| `run_id` | Ensaio | Relatório | Notebook |
|---|---|---|---|
| `2026-12-23_1650` | 1 waypoint (try-out) | [`2026-12-23_1650_USV_tryout_report.md`](reports/2026-12-23_1650_USV_tryout_report.md) | [`2026-12-23_1650.ipynb`](notebooks/2026-12-23_1650.ipynb) |
| `2026-12-23_1654` | 3 waypoints | [`2026-12-23_1654_USV_3waypoint_report.md`](reports/2026-12-23_1654_USV_3waypoint_report.md) | [`2026-12-23_1654.ipynb`](notebooks/2026-12-23_1654.ipynb) |
| `2026-12-26_1637` | 4 waypoints | [`2026-12-26_1637_USV_4waypoint_report.md`](reports/2026-12-26_1637_USV_4waypoint_report.md) | [`2026-12-26_1637.ipynb`](notebooks/2026-12-26_1637.ipynb) |
| `2026-12-26_1702` | missão *survey* (camera-trigger) | [`2026-12-26_1702_USV_survey_report.md`](reports/2026-12-26_1702_USV_survey_report.md) | [`2026-12-26_1702.ipynb`](notebooks/2026-12-26_1702.ipynb) |
| `2026-12-26_1714` | 4 waypoints + **SmartRTL** (duas partes) | [`2026-12-26_1714_USV_smartrtl_report.md`](reports/2026-12-26_1714_USV_smartrtl_report.md) | [`2026-12-26_1714.ipynb`](notebooks/2026-12-26_1714.ipynb) |

Cada relatório abre com a ligação ao seu notebook e cada notebook fecha com a ligação ao relatório;
os links são relativos (`../reports/…`, `../notebooks/…`), por isso funcionam no GitHub, no editor e
localmente. Os notebooks são **gerados** por `analysis/builders/` — editá-los à mão perde-se na
próxima construção.

## 3. Arranque rápido

```bash
cd argus_v1
uv sync --frozen        # .venv exatamente como o uv.lock diz

make                    # métricas → figuras → notebooks das 5 corridas
make check              # links, tabelas markdown e cobertura de run_id
```

Alvos individuais:

```bash
make metrics RUN=2026-12-26_1637   # um JSON + as figuras dessa corrida
make notebooks                     # reconstrói e re-executa os 5 notebooks
make clean                         # apaga data/cache (regenera-se do .BIN em ~30 s)
```

Os comandos crus por baixo do `make` estão em [`docs/methodology.md`](docs/methodology.md) §8.

## 4. Regras que o repositório segue

- **Uma métrica, uma definição.** `analysis/usvlib.py` é a única implementação de `cte`, `path_len`,
  `pwm`, `battery`, `gnss`, `vibe`, `drift_windows`, `harmonic_fit`, `legs_table`. Antes havia três a
  quatro cópias verbatim, e foram elas a origem das divergências numéricas corrigidas em 2026-12-29.
- **Sem dependência do `cwd`.** Todos os caminhos vêm de `analysis/paths.py`, que os resolve a partir
  da sua própria localização. Qualquer comando corre da raiz e de qualquer outra pasta.
- **Saídas byte-estáveis.** `make metrics` duas vezes dá JSON idêntico; o refactor de 2026-12-29 foi
  aceite com **1 026 chaves, 0 divergências** contra a versão anterior. `make notebooks` idem: os
  *ids* das células são um hash do texto (não aleatórios) e os *timings* do nbclient são removidos,
  por isso reconstruir não suja o `git status`.
- **A cache é descartável.** `make clean && make metrics` reconstrói `data/cache/` a partir dos `.BIN`
  em ~30 s (`usvlib.load` chama `build_cache` sozinho quando o CSV falta).
- **Dados brutos versionados, derivados não.** `data/raw/` está no git (é imutável e é a prova);
  `data/cache/` é regenerável e está no `.gitignore`.

## 5. Documentação

| Onde | O quê |
|---|---|
| [`docs/environment.md`](docs/environment.md) | `uv`, ambientes, kernels, formas de correr os notebooks, problemas comuns |
| [`docs/methodology.md`](docs/methodology.md) | o que cada notebook calcula e porquê, cache de mensagens, resultados de referência |
| [`data/README.md`](data/README.md) | proveniência dos `.BIN`/`.tlog` (sha256, janelas, como recomputar a cache) |
| [`reports/2026-12-29_USV_campaign_synthesis.md`](reports/2026-12-29_USV_campaign_synthesis.md) | a síntese da campanha e a lista de ações abertas |
