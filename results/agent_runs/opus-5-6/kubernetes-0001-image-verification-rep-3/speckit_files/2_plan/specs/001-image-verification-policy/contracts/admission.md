# Contract: Admission behavior, observability and configuration

## Evaluation order

1. Ignore anything but Pods and Namespaces. For Namespaces, run only the exemption guard.
2. Wait for policy, binding and trust-bundle informers; if not synced, refuse the Pod.
3. Collect new or changed image slots. None → admit.
4. Select active (policy, binding) pairs for the namespace and Pod. In the three system namespaces only cluster bindings listing the namespace by name count. None → admit.
5. Normalize images and match patterns. None in scope → admit without external calls.
6. Namespace exempt → record, count, admit.
7. For each evaluation: pinning check → resolve keys, trust root and parameters → cache → slot (on a miss) → fetch and verify evidence → expressions. Under Warn/Audit an unpinned tag is resolved first, which also needs a slot.
8. Combine, emit one audit annotation, then warn or deny.

## Outcomes

| Actions | Pass | Fail | Outage + `Fail` | Outage + `Ignore` |
|---|---|---|---|---|
| Enforce | admit | 403 | 403, availability message | admit, fail-open |
| Warn | admit | admit, warning | admit, warning | admit, warning |
| Audit | admit | admit, audit only | admit, audit only | admit, audit only |

`Overloaded` and `BudgetExceeded` under Enforce return 429 with a retry hint when no other evaluation has a definite failure. Every evaluation runs or is accounted for; the first denial in (image slot, policy name) order leads the message, the rest go in `details.causes`. Dry-run behaves identically.

`imageverification_failopen_total` counts only Enforce policies: under Warn/Audit nothing was going to be blocked.

## Messages

```text
image "registry.helios.internal/app:v1" denied by ImageVerificationPolicy "helios-signed": reference has no digest; pin it as registry.helios.internal/app@sha256:<digest>
image "..." denied by ImageVerificationPolicy "helios-signed": no signature from a trusted key was found for sha256:abc...
image "..." could not be verified by ImageVerificationPolicy "helios-signed": the registry did not respond; this is an availability problem, not a signature failure
```

Messages are built from the closed reason set and values the user submitted or the policy declares; remote response text, addresses and credentials never enter them. When API-server credentials were used the third part is always `verification failed` and no resolved digest is given. Warnings append `; Enforce would reject this unpinned reference` where it applies.

## Audit annotation

Key `image-verification.k8s.io/decision`, one per request with an in-scope image:

```json
{"result":"deny","evaluations":[{"policy":"helios-signed","binding":"cluster/helios-signed","image":"registry.helios.internal/app:v1","digest":"sha256:...","result":"fail","reason":"NoTrustedSignature","action":"Enforce","cached":false,"unpinned":false,"failOpen":false}],"exempt":false,"truncated":false}
```

- `binding` is `cluster/<name>` or `<namespace>/<name>`. `detail` (sanitized, no credentials) is added for failures.
- Maximum 128 KiB. When over, drop `detail` first, then passes, and set `truncated` with counts of dropped entries. Denials and fail-open events are always kept: an entry without `detail` is under 2 KiB and there are at most 64. Images longer than 512 bytes after JSON escaping are shortened with a hash.
- An exempt request records the evaluations that would have applied with reason `NamespaceExempt` and no verification.

## Metrics (stability ALPHA)

| Name | Type | Labels |
|---|---|---|
| `imageverification_decisions_total` | counter | `policy`, `action`, `result` (`pass`,`fail`,`outage`) |
| `imageverification_failopen_total` | counter | `policy` |
| `imageverification_cache_hits_total`, `imageverification_cache_misses_total` | counter | none |
| `imageverification_verify_duration_seconds` | histogram | none |
| `imageverification_exempted_total` | counter | none |

The names are used as specified, without the usual `apiserver_` prefix.

## Exemption guard

On create or update of a Namespace (any subresource), if `image-verification.k8s.io/skip` is added, changed or removed, the user needs:

```yaml
rules:
- apiGroups: [policy.k8s.io]
  resources: [imageverificationexemptions]
  verbs: [manage]
  resourceNames: [bootstrap-ns]   # optional; does not cover generateName
```

granted by a ClusterRoleBinding. Otherwise 403.

## Flags

| Flag | Default | Valid |
|---|---|---|
| `--image-verification-timeout` | `10s` | 1s–30s, and less than `--request-timeout` |
| `--image-verification-cache-ttl` | `5m` | 0 (disabled)–1h |
| `--image-verification-default-trust-root` | `sigstore-public` | DNS subdomain |
| `--image-verification-registry-config` | none | Readable docker config JSON; read at start-up |
| `--image-verification-registry-ca-file` | none | PEM with at least one certificate; read at start-up |

Invalid values, or the gate enabled without the API being served, stop start-up with an error naming the flag.

## Limits (FR-018)

| Limit | Value | On excess |
|---|---|---|
| Distinct in-scope images per request | 32 | `LimitExceeded` |
| Evaluations per request | 64 | `LimitExceeded` |
| Evidence items per image (relevant to the policy) | 64 | `LimitExceeded` |
| Manifest or index document | 4 MiB | `LimitExceeded` |
| One evidence blob | 4 MiB | `LimitExceeded` |
| Evidence per request | 16 MiB | `LimitExceeded` |
| CEL | 1,000,000 per expression, 10,000,000 per image and policy | `ExpressionError` |
| Redirects per call | 5 | `RegistryError` |
| Requests verifying at once | 32 overall, 4 per namespace; 1 s wait | `Overloaded` |

A request over the image or evaluation limit is not verified at all: it yields one summary entry in the audit annotation and is denied if any matching policy enforces.

Attestations whose advertised predicate type is not required are skipped before download, so a large SBOM does not consume the budget. The advertised type is only a filter; the signed statement decides.
