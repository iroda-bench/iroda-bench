.DEFAULT_GOAL := help

UV_RUN_ARGS ?=
INSPECT_ARGS ?=
# Bundled harnesses whose model API the host bridge translates with an optional SDK.
BRIDGE_SDK_HARNESSES = claude-code gemini-cli
UV_RUN = uv run --locked $(UV_RUN_ARGS)
INSPECT = $(UV_RUN) inspect

# Quote values that are passed to the shell as single arguments.
quote = '$(subst ','"'"',$(1))'

.PHONY: help setup tasks lint format format-check test test-docker test-all test-providers test-harness check \
	docker-build eval-model eval-agent eval-retry logs view log-header log-config require-log \
	mcp seed-preview

help:
	@printf '%s\n' \
	  'IRODA / MAKE TARGETS' \
	  '' \
	  'Setup and checks' \
	  '  setup        Install locked dependencies' \
	  '  tasks        List benchmark tasks' \
	  '  check        Run lint, formatting checks, and tests without Docker' \
	  '  lint         Run Ruff lint checks' \
	  '  format       Apply Ruff formatting' \
	  '  format-check Check Ruff formatting' \
	  '  test         Run tests without Docker' \
	  '  test-docker  Run Docker tests' \
	  '  test-all     Run the full test suite with Docker' \
	  '  test-providers Check provider resolution with optional SDKs' \
	  '  test-harness Build and run the bundled agent harnesses' \
	  '  docker-build Build the reference agent image, or a bundled one with HARNESS' \
	  '' \
	  'Evaluations' \
	  '  eval-model   Run the fixed model loop' \
	  '  eval-agent   Run the Docker agent' \
	  '  Pass MODEL on the make command line. Optional variables are SAMPLE, BASE_URL, and LOG_DIR.' \
	  '  eval-agent also takes HARNESS, COMMAND, and COMPOSE. Logs go to LOG_DIR/<model>/<harness>.' \
	  '  Bundled harnesses: codex, claude-code, gemini-cli, opencode, qwen-code, goose, grok-build, dsh, pi, freehand. They need only HARNESS.' \
	  '  Use INSPECT_ARGS for extra Inspect options and UV_RUN_ARGS for uv options.' \
	  '  Example: make eval-model MODEL=ollama/qwen3:4b SAMPLE=office-date' \
	  '  eval-retry   Re-run the trials of a log that errored or never ran (pass LOG=path/to/run.eval)' \
	  '  Pass RETRY_ARGS=--time-limit to also re-run trials stopped by the time limit.' \
	  '' \
	  'Logs and data' \
	  '  logs         List evaluation logs' \
	  '  view         Open Inspect View' \
	  '  log-header   Print a log header (pass LOG=path/to/run.eval)' \
	  '  log-config   Print the run configuration (pass LOG=path/to/run.eval)' \
	  '  mcp          Start the read-only MCP server over stdio' \
	  '  seed-preview Rebuild the seed in a temporary directory'

setup:
	uv sync --locked

tasks:
	$(INSPECT) list tasks benchmark.py

lint:
	$(UV_RUN) ruff check

format:
	$(UV_RUN) ruff format

format-check:
	$(UV_RUN) ruff format --check

test:
	$(UV_RUN) pytest -m 'not docker'

test-docker:
	$(UV_RUN) pytest -m docker

test-all:
	$(UV_RUN) pytest

test-providers:
	uv run --locked --extra providers pytest -m providers

test-harness:
	uv run --locked --extra providers pytest -m harness

check: lint format-check test

docker-build:
	docker compose -f $(if $(HARNESS),harnesses/$(HARNESS)/compose.yaml,environment/compose.yaml) build

# Logs go to $(LOG_DIR)/<model>/<harness>/. The model folder is the Inspect
# model identifier with every character outside A-Z a-z 0-9 . _ - replaced by _.
eval-model eval-agent: eval-%:
	@if [ '$(origin MODEL)' != 'command line' ] || [ -z $(call quote,$(strip $(MODEL))) ]; then \
	  printf '%s\n' 'Pass MODEL=<Inspect model identifier> on the make command line.' >&2; \
	  exit 2; \
	fi
	@if [ '$*' = model ] && [ -n $(call quote,$(HARNESS)$(COMMAND)$(COMPOSE)) ]; then \
	  printf '%s\n' 'HARNESS, COMMAND and COMPOSE apply only to eval-agent.' >&2; \
	  exit 2; \
	fi
	@if [ -n $(call quote,$(COMMAND)$(COMPOSE)) ] && [ -z $(call quote,$(HARNESS)) ]; then \
	  printf '%s\n' 'Pass HARNESS=<name> to label a custom COMMAND or COMPOSE.' >&2; \
	  exit 2; \
	fi
	@harness=$(call quote,$(if $(filter model,$*),iroda-loop,$(or $(HARNESS),reference))); \
	case "$$harness" in \
	  ''|[!A-Za-z0-9]*|*[!A-Za-z0-9._-]*) \
	    printf '%s\n' 'HARNESS may use only letters, digits, ".", "_" and "-", and must start with a letter or digit.' >&2; \
	    exit 2;; \
	esac; \
	model=$$(printf '%s' $(call quote,$(MODEL)) | tr -c 'A-Za-z0-9._-' '_'); \
	log_dir=$(call quote,$(or $(LOG_DIR),logs))"/$$model/$$harness"; \
	printf 'Logging to %s\n' "$$log_dir"; \
	uv run --locked $(UV_RUN_ARGS) \
	  $(if $(and $(filter agent,$*),$(filter $(BRIDGE_SDK_HARNESSES),$(HARNESS))),--extra providers) \
	  inspect eval benchmark.py@$*_benchmark \
	  --model $(call quote,$(MODEL)) --log-dir "$$log_dir" \
	  $(if $(filter agent,$*),-T "harness=$$harness") \
	  $(if $(COMMAND),-T $(call quote,command=$(COMMAND))) \
	  $(if $(COMPOSE),--sandbox $(call quote,docker:$(abspath $(COMPOSE)))) \
	  $(if $(SAMPLE),--sample-id $(call quote,$(SAMPLE))) \
	  $(if $(BASE_URL),--model-base-url $(call quote,$(BASE_URL))) \
	  $(INSPECT_ARGS)

# Writes a new log next to LOG. Pass UV_RUN_ARGS='--extra providers' when the
# original run needed it.
eval-retry: require-log
	$(UV_RUN) python -m iroda_bench.retry $(call quote,$(LOG)) $(RETRY_ARGS)

logs:
	$(INSPECT) log list --log-dir $(call quote,$(or $(LOG_DIR),logs))

view:
	$(INSPECT) view --log-dir $(call quote,$(or $(LOG_DIR),logs)) --recursive

require-log:
	@if [ -z $(call quote,$(strip $(LOG))) ]; then \
	  printf '%s\n' 'Pass LOG=path/to/run.eval on the make command line.' >&2; \
	  exit 2; \
	fi

log-header: require-log
	@$(INSPECT) log dump --header-only $(call quote,$(LOG))

log-config: require-log
	@$(INSPECT) log export-config $(call quote,$(LOG))

mcp:
	$(UV_RUN) python mcp_server.py

seed-preview:
	@out=$$(mktemp -d) && $(UV_RUN) python scripts/build_seed.py --output "$$out/seed.db"
