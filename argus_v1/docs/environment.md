# Environment and execution

> `uv`, Python, kernels, `make`, and what to do when something fails. The sections keep the
> README's original numbering (§2–§5, §10); the file structure is in
> [`../README.md`](../README.md).

## 2. Requirements

- [`uv`](https://docs.astral.sh/uv/) (tested with **0.14.0**)
- Python ≥ 3.12 (`uv` downloads it on its own if missing)
- ~600 MB of disk for `.venv` + ~140 MB per `.BIN`
- The session's `.BIN` must be at `data/raw/2026-12-23/pixhawk_6c_00000073.BIN`

Dependencies (already in `pyproject.toml`): `pymavlink`, `numpy`, `pandas`, `matplotlib`, `jupyter`
(`jupyter` pulls in `jupyterlab`, `nbconvert`, `nbclient` and `ipykernel`).

---

---

## 3. Quick start

```bash
cd argus_v1

uv sync --frozen                           # rebuild .venv exactly from uv.lock
uv run jupyter lab                         # open and run the notebook in the browser
```

In JupyterLab open `notebooks/2026-12-23_1650.ipynb` (1-waypoint trial),
`notebooks/2026-12-26_1702.ipynb` (survey mission) or
`notebooks/2026-12-26_1714.ipynb` (4 WPs + SmartRTL), pick the kernel
**"Python 3 (argus_v1 .venv)"** in the top-right corner and do *Run All*.
That kernel is registered **inside** the `.venv` (`--sys-prefix`), so it always resolves to the
project environment; the `usv-uv` kernel is equivalent but lives in the user profile.
Headless, one line:

```bash
uv run jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.timeout=1800 \
  notebooks/2026-12-23_1650.ipynb
```

> ⚠️ **The `cwd` must be `argus_v1/`.** The notebook uses relative paths
> (`data/raw/2026-12-23/…`, `data/cache/2026-12-23`). Run from any other folder and
> `pymavlink` fails with `FileNotFoundError: data/raw/2026-12-23/pixhawk_6c_00000073.BIN`.

---

---

## 4. Building the environment from scratch

If there is no `pyproject.toml` / `uv.lock` (e.g. a fresh clone without the lockfile):

```bash
cd argus_v1

# a) minimal project (only pyproject.toml, no sample files)
uv init --bare --python 3.12 --name usv-log-analysis .

# b) dependencies
uv add pymavlink numpy pandas matplotlib jupyter

# c) register the kernel INSIDE the .venv (always resolves to this environment)
uv run python -m ipykernel install --sys-prefix --name python3 \
    --display-name "Python 3 (argus_v1 .venv)"
```

Validated environment: **Python 3.12.12 · numpy 2.6.0 · pandas 3.1.2 · matplotlib 3.11.2 · pymavlink 2.4.50**.

On another machine, with `pyproject.toml` + `uv.lock` versioned, `uv sync --frozen` (reproduces
exactly the same versions) + the kernel registration is enough — full procedure and verification in
**§4b**.

---

---

## 4b. Rebuilding the environment (exact reproduction)

The environment is **pinned by versioned files**. On another machine, or after deleting `.venv`,
it is rebuilt without guessing versions:

| File | Role |
|---|---|
| `.python-version` | interpreter pin (`3.12`) — `uv` downloads it on its own if missing |
| `pyproject.toml` | top-level dependencies (no versions) |
| `uv.lock` | **exact resolution** of all 112 transitive dependencies |
| `requirements.lock.txt` | the same resolution in `pip` format, for those without `uv` |

```bash
cd argus_v1

uv sync --frozen          # rebuild .venv exactly from uv.lock (≈ 30–60 s with cache)
uv run python -m ipykernel install --sys-prefix --name python3 \
    --display-name "Python 3 (argus_v1 .venv)"        # kernel that ALWAYS resolves to this .venv
```

Execution notes:

- **`--frozen`** = re-resolve nothing; it fails instead of installing different versions. Use
  `uv sync` (without `--frozen`) only if you deliberately want to update.
- **Offline**: `uv sync --frozen --offline` (local cache only, `~/.cache/uv`).
- **Without `uv`**: `python3.12 -m venv .venv && .venv/bin/pip install -r requirements.lock.txt`.
- **Regenerating the lock** after changing dependencies: `uv lock` → `uv export --frozen --no-hashes
  --no-dev -o requirements.lock.txt`.
- `.venv/` is in `.gitignore` and must **never** be versioned — the lock is the source of truth.

### Verification (3-command checklist)

```bash
uv run python -c "import sys,numpy,pandas,matplotlib,pymavlink;print(sys.executable,numpy.__version__,pandas.__version__)"
# expected: .../argus_v1/.venv/bin/python  2.6.0  3.1.2

uv run python analysis/metrics.py --run 2026-12-26_1637   # metrics/2026-12-26_1637.json + figures/2026-12-26_1637/
uv run python analysis/builders/build_2026-12-23_1650.py  # prints: kernel python3 -> .../argus_v1/.venv/bin/python
uv run python analysis/check.py                           # links, tables and coverage
```

If the `kernel python3 -> …` line ends in `.venv/bin/python`, the kernel is resolving to the project
environment. Every `analysis/builders/build_<run_id>.py` **checks it with an `assert`** and aborts
if the kernel points at another interpreter.

### If the `.venv` becomes inconsistent

Typical symptom: `Error executing Jupyter command 'nbconvert': [Errno 2] No such file or directory`
right after **moving/renaming the project folder** — the *shebangs* in `.venv/bin/*` store absolute
paths. Fix:

```bash
rm -rf .venv && uv sync --frozen
uv run python -m ipykernel install --sys-prefix --name python3      # re-registers the kernel
uv run python -m ipykernel install --user    --name usv-uv          # (optional) "Python (USV uv)" kernel
```

If `rm -rf .venv` fails with `Directory not empty` on a FUSE mount (`/mnt/shared`), there is an
**orphaned Jupyter kernel** holding the `.so` files (`.fuse_hidden*` files):

```bash
ps -eo pid,cmd | grep -i ipykernel      # kill PIDs pointing at the old path
mv .venv .venv.broken && uv sync --frozen && rm -rf .venv.broken
```

---

## 5. Ways of running the notebook

### A. JupyterLab (interactive — recommended)

```bash
cd argus_v1
uv run jupyter lab
```
Kernel: **"Python (USV uv)"**. The notebook is marked `python3` (portable), so the first time you
have to switch kernels by hand.

### B. VS Code / Cursor

Open the `argus_v1` folder — the Jupyter extension detects the `.venv` and offers
`.venv/bin/python` as the kernel. No `uv run` needed.

### C. Headless, rewriting the notebook itself

```bash
cd argus_v1
uv run jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.timeout=1800 \
  notebooks/2026-12-23_1650.ipynb
```

For a copy (leaving the original untouched):

```bash
uv run jupyter nbconvert --to notebook --execute \
  --output 2026-12-23_1650_recheck.ipynb \
  notebooks/2026-12-23_1650.ipynb
```

### D. Export to HTML (report attachment)

```bash
uv run jupyter nbconvert --to html notebooks/2026-12-23_1650.ipynb
```

**Expected time:** ~15 s with the cache present; **2–3 min** if the cache was deleted
(re-parse of 140 MB / 3.26 M messages).

---

---

## 10. Common problems

| Symptom | Cause / fix |
|---|---|
| `FileNotFoundError: data/raw/2026-12-23/pixhawk_6c_00000073.BIN` | wrong `cwd`. `cd argus_v1` before running. |
| `ModuleNotFoundError: pymavlink` / `pandas` | old (system) kernel. Switch to **"Python (USV uv)"** or `uv sync`. |
| `KernelNotFound` / kernel not listed | `uv run python -m ipykernel install --user --name usv-uv --display-name "Python (USV uv)"` |
| `VIRTUAL_ENV=… does not match .venv` | another venv is active. `deactivate`, or use `uv run --active`. |
| Notebook takes 2–3 min | cache missing → it is parsing the `.BIN`. Normal the first time. |
| `Unable to import Axes3D` | benign matplotlib warning. Ignore. |
| `Kernel is running over TCP without encryption` | normal in local/headless execution. Ignore. |
| Values differ from section 9 | cache from another session/day → `rm -rf data/cache/2026-12-23` and repeat. |

---
