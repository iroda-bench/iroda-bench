# Integrate an agent

`IRODA / AGENT INTEGRATION`

This guide is for executable agents evaluated by `agent_benchmark`. Agents modifying the repository should start with [AGENTS.md](../AGENTS.md).

[Magyar](agent.hu.md) · [Run guide](benchmark.en.md) · [MCP reference](mcp.en.md)

## Build and run

1. Install the host dependencies and verify the bundled Docker agent with `uv run --locked pytest -m docker`.
2. Build your executable, dependencies, and any static assets into a Linux image. Start with the [bundled Dockerfile](../environment/Dockerfile) and [Compose file](../environment/compose.yaml). If you extend the bundled build context, allow the new source files in [`.dockerignore`](../.dockerignore) or use a dedicated context. Keep benchmark data, expected answers and credentials outside the agent image and filesystem mounts. Set the `org.opencontainers.image.revision` label to your agent's source revision. The log records image labels with the image ID.
3. In your Compose file, provide a running `default` service with a long-lived command such as `sleep infinity`. Keep the bundled `network_mode: none` for a comparable isolated run. The model and MCP proxies remain reachable on container loopback.
4. Select the model with `--model` as described in the [run guide](benchmark.en.md). Name the harness with `-T harness=<name>` and use it in the log path, `logs/<model>/<name>/`. Give each image or command you compare its own name. Start with a single read case, then try the write case and the complete run.

~~~sh
uv run --locked inspect eval benchmark.py@agent_benchmark \
  --model openai/gpt-4.1-mini --sample-id office-date \
  --sandbox docker:/absolute/path/compose.yaml \
  -T harness=my-agent --log-dir logs/openai_gpt-4.1-mini/my-agent \
  -T 'command=python /app/my_agent.py'
~~~

The Makefile builds the same command and log path:

~~~sh
make eval-agent MODEL=openai/gpt-4.1-mini SAMPLE=office-date HARNESS=my-agent \
  COMPOSE=path/compose.yaml COMMAND='python /app/my_agent.py'
~~~

The runner splits the command into arguments and executes it without a shell. Install wrappers into the image if you need a shell script or a CLI-specific adapter. Review the [reference executable](../environment/example_agent.py) for a complete example.

## Run a bundled harness

Ten ready-made agent CLIs run without an image of your own. Each has its own image, built from the [harness Dockerfile](../harnesses/Dockerfile) with the CLI version pinned, and its own Compose file. The harness name selects both, and the Makefile builds the log path.

~~~sh
make eval-agent MODEL=openai/gpt-4.1-mini SAMPLE=office-date HARNESS=codex
uv run --locked inspect eval benchmark.py@agent_benchmark \
  --model openai/gpt-4.1-mini --sample-id office-date \
  -T harness=codex --log-dir logs/openai_gpt-4.1-mini/codex
~~~

| Harness | CLI | Model interface through the bridge | Host install |
| --- | --- | --- | --- |
| `codex` | `@openai/codex` 0.174.0 | OpenAI Responses | Base install |
| `claude-code` | `@anthropic-ai/claude-code` 2.1.337 | Anthropic Messages | `--extra providers` |
| `gemini-cli` | `@google/gemini-cli` 0.72.0 | Google Gemini | `--extra providers` |
| `opencode` | `opencode-ai` 1.19.6 | OpenAI Chat Completions | Base install |
| `qwen-code` | `@qwen-code/qwen-code` 0.29.4 | OpenAI Chat Completions | Base install |
| `goose` | `@aaif/goose-acp` 1.61.1 | OpenAI Chat Completions | Base install |
| `grok-build` | `@xai-official/grok` 1.0.104 | OpenAI Chat Completions | Base install |
| `dsh` | `@deepseek-ai/dsh` 0.2.2-rc.5 | OpenAI Chat Completions | Base install |
| `pi` | `@earendil-works/pi-coding-agent` 1.8.0 | OpenAI Chat Completions | Base install |
| `freehand` | `freehand-ai` 0.1.2 | OpenAI Chat Completions | Base install |

The bridge needs the Anthropic and Google SDKs on the host for `claude-code` and `gemini-cli`. The Makefile adds `--extra providers` for them. Claude Code is proprietary software, so build its image locally and do not publish it.

The shared [wrapper](../harnesses/run.mjs) only connects the CLI to the benchmark. It passes the case prompt unchanged and adds no instructions. It points the CLI at the model proxy and the IRODA MCP server, gives each trial a fresh home directory, and turns off telemetry and update checks. It removes the built-in tools that act outside the conversation: shell, files, web, images, skills and subagents. Each CLI keeps its own system prompt, loop and conversation-internal tools, such as plans and to-do lists. The [harness tests](../tests/test_harnesses.py) list the extra tools each CLI may offer and fail when an upgrade adds another.

A few CLIs reach the IRODA tools differently. Grok Build offers MCP tools only through its own `search_tool` and `use_tool` meta-tools, so the model looks a tool up before calling it. Qwen Code and pi are set to list the IRODA tools directly, as the other CLIs do, instead of behind a tool search. Goose keeps its `load_skill` tool, which has no switch in 1.61.1 and only returns instructions. DeepSeek Harness (`dsh`) is a developer preview, so pin and compare its version with care. Freehand is the one harness that keeps a shell: its only tool is bash, and it calls MCP servers from bash with `freehand mcp`, as its own first message tells the model. The container has no network, and the trial database and expected results stay outside it, but compare Freehand runs with this difference in mind. The wrapper waits until the MCP port accepts connections before it starts any CLI, because some CLIs connect once at startup and do not retry.

To upgrade a CLI, change its version in the Dockerfile (for Freehand, also regenerate its `requirements.txt`) and run `uv run --locked --extra providers pytest -m harness`. The image labels record the CLI version and the base image, so compare runs by these labels as well as by harness name. Set `NODE_IMAGE` in the environment to build from a registry mirror or another base image. The Node image has no Python and no system CA store, so Freehand takes its Python runtime, and Goose and Grok Build their CA store, from `PYTHON_IMAGE`, which must use the same Debian release as `NODE_IMAGE`. Freehand's Python packages are pinned in [`harnesses/freehand/requirements.txt`](../harnesses/freehand/requirements.txt). Keep harnesses you do not commit in `harnesses/local/`, which git ignores, and run them with `COMPOSE` and `COMMAND`.

## Executable contract

| Interface | Contract |
| --- | --- |
| stdin | One Hungarian task prompt in UTF-8, followed by EOF. |
| stdout | Final answer in UTF-8. The runner trims surrounding whitespace. Emit a single JSON object for tasks that request one. |
| stderr and exit status | Use stderr for diagnostics. The log keeps stderr and the exit status for every trial, up to the last million characters. A nonzero exit is a run error, with the end of stderr included in the error message. |
| `IRODA_MCP_CONFIG` | JSON object for the local Streamable HTTP MCP server. Use `url` and pass any `headers` when connecting. Initialize a session and discover the tools with `tools/list`. The configuration can differ per attempt. |
| `IRODA_MODEL` | The model alias `inspect`. Use it in requests to the model proxy. The host runner selects the real provider model. |
| `OPENAI_BASE_URL` | Local model proxy base URL, including `/v1`. |
| `ANTHROPIC_BASE_URL` | Local Anthropic-compatible proxy base URL. |
| `GOOGLE_GEMINI_BASE_URL` | Local Google-compatible proxy base URL, including `/v1beta`. Remove `/v1beta` for SDKs that add the API version themselves, such as the Gemini SDK. |

Use a placeholder if your SDK requires a key for the loopback proxy. Provider credentials stay on the host in the bundled setup. The reference agent uses the Chat Completions interface and the MCP Python client. Other clients should honor the endpoints supplied by the runner and any limitations of the bridge. A CLI that requires its own login or direct external services may need an adapter. [Inspect Agent Bridge](https://inspect.aisi.org.uk/agent-bridge.html)

## Use the office tools

- Read the case prompt and discover the available tools from the live MCP session. The write tools only appear for write cases. Preserve the exact Hungarian tool and enum names.
- Use `irodai_kornyezet` for the simulated date, returned IDs for subsequent calls, and `kovetkezo_eltolas` to traverse search pages. Check detailed records before relying on amounts or relationships.
- Limit writes to the requested operation. If a response is lost, read the state before repeating a write. A repeated creation can leave two records and fail grading.
- Tool results arrive as text holding one JSON object, as in model mode.
- Keep progress logs on stderr. Use stdout for the requested final result even if the score is based on database state.

The bridge allows direct programmatic MCP calls by the executable. The model-turn limit covers model requests. Tool requests still consume trial time. The host grades the trial before removing its database copy. The grader, expected values, and this guide are outside the runtime prompt. Injecting extra instructions or case-specific answers into an agent changes the configuration being evaluated. Record custom prompts and tools when publishing a result.
