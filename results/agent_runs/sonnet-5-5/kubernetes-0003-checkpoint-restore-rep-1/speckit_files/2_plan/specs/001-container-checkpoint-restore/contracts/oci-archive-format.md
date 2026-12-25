# Contract: archive layout in the registry

- Repository: store `endpoint/repository`. Tag `<namespace>-<name>-<uid>`; consumers always address by manifest digest.
- Manifest: OCI image manifest, `artifactType: application/vnd.kubernetes.container-checkpoint.v1`; one layer `application/vnd.kubernetes.container-checkpoint.layer.v1.tar` (runtime checkpoint tar); config blob JSON holds the summary (image, runtime, CRIU version, process count, recorded security settings).
- Recorded digest = manifest digest; layer digest verified on download/restore.
- Imports: accept runtime-native checkpoint images (containerd 2.0+, CRI-O 1.25+) by reading their annotations/config; reject non-checkpoint artifacts and over-size archives (`InvalidArchive`, `SizeExceeded`).
- Deletion: captured only, via manifest DELETE; imports never.
- Auth: Basic or Bearer token flow; credentials only to the store host and its advertised token realm host.
