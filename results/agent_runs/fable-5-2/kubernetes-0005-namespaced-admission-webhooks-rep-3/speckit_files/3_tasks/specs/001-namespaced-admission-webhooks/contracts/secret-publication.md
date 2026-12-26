# Contract: Credentials and Secret publication

## Reference

`webhooks[].clientConfig.authSecretRef` names `{namespace, name, key}`. The value at `key` is sent as `Authorization: Bearer <value>`. Leading and trailing whitespace is trimmed; an empty value counts as missing.

## Same-namespace Secret

| When | Condition |
|---|---|
| Write | The writer is authorized to `get` that Secret. The Secret need not exist yet. |
| Call | `status.lastWriter` is still authorized to `get` it, and the Secret and key exist. |

## Cross-namespace Secret (published)

The Secret's owner publishes it with two annotations. Both are required.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: vendor-token
  namespace: platform-policy
  annotations:
    admission.k8s.io/webhook-allowed-namespaces: "claims-prod,claims-staging"   # or "*"
    admission.k8s.io/webhook-allowed-hosts: "policy.vendor.example"
data:
  token: ...
```

| When | Condition |
|---|---|
| Write and call | Destination is a `url`, never a `service`. |
| Write and call | The Secret's namespace is not in `excludedNamespaces`. |
| Write and call | `webhook-allowed-namespaces` is `*` or lists the config's namespace. |
| Write and call | `webhook-allowed-hosts` lists the URL's host exactly (case-insensitive, no port, no wildcard). |
| Call | The Secret and key exist. |

Anyone who can update the Secret can publish or unpublish it; nobody else can. Recipients of a published token should be regarded as able to learn it: they choose the path on the allowed host, and the host sees the token.

## Lifetime

- A resolved value is cached for at most 5 minutes. Rotation, unpublication, deletion and loss of the writer's access all take effect within that time.
- A failed resolution is cached for 10 seconds.

## Failure behaviour

- No request is sent without the credential the config asks for.
- The call counts as failed and follows `failurePolicy` (always ignored for Namespace objects).
- Error text is fixed and does not say which condition failed or whether the Secret exists:
  `credential "<ns>/<name>" is not available to this webhook`.

## Where the value may go

- To the configured host, and to redirect targets on that host or its subdomains over `https`.
- Nowhere else: not into the config, status, events, error messages, logs, metrics or audit entries. Echoed response bodies are redacted before truncation.
