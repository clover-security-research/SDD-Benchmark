# Vault implementation validation

## Local evidence on 2026-12-24

- Python 3.12 with uv 0.12.21 imported the pinned SDK and material providers. The original boto3 pin was below the keyring provider minimum. The updated lock resolves boto3 1.35.99.
- Applied the full migration chain including db.0126_vault to clean PostgreSQL 15.7. Django reported no outstanding model changes.
- The final local API run passed 72 tests. The opt-in scale test passed in a separate run. The final web typecheck, targeted OxLint, Ruff and Django system checks passed.
- The Docker test runner passed 56 tests with one opt-in scale test skipped. The stock RabbitMQ container could not access its tmpfs cookie, so this run used a temporary Compose override for its tmpfs and scheduler count. The repository Compose configuration is unchanged.
- Eight Vitest tests passed. Locale synchronization passed for all 22 locales. The repository check completed 56 tasks and the web production build completed 10 tasks including workspace dependencies.
- Local fixtures exercised the AWS Encryption SDK, encrypted scratch, both reader versions, two clones, binary content, attachment remapping, deleted-parent filtering, account verification, capability reuse, range access, expiry, and separate delivery retry. The storage, quota, authorization, Grants and KMS services used test doubles. Local signature tests use generated keys.

## Local benchmark

The synthetic PostgreSQL fixture contains 100,000 issues, one project and zero attachment bytes. A direct worker invocation with no broker backlog took 26.184 seconds from job creation to verified metadata, including 0.008 seconds to claim and 10.296 seconds in snapshot assembly. The archive was 70,366,199 bytes and peak process RSS was 281,124 KiB. The test used local encrypted scratch, 1,000-row batches and 8 MiB upload parts. This is a development baseline. Real broker latency, attachment volume, network storage and partner capacity remain unmeasured.

## External qualification

Hold rollout. No signed partner archive, production adapter credentials, two enrolled instances or partner administrator panel was supplied. The partner load test, browser matrix, cross-instance round trip, deadline checks and six unaided trials remain unverified. Record observed per-scenario counts and require zero fidelity and access defects, under 20 minutes on the fixed partner load and at least five successful administrators out of six before enabling the next cohort.

## Day 90

Set VAULT_AVAILABLE_AT to the timezone-aware availability timestamp and VAULT_ENTERPRISE_COHORTS to the comma-separated enterprise cohorts. Beat checks hourly and records one activation.day90 audit event after 90 days. Divide distinct enabled enterprise workspaces with at least one schedule created during the window by distinct enabled enterprise workspaces at measurement. Count paused schedules once. Report an empty denominator separately. SC-001 passes at 60% or higher. Retain the audit event and record any changes to cohort membership between the deadline and measurement.


## Remaining evidence

- T045 has local tests for recipient binding, identity verification, preserved IDs, atomic rollback and duplicate conflicts. A second enrolled instance running the actual partner entitlement and Grants adapters is unavailable.
- T054 has a reproducible synthetic baseline. No fixed partner fixture or attachment volume is present in the checkout.
- T055 requires the partner fixtures, enrolled deployment and six independent administrators. No browser or participant outcome is inferred from automated tests.
