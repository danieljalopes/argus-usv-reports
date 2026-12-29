# Método e resultados de referência

> O que cada notebook calcula e porquê, a cache de mensagens, os scripts e os números
> de referência (§6–§9, §11 da numeração original). Os relatórios estão em
> [`../reports/`](../reports/).

## 6. Cache de mensagens (`data/cache/2026-12-23/`)

O notebook e os scripts leem CSVs, não o `.BIN`. Se `data/cache/2026-12-23/NTUN.csv` existir,
o parse é saltado e tudo corre em segundos.

| Ação | Comando |
|---|---|
| Re-parse completo do `.BIN` | `rm -rf data/cache/2026-12-23` (ou `data/cache/2026-12-26`) e voltar a correr o notebook |
| Re-parse explícito (biblioteca) | `uv run python -c "import sys; sys.path.insert(0,'analysis'); import usvlib; usvlib.parse('data/raw/2026-12-23/pixhawk_6c_00000073.BIN', 'data/cache/2026-12-23', ['POS','GPS','ATT'])"` |

Tipos extraídos: `POS, GPS, ATT, BAT, RCOU, RCIN, NTUN, THR, MODE, MSG, VIBE, ERR, PIDS, CMD, ORGN, POWR, PARM`.

Para acrescentar um tipo: adicionar à lista `MSGS` na célula 2 do notebook — ou seja, em
`analysis/builders/build_<run_id>.py` — e apagar a cache, para que o parse volte a correr.

---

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
2026-12-29 o bloco de 16:54 tem o **seu próprio notebook** (`notebooks/2026-12-23_1654.ipynb`,
gerado por `analysis/builders/build_2026-12-23_1654.py`, constantes `2704.78 / 2724.82 / 2793.66 / 2846.26 /
2935.20`) — o `M2` do notebook de 16:50 fica como atalho, não como substituto.

### O notebook da missão de 3 WPs (23 dez 16:54) e o de 4 WPs (26 dez 16:37)

`notebooks/2026-12-23_1654.ipynb` e `notebooks/2026-12-26_1637.ipynb` são gerados por
`analysis/builders/build_2026-12-23_1654.py` e `analysis/builders/build_2026-12-26_1637.py` e fecham os dois blocos que, até
2026-12-29, só tinham métricas (`analysis/metrics.py`). Seguem a mesma estrutura
das restantes (§0 setup → §8/§9 resumo) e acrescentam duas coisas que os relatórios não tinham:

- a **medição da aceitação de waypoint** (`WpDist` antes do salto de índice): as pernas terminam a
  **0,02–0,21 m** do waypoint e **não** aos 3 m de `WP_RADIUS` — o que corrige o achado **B7** do
  relatório de 16:54 e explica o rácio de caminho como *overshoot + regresso ao ponto*;
- a **separação entre CTE de perna inteira e CTE de cruzeiro** (janela central de 40 %): 0,05–0,12 m
  em cruzeiro contra 0,17–0,24 m na perna — o que mostra que o CTE é uma métrica de **curva** e que
  as corridas não devem ser ordenadas por ela.

### O notebook da missão *survey* (26 dez 17:02)

`notebooks/2026-12-26_1702.ipynb` é gerado por `analysis/builders/build_2026-12-26_1702.py` e segue a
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
| 1 | Parse do `.BIN` de 26 dez (cache `data/cache/2026-12-26/`) e contagens por tipo |
| 2 | Plano de missão (`CMD`, os 9 itens), transições de modo e `MSG` |
| 3 | Trajetória ENU + tabela **path/net por perna** (1.34 / 1.31 / 1.26 / 1.27) |
| 4 | **Auditoria do payload** (D1–D3): backend de câmara, tabela `FMT`, geometria do trigger |
| 5 | **Referência de atitude (C8)**: offset constante de roll/pitch e o erro de rumo `atan(tan I·sin φ)` |
| 6 | Cross-track, rumo vs. course (`GPS.GCrs`), velocidade e tabela por perna (D4/C1) |
| 7 | Thrusters, potência, GNSS, vibração (C2, C3) |
| 8 | Corrente ambiente a partir das 5 janelas de deriva livre |
| 9 | Tabela-resumo para o relatório (inclui a linha `Images captured`) |

### O notebook das duas partes (26 dez 17:14 — 4 WPs + SmartRTL)

`notebooks/2026-12-26_1714.ipynb` é gerado por `analysis/builders/build_2026-12-26_1714.py` e é o primeiro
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
| 1 | Parse do `.BIN` (cache `data/cache/2026-12-26/`) e contagens por tipo |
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
no cabeçalho do respectivo script (`analysis/metrics.py`) e no Apêndice A do relatório.

Não há offsets manuais em lado nenhum — é por isso que os horários do notebook e do relatório
coincidem com os `MSG` do firmware.

---

---

## 8. Scripts reprodutíveis (`analysis/`)

```bash
cd argus_v1

# atalho: o Makefile na raiz
make                       # métricas + figuras + notebooks das 5 corridas
make check                 # links, tabelas e cobertura de run_id
make metrics RUN=2026-12-26_1637
make clean                 # apaga data/cache (regenerável)

# 1) métricas + figuras (JSON em metrics/<run_id>.json, PNG em figures/<run_id>/)
uv run python analysis/metrics.py --run 2026-12-26_1637   # uma corrida
uv run python analysis/metrics.py --all                   # as cinco
uv run python analysis/metrics.py --list                  # ids disponíveis

# 2) regenerar E executar os notebooks (o alvo `make notebooks` faz o ciclo todo)
uv run python analysis/builders/build_2026-12-23_1650.py   # -> notebooks/2026-12-23_1650.ipynb
uv run python analysis/builders/build_2026-12-23_1654.py   # -> notebooks/2026-12-23_1654.ipynb
uv run python analysis/builders/build_2026-12-26_1637.py   # -> notebooks/2026-12-26_1637.ipynb
uv run python analysis/builders/build_2026-12-26_1702.py   # -> notebooks/2026-12-26_1702.ipynb
uv run python analysis/builders/build_2026-12-26_1714.py   # -> notebooks/2026-12-26_1714.ipynb
```

Notas:
- **Já não há dependência do `cwd`.** `analysis/paths.py` resolve tudo a partir da sua própria
  localização (`ROOT = parents[1]`; `usvlib.py` importa-o), por isso todos os comandos correm da raiz
  ou de qualquer outra pasta. Antes, `05…09` tinham de correr dentro de `analysis/` por causa de
  `'cache_26dec/'` e `'../figures/'`;
  esse requisito — e o bug que ele escondia (`UTC_OFF = 58023.221` no comentário do `07`) — desapareceu.
- **As métricas existem uma só vez.** `usvlib.py` é a fonte única de `cte`, `path_len`, `pwm`,
  `battery`, `gnss`, `vibe`, `drift_windows`, `harmonic_fit`, `legs_table`. As três a quatro cópias
  verbatim que existiam em `05…09` foram a causa das divergências corrigidas em 2026-12-29
  (`+0,0002` vs `−0,0020` m/s; `45,33` vs `43,92` m; `94,9` vs `95,0` s).
- **O refactor foi verificado por equivalência, não por inspeção:** os 5 JSON regenerados têm
  **1 026 chaves, 0 divergências** contra o commit anterior.
- Os `analysis/builders/build_<run_id>.py` **sobrescrevem** o notebook respetivo (são a fonte de
  verdade dos notebooks entregues) e executam-no com o `cwd` em `argus_v1/`, para que os caminhos
  dentro das células (`data/raw/…`, `data/cache/…`) sejam os do repositório e não os de quem chamou.
  O plumbing que os cinco partilham está em `analysis/builders/nbk.py`: aí o *id* de cada célula é um
  hash do seu texto (e não um hexadecimal aleatório), os *timings* do kernel são removidos e os
  `stdout` consecutivos são fundidos — sem isso, `make notebooks` produzia sempre um diff novo.
- `analysis/_archive/` guarda três scripts que já cumpriram: `03_extract_sess.py` (o parse passou a ser
  `usvlib.parse`, invocável como biblioteca) e `add_section_notes.py` / `add_section_analysis.py`
  (aplicados uma vez ao template, idempotentes e já sem efeito).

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

Corrida de **4 WPs, 26 dez 16:37** (`analysis/metrics/2026-12-26_1637.json`):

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

Corrida de **4 WPs + SmartRTL, 26 dez 17:15** (`analysis/metrics/2026-12-26_1714.json`) — as duas partes:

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

---

## 11. Proveniência e limitações

- **Fontes primárias:** `data/raw/2026-12-23/pixhawk_6c_00000073.BIN` e
  `data/raw/2026-12-26/pixhawk_6c_00000074.BIN` (DataFlash, ArduRover 4.7.3). Os `.tlog` do QGC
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
  [`reports/2026-12-23_1650_USV_tryout_report.md`](../reports/2026-12-23_1650_USV_tryout_report.md).
