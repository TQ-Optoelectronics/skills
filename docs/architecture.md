# Architecture / 架構

```text
marketplace.json                 Canonical identity, versions and plugin membership
.agents/plugins/marketplace.json OpenAI / Codex catalog (generated)
.claude-plugin/marketplace.json  Claude Code catalog (generated)
plugins/<plugin>/plugin.json    Agent Plugins 1.0 portable manifest (generated)
plugins/<plugin>/.claude-plugin/plugin.json   Claude native manifest (generated)
plugins/<plugin>/skills/<skill>/SKILL.md      Canonical Agent Skill
docs/lifecycle.md               Shared lifecycle template
docs/catalog.md                 Generated plugin and skill catalog
docs/templates/                 Sources for the generated bilingual README
tools/                          Local inventory, generation, checks and packaging
tests/                          Deterministic CLI regression checks
.github/                        Collaboration forms and read-only CI
```

Stable slug plus per-plugin MAJOR.MINOR.PATCH identifies a package. Marketplace tags capture a release of the whole catalog. The repository URL derives from GitHub organization and repository rather than acquiring another manually maintained field. Both native manifests discover the same `skills/` tree. Each Skill carries generated lifecycle data and a copy of this project's guide so that standalone Skill ZIPs retain it. A dedicated end-user Lifecycle Manager would require an extra install, so each Skill points to its bundled guide instead.

## Register components

- Skill-only: create `plugins/<slug>/skills/<skill>/SKILL.md`, use Agent Skills frontmatter and add its slug to the plugin's `skills` in `marketplace.json`. Keep linked references, templates and scripts under that Skill for standalone packaging.
- MCP-only: set `"mcp": true` with `"skills": []` and author a real `mcp.json` at the plugin root. A combined plugin uses both. Native Claude `.mcp.json` is generated. The shared generator supports stdio with `command`, `args`, `env` and HTTPS Streamable HTTP or SSE with optional environment-referenced headers. Test runtime choice, trust and consent in both hosts. OAuth host extensions and stdio working directory need an explicitly reviewed host-specific implementation.
- Optional host components: declare individually reviewed OpenAI extension fields in the plugin's `openai` config or native Claude fields in `claude`, such as path-valued hooks or agents. Keep any referenced files within the package. Validate against the platform's component reference and test the correct install surface. Automatic hooks and MCP declarations can run commands or access data.
- Deprecated packages stay discoverable with migration notes via `status: deprecated` and `replacement`. A removed slug needs a documented migration and an accessible old tag.

The first package is deliberately skills-only. Inventory and unlicensed copies live outside the Git root. The project needs Python and Git for maintenance. Users of a skills-only package need only a compatible host.
