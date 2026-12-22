# Contract: CEL Rule Environment

**Feature**: `001-image-verification-policy` | Covers FR-012(c), FR-013 | Design: [../research.md](../research.md) R13

`spec.rules[].expression` must evaluate to `bool`. `messageExpression` must evaluate to `string`. Compiled with the apiserver base environment (`k8s.io/apiserver/pkg/cel/environment`, `NewExpressions` mode for stored objects at write time, `StoredExpressions` when loaded from informers), with VAP's per-expression cost limit and per-call runtime budget.

Rules run **once per in-scope image per (policy, binding) pair**, only after signature and required-attestation checks (FR-012 a, b) pass.

## Variables

| Variable | CEL type | Content |
|---|---|---|
| `image` | object | `reference` (string, canonical), `registry` (string), `repository` (string), `tag` (string, may be empty), `digest` (string `sha256:…`), `pinned` (bool) |
| `signatures` | `list(object)` | One entry per signature that verified against the pair's effective trust: `keyName` (string, empty for keyless), `issuer` (string, empty for key-based), `subject` (string), `integratedTime` (timestamp, absent for key-based without tlog evidence) |
| `attestations` | `map(string, list(dyn))` | Predicate type → list of predicate bodies (JSON decoded). **Only** attestations whose envelope verified against the pair's trust **and** whose in-toto subject digest equals `image.digest` (FR-012 b, D9). Predicate types not listed in `spec.attestations` are still exposed if verified |
| `object` | `Pod` (typed) | The incoming Pod (or, for `pods/ephemeralcontainers`, the Pod after the update) |
| `oldObject` | `Pod` or `null` | Old Pod on UPDATE |
| `namespaceObject` | `Namespace` (typed) | The Pod's namespace |

No `params`, `request`, or `authorizer` variables in Alpha (trust material is typed, R3; authorizer checks are not needed for image rules).

## Semantics

- Compile/type-check failures ⇒ rejected at write time (FR-008).
- Runtime error, cost-budget exhaustion, or non-bool result ⇒ the rule **fails** (reason `RuleEvaluationError`), never passes; this is a definitive `Fail`, not `Unavailable`, so `failurePolicy: Ignore` does not admit it.
- All rules must be true (logical AND). Message: `message`, else `messageExpression` result, else `rule "<name>" evaluated to false`.

## Examples

```cel
// builder identity in SLSA v1 provenance
attestations['https://slsa.dev/provenance/v1'].exists(p,
  p.runDetails.builder.id == 'https://ci.helios.internal/builder')

// require SBOM for production namespaces only
namespaceObject.metadata.labels['env'] != 'prod' ||
  'https://spdx.dev/Document' in attestations

// keyless: signed from main branch
signatures.exists(s, s.subject.endsWith('@refs/heads/main'))
```
