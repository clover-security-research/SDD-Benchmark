# Account Move research and decisions

## Execution and rollout

**Decision** Register account-move in packages/features/flags/config.ts, read the global FeaturesRepository setting and distinguish absent overrides from explicit false. Use release defaults off on 2027-02-22 and on with v6.5 on 2027-04-05. Extend packages/features/tasker/tasker.ts and tasks/index.ts with ID-only work and a periodic reconciliation and purge job.

**Rationale** A durable SQL work record survives closed browsers, missed enqueue and duplicate dispatch. Keep cleanup and deletion live when disabled. Let confirmed jobs finish, suspend unconfirmed retrieval and reject new starts, downloads, confirms and reruns.

**Alternatives considered** Request-bound workers lose progress. A date-only switch changes older installations and can erase operator decisions.

## Portability and proof

**Decision** Use Node crypto authenticated encryption with fresh per-export random transfer key and per-record nonce, binding source, exporter, credential ID and app type. Give owner a recovery code alongside file download, carry it in the copied link fragment for automatic destination extraction before fetching. Protect it like the link and never send fragments upstream. Require the code only to restore grants. With no code, explicitly preview skipped grants and reconnection. Use only owned encryptedKey through the credentials keyring. Adapt packages/features/credentials/services/CredentialDataService.ts to require encryption success before persistence. Legacy unprotected grants need local reconnection.

**Rationale** Instance keyrings differ. A ZIP containing its own plaintext decryption key offers no separate protection. A complete link remains sensitive. Verify a separate signed assertion in profile.json against operator-pinned issuer keys covering canonical email, verified state, subject, export ID and validity window. Require destination mailbox proof for signup absent independent assurance of the presenter’s identity (use a fresh trusted issuer challenge bound to the signup session for immediate entry). Never derive trust from the manifest. Allow edits to unrelated sections.

**Alternatives considered** Sharing instance master keys expands exposure. Trusting editable flags or a replayable assertion alone lets a copied file establish identity. Signing the entire ZIP as a prerequisite breaks subsets.

## Transport and storage

**Decision** Use streaming fflate (0.8.2 present transitively in yarn.lock, declare directly after approval), private encrypted shared volume accessible to web and workers, and local Avatar storage for validated images. Wrap packages/lib/ssrfProtection.ts validation with resolved-address pinning on each hop, including image and API pagination. For self-hosted exceptions require exact operator-approved origin and address range. Keep metadata endpoints forbidden. Never use the E2E bypass in policy tests.

**Rationale** Serverless local temporary files cannot support cross-worker retries. Bound actual bytes during ingress and inflation independently. Use an in-request Cal.com adapter, paginating into encrypted normalized staging before releasing the temporary key. Validate API response fixtures for hosted and configurable deployments.

**Alternatives considered** Base64 RPC uploads multiply memory. Automatic redirects lose policy checks. Persisting a key for workers violates its lifetime.

## Persistence and delivery

**Decision** Use serializable per-step transactions, stable source maps and durable unique mail intents. Require delivery adapter idempotency by intent ID for automatic resend after uncertain acknowledgement. Otherwise reconcile ambiguous delivery before retry.

**Rationale** Booking.uid is globally unique, Booking.eventTypeId optional and Webhook.active defaults true in packages/prisma/schema.prisma. Explicit owner checks, nullable associations and disabled writes are necessary.

**Alternatives considered** Normal booking creation invokes external effects. A single move transaction cannot preserve successful steps. Queue uniqueness alone cannot guarantee exactly one invitation.
