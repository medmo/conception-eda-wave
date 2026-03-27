# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this workspace is

A Claude Code workspace for **designing Kafka/Avro events** using custom skills and an orchestrator agent. There is no application code, no build system, and no test suite — the output is documentation and Avro schema files (`.avsc`).

## Skills and how to invoke them

Three skills are available via the `/` shorthand or the `Skill` tool:

| Skill | Trigger | Output |
|-------|---------|--------|
| `domain-context-analyser` | Domain description → generate business context | `context-{domain}.md` at project root |
| `eda-event-designer` | Event to design (CONCEPTION) or list to validate (IDENTIFICATION) | `eda-design-{event-kebab}.md` at project root |
| `avro-schema-generator` | Path to an `eda-design-*.md` file | `schemas/{domain}/{event}.avsc` |

The **orchestrator agent** `@event-designer-agent` chains all skills automatically across 4 steps:
1. `domain-context-analyser` → `context-{domain}.md`
2. `eda-event-designer` Mode IDENTIFICATION → validated event list
3. Interactive checklist review with the user
4. `eda-event-designer` Mode CONCEPTION + `avro-schema-generator` per event

## Output file locations

| Artifact | Path |
|----------|------|
| Business context | `context-{domain}.md` (root) |
| Event design doc | `eda-design-{event-name-kebab-case}.md` (root) |
| Avro schema | `schemas/{domain}/{event-name-kebab-case}.avsc` |

## Key reference files

- `.claude/skills/eda-event-designer/assets/eda-design-template.md` — template for event design documents
- `.claude/skills/avro-schema-generator/assets/avro-best-practices.md` — Avro type rules (decimal, uuid, timestamp, etc.)
- `.claude/skills/avro-schema-generator/assets/event-template.avsc` — Avro schema template
- `.claude/agents/event-designer-agent.md` — orchestrator pipeline definition
- `eda_good_practice.md` — **authoritative EDA conventions** referenced by all skills (must exist at root; currently absent — create it if missing)

## EDA conventions enforced by the skills

**Event naming:** `com.{domain}.events.{EntityAction}` — PascalCase, past tense (e.g., `PaiementAccepte`)

**Envelope fields** (always first, before any payload field):
`eventId`, `occurredAt`, `source`, `type`, `correlationId`, `causationId`, `traceId`

**Topic naming:** `{env}.{visibility}.event.{domain}.{entity}-by-{partitionKey}`
- Visibility: `private` | `internal` | `shared` | `external`
- Always propose a `.dlq` sibling topic

**Avro rules:**
- Never `float`/`double` for monetary values → use `{"type":"bytes","logicalType":"decimal","precision":18,"scale":6}`
- Always `timestamp-millis` (UTC) — never `local-timestamp-*`
- Nullable fields: `["null", <type>]` with `null` first and `"default": null`
- All enum types must include an `UNKNOWN` catch-all default symbol
- Every field must have a `"doc"` attribute

**Schema Registry:** `RecordNameStrategy`, compatibility mode `FULL`, auto-registration disabled in production.
