# Contract: Pages, actions and remote API

Covers FR-001–FR-006, FR-013–FR-015, FR-043–FR-048, FR-050. Roles: **reader** (read access), **maintainer** (reader named on this pool), **admin** (Administer). A maintainer of pool A is only a reader on pool B.

All paths are relative to the controller root. Everything under `/agent-pools/` except `POST /agent-pools/{pool}/enroll` requires read access before anything else is evaluated.

## Pages (GET, never change state, never cause outbound calls)

| Path | reader | maintainer | admin |
|------|:------:|:----------:|:-----:|
| `/agent-pools/` (list; admin also sees *New pool* and *Protected labels*) | ✔ | ✔ | ✔ |
| `/agent-pools/{pool}/` (Overview) | ✔ | ✔ | ✔ |
| `/agent-pools/{pool}/agents` | ✔ (no actions) | ✔ | ✔ |
| `/agent-pools/{pool}/bootstrap` | ✔ (placeholder instead of token) | ✔ (default token filled in) | ✔ |
| `/agent-pools/{pool}/activity` | ✔ (no hook response content) | ✔ | ✔ |
| `/agent-pools/{pool}/tokens` | ✘ 403 | ✔ | ✔ |
| `/agent-pools/{pool}/settings` | ✘ 403 | ✔ (admin-only fields read-only) | ✔ |

## Actions (all `POST`, crumb required, refused for `GET`)

| Path | Who | Effect |
|------|-----|--------|
| `/agent-pools/createPool` | admin | create pool (and its default token) |
| `/agent-pools/configureProtectedLabels` | admin | set instance-wide protected labels; sweeps ungranted pools |
| `/agent-pools/{pool}/configSubmit` | maintainer: maintainer fields only; admin: all fields | a non-admin request that changes ceiling, maintainers, name or granted labels is refused as a whole (403), nothing saved |
| `/agent-pools/{pool}/doDelete` | admin | delete pool after confirmation |
| `/agent-pools/{pool}/tokens/create` | maintainer | create token; the response page shows the value once |
| `/agent-pools/{pool}/tokens/{id}/revoke` | maintainer | revoke |
| `/agent-pools/{pool}/tokens/{id}/removeAgents` | maintainer | remove agents whose latest enrollment used this token |
| `/agent-pools/{pool}/agents/{agent}/disconnect` | maintainer | only if `{agent}` is a member of `{pool}`, else 404 |
| `/agent-pools/{pool}/agents/{agent}/remove` | maintainer | as above |
| `/agent-pools/{pool}/agents/{agent}/keep` | maintainer | as above; set/unset *Keep* |
| `/agent-pools/{pool}/testHook` | maintainer | send sample hook call; result shown to the caller only |

Form-validation endpoints (`check*`) are `POST`, permission-checked like the field they validate, and never contact the hook address.

## Remote API

`GET /agent-pools/api/json|xml` and `GET /agent-pools/{pool}/api/json|xml`, with the usual `depth`, `tree` and (XML) `xpath` parameters. Visibility is decided per property for the caller, so no parameter combination widens it.

| Property (pool) | reader | maintainer / admin |
|-----------------|:------:|:------------------:|
| `name`, `description`, `labels`, `agentCeiling`, `agentCount`, `onlineCount`, `utilisation` | ✔ | ✔ |
| `metrics` (enrollments/min, refusals by reason, hook duration, enrollment→first build) | ✔ | ✔ |
| `agents[]`: `name`, `status`, `labels`, `executors`, `enrolledAt`, `tokenNote`, `image`, `lastBuild`, `keep` | ✔ | ✔ |
| `activity[]` (all fields except `restrictedBody`) | ✔ | ✔ |
| `activity[].restrictedBody` | absent | ✔ |
| `bootstrap.snippets[]` (`kind`, `text`) | ✔ with `<ENROLLMENT_TOKEN>` placeholder | ✔ with default token |
| `bootstrap.defaultToken` | absent | ✔ |
| `tokens[]`: `id`, `prefix`, `note`, `createdBy`, `createdAt`, `expiresAt`, `maxUses`, `uses`, `state`, `default` | absent | ✔ |
| `settings` (executors, remote root, retention, accepted reported labels, hook `url`, `whenUnreachable`, `hasSharedSecret`, maintainers, granted protected labels) | absent | ✔ |
| non-default token values; hook shared secret | never | never |

The agent's connection secret is not part of any pool API output; it remains available where it is today (the node's own page, under the existing per-agent permission).

## Rendering rule

Every value that originated from a machine or a hook (names, hostnames, labels, facts, reasons, response headers and bodies) is output as escaped text in HTML and as string values in JSON/XML.
