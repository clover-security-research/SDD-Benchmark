# Proposed Hub interfaces

## Browser API

Under `/api/plugin-hub`, use authenticated Grafana requests and standard mutation protections. Derive account from the authenticated context. Require toggle, entitlement, enabled account and organization membership except for eligible admin enrollment. Enforce target ownership before evaluating stack rights. Return 404 for foreign or unavailable resources, 403 for insufficient action, 409 for stale revision or conflict and 422 for invalid input. Errors expose only safe code, corrective message and correlation ID. Paginate lists by opaque account-bound cursor.

| Method and relative path | Caller and behavior |
|---|---|
| PUT /settings | Account admin sets enabled, isolation and concurrency with expected revision. Allow enablement while disabled. |
| GET /catalog, GET /catalog/{entry} | Members receive source-qualified public and private summaries or details, capabilities, publisher, type, version, authority, approval actor/state, manifest, complete inventory, permissions, predecessor diff and safe preview. Public listings without review show unapproved. |
| POST /submissions | Submit permission. Multipart private archive, source, optional template and write-only secret fields, or connected public listing reference resolved server-side. Return 201 with immutable entry ID and digest. Identical replay returns existing entry. |
| POST /catalog/{entry}/approve or /revoke | Curate permission. Require displayed digest and revision. Return decision and actor. No stack grants or trust edits. |
| GET /trust, PUT /trust/{kind}/{id} | Account admin lists or updates sources, internal IDs and key status with expected revision. Show fingerprints and impacted versions. Rotation selects protected signer handles server-side. |
| PUT /stacks/{stack}/consent | Target plugins:install sets automatic provisioning boolean and expected revision. |
| POST /stacks/{stack}/install | Target plugins:install supplies entry ID and optional explicit replace-settings consent bound to configuration revision. Return 202 and deployment ID. |
| PUT or DELETE /stacks/{stack}/pins/{plugin} | Target plugins:install selects approved entry or removes pin with expected revision. Return resulting desired state. |
| GET /stacks/{stack}/deployments, POST /stacks/{stack}/deployments/{job}/retry | Target plugins:install reads progress, installed version, pin and failure reason or retries current eligible work. Return 202 for queued retry. |
| GET /reports | Account admin receives scoped aggregate outcomes, lag, incomplete counts, adoption and pin coverage. |

Use plugins.catalog:submit and plugins.catalog:curate independently. Require idempotency keys for deployment commands scoped to actor, account, target and request digest. Reject mismatched replay. A preview exposes destination, auth mode, public defaults and secret-name booleans only. Never serialize protected refs, raw provider errors or request bodies into logs, traces, audit or analytics.

## Service boundaries

- Deployment provider resolves actor, entitlement, stack binding and current grants. Worker authentication binds account and stack on every claim, renewal, commit and completion. Automated grants cover only consented provisioning or maintenance of managed installations. Recheck initiating rights for manual work.
- Signer accepts an authorized account and canonical private manifest. Return signed bytes and fingerprint only. Verify named key, class, identity, version, exact file map, private root and approved release digest on each load. Public and commercial releases require Grafana authority. Reject unknown policy or mismatches before execution.
- Claim returns job, generation, expiry, fencing token and authenticated release descriptor. Fetch only reviewed variants and authenticated assets. Commit requires matching lease, current enrollment, approval, authority, source, root, target rights, consent where applicable, compatibility and pin. Stale tokens cannot publish or acknowledge. Completion reports generation and safe outcome.
- Resolve required secret versions only for that grant, template and connection via authenticated confidential service transport. Deliver directly to target secure data source inputs. No secrets in queue payloads or browser reads.

## UI behavior

Keep origin badges and authority visible throughout selection. Render escaped review text and verified media only. Offer signing for legacy uploads, independent review actions, one-action install, accessible progress and retry, explicit major selection, pin controls and running-revoked warnings. Show identical safe previews before and after deployment. Hide unavailable actions and omit Hub navigation when unavailable. Keep enrollment discoverable to eligible administrators.
