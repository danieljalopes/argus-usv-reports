# argus_v1 — o que fazer e como. Todos os alvos correm a partir desta pasta.
#
#   make                    métricas + figuras + notebooks das 5 corridas
#   make metrics            same, metrics only (RUN=2026-12-26_1637 for a single run)
#   make notebooks          reconstrói e re-executa os 5 notebooks
#   make check              links, tabelas markdown e cobertura de run_id
#   make clean              apaga data/cache (regenerável a partir dos .BIN)

PY   := uv run python
RUNS := $(patsubst analysis/runs/run_%.py,%,$(wildcard analysis/runs/run_*.py))

.PHONY: all metrics notebooks check clean list

all: metrics notebooks

metrics:                       ## JSON em metrics/ + PNG em figures/
	$(PY) analysis/metrics.py $(if $(RUN),--run $(RUN),--all)

notebooks:                     ## gera E executa cada notebook
	@for b in analysis/builders/build_*.py; do \
	    echo "== $$b"; \
	    $(PY) "$$b" || exit 1; \
	done

check:                         ## o que o CI faria, dito em português
	$(PY) analysis/check.py

clean:                         ## the cache is derived: deleting it loses nothing
	rm -rf data/cache/*/

list:                          ## ids das corridas
	@printf '%s\n' $(RUNS)
