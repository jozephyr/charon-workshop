# Symphonic Development Workshop — charon

Welcome! This is the hands-on repository for the **Symphonic Coding & Product
Development** workshop. You'll connect your IDE's AI agent to **{zeph}** over MCP
and run an automated `/feature` planning pipeline against this project.

> You never need to push anything back. The pipeline writes plan artifacts to
> your **local** clone only. Experiment freely.

---

## 1. Clone & open

```bash
git clone https://github.com/jozephyr/charon-workshop.git
cd charon-workshop
```

Open the `charon-workshop` folder in **Cursor**, **Windsurf**, or **VS Code + Cline**.

## 2. Shared API key (sandbox only)

Everyone uses this exact key. It is scoped to a throwaway sandbox project — safe
to share.

```
zeph_pk_db8469c653b42c0139fdf39bba198a669dad9a5aa5497975547ed081433ff4ae
```

## 3. Connect your IDE to the {zeph} MCP server

**MCP URL:** `https://vaoyyk6w59.execute-api.us-east-1.amazonaws.com/v1/mcp`

<details open>
<summary><b>Cursor</b> — create <code>.cursor/mcp.json</code></summary>

```json
{
  "mcpServers": {
    "zeph": {
      "url": "https://vaoyyk6w59.execute-api.us-east-1.amazonaws.com/v1/mcp",
      "headers": { "X-API-Key": "zeph_pk_db8469c653b42c0139fdf39bba198a669dad9a5aa5497975547ed081433ff4ae" },
      "type": "remote"
    }
  }
}
```
</details>

<details>
<summary><b>Windsurf</b> — edit <code>~/.codeium/windsurf/mcp_config.json</code> (note: <code>serverUrl</code>, not <code>url</code>)</summary>

```json
{
  "mcpServers": {
    "zeph": {
      "serverUrl": "https://vaoyyk6w59.execute-api.us-east-1.amazonaws.com/v1/mcp",
      "headers": { "X-API-Key": "zeph_pk_db8469c653b42c0139fdf39bba198a669dad9a5aa5497975547ed081433ff4ae" }
    }
  }
}
```
</details>

<details>
<summary><b>VS Code + Cline</b> — MCP Servers icon → Configure → add to <code>cline_mcp_settings.json</code></summary>

```json
{
  "mcpServers": {
    "zeph": {
      "type": "streamableHttp",
      "url": "https://vaoyyk6w59.execute-api.us-east-1.amazonaws.com/v1/mcp",
      "headers": { "X-API-Key": "zeph_pk_db8469c653b42c0139fdf39bba198a669dad9a5aa5497975547ed081433ff4ae" }
    }
  }
}
```
</details>

Save, then refresh/restart the MCP server so it connects.

## 4. Install the {zeph} Covenants extension

The extension ships in this repo: [`zeph-covenants-0.2.0.vsix`](./zeph-covenants-0.2.0.vsix).

1. Command Palette (`Cmd/Ctrl + Shift + P`)
2. Run **Extensions: Install from VSIX…**
3. Select `zeph-covenants-0.2.0.vsix`
4. Command Palette → **Developer: Reload Window**

The **{zeph}** panel appears in the Activity Bar with a tree of all 15 covenants.

## 5. Confirm access

- In your agent chat, confirm the `zeph` MCP server is connected (green) with tools listed.
- Ask it to run `query_covenant` with `covenant_type: "vision"` — you should get the Vision covenant back.
- Or run `/onboard` to load the full governance context.

## 6. Run the `/feature` pipeline

In your agent, run:

```
/feature
  id: 042
  name: dark-mode-toggle
  description: Add a user-facing dark/light theme toggle persisted per user.
```

The pipeline runs four stages — **research → spec → plan → tasks** — one at a
time. After each stage it stops and waits: reply **`proceed`** to advance. You
are the conductor.

Artifacts land under `specs/features/042-dark-mode-toggle/`.

Want to keep going? Run `/feat-execute 042` to implement the tasks — still
governed by the covenants every step of the way.

---

*Humans compose the score. AI performs the symphony.*
