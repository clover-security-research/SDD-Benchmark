# Organization Connection Management Contract

External backend connections are managed from the organization's Actions settings. The web UI is the first-release management interface; no new public REST API is planned.

## Authorization and feature gate

- Every list, create, edit, test, grant, disable, and delete action requires organization-owner permission.
- When `ACTIONS.EXTERNAL_SECRETS_ENABLED` is false, the connection page and mutation handlers are unavailable, and workflow resolution is denied before any provider call.
- Existing Gitea-managed Actions secrets remain usable under their current policy.

## Connection fields

| Field | Contract |
|---|---|
| Name | Required organization-unique identifier used by workflow references. |
| Backend type | `vault` or `aws-secrets-manager`. Unsupported values are rejected. |
| Endpoint | Vault base URL. AWS derives its service endpoint from the region unless an approved custom endpoint is supported by configuration. |
| Authentication | Vault auth mount, role, audience, and optional namespace; or AWS region, role ARN, and audience. Use the Gitea job OIDC identity. Sensitive optional fields are write-only and encrypted at rest. |
| Passthrough | Disabled by default; enabled only for Vault roles that issue revocable, path-limited tokens. AWS passthrough is unavailable in the first release. |
| State | Enabled or disabled. Disabled connections cannot resolve workflow references. |
| Health | Latest reachability/authentication check and check time. Health does not grant access to every path. |

## Grant rules

Owners grant one or more tuples of repository, environment, and allowed path prefix. Repository `All` means every repository in the organization; environment `Any` means jobs without an environment or with any environment. A job is authorized when a single tuple matches its repository, evaluated environment, and expanded backend path. Path prefix comparison respects segment boundaries. A policy update takes effect on the next secret request and before any cache lookup.

## User-visible operations

The settings page supports:

1. Create a connection and submit role/authentication configuration.
2. Validate the endpoint and authenticate with the selected provider without reading a secret value.
3. Add or remove repository/environment/path grants.
4. Review health, grant state, and sanitized resolution history.
5. Update, disable, re-enable, or delete a connection.

On edit, a saved credential is represented only as configured; the form never returns its stored value. A replacement credential is used only when the owner explicitly submits one. Provider errors shown in the UI are sanitized and omit response bodies, tokens, secret values, and lease handles.

## Initial route shape

The intended route group is under `/{org}/settings/actions/external-secrets`, adjacent to existing Actions settings. It uses organization settings authorization and the normal Gitea web forms/CSRF handling. Route names may follow neighboring Gitea conventions during implementation; the behaviors and permission checks above are normative.
