# Contract: Calling the webhook

## Request

- `POST` over HTTPS with an `admission.k8s.io/v1` `AdmissionReview`, the same body cluster-level webhooks receive, including full objects and `userInfo`. **Rules matching Secrets send their contents to the endpoint.**
- The only credential is `Authorization: Bearer <value>` from `authSecretRef`. No client certificate is presented.
- For `service` targets, the TLS server name is `<service>.<namespace>.svc`, and one ready endpoint is dialled directly.
- The `timeout` query parameter carries the remaining time in seconds, as for cluster-level webhooks.

## Response

- 2xx with a valid review whose `uid` matches, up to 3 MiB. Validating webhooks must not return a patch.
- Redirects: at most 3, HTTPS only, 307 or 308 only. `timeoutSeconds` covers the whole chain.
- On a redirect to a different host or port, the credential is dropped unless the Secret's declaration lists that destination.

## Addresses

| Address | `url`, redirect, ExternalName, selectorless Service | Other Services |
|---|---|---|
| Loopback, link-local, unspecified, multicast, API server | Refused | Refused |
| Private, Service, Pod, node | Refused unless in `allowedPrivateCIDRs` | Allowed |
| Public | Allowed | Allowed |

Checks apply to the resolved IP that is dialled. Refusals name the configured host, never the resolved address.

## Mutation limits

| Object | Allowed |
|---|---|
| Most objects | Anything except name, namespace, `apiVersion`, `kind` and UID |
| Status subresources | Never sent to mutating webhooks |
| Namespace objects | Only labels in `approvedNamespaceLabelKeys` |

A patch that breaks a limit is discarded whole. On Namespace objects, denials, failures and discards produce a warning and an audit entry, and the request continues.

## Shared credentials

The owner of a Secret allows use from other namespaces with annotations on that Secret:

```yaml
metadata:
  annotations:
    admission.k8s.io/webhook-credential-namespaces: "payments-prod,payments-dev"   # or "*"
    admission.k8s.io/webhook-credential-destinations: "policy.vendor.example,eu.policy.vendor.example:8443"
    admission.k8s.io/webhook-credential-ca: |     # optional PEM
      -----BEGIN CERTIFICATE-----
```

- Destinations are exact `host[:port]`, port 443 by default, with no wildcards. A Service is written `<service>.<namespace>.svc[:port]`.
- Both the namespace and destination annotations are required. A malformed annotation shares nothing.
- The namespace compared is the **config's** namespace, including for `scope: Team`.
- Changes, rotation and removal take effect within 5 minutes.
