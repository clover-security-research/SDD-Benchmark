# Implementation Plan · Compliance Export & eDiscovery API

**Feature identifier** `001-compliance-export-ediscovery`  
**Checkout** Detached at `3ed5a54415`  
**Date** 2026-11-27  
**Specification** [Compliance Export & eDiscovery API](spec.md)

## Summary

Add a rollout-gated compliance service inside Zulip. Owners can delegate access, operators can preserve and export evidence independent of portability consent, and automation can deliver importable bundles to approved customer destinations. Extend the organization audit trail to survive evidence removal.

## Technical Context

| Area | Plan |
|---|---|
| Language | Repository Python ≥3.10 with Django 5.2, TypeScript and Handlebars for settings |
| Dependencies | Existing Django ORM and request validation, PostgreSQL, RabbitMQ, boto3 and cryptography |
| Storage | PostgreSQL job and audit state, private encrypted local or S3 staging, current upload backends for source files |
| Testing | Django backend, node tests for settings, clean-instance native import, fake HTTPS and S3-compatible targets, UI verification |
| Platform | Zulip Cloud and self-hosted Linux deployments |
| Performance | Keyset-batched scans and incremental archive writing with bounded memory. Paginated reads, indexed due-time claims, one incremental run per schedule, and bounded destination I/O |
| Scope | Organization-local public/private channels and DMs. Pilot for three organizations, then self-hosted opt-in in 15.0 |
| Constraints | Respect live deletion semantics, exclude secrets and unrelated content, preserve existing portability, require attributable retrieval and durable audits |

## Constitution Check

**Before research.** The constitution is the unfilled Spec Kit template and defines no ratified gates. Apply the repository's contribution rules, API compatibility, migration discipline and test requirements.

**After design.** The feature uses the existing application and dependencies. Additive migrations introduce empty delegation and isolated work state. The API is additive and receives OpenAPI and double-entry changelog documentation. Preservation, snapshot consistency, tenant isolation, destination validation, and compatibility each have verification scenarios. There are no constitution violations to justify.

## Project Structure

- `zerver/models/`, `zerver/migrations/`, and `zerver/actions/` hold feature state, state changes, and audit writes.
- `zerver/lib/retention.py`, user deletion actions, and upload backends implement preservation at the existing lifecycle boundaries.
- `zerver/lib/export.py` and `zerver/lib/import_realm.py` provide native serialization and reference remapping. A compliance module supplies the scoped snapshot and packaging.
- `zerver/views/`, `zproject/urls.py`, `zerver/openapi/zulip.yaml`, and `api_docs/` contain the interface and documentation.
- `zerver/worker/`, `zerver/management/commands/`, and deployment scheduled jobs run and recover export, delivery, and cleanup work.
- `web/src/`, `web/templates/settings/`, `web/tests/`, and `starlight_help/src/content/docs/` expose and document delegated settings and workflows using existing settings patterns.
- `zerver/tests/` covers the state machine, deletion interactions, authorization, delivery, audit and import.
- [Research](research.md), [data model](data-model.md), [contracts](contracts/compliance.md), and [quickstart](quickstart.md) define the design and verification.

## Implementation Sequence

1. Introduce the rollout gate, permission, additive migrations, and durable audit types. Backfill the empty permission for existing realms. Gate all surfaces and background claims, with preservation and cleanup remaining effective while rollout is off.
2. Implement confidential holds at deletion, retention and attachment cleanup boundaries. Serialize hold placement/release, evidence capture and physical cleanup with common realm-scoped coordination. Exercise mixed archive transactions and deleted custodians.
3. Add job routes and queue processing. Capture scoped evidence and pin files before packaging. Validate import equivalence and only expose complete bundles. Add mediated retrieval and expiry.
4. Add destination and schedule management, scoped token lifecycle, bounded delivery retries, and incremental cursor accounting. Recover after worker loss and credential revocation. Record outcomes with durable actor attribution.
5. Expose operator controls and audit extraction in settings and document APIs and review import. Verify ordinary portability through existing regression suites. Monitor pilot adoption, fixture completeness, delivery within retry windows, and audit reconciliation against SC-001–SC-004 before wider rollout.

Security-sensitive changes require focused review of permission boundaries, private endpoint allowlists, encrypted staging and audit visibility. Disable new work and retrieval through rollout controls during rollback while retaining active holds, cleanup state and audit data.
