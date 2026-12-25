# Contract: Decision semantics

## Order of evaluation for a Pod request

1. Collect new and changed images. None: admit.
2. If policies are not yet loaded: reject.
3. Namespace annotated `image-verification.k8s.io/skip: "true"`: admit, record `Skipped`.
4. Select applicable invocations. Cluster bindings are ignored in the three control-plane namespaces.
5. For each image, keep invocations whose policy patterns match. None: that image is out of scope.
6. Evaluate each remaining (image, invocation). All are evaluated, so one response reports every problem.
7. Combine as below, then write the audit annotation, metrics and warnings.

## Classification

| Condition | Outcome |
|---|---|
| Connection refused or reset, DNS failure, image timer expired, HTTP 5xx or 429 after all credentials | `Unavailable` |
| TUF fetch failure with no usable root | `Unavailable` |
| No valid signature; wrong key, identity or digest | `Fail` |
| Attestation missing, untrusted, for another image, or expression not true | `Fail` |
| HTTP 401, 403 or 404 after all credentials | `Fail` |
| Address refused by policy; TLS verification error; disallowed redirect | `Fail` |
| Malformed content, or a content or CEL cost limit exceeded | `Fail` |
| Parameter missing with `Deny`, empty, malformed, unreadable or not synced | `Fail` |
| Policy fails to compile, or its trust object is missing or malformed | `Fail` |
| Unparseable image reference | `Fail` |
| Request budget exhausted | `Fail` |
| Concurrency or memory limit reached | `Limited` |

Anything not listed is `Fail`. `Unavailable` is a closed list, so a new error type cannot cause fail-open.

A parameter missing with `parameterNotFoundAction: Allow` produces no invocation for that binding. A binding without `paramRef` to a policy with `paramKind` is `Fail`.

## Outcome to decision

| Outcome | `Enforce` | `Warn` | `Audit` |
|---|---|---|---|
| `Pass` | admit | admit | admit |
| `Fail` | **403** | admit + warning | admit |
| `Unavailable`, `Fail` policy | **403** | admit + warning | admit |
| `Unavailable`, `Ignore` policy | admit, fail-open | admit + warning, fail-open | admit, fail-open |
| `Limited` | **429**, `Retry-After: 1` | admit + warning | admit |

Every outcome is audited whatever the action. If any (image, invocation) gives 403, the response is 403; otherwise if any gives 429, it is 429.

## Tags

| | `Enforce` | `Warn`, `Audit` |
|---|---|---|
| Tag only | `Fail`. The digest is resolved for the message only: best effort, at most 2s, not a condition of the decision | Resolved and verified, and also reported as something `Enforce` would reject |
| Tag and digest | Digest used, tag ignored | Same |

## Messages

```text
image "registry.helios.internal/web:v3" rejected by ImageVerificationPolicy "company-signed": image must be referenced by digest; use registry.helios.internal/web@sha256:...
image "registry.helios.internal/web@sha256:..." rejected by ImageVerificationPolicy "company-signed": no signature from a trusted key was found; sign the image with a key trusted by this policy
```

The parts are fixed: image, policy, reason, corrective action. The only free text is the policy author's `attestations[].message`. For `Unavailable`, the reason names the registry or trust service host.
