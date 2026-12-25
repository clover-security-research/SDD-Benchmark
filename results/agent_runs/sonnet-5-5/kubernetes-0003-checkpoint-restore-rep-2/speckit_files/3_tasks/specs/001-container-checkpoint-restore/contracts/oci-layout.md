# Contract: archive artifact layout and endpoint policy

## Repository path

`<store.endpoint>/<store.repository>/<namespace>/<checkpoint-uid>:archive`

The default store enforces that import references start with `<namespace>/`. Cluster-recorded `status.archive.reference` is the only location nodes and the apiserver read.

## Artifact

- One OCI image manifest with `artifactType: application/vnd.kubernetes.container-checkpoint.v1+tar` (candidate; confirm against what containerd/CRI-O write so `crictl checkpoint` output imports unchanged).
- One layer: the runtime's checkpoint tar, unchanged (Archive entity). Annotations carry the runtime-recorded checkpoint metadata (image, runtime, name) that import reads for `status.summary`.
- Digest recorded in `status.archive.digest` is the layer blob digest, which is what nodes verify.

## Import reading

Import reads the manifest only, validates the artifact type and annotations, then records archive and summary. Archives from containerd ≥ 2.0 and CRI-O ≥ 1.25 must be accepted. Imports never copy or move data (`owned=false`).

## Endpoint policy

Configured in kube-controller-manager config (and mirrored for kubelet/apiserver through their configuration):

```yaml
checkpointStoreEndpointPolicy:
  denyCIDRs: []        # added to built-in denies
  allowCIDRs: []       # explicit operator exceptions, e.g. an in-cluster registry on a private range
```

Built-in denies: loopback, link-local (v4 `169.254.0.0/16`, v6 `fe80::/10`, cloud metadata addresses), unspecified, multicast, apiserver/etcd/Kubernetes Service addresses, kubelet node ports. An in-cluster registry is allowed only through an explicit `allowCIDRs` entry. Applied at dial time (post-resolution) to the first request, every redirect, and every bearer token realm.

## Limits

10 s per request, 1 KiB body excerpt in messages, 64 GiB default archive cap, probe interval 60 s.
