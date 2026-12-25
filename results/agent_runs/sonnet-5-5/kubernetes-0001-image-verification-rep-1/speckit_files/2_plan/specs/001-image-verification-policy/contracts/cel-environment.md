# Contract: CEL environment for attestation expressions

Evaluated once per (image, attestation) with the shared admission CEL cost limits (FR-018).

| Variable | Type | Content |
|----------|------|---------|
| `image` | object | `reference`, `host`, `repository`, `digest`, `pinned` (bool) |
| `attestations.<name>` | object | for each declared attestation: `predicateType`, `predicate` (dyn map, parsed JSON), `subjectDigests` (list of string) |
| `object` | object | the Pod |
| `namespaceObject` | object | the Pod's Namespace |

Rules: expression must be bool; a missing attestation of a declared type makes the policy fail for that
image without evaluating; predicate JSON over 1 MiB is a verification failure with reason `AttestationTooLarge`;
runtime CEL errors are treated as deny (not governed by `failurePolicy`, which covers infrastructure only).
`params` is deliberately not exposed: parameter objects carry keys, which must not be readable by expressions.
