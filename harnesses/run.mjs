#!/usr/bin/env node
// Plumbing between the IRODA agent contract and a ready-made agent CLI.
//
// The wrapper passes the case prompt through unchanged and adds no
// instructions. It points the CLI at the model proxy and the IRODA MCP server,
// removes the built-in tools that act outside the conversation (shell, files,
// web, images, skills, subagents), turns off telemetry and update checks, and prints
// the CLI's final answer on stdout. Everything else is the CLI's own design.

import { spawn } from "node:child_process";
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
};

async function main() {
  const name = requireEnv("IRODA_HARNESS");
  const harness = harnesses[name];
  if (!harness) fail(`unknown harness ${JSON.stringify(name)}.`);
  const mcp = JSON.parse(requireEnv("IRODA_MCP_CONFIG"));
  requireEnv("IRODA_MODEL");
  const prompt = readFileSync(0, "utf8");
  // A fresh home per attempt: no saved logins, sessions or memories carry over.
  const home = mkdtempSync(join(homedir(), "iroda-"));
  const work = join(home, "work");
  mkdirSync(work);
  const env = { ...process.env, HOME: home, XDG_CONFIG_HOME: join(home, ".config") };
  const answer = await harness({ prompt, mcp, home, work, env });
  process.stdout.write(answer.trim() + "\n");
}

main().catch((error) => fail(error.message));
