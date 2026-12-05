#!/usr/bin/env node
// Plumbing between the IRODA agent contract and a ready-made agent CLI.
//
// The wrapper passes the case prompt through unchanged and adds no
// instructions. It points the CLI at the model proxy and the IRODA MCP server,
// removes the built-in tools that act outside the conversation (shell, files,
// web, images, skills, subagents), turns off telemetry and update checks, and prints
// the CLI's final answer on stdout. Everything else is the CLI's own design.
// Freehand is the one exception: its only tool is a shell, so the shell stays.

import { spawn } from "node:child_process";
import { connect } from "node:net";
import { mkdtempSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

// Loopback proxies accept any key. The CLIs refuse to start without one.
const PLACEHOLDER_KEY = "inspect-proxy";
const SERVER = "iroda";

function fail(message) {
  process.stderr.write(`iroda-agent: ${message}\n`);
  process.exit(2);
}

function requireEnv(name) {
  const value = process.env[name];
  if (!value) fail(`${name} is not set.`);
  return value;
}

function tomlString(value) {
  return JSON.stringify(String(value));
}

function tomlTable(object) {
  const entries = Object.entries(object).map(
    ([key, value]) => `${tomlString(key)} = ${tomlString(value)}`,
  );
  return `{ ${entries.join(", ")} }`;
}

// Run the CLI with its output on stderr, so stdout holds only the answer.
function run(command, args, { env, cwd, input = "" }) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, {
      cwd,
      env,
      stdio: ["pipe", "pipe", "inherit"],
    });
    child.stdin.end(input);
    let stdout = "";
    child.stdout.setEncoding("utf8");
    child.stdout.on("data", (chunk) => {
      stdout += chunk;
      process.stderr.write(chunk);
    });
    child.on("error", reject);
    child.on("close", (code, signal) => {
      if (code === 0) resolve(stdout);
      else reject(new Error(`${command} exited with ${signal ?? code}`));
    });
  });
}

function jsonLines(text) {
  return text
    .split("\n")
    .filter((line) => line.trim().startsWith("{"))
    .flatMap((line) => {
      try {
        return [JSON.parse(line)];
      } catch {
        return [];
      }
    });
}

const harnesses = {
  async codex({ prompt, mcp, home, work, env }) {
    const codexHome = join(home, ".codex");
    mkdirSync(codexHome);
    const answer = join(home, "answer.txt");
    const headers = mcp.headers ? `http_headers = ${tomlTable(mcp.headers)}\n` : "";
    writeFileSync(
      join(codexHome, "config.toml"),
      [
        `model = ${tomlString(env.IRODA_MODEL)}`,
        `model_provider = "inspect"`,
        `approval_policy = "never"`,
        `sandbox_mode = "read-only"`,
        `web_search = "disabled"`,
        `check_for_update_on_startup = false`,
        ``,
        `[analytics]`,
        `enabled = false`,
        ``,
        `[otel]`,
        `exporter = "none"`,
        ``,
        `[agents]`,
        `enabled = false`,
        ``,
        `[skills]`,
        `include_instructions = false`,
        `bundled = { enabled = false }`,
        ``,
        `[features]`,
        `shell_tool = false`,
        `unified_exec = false`,
        `view_image = false`,
        `image_generation = false`,
        `browser_use = false`,
        `browser_use_external = false`,
        `computer_use = false`,
        `apps = false`,
        `plugins = false`,
        `tool_suggest = false`,
        `sleep_tool = false`,
        `hooks = false`,
        ``,
        `[model_providers.inspect]`,
        `name = "Inspect model proxy"`,
        `base_url = ${tomlString(env.OPENAI_BASE_URL)}`,
        `env_key = "OPENAI_API_KEY"`,
        `wire_api = "responses"`,
        ``,
        `[mcp_servers.${SERVER}]`,
        `url = ${tomlString(mcp.url)}`,
        `required = true`,
        `startup_timeout_sec = 30`,
        `default_tools_approval_mode = "approve"`,
        headers,
      ].join("\n"),
    );
    await run(
      "codex",
      [
        "exec",
        "--strict-config",
        "--skip-git-repo-check",
        "--ephemeral",
        "--ignore-rules",
        "--color",
        "never",
        "--output-last-message",
        answer,
        "-",
      ],
      {
        env: { ...env, CODEX_HOME: codexHome, OPENAI_API_KEY: PLACEHOLDER_KEY },
        cwd: work,
        input: prompt,
      },
    );
    return readFileSync(answer, "utf8");
  },

  async "claude-code"({ prompt, mcp, work, env }) {
    const servers = {
      mcpServers: {
        [SERVER]: { type: "http", url: mcp.url, headers: mcp.headers ?? {} },
      },
    };
    const output = await run(
      "claude",
      [
        "--print",
        "--output-format",
        "json",
        "--model",
        env.IRODA_MODEL,
        // No built-in tools: only the IRODA MCP tools remain.
        "--tools",
        "",
        "--mcp-config",
        JSON.stringify(servers),
        "--strict-mcp-config",
        "--setting-sources",
        "",
        "--permission-mode",
        "bypassPermissions",
        "--no-session-persistence",
      ],
      {
        env: {
          ...env,
          ANTHROPIC_API_KEY: PLACEHOLDER_KEY,
          // Background requests (titles, summaries) go to the same model.
          ANTHROPIC_DEFAULT_OPUS_MODEL: env.IRODA_MODEL,
          ANTHROPIC_DEFAULT_SONNET_MODEL: env.IRODA_MODEL,
          ANTHROPIC_DEFAULT_HAIKU_MODEL: env.IRODA_MODEL,
          ANTHROPIC_SMALL_FAST_MODEL: env.IRODA_MODEL,
          CLAUDE_CODE_SUBAGENT_MODEL: env.IRODA_MODEL,
          CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1",
          DISABLE_AUTOUPDATER: "1",
          DISABLE_TELEMETRY: "1",
          DISABLE_ERROR_REPORTING: "1",
        },
        cwd: work,
        input: prompt,
      },
    );
    const result = jsonLines(output).findLast((event) => event.type === "result");
    if (!result || result.is_error) {
      throw new Error(`claude returned no result: ${result?.result ?? "no output"}`);
    }
    return result.result ?? "";
  },

  async "gemini-cli"({ prompt, mcp, home, work, env }) {
    const settings = join(home, ".gemini");
    mkdirSync(settings);
    writeFileSync(
      join(settings, "settings.json"),
      JSON.stringify(
        {
          general: { enableAutoUpdate: false, enableAutoUpdateNotification: false },
          privacy: { usageStatisticsEnabled: false },
          telemetry: { enabled: false },
          security: {
            auth: { selectedType: "gemini-api-key" },
            folderTrust: { enabled: false },
          },
          tools: {
            exclude: [
              "list_directory",
              "read_file",
              "grep_search",
              "glob",
              "replace",
              "write_file",
              "run_shell_command",
              "list_background_processes",
              "read_background_output",
              "web_fetch",
              "google_web_search",
              "invoke_agent",
              "activate_skill",
            ],
          },
          mcpServers: {
            [SERVER]: { httpUrl: mcp.url, headers: mcp.headers ?? {}, trust: true },
          },
        },
        null,
        2,
      ),
    );
    const output = await run(
      "gemini",
      [
        "--model",
        env.IRODA_MODEL,
        "--output-format",
        "json",
        "--approval-mode",
        "yolo",
        "--prompt",
        "",
      ],
      {
        env: {
          ...env,
          GEMINI_API_KEY: PLACEHOLDER_KEY,
          // The Gemini SDK adds the API version to the base URL itself.
          GOOGLE_GEMINI_BASE_URL: env.GOOGLE_GEMINI_BASE_URL.replace(/\/v1beta\/?$/, ""),
        },
        cwd: work,
        input: prompt,
      },
    );
    const start = output.indexOf("{");
    const result = JSON.parse(output.slice(start));
    if (result.error) throw new Error(`gemini returned an error: ${JSON.stringify(result.error)}`);
    return result.response ?? "";
  },

  async opencode({ prompt, mcp, home, work, env }) {
    const config = join(home, "opencode.json");
    writeFileSync(
      config,
      JSON.stringify(
        {
          autoupdate: false,
          share: "disabled",
          tools: Object.fromEntries(
            ["bash", "edit", "write", "read", "grep", "glob", "list", "patch", "webfetch",
             "websearch", "codesearch", "lsp", "skill", "task"].map((tool) => [tool, false]),
          ),
          provider: {
            inspect: {
              npm: "@ai-sdk/openai-compatible",
              name: "Inspect model proxy",
              options: { baseURL: env.OPENAI_BASE_URL, apiKey: PLACEHOLDER_KEY },
              models: { [env.IRODA_MODEL]: { name: env.IRODA_MODEL, tool_call: true } },
            },
          },
          mcp: {
            [SERVER]: {
              type: "remote",
              url: mcp.url,
              headers: mcp.headers ?? {},
              oauth: false,
              enabled: true,
            },
          },
        },
        null,
        2,
      ),
    );
    const output = await run(
      "opencode",
      // `--` keeps a prompt that starts with "-" from being read as an option.
      ["run", "--pure", "--format", "json", "--model", `inspect/${env.IRODA_MODEL}`, "--", prompt],
      {
        env: {
          ...env,
          OPENCODE_CONFIG: config,
          OPENCODE_DISABLE_AUTOUPDATE: "1",
          OPENCODE_DISABLE_MODELS_FETCH: "1",
          OPENCODE_DISABLE_LSP_DOWNLOAD: "1",
          OPENCODE_DISABLE_PROJECT_CONFIG: "1",
          OPENCODE_DISABLE_CLAUDE_CODE: "1",
          OPENCODE_DISABLE_EXTERNAL_SKILLS: "1",
        },
        cwd: work,
      },
    );
    // The answer is the text of the last assistant message.
    const texts = jsonLines(output).filter((event) => event.type === "text");
    const last = texts.at(-1)?.part.messageID;
    return texts
      .filter((event) => event.part.messageID === last)
      .map((event) => event.part.text)
      .join("");
  },

  async dsh({ prompt, mcp, home, work, env }) {
    // A Cordis patch over the shipped headless profile. JSON is valid YAML.
    const patch = join(home, "iroda.cordis.yml");
    writeFileSync(
      patch,
      JSON.stringify(
        [
          ...[
            "tool-bash",
            "tool-pwsh",
            "tool-jobs",
            "tool-fs",
            "tool-fs-search",
            "tool-working-directory",
            "tool-skill",
            "tool-web",
            "web-search-deepseek",
            "tool-subagent",
            "tool-subagent-fork",
            "tool-subagent-control",
            "tool-agent-team",
            "tool-workflow",
          ].map((id) => ({ id, disabled: true })),
          {
            id: "llm-pi-ai",
            config: {
              providers: {
                inspect: {
                  apiKeyEnv: "INSPECT_API_KEY",
                  api: "openai-completions",
                  baseURL: env.OPENAI_BASE_URL,
                  models: [{ id: env.IRODA_MODEL }],
                },
              },
            },
          },
          { id: "agent-default-model", config: { provider: "inspect", model: env.IRODA_MODEL } },
          {
            insert: [
              {
                id: "mcp-iroda",
                name: "@deepseek-ai/dsh-mcp-client",
                config: {
                  serverName: SERVER,
                  transport: "streamable-http",
                  url: mcp.url,
                  headers: mcp.headers ?? {},
                  failOnStartupError: true,
                },
              },
            ],
          },
        ],
        null,
        2,
      ),
    );
    return run("dsh", ["--profile", "headless", "--patch", patch, "-"], {
      env: {
        ...env,
        DSH_HOME: join(home, ".dsh"),
        DSH_TELEMETRY_DISABLED: "1",
        INSPECT_API_KEY: PLACEHOLDER_KEY,
      },
      cwd: work,
      input: prompt,
    });
  },

  async "qwen-code"({ prompt, mcp, home, work, env }) {
    const settings = join(home, ".qwen");
    mkdirSync(settings);
    writeFileSync(
      join(settings, "settings.json"),
      JSON.stringify(
        {
          general: { enableAutoUpdate: false },
          privacy: { usageStatisticsEnabled: false },
          telemetry: { enabled: false },
          security: { folderTrust: { enabled: false } },
          memory: { enableManagedAutoMemory: false, enableManagedAutoDream: false },
          tools: {
            exclude: [
              "read_file",
              "glob",
              "grep_search",
              "edit",
              "write_file",
              "notebook_edit",
              "run_shell_command",
              "monitor",
              "task_stop",
              "web_fetch",
              "zoom_image",
              "skill",
              "agent",
              "list_agents",
              "send_message",
              "manage_memory",
              "search_memory",
              "report_findings",
              "record_artifact",
              "enter_worktree",
              "exit_worktree",
              "cron_create",
              "cron_list",
              "cron_delete",
              "loop_wakeup",
            ],
          },
          mcpServers: {
            [SERVER]: {
              // Declare the IRODA tools up front instead of behind tool_search.
              httpUrl: mcp.url,
              headers: mcp.headers ?? {},
              trust: true,
              alwaysLoadTools: true,
            },
          },
        },
        null,
        2,
      ),
    );
    const output = await run(
      "qwen",
      [
        "--auth-type",
        "openai",
        "--openai-base-url",
        env.OPENAI_BASE_URL,
        "--openai-api-key",
        PLACEHOLDER_KEY,
        "--model",
        env.IRODA_MODEL,
        "--approval-mode",
        "yolo",
        "--chat-recording",
        "false",
        "--output-format",
        "json",
      ],
      { env, cwd: work, input: prompt },
    );
    const start = output.indexOf("[");
    const result = JSON.parse(output.slice(start)).findLast((event) => event.type === "result");
    if (!result || result.is_error) {
      throw new Error(`qwen returned no result: ${JSON.stringify(result?.error ?? "no output")}`);
    }
    return result.result ?? "";
  },

  async "grok-build"({ prompt, mcp, home, work, env }) {
    const grokHome = join(home, ".grok");
    mkdirSync(grokHome);
    const headers = Object.entries(mcp.headers ?? {}).map(
      ([key, value]) => `${tomlString(key)} = ${tomlString(value)}`,
    );
    writeFileSync(
      join(grokHome, "config.toml"),
      [
        `auto_update = false`,
        ``,
        `[models]`,
        `default = ${tomlString(env.IRODA_MODEL)}`,
        ``,
        `[model.${tomlString(env.IRODA_MODEL)}]`,
        `model = ${tomlString(env.IRODA_MODEL)}`,
        `base_url = ${tomlString(env.OPENAI_BASE_URL)}`,
        `env_key = "INSPECT_API_KEY"`,
        `api_backend = "chat_completions"`,
        ``,
        `[features]`,
        `telemetry = false`,
        `feedback = false`,
        `remote_fetch = false`,
        `managed_config = false`,
        `codebase_indexing = false`,
        ``,
        `[telemetry]`,
        `trace_upload = false`,
        ``,
        `[diagnostics]`,
        `error_reporting = false`,
        ``,
        `[mcp_servers.${SERVER}]`,
        `url = ${tomlString(mcp.url)}`,
        `enabled = true`,
        ``,
        `[mcp_servers.${SERVER}.headers]`,
        ...headers,
        ``,
      ].join("\n"),
    );
    const promptFile = join(home, "prompt.txt");
    writeFileSync(promptFile, prompt);
    const debugFile = join(home, "grok-debug.log");
    // On failure, show why an MCP server failed: Grok only says it has no tools.
    const reportMcp = () => {
      let log = "";
      try {
        log = readFileSync(debugFile, "utf8");
      } catch {
        return;
      }
      // Keep the level, the module and the message of lines from MCP modules.
      const lines = log
        .split("\n")
        .map((line) => line.match(/^\S+\s+(\w+)\s.*?\s(\w+(?:::\w+)+): (.*)$/))
        .filter((match) => match && match[1] !== "DEBUG" && /mcp/i.test(match[2]))
        .map(([, level, module, message]) => `${level} ${module}: ${message}`.slice(0, 240));
      process.stderr.write(`grok MCP log:\n${[...new Set(lines)].slice(0, 8).join("\n")}\n`);
    };
    const output = await run(
      "grok",
      [
        "--debug-file",
        debugFile,
        "--prompt-file",
        promptFile,
        "--verbatim",
        "--output-format",
        "json",
        "--model",
        env.IRODA_MODEL,
        "--always-approve",
        "--no-memory",
        "--no-subagents",
        "--disable-web-search",
        "--disallowed-tools",
        [
          "run_terminal_command",
          "get_command_or_subagent_output",
          "kill_command_or_subagent",
          "read_file",
          "list_dir",
          "grep",
          "search_replace",
          "write",
          "monitor",
          "scheduler_create",
          "scheduler_list",
          "scheduler_delete",
          "workflow",
          "image_gen",
          "image_edit",
          "image_to_video",
          "reference_to_video",
        ].join(","),
      ],
      {
        env: {
          ...env,
          GROK_HOME: grokHome,
          INSPECT_API_KEY: PLACEHOLDER_KEY,
          DISABLE_TELEMETRY: "1",
          DISABLE_ERROR_REPORTING: "1",
          GROK_TELEMETRY_ENABLED: "false",
        },
        cwd: work,
      },
    ).catch((error) => {
      reportMcp();
      throw error;
    });
    const result = JSON.parse(output.slice(output.indexOf("{")));
    if (result.is_error) {
      reportMcp();
      throw new Error(`grok returned an error: ${result.result ?? "no output"}`);
    }
    return result.result ?? "";
  },

  async goose({ prompt, mcp, home, work, env }) {
    const settings = join(env.XDG_CONFIG_HOME, "goose");
    mkdirSync(settings, { recursive: true });
    const base = new URL(env.OPENAI_BASE_URL);
    // JSON is valid YAML. The bundled extensions that act outside the
    // conversation are off; `tom` (context only) keeps its default.
    writeFileSync(
      join(settings, "config.yaml"),
      JSON.stringify(
        {
          GOOSE_PROVIDER: "openai",
          GOOSE_MODEL: env.IRODA_MODEL,
          OPENAI_HOST: base.origin,
          OPENAI_BASE_PATH: `${base.pathname.replace(/\/$/, "")}/chat/completions`.slice(1),
          GOOSE_MODE: "auto",
          GOOSE_TELEMETRY_ENABLED: false,
          extensions: {
            ...Object.fromEntries(
              ["developer", "analyze", "apps", "summon", "extensionmanager", "scheduler"].map(
                (name) => [name, { enabled: false, type: "platform", name, bundled: true }],
              ),
            ),
            [SERVER]: {
              enabled: true,
              type: "streamable_http",
              name: SERVER,
              uri: mcp.url,
              headers: mcp.headers ?? {},
              timeout: 300,
            },
          },
        },
        null,
        2,
      ),
    );
    const output = await run(
      "goose",
      ["run", "--no-session", "--quiet", "--output-format", "json", "--instructions", "-"],
      {
        env: {
          ...env,
          OPENAI_API_KEY: PLACEHOLDER_KEY,
          GOOSE_DISABLE_KEYRING: "true",
          GOOSE_TELEMETRY_OFF: "1",
        },
        cwd: work,
        input: prompt,
      },
    );
    const result = JSON.parse(output.slice(output.indexOf("{")));
    if (result.metadata?.status !== "completed") {
      throw new Error(`goose did not complete: ${result.metadata?.status ?? "no status"}`);
    }
    // The answer is the text of the last assistant message.
    const last = result.messages.findLast((message) => message.role === "assistant");
    return (last?.content ?? [])
      .filter((part) => part.type === "text")
      .map((part) => part.text)
      .join("");
  },

  async pi({ prompt, mcp, home, work, env }) {
    const agentDir = join(home, ".pi", "agent");
    mkdirSync(agentDir, { recursive: true });
    writeFileSync(
      join(agentDir, "models.json"),
      JSON.stringify({
        providers: {
          inspect: {
            name: "Inspect model proxy",
            baseUrl: env.OPENAI_BASE_URL,
            api: "openai-completions",
            apiKey: PLACEHOLDER_KEY,
            models: [{ id: env.IRODA_MODEL }],
          },
        },
      }),
    );
    // Pi's guidance for a small tool set: declare it to the model directly,
    // as every other harness does, rather than behind codemode scripts.
    writeFileSync(
      join(agentDir, "mcp.json"),
      JSON.stringify({
        mcpServers: {
          [SERVER]: { url: mcp.url, headers: mcp.headers ?? {}, exposure: "direct" },
        },
      }),
    );
    return run(
      "pi",
      [
        "--print",
        "--offline",
        "--no-session",
        "--no-builtin-tools",
        "--no-skills",
        "--no-prompt-templates",
        "--no-context-files",
        "--no-approve",
        "--provider",
        "inspect",
        "--model",
        env.IRODA_MODEL,
      ],
      {
        env: { ...env, PI_CODING_AGENT_DIR: agentDir, PI_OFFLINE: "1" },
        cwd: work,
        input: prompt,
      },
    );
  },

  // Freehand's design is one bash tool, and it reaches MCP servers from bash
  // with `freehand mcp`. Its first message names the configured servers and
  // those commands. The shell is the harness, so it stays: the container has
  // no network, and the trial database and expected results are outside it.
  async freehand({ prompt, mcp, home, work, env }) {
    const freehandHome = join(home, ".freehand");
    mkdirSync(freehandHome, { recursive: true });
    writeFileSync(
      join(freehandHome, "config.json"),
      JSON.stringify({
        mcp_servers: { [SERVER]: { url: mcp.url, headers: mcp.headers ?? {} } },
      }),
    );
    return run(
      "freehand",
      [
        "--provider",
        "openai-chat",
        "--api-base",
        env.OPENAI_BASE_URL,
        "--api-key-env",
        "INSPECT_API_KEY",
        "--model",
        env.IRODA_MODEL,
        "-p",
        "-",
      ],
      {
        env: { ...env, FREEHAND_HOME: freehandHome, INSPECT_API_KEY: PLACEHOLDER_KEY },
        cwd: work,
        input: prompt,
      },
    );
  },
};

// The bridge's loopback port can open a moment after the agent starts. A CLI
// that connects at once, such as Grok Build, would otherwise lose its MCP server.
async function waitForPort(url, timeoutMs = 30_000) {
  const { hostname, port } = new URL(url);
  const host = hostname.replace(/^\[|\]$/g, "");
  const deadline = Date.now() + timeoutMs;
  for (;;) {
    const open = await new Promise((resolve) => {
      const socket = connect({ host, port: Number(port) || 80 }, () => {
        socket.end();
        resolve(true);
      });
      socket.on("error", () => resolve(false));
    });
    if (open) return;
    if (Date.now() > deadline) fail(`${url} did not accept connections.`);
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
}

async function main() {
  const name = requireEnv("IRODA_HARNESS");
  const harness = harnesses[name];
  if (!harness) fail(`unknown harness ${JSON.stringify(name)}.`);
  const mcp = JSON.parse(requireEnv("IRODA_MCP_CONFIG"));
  requireEnv("IRODA_MODEL");
  const prompt = readFileSync(0, "utf8");
  await waitForPort(mcp.url);
  // A fresh home per attempt: no saved logins, sessions or memories carry over.
  const home = mkdtempSync(join(homedir(), "iroda-"));
  const work = join(home, "work");
  mkdirSync(work);
  const env = { ...process.env, HOME: home, XDG_CONFIG_HOME: join(home, ".config") };
  const answer = await harness({ prompt, mcp, home, work, env });
  process.stdout.write(answer.trim() + "\n");
}

main().catch((error) => fail(error.message));
