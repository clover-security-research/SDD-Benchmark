---
title: Connect Clusters for Secret Sharing
content_type: task
weight: 30
---

<!-- overview -->

{{< feature-state feature_gate_name="CrossNamespaceSecretSharing" >}}

This page shows how the operators of two clusters allow the cluster `us-east` to import Secrets
from the cluster `eu-central`. The connection has only this direction.

{{< caution >}}
The source cluster cannot check what happens in the consuming cluster. Its administrators can
read everything that is shared with any of its namespaces.
{{< /caution >}}

## {{% heading "prerequisites" %}}

- [Secret sharing is enabled](/docs/tasks/administer-cluster/secret-sharing/configure-secret-sharing/)
  in both clusters.
- kube-controller-manager of `us-east` runs with `--use-service-account-credentials`.
- kube-controller-manager of `us-east` can connect to the API server of `eu-central` directly.
  Proxy settings in its environment are ignored.
- **Each cluster has a unique `--service-account-issuer`.** The issuer is what identifies a
  cluster. Clusters that were created with the default value
  `https://kubernetes.default.svc` cannot be told apart. If two SecretSharingPeers have the same
  issuer, both are refused.
- The API server of `eu-central` can get the keys of the issuer of `us-east`.

<!-- steps -->

## In the source cluster (`eu-central`)

1. Add the consuming cluster to the
   [authentication configuration](/docs/reference/access-authn-authz/authentication/#using-authentication-configuration):

   ```yaml
   apiVersion: apiserver.config.k8s.io/v1
   kind: AuthenticationConfiguration
   jwt:
   - issuer:
       url: https://us-east.example.com
       audiences: ["sharing.k8s.io/peer/eu-central"]
     claimMappings:
       username:
         expression: '"us-east:" + claims.sub'
   ```

   Use exactly this audience, so that tokens for other purposes are not accepted. Always use a
   prefix. Without it, a ServiceAccount of `us-east` would have the permissions of the
   ServiceAccount with the same name in `eu-central`.

2. Permit the controller of the other cluster to ask for shared data:

   ```shell
   kubectl create clusterrolebinding secret-sharing-us-east \
     --clusterrole=system:secret-sharing-peer \
     --user=us-east:system:serviceaccount:kube-system:secret-sharing-controller
   ```

3. Register the cluster. The name is what owners of Secrets use in their exports:

   ```yaml
   apiVersion: sharing.k8s.io/v1alpha1
   kind: SecretSharingPeer
   metadata:
     name: us-east
   spec:
     inbound:
       issuer: https://us-east.example.com
   ```

## In the consuming cluster (`us-east`)

Register the source cluster. The name must be the one in the audience above:

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretSharingPeer
metadata:
  name: eu-central
spec:
  outbound:
    server: https://api.eu-central.example.com
    caBundle: LS0tLS1CRUdJTi... # base64 encoded PEM
```

The certificates in `caBundle` are the only ones that are trusted. If the server redirects
requests, list the other addresses in `redirectServers`. Redirects to other addresses are
refused.

## Set the refresh period

The consuming cluster asks for changes every 60 seconds, plus or minus some variation. You can
change that with the flag `--secret-sharing-remote-refresh-period` of kube-controller-manager.
The minimum is 10 seconds. With more than 60 seconds, changes can take longer than two minutes.

## Troubleshoot a connection

The import reports `RemoteUnavailable`, and `status.remoteFailure` has the category:

| Category | Check |
|---|---|
| `Connection` | `server` and the network |
| `Certificate` | `caBundle` |
| `Authentication` | The authentication configuration: issuer, audience, and whether the keys can be fetched |
| `Access` | The ClusterRoleBinding, and `inbound.issuer` of the SecretSharingPeer |
| `Redirect` | `redirectServers` |
| `Server` | The API server, and whether it serves `sharing.k8s.io/v1alpha1` |
| `InvalidResponse` | Whether `server` is a Kubernetes API server with a compatible version |

Details, such as the address of a refused redirect, are only in the log of
kube-controller-manager.

## Disconnect a cluster

1. In the source cluster, delete the SecretSharingPeer, the ClusterRoleBinding and the entry in
   the authentication configuration. Deleting the SecretSharingPeer alone stops all deliveries.
2. In the consuming cluster, delete the SecretSharingPeer. Its imports report
   `PeerNotConfigured`.
3. Rotate everything that was shared. Existing copies remain in the consuming cluster.
