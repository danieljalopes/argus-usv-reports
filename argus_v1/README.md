# ARGUS USV — Análise de logs dos ensaios de 23 e 26 dez 2026

Repositório de análise dos ensaios **USV com firmware `ArduRover V4.7.3 (d9c5097c)`**:

| Sessão | Corridas | Relatório |
|---|---|---|
| **23 dez 2026** | 16:50 (1 waypoint) · 16:54 (3 waypoints) | `reports/2026-12-23_1650_USV_tryout_report.md` · `reports/2026-12-23_1654_USV_3waypoint_report.md` |
| **26 dez 2026** | 16:37 (4 waypoints) · 17:02 (missão *survey* com camera-trigger) · 17:15 (4 waypoints + **SmartRTL**) | `reports/2026-12-26_1637_USV_4waypoint_report.md` · `reports/2026-12-26_1702_USV_survey_report.md` · `reports/2026-12-26_1714_USV_smartrtl_report.md` |

Contém os **relatórios de field test**, os **notebooks de análise** já executados, as **figuras** e os
**scripts reprodutíveis** que os geram, tudo em ambiente `uv`.

---

## 1. Estrutura

```
argus_v1/
├── README.md                                   ← este ficheiro
├── pyproject.toml / uv.lock / requirements.lock.txt / .python-version
│                                             ← ambiente Python fixado (ver §4b)
├── usv_log_analysis_2026-12-23_1650.ipynb      ← notebook do ensaio de 23 dez (34 células, executado)
├── usv_log_analysis_2026-12-23_1654.ipynb      ← notebook da missão de 3 WPs de 23 dez 16:54 (37 células, executado)
├── usv_log_analysis_2026-12-26_1637.ipynb      ← notebook da missão de 4 WPs de 26 dez 16:37 (41 células, executado)
├── usv_log_analysis_2026-12-26_1702.ipynb      ← notebook da missão *survey* de 26 dez 17:02 (41 células, executado)
├── usv_log_analysis_2026-12-26_1714.ipynb      ← notebook das 2 partes de 26 dez 17:14 (4 WPs + SmartRTL, 41 células, executado)
├── usv_log_analysis_template.ipynb             ← template genérico, com notas "what/why" por secção
├── usv_field_test_report_template.md           ← template do relatório
├── reports/
│   ├── 2026-12-23_1650_USV_tryout_report.md    ← RELATÓRIO final (1 WP, 16:50)
│   ├── 2026-12-23_1654_USV_3waypoint_report.md ← RELATÓRIO final (3 WPs, 16:54)
│   ├── 2026-12-26_1637_USV_4waypoint_report.md ← RELATÓRIO (4 WPs, 16:37)
│   ├── 2026-12-26_1702_USV_survey_report.md   ← RELATÓRIO (survey 17:02 — camera-trigger, sem imagens)
│   ├── 2026-12-26_1714_USV_smartrtl_report.md ← RELATÓRIO (17:15 — 4 WPs + SmartRTL, duas partes)
│   └── 2026-12-29_USV_campaign_synthesis.md  ← SÍNTESE dos 5 relatórios (o que a campanha estabelece)
├── figures/
│   ├── fig1_trajectory.png                     ← trajetória (sessão + run)
│   ├── fig2_xtrack.png                         ← range ao WP + cross-track error
│   ├── fig3_heading_speed.png                  ← heading, LOS, velocidades
│   ├── fig4_actuators.png                      ← PWM dos thrusters + diferencial
│   ├── fig5_power_gnss.png                     ← potência + qualidade GNSS
│   ├── 3wp_1..3wp_5.png                        ← o mesmo para a corrida de 3 WPs (23 dez 16:54)
│   ├── 4wp_1..4wp_6.png                        ← 26 dez 16:37 (o 4wp_6 é a análise de corrente)
│   ├── 17h02_1..17h02_5.png                    ← 26 dez 17:02 (trajetória, geometria, guiamento, potência, saúde)
│   └── 17h14_1..17h14_5.png                    ← 26 dez 17:15 (trajetória 2 partes, retrace SmartRTL, guiamento, potência, saúde)
├── analysis/
│   ├── 03_extract_sess.py                      ← parse do .BIN → CSV cache
│   ├── 05_run_metrics.py                        ← métricas + 5 figuras
│   ├── 06_metrics_3wp.py                        ← métricas + 5 figuras da corrida de 3 WPs
│   ├── 07_metrics_4wp.py                        ← métricas + 6 figuras da corrida de 4 WPs (26 dez)
│   ├── 08_metrics_17h02.py                      ← métricas + 5 figuras da missão survey (26 dez 17:02)
│   ├── 09_metrics_smartrtl.py                   ← métricas + 5 figuras da missão 4 WPs + SmartRTL (26 dez 17:15)
│   ├── build_notebook.py                        ← gera e executa o notebook de 23 dez (16:50)
│   ├── build_notebook_3wp.py                    ← gera e executa o notebook de 23 dez 16:54 (3 WPs)
│   ├── build_notebook_4wp.py                    ← gera e executa o notebook de 26 dez 16:37 (4 WPs)
│   ├── build_notebook_17h02.py                  ← gera e executa o notebook de 26 dez 17:02
│   ├── build_notebook_17h14.py                  ← gera e executa o notebook de 26 dez 17:14 (2 partes)
│   ├── metrics_1650.json / metrics_3wp.json / metrics_4wp.json / metrics_17h02.json / metrics_smartrtl.json
│   ├── cache_23dec/*.csv                        ← cache do .BIN de 23 dez
│   └── cache_26dec/*.csv                        ← cache do .BIN de 26 dez
├── 23_december_2026/
│   ├── pixhawk_6c_00000073.BIN                 ← DataFlash (140 MB, 53.9 min, 3.26 M msgs)
│   └── qgc_2026-12-23 16-*.tlog                ← 5 telemetrias QGC (nome = hora de FIM)
└── 26_december_2026/
    ├── pixhawk_6c_00000074.BIN                 ← DataFlash (207 MB, 58.6 min)
    └── qgc_2026-12-26 17-26-02.tlog            ← telemetria QGC (nome = hora de FIM)
```

### Relatórios ↔ notebooks (ligações bidirecionais)

Cada **relatório** aponta para o notebook que produz os seus números em dois sítios: a linha
**Analysis notebook:** no bloco de fontes do cabeçalho e a linha **Analysis notebook** na tabela
do §1. Cada **notebook** devolve a ligação também em dois sítios: a linha **Report** da tabela do
cabeçalho e a última célula (*hand-off to the report*). Todos os links são **relativos**
(`../usv_log_analysis_*.ipynb` a partir de `reports/`), por isso funcionam no GitHub, no editor e
localmente.

> ⚠️ Os links dos notebooks são gerados **pelos scripts** `analysis/build_notebook*.py`. Editar o
> `.ipynb` à mão funciona até à próxima reconstrução — a alteração tem de ser feita no gerador.

| Relatório | Notebook | Cobertura |
|---|---|---|
| `2026-12-23_1650_USV_tryout_report.md` — 1 WP | `usv_log_analysis_2026-12-23_1650.ipynb` | **dedicado**, 34 células, 5 figuras |
| `2026-12-23_1654_USV_3waypoint_report.md` — 3 WPs | `usv_log_analysis_2026-12-23_1654.ipynb` | **dedicado**, 37 células, 5 figuras |
| `2026-12-26_1637_USV_4waypoint_report.md` — 4 WPs | `usv_log_analysis_2026-12-26_1637.ipynb` | **dedicado**, 41 células, 6 figuras |
| `2026-12-26_1702_USV_survey_report.md` — survey | `usv_log_analysis_2026-12-26_1702.ipynb` | **dedicado**, 41 células, 5 figuras |
| `2026-12-26_1714_USV_smartrtl_report.md` — 4 WPs + SmartRTL | `usv_log_analysis_2026-12-26_1714.ipynb` | **dedicado**, 41 células, 5 figuras, partes A + B |

O `usv_log_analysis_template.ipynb` **não tem relatório** (é o template genérico) e di-lo no
cabeçalho; o mesmo para `usv_field_test_report_template.md`, que traz a linha **Analysis notebook**
vazia para os relatórios novos já nascerem ligados.

O documento de fecho da campanha é `reports/2026-12-29_USV_campaign_synthesis.md`
(`USV-20261229-SYN`): lê os cinco relatórios em conjunto, consolida 32 achados em 18 problemas
distintos, ordena as cinco listas de acções numa só e diz o que a campanha pode e não pode afirmar.

---

## 2. Requisitos

- [`uv`](https://docs.astral.sh/uv/) (testado com **0.14.0**)
- Python ≥ 3.12 (o `uv` descarrega-o sozinho se não existir)
- ~600 MB de disco para `.venv` + ~140 MB por `.BIN`
- O `.BIN` da sessão tem de estar em `23_december_2026/pixhawk_6c_00000073.BIN`

Dependências (já em `pyproject.toml`): `pymavlink`, `numpy`, `pandas`, `matplotlib`, `jupyter`
(o `jupyter` traz `jupyterlab`, `nbconvert`, `nbclient` e `ipykernel`).

---

## 3. Arranque rápido

```bash
cd argus_v1

uv sync --frozen                           # reconstrói .venv exatamente a partir do uv.lock
uv run jupyter lab                         # abrir e correr o notebook no browser
```

No JupyterLab abre `usv_log_analysis_2026-12-23_1650.ipynb` (ensaio de 1 waypoint),
`usv_log_analysis_2026-12-26_1702.ipynb` (missão *survey*) ou
`usv_log_analysis_2026-12-26_1714.ipynb` (4 WPs + SmartRTL), escolhe o kernel
**"Python 3 (argus_v1 .venv)"** no canto superior direito e faz *Run All*.
Esse kernel está registado **dentro** do `.venv` (`--sys-prefix`), por isso resolve sempre para o
ambiente do projeto; o kernel `usv-uv` é equivalente mas vive no perfil do utilizador.
Sem interação (headless), uma linha:

```bash
uv run jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.timeout=1800 \
  usv_log_analysis_2026-12-23_1650.ipynb
```

> ⚠️ **O `cwd` tem de ser `argus_v1/`.** O notebook usa caminhos relativos
> (`23_december_2026/…`, `analysis/cache_23dec`). Correndo a partir de outra pasta,
> o `pymavlink` falha com `FileNotFoundError: 23_december_2026/pixhawk_6c_00000073.BIN`.

---

## 4. Criar o ambiente do zero

Se não existir `pyproject.toml` / `uv.lock` (ex.: clone novo sem lockfile):

```bash
cd argus_v1

# a) projeto mínimo (só pyproject.toml, sem ficheiros de exemplo)
uv init --bare --python 3.12 --name usv-log-analysis .

# b) dependências
uv add pymavlink numpy pandas matplotlib jupyter

# c) registar o kernel DENTRO do .venv (resolve sempre para este ambiente)
uv run python -m ipykernel install --sys-prefix --name python3 \
    --display-name "Python 3 (argus_v1 .venv)"
```

Ambiente validado: **Python 3.12.12 · numpy 2.6.0 · pandas 3.1.2 · matplotlib 3.11.2 · pymavlink 2.4.50**.

Noutra máquina, com `pyproject.toml` + `uv.lock` versionados, basta `uv sync --frozen` (reproduz
exatamente as mesmas versões) + o registo do kernel — procedimento completo e verificação em **§4b**.

---

## 4b. Reconstruir o ambiente (reprodução exata)

O ambiente está **fixado por ficheiros versionados**. Noutra máquina, ou depois de apagar o
`.venv`, o ambiente reconstrói-se sem adivinhar versões:

| Ficheiro | Papel |
|---|---|
| `.python-version` | pin do interpretador (`3.12`) — o `uv` descarrega-o sozinho se faltar |
| `pyproject.toml` | dependências de topo (sem versões) |
| `uv.lock` | **resolução exata** de todas as 112 dependências transitivas |
| `requirements.lock.txt` | a mesma resolução em formato `pip`, para quem não tem `uv` |

```bash
cd argus_v1

uv sync --frozen          # reconstrói .venv exatamente a partir do uv.lock (≈ 30–60 s com cache)
uv run python -m ipykernel install --sys-prefix --name python3 \
    --display-name "Python 3 (argus_v1 .venv)"        # kernel que resolve SEMPRE para este .venv
```

Notas de execução:

- **`--frozen`** = não re-resolve nada; falha em vez de instalar versões diferentes. Usa `uv sync`
  (sem `--frozen`) apenas se quiseres atualizar deliberadamente.
- **Offline**: `uv sync --frozen --offline` (usa só a cache local, `~/.cache/uv`).
- **Sem `uv`**: `python3.12 -m venv .venv && .venv/bin/pip install -r requirements.lock.txt`.
- **Regenerar o lock** depois de mudar dependências: `uv lock` → `uv export --frozen --no-hashes
  --no-dev -o requirements.lock.txt`.
- `.venv/` está no `.gitignore` e **nunca** deve ser versionado — o lock é a fonte de verdade.

### Verificação (checklist de 3 comandos)

```bash
uv run python -c "import sys,numpy,pandas,matplotlib,pymavlink;print(sys.executable,numpy.__version__,pandas.__version__)"
# esperado: .../argus_v1/.venv/bin/python  2.6.0  3.1.2

uv run python analysis/06_metrics_3wp.py   # relatório 3 WPs: metrics_3wp.json + figures/3wp_1..5.png
uv run python analysis/07_metrics_4wp.py   # relatório 4 WPs: metrics_4wp.json + figures/4wp_1..6.png
uv run python analysis/build_notebook.py     # imprime: kernel python3 -> .../argus_v1/.venv/bin/python
cd analysis && uv run python 05_run_metrics.py && cd ..   # regenera as 5 figuras + metrics_1650.json
```

Se a linha `kernel python3 -> …` terminar em `.venv/bin/python`, o kernel está a resolver para o
ambiente do projeto. O `build_notebook.py` **verifica-o com um `assert`** e aborta se o kernel
apontar para outro interpretador.

### Se o `.venv` ficar inconsistente

Sintoma típico: `Error executing Jupyter command 'nbconvert': [Errno 2] No such file or directory`
logo a seguir a **mover/renomear a pasta do projeto** — os *shebangs* em `.venv/bin/*` guardam
caminhos absolutos. Correção:

```bash
rm -rf .venv && uv sync --frozen
uv run python -m ipykernel install --sys-prefix --name python3      # re-regista o kernel
uv run python -m ipykernel install --user    --name usv-uv          # (opcional) kernel "Python (USV uv)"
```

Se o `rm -rf .venv` falhar com `Directory not empty` num mount FUSE (`/mnt/shared`), há um **kernel
Jupyter órfão** a segurar os `.so` (ficheiros `.fuse_hidden*`):

```bash
ps -eo pid,cmd | grep -i ipykernel      # mata PIDs que apontem para o caminho antigo
mv .venv .venv.broken && uv sync --frozen && rm -rf .venv.broken
```

## 5. Formas de correr o notebook

### A. JupyterLab (interativo — recomendado)

```bash
cd argus_v1
uv run jupyter lab
```
Kernel: **"Python (USV uv)"**. O notebook está marcado como `python3` (portável), por isso a
primeira vez tens de trocar de kernel à mão.

### B. VS Code / Cursor

Abrir a pasta `argus_v1` — a extensão Jupyter deteta o `.venv` e propõe
`.venv/bin/python` como kernel. Não é preciso `uv run`.

### C. Headless, regravando o próprio notebook

```bash
cd argus_v1
uv run jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.timeout=1800 \
  usv_log_analysis_2026-12-23_1650.ipynb
```

Para uma cópia (sem tocar no original):

```bash
uv run jupyter nbconvert --to notebook --execute \
  --output usv_log_analysis_2026-12-23_1650_recheck.ipynb \
  usv_log_analysis_2026-12-23_1650.ipynb
```

### D. Exportar para HTML (anexo do relatório)

```bash
uv run jupyter nbconvert --to html usv_log_analysis_2026-12-23_1650.ipynb
```

**Tempo esperado:** ~15 s com cache presente; **2–3 min** se a cache for apagada
(re-parse de 140 MB / 3.26 M mensagens).

---

## 6. Cache de mensagens (`analysis/cache_23dec/`)

O notebook e os scripts leem CSVs, não o `.BIN`. Se `analysis/cache_23dec/NTUN.csv` existir,
o parse é saltado e tudo corre em segundos.

| Ação | Comando |
|---|---|
| Re-parse completo do `.BIN` | `rm -rf analysis/cache_23dec` (ou `cache_26dec`) e voltar a correr o notebook |
| Re-parse explícito (script) | `cd analysis && uv run python 03_extract_sess.py ../23_december_2026/pixhawk_6c_00000073.BIN cache_23dec` |

Tipos extraídos: `POS, GPS, ATT, BAT, RCOU, RCIN, NTUN, THR, MODE, MSG, VIBE, ERR, PIDS, CMD, ORGN, POWR, PARM`.

Para acrescentar um tipo: adicionar à lista `LIGHT` em `analysis/03_extract_sess.py` **e** à lista
`MSGS` na célula 2 do notebook (e/ou em `analysis/build_notebook.py`), depois apagar a cache.

---

## 7. O que o notebook calcula

Cada secção tem **dois** blocos de texto:

- **antes do código** — *What is studied and why*, já preenchido com os números deste ensaio: o que
  se mede, que modo de falha expõe e o que o valor obtido significa;
- **depois do código** — *Reading this output / plot / numbers*: limiares de decisão, o que é
  saudável vs. suspeito, e o que transitar para o relatório. O template genérico tem os mesmos dois
  blocos, com valores de referência do fallback sintético (120 s, 248.6 m, yaw RMS 4.15°, CTE RMS
  0.42 m, 16.52→15.40 V, 5.53 Wh, 17 sats).

A tabela abaixo é o índice dessas secções.

| Secção | Conteúdo |
|---|---|
| 0 | Setup, caminhos, **âncora temporal absoluta**, definição do run (`T_ARM`, `T_AUTO`, `T_ARRIVE`, `T_DISARM`) |
| 1 | Parse do `.BIN` (ou leitura da cache) + conversão `TimeUS` → UTC |
| 2 | Transições de modo, eventos `MSG`, mission items |
| 3 | Trajetória em ENU local (OffbN/OffbE do `POS`), vista de sessão e vista do run |
| 4 | **Cross-track error** (`NTUN.XTrack`), **heading error** vs. bearing-to-waypoint (`NTUN.WpBrg`), yaw rate |
| 5 | Velocidade comandada (`NTUN`/`THR`) vs. EKF vs. GPS; PWM dos thrusters (`RCOU` C1/C3), diferencial e autoridade |
| 6 | Bateria/energia (`BAT`), GNSS (`GPS`: NSats, HDop, Status) |
| 7 | Tabela-resumo para o relatório + deriva livre em 5 janelas sem potência (limite da corrente ambiente) |

### Constantes de fase (célula 2)

São as janelas do run, em segundos desde o primeiro `TimeUS` (base `TimeUS = 40 047 366`):

```python
T_ARM    = 2441.560   # 16:50:01.2  armed  (início do run)
T_AUTO   = 2455.100   # 16:50:14.7  AUTO + "Mission: 1 WP"
T_ARRIVE = 2532.320   # 16:51:31.9  "Reached waypoint #1"
T_DISARM = 2552.321   # 16:51:51.9  disarmed (fim do run)
```

Para analisar outro bloco da mesma sessão (ex.: o run de 3 WPs, 16:54:44 → 16:58:14), basta
editar estas quatro linhas — ou usar `M2 = (2724.770, 2935.150)` já presente no notebook. Desde
2026-12-29 o bloco de 16:54 tem o **seu próprio notebook** (`usv_log_analysis_2026-12-23_1654.ipynb`,
gerado por `analysis/build_notebook_3wp.py`, constantes `2704.78 / 2724.82 / 2793.66 / 2846.26 /
2935.20`) — o `M2` do notebook de 16:50 fica como atalho, não como substituto.

### O notebook da missão de 3 WPs (23 dez 16:54) e o de 4 WPs (26 dez 16:37)

`usv_log_analysis_2026-12-23_1654.ipynb` e `usv_log_analysis_2026-12-26_1637.ipynb` são gerados por
`analysis/build_notebook_3wp.py` e `analysis/build_notebook_4wp.py` e fecham os dois blocos que, até
2026-12-29, só tinham métricas (`06_metrics_3wp.py` / `07_metrics_4wp.py`). Seguem a mesma estrutura
das restantes (§0 setup → §8/§9 resumo) e acrescentam duas coisas que os relatórios não tinham:

- a **medição da aceitação de waypoint** (`WpDist` antes do salto de índice): as pernas terminam a
  **0,02–0,21 m** do waypoint e **não** aos 3 m de `WP_RADIUS` — o que corrige o achado **B7** do
  relatório de 16:54 e explica o rácio de caminho como *overshoot + regresso ao ponto*;
- a **separação entre CTE de perna inteira e CTE de cruzeiro** (janela central de 40 %): 0,05–0,12 m
  em cruzeiro contra 0,17–0,24 m na perna — o que mostra que o CTE é uma métrica de **curva** e que
  as corridas não devem ser ordenadas por ela.

### O notebook da missão *survey* (26 dez 17:02)

`usv_log_analysis_2026-12-26_1702.ipynb` é gerado por `analysis/build_notebook_17h02.py` e segue a
mesma estrutura (bloco *what/why* → código → bloco *reading*), mas é específico desta missão: **9
itens de missão, quatro pernas, dois comandos `DO_SET_CAM_TRIGG_DIST`**. Diferenças face ao de 23 dez:

- **não há arming próprio** — o veículo já estava armado desde 16:37:30, logo o run começa no
  *engage* do `AUTO`;
- a janela é `RUN0..RUN1` = bloco `AUTO` completo (inclui o item `RTL`) e `MOT0..MOT1` = só as quatro
  pernas, para não inflacionar metros nem energia por metro;
- a **§4 audita o payload** (`CAM1_TYPE`, tabela `FMT`, contagem de mensagens `CAM`/`TRIG` e geometria
  da janela de trigger) — é a secção que decide se a missão produziu ou não imagens;

```python
T_AUTO   = 2172.0                                    # 17:02:35.2  AUTO, item 1
T_WP2, T_WP3, T_WP5, T_WP7 = 2318.2, 2384.7, 2430.1, 2490.6   # itens 2, 3, 5, 7
T_DONE   = 2575.2                                    # 17:09:18.5  Mission Complete
T_DISARM = 2850.4                                    # 17:13:53.7  disarmed
```

| Secção | Conteúdo |
|---|---|
| 0 | Setup, âncora temporal de 26 dez, definição do run |
| 1 | Parse do `.BIN` de 26 dez (cache `analysis/cache_26dec/`) e contagens por tipo |
| 2 | Plano de missão (`CMD`, os 9 itens), transições de modo e `MSG` |
| 3 | Trajetória ENU + tabela **path/net por perna** (1.34 / 1.31 / 1.26 / 1.27) |
| 4 | **Auditoria do payload** (D1–D3): backend de câmara, tabela `FMT`, geometria do trigger |
| 5 | **Referência de atitude (C8)**: offset constante de roll/pitch e o erro de rumo `atan(tan I·sin φ)` |
| 6 | Cross-track, rumo vs. course (`GPS.GCrs`), velocidade e tabela por perna (D4/C1) |
| 7 | Thrusters, potência, GNSS, vibração (C2, C3) |
| 8 | Corrente ambiente a partir das 5 janelas de deriva livre |
| 9 | Tabela-resumo para o relatório (inclui a linha `Images captured`) |

### O notebook das duas partes (26 dez 17:14 — 4 WPs + SmartRTL)

`usv_log_analysis_2026-12-26_1714.ipynb` é gerado por `analysis/build_notebook_17h14.py` e é o primeiro
com **duas partes no mesmo arming**: uma missão de quatro `NAV_WAYPOINT` (**parte A**) seguida de um
**`SMART_RTL`** pedido pela GCS 10.0 s depois do `Mission Complete` (**parte B**). Diferenças face ao
de 17:02:

- **o plano não tem item de retorno** — os 5 itens carregados são todos `NAV_WAYPOINT` (`MIS_TOTAL = 4`),
  logo a parte B existe só porque um operador mudou de modo (é o achado E4);
- **há arming próprio** (17:14:47.0), pelo que o bloco alimentado começa no arming e não no `AUTO`;
- **três janelas**: `A0..A1` (parte A, 198.5 s), `B0..B1` (parte B, 221.4 s) e `RUN0..RUN1`
  (arming → radio failsafe, 564.2 s);
- a **§5 mede o retrace** perna-a-perna contra o *outbound* (curva-com-curva): 0.29 m de média,
  1.83 m de máximo — o melhor resultado da campanha e um teste fechado de toda a stack;
- a **§7 fecha o C3** (0.170/0.174 Ω a partir do troço manual a plena potência) e transforma o C2 numa
  lei (8.05 µs/%, R² 0.99996 sobre 8 pernas);
- a **§6 corrige** uma leitura anterior: a cauda pós-failsafe **não** é o casco a responder à água — a
  atitude dá **degraus** (patamares com σ ≈ 0.02°), ou seja o Pixhawk foi manuseado.

```python
T_ARM    = 2903.76                                   # 17:14:47.0  Throttle armed
T_AUTO   = 2930.74                                   # 17:15:14.0  AUTO  -> parte A
T_WP1, T_WP2, T_WP3, T_WP4 = 2988.42, 3031.78, 3082.68, 3129.28
T_SRTL   = 3139.30                                   # 17:18:42.6  SMART_RTL -> parte B
T_DEST   = 3360.66                                   # 17:22:23.9  Reached destination
T_MAN2   = 3421.98                                   # 17:23:25.3  handover manual
T_HOLD   = 3467.96                                   # 17:24:11.3  radio failsafe
```

| Secção | Conteúdo |
|---|---|
| 0 | Setup, âncora temporal, as treze marcas de fase do bloco #3 |
| 1 | Parse do `.BIN` (cache `analysis/cache_26dec/`) e contagens por tipo |
| 2 | Plano (5 itens, todos `NAV_WAYPOINT`), transições de modo e `MSG` (E4, C7) |
| 3 | Trajetória das duas partes, geometria e o fecho de 17.56 m |
| 4 | Parte A: CTE, rumo, velocidade, tabela por perna (E1, E5) |
| 5 | Parte B: memória de caminho, fidelidade do retrace (0.29 m) e terminação (0.33 m) |
| 6 | Referência de atitude (C8) nas duas partes e o canal de rumo (C1), com a correção da cauda |
| 7 | Thrusters, potência, GNSS: **C3 fechado**, **C2 como lei**, `MOT_THR_MAX` (E2) |
| 8 | Cauda: handover manual, radio failsafe e a ausência de disarm (C4/C6, E3) |
| 9 | Tabela-resumo para o relatório |

### Âncora temporal absoluta

O `TimeUS` é **relativo ao boot**, não ao dia. A conversão usada é um ajuste por mínimos quadrados
dos campos `GWk`/`GMS` das mensagens `GPS` contra `t`:

```
23 dez:  UTC = 2026-12-23 00:00:00 + (1.000023 · t + 58159.627) s      (resíduo σ = 13 ms)
26 dez:  UTC = 2026-12-26 00:00:00 + (1.0000211 · t + 59183.221) s     (resíduo σ = 14 ms)
```

O ajuste é feito **por log** (o offset depende da hora de boot); as constantes de cada sessão estão
no cabeçalho do respectivo script (`05_/06_/07_metrics_*.py`) e no Apêndice A do relatório.

Não há offsets manuais em lado nenhum — é por isso que os horários do notebook e do relatório
coincidem com os `MSG` do firmware.

---

## 8. Scripts reprodutíveis (`analysis/`)

```bash
cd argus_v1

# 1) métricas + as 5 figuras  (escreve analysis/metrics_1650.json e figures/*.png)
cd analysis && uv run python 05_run_metrics.py && cd ..

# 1b) corridas de 3 e 4 waypoints (23 dez 16:54 / 26 dez 16:37)
cd analysis && uv run python 06_metrics_3wp.py && uv run python 07_metrics_4wp.py && cd ..

# 1c) missão survey de 26 dez 17:02 (escreve analysis/metrics_17h02.json e figures/17h02_*.png)
cd analysis && uv run python 08_metrics_17h02.py && cd ..

# 1d) missão 4 WPs + SmartRTL de 26 dez 17:15 (metrics_smartrtl.json e figures/17h14_*.png)
cd analysis && uv run python 09_metrics_smartrtl.py && cd ..

# 2) regenerar E executar os notebooks
uv run python analysis/build_notebook.py          # -> usv_log_analysis_2026-12-23_1650.ipynb
uv run python analysis/build_notebook_3wp.py      # -> usv_log_analysis_2026-12-23_1654.ipynb
uv run python analysis/build_notebook_4wp.py      # -> usv_log_analysis_2026-12-26_1637.ipynb
uv run python analysis/build_notebook_17h02.py    # -> usv_log_analysis_2026-12-26_1702.ipynb
uv run python analysis/build_notebook_17h14.py    # -> usv_log_analysis_2026-12-26_1714.ipynb

# 3) (re)inserir no template as notas "what/why" (antes do código) e "reading the results" (depois)
uv run python analysis/add_section_notes.py
uv run python analysis/add_section_analysis.py
```

Ambos são idempotentes e não tocam nas células de código; a ordem é indiferente.

Notas:
- `05_run_metrics.py`, `06_metrics_3wp.py`, `07_metrics_4wp.py`, `08_metrics_17h02.py` e
  `09_metrics_smartrtl.py` **têm de correr dentro de `analysis/`** (usam `cache_23dec/`,
  `cache_26dec/` e `../figures/`).
- `build_notebook.py`, `build_notebook_3wp.py`, `build_notebook_4wp.py`, `build_notebook_17h02.py` e
  `build_notebook_17h14.py` **têm de correr a partir de `argus_v1/`** e **sobrescrevem** o notebook
  respetivo (são a fonte de verdade dos notebooks entregues). Todas as execuções são determinísticas —
  as figuras saem byte-a-byte iguais.
- `add_section_notes.py` pode correr de qualquer sítio; se as notas já existirem, sai sem alterar
  nada. O template mantém-se **sem outputs** (executa-se à parte, ver abaixo).

### Testar o template sem log

Sem `log.bin`, o template cai no gerador de dados sintéticos. Verificação rápida (não grava nada
no repositório):

```bash
uv run jupyter nbconvert --to notebook --execute --output /tmp/tmpl_exec.ipynb \
  usv_log_analysis_template.ipynb
```

---

## 9. Resultados de referência

Para confirmar que a tua execução está correta, estes valores têm de aparecer:

```
run          16:50:01 → 16:51:51   (110.8 s)      missão 16:50:14.7 → 16:51:31.9
path         11.27 m    displacement 10.47 m     GPS speed mean 0.146 / max 0.349 m/s
cross-track  mean -0.021 m | |mean| 0.190 | RMS 0.240 | max 0.676 m
heading err  |mean| 31.2° | RMS 46.8° | max 108.6°   (approach)   steady-cruise -11.6°
yaw rate     RMS 5.71 °/s | max 22.21 °/s
throttle     -11.4 … +17.8 % (mean |·| 9.0 %)      PWM differential -91 … +142 µs (mean +67)
battery      23.44 → 23.38 V (min 23.22) | 0.24 A mean / 0.84 A max | 0.175 Wh
GNSS         17 / 19.6 / 21 sats | HDOP 0.64 / 0.68 / 0.92 | Status 4 (DGPS/SBAS, no RTK)
vibration    VIBE max 0.348 | clip 0
```

Corrida de **4 WPs, 26 dez 16:37** (`analysis/metrics_4wp.json`):

```
run          16:37:30 → 16:43:10   (340.6 s)      missão 16:37:31.0 → 16:43:10.8
path         65.59 m (planeado 55.38 m)           GPS speed mean 0.165 / max 0.341 m/s
cross-track  mean -0.045 m | |mean| 0.118 | RMS 0.174 | max 0.643 m
yaw rate     RMS 3.62 °/s | max 14.39 °/s
PWM          C1 mean 1552.3 / C3 mean 1481.7 µs   diferencial -114 … +158 µs (média +70.5)
battery      24.44 → 24.34 V (min 24.29) | 0.15 A mean / 0.39 A max | 0.355 Wh (medido — ver C3)
GNSS         17 / 18.8 / 20 sats | HDOP 0.67–0.75 | Status 3 → 4 (DGPS a partir de 16:39:26)
atitudes     roll +11.65° e pitch -2.18° constantes (lista estática — anomalia C8)
corrente     ~0.010 m/s para ~266° (drift livre, 441 s) ; ~0.008 m/s pelo esforço por rumo
```

Corrida de **4 WPs + SmartRTL, 26 dez 17:15** (`analysis/metrics_smartrtl.json`) — as duas partes:

```
parte A      AUTO 17:15:14.0 → Mission Complete 17:18:32.6  (198.5 s)   4/4 waypoints
pernas       6.23 / 7.61 / 8.96 / 6.71 m planeados = 29.51 m → 40.32 m voados (×1.37)
cross-track  mean -0.020 m | |mean| 0.140 | RMS 0.210 | max 0.707 m     WpDist final 0.133 m
velocidade   comandada 0.145 / EKF 0.148 / GNSS 0.170 m/s  (−19 % vs WP_SPEED 0.18)
PWM          C1 1556.5 / C3 1481.6 µs   diferencial +74.9 ± 36.3 µs   autoridade 44.2 %
energia      0.217 Wh em 40.32 m = 5.38 mWh/m  (2.07 mWh/(kg·m))
parte B      SMART_RTL 17:18:42.6 → Reached destination 17:22:23.9  (221.4 s)
retrace      42.10 m de traço (×1.04 do outbound)   desvio médio 0.29 m  mediana 0.21  máx 1.83 m
terminação   parou a 1.94 m do home do plano e a 0.33 m do ponto de arming (SRTL_ACCURACY 2 m)
falha RC     Radio Failsafe 17:24:11.3 → HOLD (Mode 4, Rsn 25)    limpo 5.0 s depois
             (mode 4 é HOLD no ArduRover; «LOITER» é o nome Copter do mesmo número)
cauda        atitude em patamares com σ ≈ 0.02° ⇒ o Pixhawk foi manuseado, não é casco na água;
             os 4.9 cm/s do tail são limite superior, não corrente
C2 (lei)     diferencial = 8.05 µs por % de throttle  (R² 0.99996, resid. 0.04 µs, 8 pernas)
C3 (fechado) 0.16 A em cruzeiro e 10.15 A a stick cheio, com a mesma resistência interna
             (0.170 / 0.174 Ω) ⇒ o sensor de corrente está correto, não é limite inferior
```

> ⚠️ Nesta sessão o **heading reportado (`ATT.Yaw`) diverge do rumo GNSS até ±45°** (anomalia C1):
> os números de *heading error* não são usados como conclusão. Cross-track, velocidade e potência
> não são afetados (vêm do GNSS/atuadores). Ver §4.3 do relatório.

---

## 10. Problemas comuns

| Sintoma | Causa / solução |
|---|---|
| `FileNotFoundError: 23_december_2026/pixhawk_6c_00000073.BIN` | `cwd` errado. `cd argus_v1` antes de correr. |
| `ModuleNotFoundError: pymavlink` / `pandas` | Kernel antigo (do sistema). Trocar para **"Python (USV uv)"** ou `uv sync`. |
| `KernelNotFound` / kernel não aparece | `uv run python -m ipykernel install --user --name usv-uv --display-name "Python (USV uv)"` |
| `VIRTUAL_ENV=… does not match .venv` | Tens outro venv ativo. `deactivate`, ou usar `uv run --active`. |
| Notebook demora 2–3 min | Cache ausente → está a fazer parse do `.BIN`. Normal na 1.ª vez. |
| `Unable to import Axes3D` | Aviso benigno do matplotlib. Ignorar. |
| `Kernel is running over TCP without encryption` | Normal em execução local/headless. Ignorar. |
| Valores diferentes dos da secção 9 | Cache de outra sessão/dia → `rm -rf analysis/cache_23dec` e repetir. |

---

## 11. Proveniência e limitações

- **Fontes primárias:** `23_december_2026/pixhawk_6c_00000073.BIN` e
  `26_december_2026/pixhawk_6c_00000074.BIN` (DataFlash, ArduRover 4.7.3). Os `.tlog` do QGC
  foram usados só para *cross-check*; **o nome do ficheiro `.tlog` é a hora de FIM, não de início**.
- **Fonte de projecto:** `../argus-usv-sim` (CAD Onshape → URDF/SDF, simulação Gazebo). Usada
  apenas para massa, geometria, posição dos thrusters e limites de impulso. Os coeficientes
  hidrodinâmicos (`xU = −5 N/(m/s)`, `kP = −0.5`) e o coeficiente de impulso (`0.004`) são
  **adivinhados** segundo a própria documentação da simulação (`03-ardupilot_integration/experiments/EXPERIMENTS.md`),
  e não foram usados para nenhuma conclusão destes relatórios.
- **Precisão:** os recetores reportam `GPS.Status = 4` (**DGPS/SBAS, sem RTK**). O cross-track
  absoluto (0.24 m RMS em 23 dez, 0.174 m em 26 dez) está ao nível do ruído do próprio recetor —
  só comparações **relativas** entre corridas são válidas. Ver limitações de cada relatório.
- **Nenhuma correção** de lever arm, escala de thruster ou calibração de sensor de corrente foi
  aplicada; os valores são os do log.
- **Massa all-up 2.593 kg** (URDF do CAD Onshape; o operador indicou "≈ 2.5 kg" em 2026-12-29, e o
  valor **inclui bateria e todo o equipamento**). É a única normalização por massa usada nos
  relatórios: `0.355 Wh / (2.593 kg · 65.59 m) = 2.1 mWh/(kg·m)` na corrida de 4 waypoints. A
  geometria (LOA 0.387 m, boca 0.470 m, calado ≈34 mm, 4 flutuadores Ø90×297 mm), o CoM e os
  limites de impulso (2×3.0 N ⇒ T/W 0.235) vêm do CAD Onshape/Gazebo em `../argus-usv-sim` — ver
  Appendix C do relatório de 26 dez. São valores de **projecto**, não medições do casco construído.
- **26 dez:** o `ATT.Yaw` diverge do rumo GNSS até ±45° (anomalia **C1**); o offset estático de
  +11.65° de roll é a **C8**, e está **resolvido: é a montagem do Pixhawk**, não o casco — a placa
  está colocada fora do centro (a bombordo) e presa com **abraçadeiras pouco apertadas**, pelo que não
  assenta paralela ao convés (operador, 2026-12-29). O casco está nivelado na água: os valores
  derivados de GM ≈ 0.11 m (0.56 N·m, 22 mm de deslocamento lateral do CoG, 48 mm de diferença entre
  filas de flutuadores) são uma **sensibilidade**, não uma medição. Nenhum parâmetro foi alterado
  entre as sessões (940 comuns; só offsets de giroscópio, pressão de baro, `COMPASS_DEC` por autodec e
  contadores diferem), `AHRS_TRIM_X/Y = 0` em ambos os dias e a calibração do acelerômetro
  (`INS_ACCOFFS_*`, `INS_ACCSCAL_*`) é **bit-idêntica** — coerente com um tilt mecânico introduzido
  depois da calibração. O mesmo tilt **contamina C1**: uma referência de roll errada em φ injeta em
  yaw ≈ `atan(tan I · sin φ)` (≈17° a 11.65°, ≈6° a 4.0°, I ≈ 57°), o que explica o crescimento de
  2.2× da dispersão heading-vs-rumo entre 23 e 26 dez. Acção: voltar a assentar a placa, verificar
  `ATT.Roll/Pitch < 0.5°` numa bancada nivelada e repetir uma missão de 3 WPs.
- **Local de ensaio:** **Barragem da Queimadela, Portugal** (pequeno reservatório; operador,
  2026-12-29). O CAD Onshape é a **representação do USV** em operação, mas os valores de Appendix C
  continuam a ser de **projecto**, não medições do artigo construído. Operador/equipa: **não
  divulgados** pelo operador.
- Detalhes de cada anomalia (A1–A8 em 23 dez; C1–C8 em 26 dez), causas-raiz e planos de ação estão nos
  [`reports/2026-12-23_1650_USV_tryout_report.md`](reports/2026-12-23_1650_USV_tryout_report.md).
