"""Build + execute a run notebook the same way every time.

The five `build_<run_id>.py` scripts differ only in their cells; the plumbing that
writes and executes a notebook is here, once, because it carries two rules that are
easy to break by copying:

  * **cell ids are a hash of the source**, not random — `make notebooks` must not
    invent a new id (and so a new diff) every time it runs;
  * **per-cell timings are dropped** after execution — nbclient stamps
    `metadata.execution.iopub.*` with wall-clock times, which are churn, not evidence.
    `execution_count` and the outputs are kept: those *are* the evidence.

The kernel is pinned to this project's `.venv` and asserted, so a notebook can never
be silently executed by some other interpreter.
"""
import hashlib
import os
import sys

import nbformat as nbf
from jupyter_client.kernelspec import KernelSpecManager
from nbclient import NotebookClient

KERNEL = os.environ.get('USV_KERNEL', 'python3')


def stable_ids(nb):
    """Give every cell an id derived from its position and source."""
    for i, cell in enumerate(nb.cells):
        cell['id'] = hashlib.sha1(f'{i}\0{cell.source}'.encode()).hexdigest()[:8]
    return nb


def strip_timing(nb):
    """Remove nbclient's wall-clock stamps; keep counts and outputs."""
    for cell in nb.cells:
        cell.get('metadata', {}).pop('execution', None)
    return nb


def merge_streams(nb):
    """Join consecutive stdout/stderr chunks of one cell into a single output.

    The kernel flushes stdout in arbitrary chunks, so the same run can produce one
    stream output or two; the text is identical either way. Merging makes the file
    byte-stable across rebuilds (an equality test that would otherwise flake).
    """
    for cell in nb.cells:
        merged = []
        for o in cell.get('outputs', []):
            if (o.get('output_type') == 'stream' and merged
                    and merged[-1].get('output_type') == 'stream'
                    and merged[-1].get('name') == o.get('name')):
                merged[-1]['text'] = merged[-1]['text'] + o['text']
            else:
                merged.append(o)
        cell['outputs'] = merged
    return nb


def build_and_execute(nb, out, root):
    """Write `nb` to `out`, execute it with the .venv kernel, write it again."""
    stable_ids(nb)
    nbf.write(nb, out)
    print('written', out)

    argv0 = KernelSpecManager().get_kernel_spec(KERNEL).argv[0]
    assert os.path.realpath(argv0) == os.path.realpath(sys.executable), (
        f"kernel '{KERNEL}' runs {argv0}, not this venv ({sys.executable})")
    print(f'kernel {KERNEL} -> {argv0}')

    NotebookClient(nb, timeout=1800, kernel_name=KERNEL,
                   resources={'metadata': {'path': str(root)}}).execute()
    strip_timing(nb)
    merge_streams(nb)
    nbf.write(nb, out)
    print('executed', out, 'cells:', len(nb.cells))
    return nb
