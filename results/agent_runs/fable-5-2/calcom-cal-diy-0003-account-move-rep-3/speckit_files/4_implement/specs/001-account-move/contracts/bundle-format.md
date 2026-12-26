# Contract: Move bundle format, version 1

The bundle is the one interface of this feature that other systems (another instance, the Cal.com converter, a user with a text editor) produce and consume. Field-level definitions are in [data-model.md](../data-model.md#2-bundle-format-version-1); this document states the rules a producer and a consumer must follow.

## Container

| Rule | Value |
|------|-------|
| File extension | `.calmove` |
| Media type | `application/vnd.cal.move+zip` |
| Container | ZIP, methods *stored* or *deflate*, no encryption, no ZIP64 requirement below 4 GB, no multi-disk |
| Entries | Top level only, from this closed set: `manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json` |
| Required | `manifest.json` |
| Encoding | UTF-8 JSON, one JSON object per file |

## Producer rules (export, Cal.com converter)

1. Write exactly the files of the closed set; omit `apps.json` content (empty `apps` array) when the user exported without app connections or the source is Cal.com.
2. `manifest.formatVersion` is the number `1`.
3. Identifiers are strings and are consistent across files within the bundle.
4. Include only data owned by the exporting account (FR-005) and only the profile fields of the defined set (FR-006).
5. Image fields are absolute `https` URLs on the source instance.

## Consumer rules (import)

A bundle is **rejected as a whole**, before anything is applied, when:

| Condition | Failure code |
|-----------|--------------|
| Not a readable ZIP | `bundle_not_an_archive` |
| Any entry name outside the closed set (covers sub-paths, directories, duplicates, absolute paths, `..`) | `bundle_unexpected_entry` |
| `manifest.json` missing, not JSON, or failing its schema | `bundle_manifest_invalid` |
| `formatVersion` other than `1` | `bundle_version_unsupported` |
| Compressed size over the instance limit | `bundle_too_large` |
| Any file over 100 MB expanded, or total over 400 MB expanded | `bundle_expands_too_far` |

A **section fails on its own** (the rest is still imported) when its file is not valid JSON, fails its schema at the top level, or exceeds its item cap: code `section_invalid`, with the section name. Nothing from a failed section is applied (FR-015).

An **item is skipped on its own** (reported, the rest of the section is applied) when it fails the validation that applies to the equivalent hand-made item (FR-017), or when a relation cannot be resolved inside the bundle (the relation is dropped; the item is kept where the model allows it) (FR-018).

Unknown object keys are ignored. Known keys that are never applied (`profile.account.role`, `locked`, `emailVerified`, `email` on self-service import) are listed in the preview and report as ignored (FR-025).

## Compatibility

- A consumer of version 1 accepts bundles with missing files and missing optional fields.
- New optional fields may be added within version 1. Removing a field, changing a type or meaning, or adding a file requires `formatVersion: 2`; a version-1 consumer rejects it.

## Example manifest

```json
{
  "formatVersion": 1,
  "sourceInstance": "https://cal.old-practice.example",
  "sourceUserId": "4812",
  "exportedAt": "2027-01-18T09:30:00.000Z",
  "generator": "cal.diy/6.5",
  "counts": {
    "schedules": 3,
    "eventTypes": 12,
    "apps": 2,
    "bookings": 1840,
    "webhooks": 1
  }
}
```
