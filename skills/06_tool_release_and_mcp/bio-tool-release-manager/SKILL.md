---
name: bio-tool-release-manager
description: Open-source bioinformatics tool, web server, and MCP server release manager — standardizes READMEs, API/MCP schemas, changelogs, semantic versioning, privacy checks, and publication-ready GitHub release notes.
---

# Bio-Tool, Web Server & MCP Release Manager

Use this skill when packaging, documenting, auditing, or releasing an open-source bioinformatics toolkit, web portal, or MCP server (such as **ZymeKit** / **ZymeScientist**).

## 1. Standard Repository README Structure

Every public bio-tool README should deliver immediate usability within 60 seconds:
1. **Header**: Exact-case tool name, crisp 1-sentence value proposition, banner image (light editorial style), license / version / Python / platform badges.
2. **Overview & Key Features**: Bullet list of real implemented capabilities (no roadmap vaporware).
3. **Quickstart Installation**: Deterministic Conda/Mamba or `pip` commands with exact tested versions and hardware requirements (CPU vs GPU VRAM).
4. **Minimal Working Example**: Copy-pasteable Python API, CLI, and MCP JSON invocation producing verifiable real output.
5. **Inputs & Outputs Contract Table**: Exact parameter names, types, defaults, units, and output schema fields.
6. **Databases / Weights & Provenance**: Official download commands, sources, and licensing notices (note clearly if academic registration is required).
7. **Citation & License**: Exact BibTeX / DOI for the tool and wrapped upstream methods.

## 2. API / Docs / MCP Synchronization Checklist

Whenever adding, renaming, or removing a tool/operation, update all layers together in the same release:
- Tool directory: `api.py`, `schema.json`, `README.md`, `install.sh`, `requirements.txt`, `example.py`, `examples/request.json`, `test_api.py`
- Shared registries: `tools/catalog.csv`, `databases.json`, MCP `server.py` (when adding new MCP functions)
- Documentation site: `docs.json`, MDX tool/database pages, banners, redirect stubs for renamed paths
- **Verify zero stale links or removed tool references** across README, catalog, and Docs site.

## 3. Security & Privacy Hygiene (Pre-Push Gate)

Before committing or tagging a public release, verify **NONE** of the following are tracked:
- Private machine paths inside public metadata (`databases.json`, `README.md`, `schema.json`) — keep local paths strictly inside gitignored `local.json`
- API keys, tokens, passwords, SSH hosts/credentials, `.env` files, or private user inputs/outputs
- Large Conda environments, model weights (`.pt`, `.safetensors`, `.npz`), temporary logs, or build caches

```bash
# Quick pre-release secret & private-path audit
git status --short
git diff --cached | grep -nE "(/home/<user>/|/mnt/<volume>/|OPENAI_API_KEY|HF_TOKEN|GITHUB_TOKEN|BEGIN .* PRIVATE KEY|password=)" || echo "Clean"
```

## 4. Semantic Versioning & Keep-a-Changelog

- **Versioning (`vMAJOR.MINOR.PATCH`)**:
  - `MAJOR`: Breaking CLI / Python API / MCP schema change
  - `MINOR`: New tools, databases, MCP endpoints, or backward-compatible features
  - `PATCH`: Bug fixes, path/env fixes, documentation and performance improvements
- **Changelog format (`CHANGELOG.md`)**: Group under `Added`, `Changed`, `Fixed`, `Removed`, `Verified`.

## 5. GitHub Release Notes Template

```markdown
## vX.Y.Z — YYYY-MM-DD

### Highlights
- **Added**: <concise bullet with exact tool/database names & counts>
- **Fixed**: <real bug fixed + impact>
- **Changed**: <any API, catalog, or docs change>

### Verification Summary
- Test command: `<exact command>`
- Environment: `<Python version / GPU / OS>`
- Known limitations: `<license-gated tools, external API dependencies, or untested platforms>`
```
