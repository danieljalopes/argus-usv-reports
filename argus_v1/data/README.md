# `data/` — proveniência

Duas camadas, com regras diferentes:

| Camada | Conteúdo | Git | Regenerável |
|---|---|---|---|
| `raw/<data>/` | `.BIN` DataFlash do autopiloto + `.tlog` do QGroundControl | **versionado** (é a prova, e é imutável) | não |
| `cache/<data>/` | um CSV por tipo de mensagem, `t` em segundos desde o primeiro `TimeUS` | **gitignored** (141 MB, derivado) | sim, `make metrics` / `make clean` |

## Ficheiros brutos

### 23 dez 2026 — `data/raw/2026-12-23/`

| Ficheiro | Tamanho | sha256 |
|---|---|---|
| `pixhawk_6c_00000073.BIN` | 134 MB | `8b241758856b5b2a9ecde156174fdee5e1f692d91eac27a895d04922772b7318` |
| `qgc_2026-12-23 16-08-21.tlog` | 13 MB | `11a3c27274ec300f85e924479d17977c8dbab4e0522e52beb6000cbe1b849515` |
| `qgc_2026-12-23 16-28-50.tlog` | 9.4 MB | `98500441e351693a91065e1c2ed5fdd3287d1f5c818b2b181e30810c5331c166` |
| `qgc_2026-12-23 16-41-37.tlog` | 6.2 MB | `7638d50dc071637d7b69b3446da227a52dada4aa8740f6921169663c2ec2d6ae` |
| `qgc_2026-12-23 16-59-55.tlog` | 7.4 MB | `e00a7b1f2c0dd5ebfd6d4abf56f3563763cebe26962284d1498004db2a507230` |
| `qgc_2026-12-23 20-28-24.tlog` | 1.2 MB | `2d234fb249a35000e04803a857af828040e4043bff71915975625ef7df983b0e` |

O `.BIN` cobre **16:08:39 – 17:02:34** (53.9 min, 3.26 M mensagens). O nome dos `.tlog` é a hora de
**fim** da gravação, não a de início.

### 26 dez 2026 — `data/raw/2026-12-26/`

| Ficheiro | Tamanho | sha256 |
|---|---|---|
| `pixhawk_6c_00000074.BIN` | 198 MB | `2e2c6a03f6caf95ab0515632aca93f18184c65d6146c13b9047c367027e73174` |
| `qgc_2026-12-26 17-26-02.tlog` | 30 MB | `0d487c7ec682e4941daabcaa0b52e7e193fcfdf8bbec7baafde6b8c49a0937cf` |

Um único boot com **três missões e um só arming**: 16:37 (4 WPs), 17:02 (*survey*) e 17:15
(4 WPs + SmartRTL). Por isso três `run_id` partilham este `.BIN` e esta cache.

## Cache de mensagens

`data/cache/<data>/` tem 17 CSV (23 dez) e 16 CSV (26 dez), um por tipo (`ATT`, `GPS`, `POS`, `NTUN`,
`RCOU`, `BAT`, `THR`, `VIBE`, `MSG`, …). Gerada por `usvlib.parse()` a partir do `.BIN`, com **`t = 0`
no primeiro `TimeUS`** — é essa a base de todos os instantes dos relatórios. A coluna `t` não é UTC:
a conversão está em `usvlib.SESSIONS` (regressão de `GPS.GWk/GMS`, σ = 13 ms e 14 ms).

Reconstruir do zero:

```bash
make clean && make metrics      # ~30 s para 397 MB de .BIN (medido a 2026-12-29)
```

Nada aqui é escrito à mão: se um número dos relatórios mudar, muda em `analysis/` e a cache é
descartável.
