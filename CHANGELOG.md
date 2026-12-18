# Changelog

## v0.1.0 — 2026-12-17

Initial release.

- Recursive scan that groups files by size, then by SHA-256, in a background thread.
- Tree view of duplicate groups with reclaimable space.
- Reveal a file in the system file manager.
- Move selected files to an app-owned trash folder instead of deleting.
- Safety check that keeps at least one copy per group.
