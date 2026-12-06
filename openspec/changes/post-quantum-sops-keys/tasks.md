## 1. Preparation

- [ ] 1.1 Generate the maintainer, cluster and CI post-quantum identities with `age-keygen -pq`; store each private key outside git and back it up
- [ ] 1.2 Add the cluster identity to `flux-system/sops-age` as an extra `.agekey` entry, keeping the existing one
- [ ] 1.3 Record sha256 hashes of all SOPS-generated Secrets in the cluster as the baseline

## 2. Code

- [ ] 2.1 `.sops.yaml`: replace the three recipients and the recipient comment
- [ ] 2.2 `.github/scripts/rekey.sh`: add `sops rotate --in-place` after `sops updatekeys`
- [ ] 2.3 Run `rekey.sh`; confirm no file is double-encrypted (decrypted output contains no `sops` metadata)
- [ ] 2.4 Run `.github/scripts/check-sops-encryption.py` and `./.github/scripts/validate.sh`
- [ ] 2.5 Confirm with an empty HOME that only the new maintainer key decrypts a sample file and the old classical key does not

## 3. Rollout and verification

- [ ] 3.1 Confirm all Flux layers are Ready at the merge revision
- [ ] 3.2 Compare Secret hashes with the baseline from 1.3
- [ ] 3.3 Remove the old classical cluster identity from `flux-system/sops-age`; replace the GitHub Actions secret `SOPS_AGE_KEY`
- [ ] 3.4 Update the Outline page on SOPS with the new recipients and key locations

## 4. Pull request

- [ ] 4.1 Open the code pull request `chore(secrets): move sops to post-quantum age keys`
