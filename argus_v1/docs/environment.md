# Ambiente e execução

> `uv`, Python, kernels, `make` e o que fazer quando algo falha. As secções mantêm a
> numeração original do README (§2–§5, §10); a estrutura de ficheiros está no
> [`../README.md`](../README.md).

## 2. Requisitos

- [`uv`](https://docs.astral.sh/uv/) (testado com **0.14.0**)
- Python ≥ 3.12 (o `uv` descarrega-o sozinho se não existir)
- ~600 MB de disco para `.venv` + ~140 MB por `.BIN`
- O `.BIN` da sessão tem de estar em `data/raw/2026-12-23/pixhawk_6c_00000073.BIN`

Dependências (já em `pyproject.toml`): `pymavlink`, `numpy`, `pandas`, `matplotlib`, `jupyter`
(o `jupyter` traz `jupyterlab`, `nbconvert`, `nbclient` e `ipykernel`).

---

---

## 3. Arranque rápido

```bash
cd argus_v1

uv sync --frozen                           # reconstrói .venv exatamente a partir do uv.lock
uv run jupyter lab                         # abrir e correr o notebook no browser
```

No JupyterLab abre `notebooks/2026-12-23_1650.ipynb` (ensaio de 1 waypoint),
`notebooks/2026-12-26_1702.ipynb` (missão *survey*) ou
`notebooks/2026-12-26_1714.ipynb` (4 WPs + SmartRTL), escolhe o kernel
**"Python 3 (argus_v1 .venv)"** no canto superior direito e faz *Run All*.
Esse kernel está registado **dentro** do `.venv` (`--sys-prefix`), por isso resolve sempre para o
ambiente do projeto; o kernel `usv-uv` é equivalente mas vive no perfil do utilizador.
Sem interação (headless), uma linha:

```bash
uv run jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.timeout=1800 \
  notebooks/2026-12-23_1650.ipynb
```

> ⚠️ **O `cwd` tem de ser `argus_v1/`.** O notebook usa caminhos relativos
> (`data/raw/2026-12-23/…`, `data/cache/2026-12-23`). Correndo a partir de outra pasta,
> o `pymavlink` falha com `FileNotFoundError: data/raw/2026-12-23/pixhawk_6c_00000073.BIN`.

---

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

uv run python analysis/metrics.py --run 2026-12-26_1637   # metrics/2026-12-26_1637.json + figures/2026-12-26_1637/
uv run python analysis/builders/build_2026-12-23_1650.py  # imprime: kernel python3 -> .../argus_v1/.venv/bin/python
uv run python analysis/check.py                           # links, tabelas e cobertura
```

Se a linha `kernel python3 -> …` terminar em `.venv/bin/python`, o kernel está a resolver para o
ambiente do projeto. Cada `analysis/builders/build_<run_id>.py` **verifica-o com um `assert`** e
aborta se o kernel apontar para outro interpretador.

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

---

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
  notebooks/2026-12-23_1650.ipynb
```

Para uma cópia (sem tocar no original):

```bash
uv run jupyter nbconvert --to notebook --execute \
  --output 2026-12-23_1650_recheck.ipynb \
  notebooks/2026-12-23_1650.ipynb
```

### D. Exportar para HTML (anexo do relatório)

```bash
uv run jupyter nbconvert --to html notebooks/2026-12-23_1650.ipynb
```

**Tempo esperado:** ~15 s com cache presente; **2–3 min** se a cache for apagada
(re-parse de 140 MB / 3.26 M mensagens).

---

---

## 10. Problemas comuns

| Sintoma | Causa / solução |
|---|---|
| `FileNotFoundError: data/raw/2026-12-23/pixhawk_6c_00000073.BIN` | `cwd` errado. `cd argus_v1` antes de correr. |
| `ModuleNotFoundError: pymavlink` / `pandas` | Kernel antigo (do sistema). Trocar para **"Python (USV uv)"** ou `uv sync`. |
| `KernelNotFound` / kernel não aparece | `uv run python -m ipykernel install --user --name usv-uv --display-name "Python (USV uv)"` |
| `VIRTUAL_ENV=… does not match .venv` | Tens outro venv ativo. `deactivate`, ou usar `uv run --active`. |
| Notebook demora 2–3 min | Cache ausente → está a fazer parse do `.BIN`. Normal na 1.ª vez. |
| `Unable to import Axes3D` | Aviso benigno do matplotlib. Ignorar. |
| `Kernel is running over TCP without encryption` | Normal em execução local/headless. Ignorar. |
| Valores diferentes dos da secção 9 | Cache de outra sessão/dia → `rm -rf data/cache/2026-12-23` e repetir. |

---
