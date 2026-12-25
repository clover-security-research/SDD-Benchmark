# Phase 0 research — Vault

## Snapshot and execution

**Decision** Use a separate Django job ledger, Celery workers and a Beat sweep registered in apps/api/plane/celery.py. Use PostgreSQL repeatable-read for a single bounded snapshot attempt, cursor batches and private encrypted multipart staging. Pin source file versions or hold deletion leases through copying. Restart an interrupted snapshot from scratch under a new attempt token.

**Rationale** plane/app/urls/exporter.py exposes issue export and plane/utils/exporters/schemas/issue.py describes a narrower inventory. A workspace snapshot needs consistent parent visibility across collections. Database uniqueness survives broker retries.

**Alternatives considered** Extending ExporterHistory couples legacy permissions to Vault. Paging across independent transactions can mix revisions. Measure long transaction age and worker memory during the reference run.

## Custody and access

**Decision** Use managed KMS wrapping and signing via boto3 and established authenticated streaming encryption via a maintained SDK (AWS Encryption SDK for Python, committing framed suite with a KMS keyring). Use a workspace-specific data key wrapped under both KMS keys to protect per-bundle SDK data keys via the SDK raw AES keyring. Keep plaintext keys in worker memory only. Authorize source-side rewrapping to an enrolled target KMS recipient via an authenticated transfer service, bound to one bundle and target.

**Rationale** A fresh bundle key limits transfer scope. Independent trusted source signing keys establish provenance even for recovery. Require custody adapter integration tests including key rotation and historical versions.

**Alternatives considered** Sharing recovery credentials across instances or trusting a signer embedded in an upload fails isolation. Use an opaque expiring read capability backed by a private streaming gateway because generic object URLs cannot guarantee identical reuse and precise cutoff across storage providers.

## Scheduling and connections

**Decision** Use django_celery_beat's installed cron machinery for five UTC fields with explicit range and future occurrence checks. Use a common controlled HTTPS transport for signed S3 requests, GCS XML interoperability credentials, webhooks, HTTPS PUT and URL GET. Resolve all answers, reject any nonpublic result including mapped IPv4 and metadata, connect only to a vetted IP, verify peer, original TLS hostname and SNI. Disable environment proxies, automatic redirects and implicit SDK retries. Repeat checks on every connection and redirect, reject origin changes and cap same-origin redirects at three.

**Rationale** Separate scheduler ticks from durable due slots. Rechecking at dial time prevents resolution changes bypassing form checks.

**Alternatives considered** Per-schedule broker timers complicate pause and deduplication. Unrestricted SDK transports can follow alternate endpoints outside policy.

## Identity and publication

**Decision** Match verified User.is_email_verified email and Account(provider, provider_account_id) only with trusted issuer mapping. Require unique consistent matches and target policy approval. WorkspaceMember and WorkspaceMemberInvite use numeric roles (20/15/5 in plane/app/permissions/base.py). Add a Grants adapter for custom definitions, assignment checks and pending grants, requiring transactional participation. Gate rollout on working Grants, quota, key custody, identity and audit adapters. Reject unavailable required capabilities explicitly.

**Rationale** The checkout has no equivalent custom Grants model. Reuse plane/app/views/workspace/invite.py acceptance with verified recipient checks and post-commit workspace_invitation_task dispatch. Keep immutable files private until committed references authorize access.

**Alternatives considered** Downgrading custom roles loses fidelity. Publishing per batch exposes failed imports. Use database staging and a single final transaction instead.

## Compatibility decisions

**Decision** Define the initial limits and v2/v1 compatibility profile in [bundle.md](contracts/bundle.md). Qualify it with signed partner fixtures before release. Use a typed interpreter with a closed instruction set.

**Rationale** The spec supplies helper limits but no wire encoding, historical samples or expansion thresholds. These are proposed defaults, not claims about deployed formats.

**Alternatives considered** Executable templates and generic archive extraction cannot enforce field and file boundaries.
