# Plugin Hub Quickstart Validation

This guide describes the end-to-end checks for the implemented stack integration. It uses a test control-plane client and test signing keys so no real account, plugin artifact, or credential is required. The entity and lifecycle expectations are in [data-model.md](data-model.md); the API shape is in [contracts/plugin-hub-stack-api.yaml](contracts/plugin-hub-stack-api.yaml) and the control-plane boundary is in [contracts/control-plane-client.md](contracts/control-plane-client.md).

## Prerequisites

- Grafana repository dependencies installed for Go and frontend development.
- A test Grafana configuration with Plugin Hub enabled and a test Enterprise/Cloud entitlement.
- A fake Plugin Hub control-plane service with two isolated accounts and two stacks in the first account.
- Test signed plugin archives for a valid account key, a different/untrusted key, a modified file, an unregistered origin, and an unsigned internal plugin.
- A test Secrets Manager backend with inspection support for encrypted/write-only values.

## Focused validation

Run the targeted backend and UI suites once they are added by the implementation:

```bash
go test ./pkg/services/pluginhub ./pkg/api -run TestPluginHub
pnpm exec jest --no-watch --watchAll=false public/app/features/plugins/hub
```

If the implementation changes generated definitions, run `make gen-feature-toggles`; if it changes `apps/plugins` resource schemas, run `make gen-cue` and commit generated sources with the schema update.

Expected result: all targeted suites pass. Backend cases must cover account isolation, license/feature gates, role checks, lifecycle transitions, safe redirect/source validation, key rotation, signature/file verification, secret redaction, and failed-update preservation. UI cases must cover review visibility, source/signature labels, install confirmation, credential field descriptions, and pin state.

## End-to-end scenarios

1. **Submit and review a private version**
   - Create an active account public key and register the artifact origin.
   - Submit a valid signed archive using `POST /api/plugins/hub/submissions`.
   - Confirm the version appears as `submitted`, while an identical `(pluginId, version)` is rejected as a conflict.
   - Read the review and confirm it contains the manifest summary, safe file paths and digests, requested permissions, and a diff when a prior approved version exists.
   - Attempt approval with an author-only role and expect `403`; approve with a curator and expect `approved` plus an audit event.

2. **Install and verify in an eligible stack**
   - List eligible stacks, choose one from the same account, and request installation of an approved public and private plugin.
   - Confirm the stack's `apps/plugins` desired resource is reconciled and the plugin becomes available only after digest, allowed origin, manifest, trusted key, and per-file checks succeed.
   - Repeat with a modified archive, unknown key, bad signature, unregistered host, and redirect to an unregistered host. Each attempt must fail without changing the active version.

3. **Check account separation and eligibility**
   - As a member of account A, confirm catalog entries, trust keys, templates, internal IDs, and eligible stacks from account B cannot be listed, fetched by identifier, or changed.
   - Disable the feature or remove eligible entitlement and expect Hub routes to return unavailable/forbidden while existing local plugin APIs and installed plugins continue working.

4. **Apply shared settings without disclosing secrets**
   - Install a plugin with a template containing public settings and required credential fields.
   - Confirm the review UI shows the public values and field names but never a credential value.
   - Confirm the credential is stored through secret handling, and catalog, install, error, audit, and telemetry responses contain no plaintext secret.

5. **Reconcile fleet updates and pins**
   - Install version `1.0.0` on two stacks; pin the first stack and leave the second opted in to updates.
   - Approve `1.1.0` and confirm only the unpinned stack advances after verification. A failed/interrupted update must leave the last verified version active for that stack and not block the other.
   - Approve a new major version and confirm automatic update does not cross the major version. Clear the pin and confirm the stack can advance under the update policy.
   - Revoke a version and confirm new installs and updates reject it while an existing installation remains until an explicit admin action.

6. **Verify air-gapped behavior**
   - Configure custom registered sources and local-only/disabled telemetry.
   - Install from an available local source and observe that no plugin content or telemetry request leaves the instance. An unavailable source must fail safely without activating an unverified plugin.

## Full repository validation

After focused scenarios pass, run the relevant repository CI targets selected by maintainers. The feature plan intentionally does not replace the existing plugin installer, signature, API, access-control, or frontend test suites; those suites should remain green to prove the additive behavior does not regress instance-local plugins.
