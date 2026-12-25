# Data Model: Namespaced Admission Webhooks

Group/version: `admissionregistration.k8s.io/v1alpha1`. Both kinds are namespaced, have a `status` subresource, and exist only when `NamespacedAdmissionWebhooks` is on.

## NamespacedValidatingWebhookConfiguration (`nvwc`) / NamespacedMutatingWebhookConfiguration (`nmwc`)

| Field | Type | Rules |
|-------|------|-------|
| `metadata` | ObjectMeta | Namespace must not be excluded (FR-005). At most N configs per namespace (default 10, FR-004). Annotation `admission.k8s.io/paused-until` validated per FR-026. |
| `webhooks[]` | `[]NamespacedValidatingWebhook` / `[]NamespacedMutatingWebhook` | 1–10 entries; names unique and DNS-subdomain-style with at least 3 segments, as cluster-level. |
| `status` | `NamespacedWebhookConfigurationStatus` | System-written only (FR-007). |

### Webhook entry
Fields are those of `ValidatingWebhook` / `MutatingWebhook` v1 (`name`, `rules`, `failurePolicy`, `matchPolicy`, `objectSelector`, `sideEffects`, `timeoutSeconds`, `admissionReviewVersions`, `matchConditions`, plus `reinvocationPolicy` for mutating), except:

| Field | Change |
|-------|--------|
| `namespaceSelector` | **Absent from the type**; a submitted value is rejected by the decoder or strategy with an error naming the field (FR-002). |
| `scope` | enum `Namespace` (default) \| `Team`. Unknown values rejected. |
| `clientConfig` | `NamespacedWebhookClientConfig`: exactly one of `url` or `service`; optional `caBundle`; optional `credentialRef`. |
| `timeoutSeconds` | 1–30, default 10. |
| `failurePolicy` | `Fail` (default) \| `Ignore`. |

### NamespacedWebhookClientConfig
- `url` (string): must be `https://`, no user info, no fragment, host present.
- `service`: `{namespace, name, path, port}`; namespace may be any namespace. Port defaults to 443.
- `caBundle` ([]byte, optional): when empty, system roots are used.
- `credentialRef`: `{namespace (default = config's), name, key}`.

### NamespacedWebhookConfigurationStatus
- `coveredNamespaceCount` (int32)
- `lastCallTime` (*metav1.Time)
- `lastError` (string, max 1 KiB, same text as the user-facing error, never contains credentials)
- `conditions[]` (`Ready`/`TeamScopeActive`: reason says why Team scope is inactive, e.g. namespace unrecognized, no team label)

Status is a derived view; it is overwritten by the status writer and reset by the strategy on user writes.

## Derived (in-memory) entities

| Entity | Fields | Source |
|--------|--------|--------|
| TeamAssociation | namespace, labelValue, recognizedValue, `effectiveTeam` = labelValue if labelValue == recognizedValue, else none | Namespace label (key from plugin config) + annotation `admission.k8s.io/team-recognized` |
| CoverageSnapshot | `map[namespace][]CoveredConfig`, built atomically | configs + namespaces + excluded list + limits |
| CoveredConfig | kind, name, namespace, scope, webhooks (sorted), pausedUntil | config object |
| ResolvedCredential | value (memory only), boundHost, fetchedAt (TTL 5 min) | Secret + publication annotations |
| CallBudget | deadline, callsRemaining | per request |

## Annotation-based state on existing kinds

| Object | Key | Meaning | Write guard |
|--------|-----|---------|-------------|
| Namespace | `admission.k8s.io/team-recognized` | Platform recognition of the team the namespace belongs to; value = team label value | `NamespaceTeamRecognition` plugin: needs verb `recognize-team` on `namespaces` |
| NS*WC | `admission.k8s.io/paused-until` | RFC 3339 time at most 30 min ahead | Registry validation; update authority = `admin` |
| Secret | `admission.k8s.io/published-to` | `ns:<name>` / `team:<value>` list that may reference the Secret from another namespace | Normal Secret write rights |
| Secret | `admission.k8s.io/published-hosts` | Hosts the value may be sent to | Normal Secret write rights |

## Plugin configuration (operator, restart to apply)
`teamLabelKey`, `excludedNamespaces`, `maxConfigsPerNamespace`, `destinationPolicy`, `protectedKeys`, `aggregateTimeout`, `maxCallsPerRequest`. Defaults and bounds are in [contracts/plugin-config.md](contracts/plugin-config.md).

## State transitions

- **Coverage of a Team-scoped config**: `inactive` (own namespace unrecognized or unlabeled) → `active` (recognized) → `inactive` (label changed, recognition removed, or namespace deleted). It falls back to covering nothing outside its own namespace and the status condition gives the reason.
- **Pause**: `unpaused` → `paused(until T)` on a valid write → `unpaused` at T with no write, or earlier if the annotation is cleared. Re-pausing is a new audited write.
- **Credential**: `unresolved` → `cached(≤5 min)` → re-resolved. It is dropped at once if publication or host binding no longer matches.
- **Gate**: off → configs ignored and not served; on again → resumes (FR-032).
