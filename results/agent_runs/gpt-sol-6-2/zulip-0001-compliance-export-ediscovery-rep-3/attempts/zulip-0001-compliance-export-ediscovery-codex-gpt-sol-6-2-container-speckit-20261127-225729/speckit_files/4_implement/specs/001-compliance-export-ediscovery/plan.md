# Implementation Plan for Compliance Export & eDiscovery API

**Feature** — `001-compliance-export-ediscovery` (detached checkout)
**Date** — 2026-11-27
**Specification** — [spec.md](spec.md)

## Summary

Add a realm-scoped compliance API, owner delegation, confidential evidence preservation, portable asynchronous exports, and recurring customer delivery. Integrate with Zulip's archive, import, and worker systems. Keep compliance authorization and audit records distinct from ordinary exporting and administration.

## Technical Context

| Area | Design |
| --- | --- |
| Language | Repository Python baseline (3.10+) and TypeScript/Handlebars for owner delegation |
| Dependencies | Django ORM and API views, PostgreSQL, RabbitMQ workers, boto3 and existing HTTP client |
| Storage | Realm-scoped PostgreSQL state, private encrypted local or S3 artifact storage |
| Testing | Targeted Django, Node and browser checks, plus a clean-instance import |
| Platform | Zulip Cloud Linux deployments and self-hosted Zulip Server |
| Project type | Existing Zulip server and web app |
| Performance | Keyset batches, bounded staging memory and I/O, capped concurrent jobs, paginated lists. Limit snapshot lifetime and monitor database age and hold storage growth |
| Constraints | Exact cutoff, revocable retrieval, confidential holds, transactional checkpoint, complete-or-fail packaging and secret-free audit |
| Rollout | Default off. Enable for three Cloud design partners in Q1 2027, then make opt-in available for Server 15.0. Measure scheduled adoption, completeness escalations, and 99% run delivery within retry window from redacted counters and operator follow-up |

## Constitution Check

**Before research and after design** — The constitution file is an unratified template. Its example principles impose no gates. The design follows the repository's existing app structure, Django migration conventions, API changelog and help documentation requirements, and targeted regression testing. Review the permission boundaries, irreversible deletion paths, append-only audit lifecycle, and migration rollback before rollout. No constitution exceptions were identified.

## Project Structure

```text
specs/001-compliance-export-ediscovery/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── api.md
    └── bundle.md

zerver/
├── actions/                 # transactional holds, jobs, delivery and audit
├── lib/                     # scope, evidence, serialization and storage
├── models/                  # registered Django models
├── migrations/              # additive schema and bounded backfill
├── views/                   # typed REST handlers
├── worker/                  # deferred work consumption
├── management/commands/     # due work and compatible review import
├── openapi/zulip.yaml       # schemas and endpoint definitions
└── tests/                   # permission, lifecycle and import tests
zproject/                    # routes and deployment settings
web/src/                     # owner permission settings
web/templates/settings/      # group selection UI
web/tests/                   # delegation and visibility coverage
api_docs/                    # API changelog and examples
docs/production/             # provisioned storage, keys and egress
starlight_help/src/content/docs/ # delegation and operator guidance
```

## Design and rollout sequence

1. Add nullable or empty-default schema, per-realm capability checks, and owner delegation. Initialize new realms and backfill existing realms before enabling. Publish only the group-setting metadata needed for delegation. Test owners and administrators without membership, ordinary operators, inactive accounts and cross-realm IDs.
2. Integrate participation history, source change recording, and evidence preservation with send/edit/move/reaction/attachment, membership, destructive account changes, archive and purge paths. Backfill recoverable history in batches. Hold activation and destructive cleanup must serialize at the evidence boundary. An active hold protects matching message data without changing recipient-visible deletion. Release removes only that hold's protection. Gate enrollment on preservation and data-coverage checks.
3. Implement worker cutoff acquisition, staged projection, importable bundle, and revocable retrieval. Use post-commit notifications with a durable scanner to repair lost dispatches. Enforce job state and generation before publishing artifacts. Test mutation during collection, incomplete sources, missing blobs, cancellation and clean-instance round trip.
4. Implement schedule and delivery state, scoped automation, and compliance audit export. Use deterministic per-run delivery identifiers, transactional audit events, and bounded retries. Validate customer egress routes and crypto configuration before enrollment. Disabling rollout denies public access and pauses new collection and delivery. Preservation, expiry and cleanup remain operational for existing state.
5. Document new endpoints in OpenAPI and both API changelog locations. Document enabling the feature, storage and egress setup, the owner UI, and review import. Run the [validation guide](quickstart.md) before enabling partners.

See [research](research.md), [data model](data-model.md), [REST and delivery contract](contracts/api.md), and [bundle contract](contracts/bundle.md).
