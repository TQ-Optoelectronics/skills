# Security / 安全回報

Use the maintainer address shown in the [catalog](docs/catalog.md) or, after public setup, GitHub private vulnerability reporting if enabled. If both are pending, keep a private draft and contact the maintainer through an existing private channel. Include versions, impact and a sanitized minimal example. Public Issues are for ordinary bugs and feature work. A maintainer should acknowledge receipt, assess scope, coordinate fixes and agree on disclosure timing privately.

Treat plugin manifests, hooks, MCP settings, templates and scripts as runnable supply-chain material. Review before installing or merging. Pull-request CI is read-only and uses no deploy credentials. Check binary assets manually for private data and review the Git history before any first push. The local scanner detects common patterns and redacts their values. [Publication checks](docs/release.md)
