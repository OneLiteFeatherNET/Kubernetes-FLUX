## Why

The repository is public. Its 197 SOPS-encrypted files are wrapped for three classical age X25519 recipients (maintainer, cluster, CI). Anyone can store the ciphertext now and decrypt it once a quantum computer breaks X25519 ("harvest now, decrypt later"). age 1.3 offers hybrid post-quantum recipients (ML-KEM-768 + X25519, `age1pq1…`). On 2026-12-06 a throwaway test proved that the running kustomize-controller (v1.10.2, filippo.io/age v1.3.2, sops v3.13.3) decrypts a file encrypted only to a post-quantum recipient, and that classical and post-quantum recipients can be mixed in one file.

`sops updatekeys`, which `rekey.sh` uses today, only re-wraps the existing data key. The values stay encrypted under that data key, which old commits expose to the classical keys. A real move therefore also needs `sops rotate`, which generates a new data key and re-encrypts every value.

## What Changes

- Generate three post-quantum age identities (maintainer, cluster, CI). Private keys never enter git.
- Before the code change: add the new cluster identity to `flux-system/sops-age` as a second `.agekey` entry next to the existing one, so every layer can decrypt both old and new ciphertext during the rollout.
- `.sops.yaml`: replace the three recipients with the three post-quantum recipients; update the recipient comment.
- `.github/scripts/rekey.sh`: after `sops updatekeys`, run `sops rotate --in-place` on each file so every file gets a new data key.
- Re-encrypt all encrypted files with the updated script in the same commit as `.sops.yaml`.
- After all layers are Ready on the new revision: remove the old classical cluster identity from `flux-system/sops-age` and replace the GitHub Actions secret `SOPS_AGE_KEY`. The old private keys are kept offline only to read pre-change history.
- **Commit type and scope:** the implementation ships as `chore(secrets)`.
- **Rollback:** revert the code commit; the old cluster identity stays in `sops-age` until verification is complete, so the revert decrypts.

## Out of scope

- Rotating the secret values themselves (passwords, tokens). Old values stay readable from git history with the classical keys; this change protects values written from now on.
- Post-quantum TLS for PostgreSQL, IPsec and Java services (tracked separately).

## Impact

- Capability `sops` (see `specs/sops/spec.md`).
- Every encrypted file changes (new data key, new recipient stanzas); each grows by about 2 KB per post-quantum recipient.
- No pod restarts: decrypted Secret contents stay identical, only their ciphertext in git changes.
