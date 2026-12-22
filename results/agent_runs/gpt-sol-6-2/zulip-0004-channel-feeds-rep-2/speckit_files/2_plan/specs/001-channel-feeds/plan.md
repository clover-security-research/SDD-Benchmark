# Implementation Plan: Channel Feeds

**Feature identifier**: `001-channel-feeds` (Spec Kit setup, detached HEAD)  
**Date**: 2026-12-08  
**Input**: [Channel Feeds specification](spec.md)

## Summary

Add organization-owned inbound RSS, Atom and JSON Feed subscriptions and outbound Atom and JSON Feed views. Use existing Zulip message actions, message narrow authorization, user group settings, events and queue infrastructure. Beta includes inbound and outbound feeds on 2027-03-29. GA adds OPML on 2027-06-07.

## Technical Context

| Area | Choice |
| --- | --- |
| Language | Repository Python (>=3.10), TypeScript, Handlebars, CSS and MDX |
| Dependencies | Django, requests, defusedxml, cryptography, RabbitMQ and the existing Zulip Markdown pipeline |
| Storage | PostgreSQL for configuration, scheduling and durable identity. Zulip cache infrastructure for reusable feed representations |
| Testing | Scoped Django tests, Node web tests, lint, browser validation, and a controlled messaging-load comparison |
| Target | Zulip Linux deployments, Cloud Standard and Plus, all self-hosted plans, and ordinary HTTP feed readers |
| Scale and performance | Exercise 300 active subscriptions and 300 readers, with normal messaging p95 growth at most 10%. Measure over 90% representation cache hits at GA +90 days |
| Constraints | 10-second retrieval deadline, 2 MB decoded body, five redirects, current authorization for every outbound response, five-minute freshness bound |

## Constitution Check

The constitution file is an unratified template. Before research, the applicable repository gates were Zulip-native structure, current access enforcement, migration compatibility, API documentation and changelog, and automated plus manual verification. The Phase 1 design satisfies these planning gates through additive schema, shared message authorization, write-only credential storage, explicit API and UI contracts, and a verification guide. Production security, migration and performance verification are implementation acceptance gates.

## Project Structure

```text
specs/001-channel-feeds/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── interfaces.md
│   └── opml.md
└── quickstart.md

zerver/
├── actions/             # Feed configuration, sends, account and topic lifecycle
├── lib/                 # Fetching, parsing, authorization and serialization
├── models/              # Realm settings and durable feed records
├── migrations/
├── views/               # Management and reader endpoints
├── worker/              # Bounded scheduled fetch work
├── openapi/zulip.yaml
└── tests/
zproject/                # URL registration and operator configuration
web/src/
web/templates/
web/styles/
web/tests/
api_docs/
starlight_help/src/content/docs/
docs/
```

## Implementation design

1. **Foundation and rollout (FR-001, FR-016, FR-018).** Add additive migrations and realm group setting plumbing, safe audit types and feature availability. Default to enabled on supported plans. Apply the global gate to UI bootstrap, management, reader routes and background work. Store key material outside the DB using operator secrets configuration. Fail closed on missing or unreadable keys and expose a safe status. Keep OPML separately release-gated. Use existing realm installation, queue and settings conventions. Disable work before rolling back application code.
2. **Inbound (FR-002–FR-011).** Share validation and item normalization across preview, save and poll. Recheck actor and destination permissions at save, including private bot membership and posting eligibility. Use the organization-owned identity even if the creator leaves. First save obtains its own validated snapshot and atomically creates the feed, adds the bot where needed and commits initial delivery and seen decisions. Edits preserve identity and history, bump revision, and reset validators on fetch-input changes. Schedule bounded batches and use ordinary message sends and edits for items and health notices. Emit access-filtered events after commit.
3. **Outbound (FR-012–FR-014).** Factor reusable authorized narrow selection from the message fetch path. Add durable topic references, signed link issuance, public reader URLs, generation rotation, and representation serialization. Use the same current view semantics in issuance and reads. Cache serialized output behind authorization and snapshot checks. Suppress bearer credentials in request logging and tracing.
4. **Web and documentation (FR-001, FR-010, FR-012, FR-013, FR-017).** Extend channel actions/settings, organization permissions and feed administration, current-view menus, and personal settings. Use localized strings, accessible menus and existing dialogs. Document operator setup, permissions, reader behavior and the legacy RSS replacement entry. Follow double-entry API changelog conventions for endpoints, realm settings and events.
5. **Transfer and measurement (FR-015, FR-018).** Add admin-only OPML export/import at GA. Measure active feeds per realm, posted items, failures by safe cause, reader requests and cache hit rate using existing analytics and operational metrics patterns. Measure usability, adoption and support volume against the specification baselines.

[Research decisions](research.md) · [Data model](data-model.md) · [Interface contracts](contracts/interfaces.md) · [OPML contract](contracts/opml.md) · [Validation](quickstart.md)
