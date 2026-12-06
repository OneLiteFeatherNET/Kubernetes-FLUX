## ADDED Requirements

### Requirement: Secrets are encrypted to post-quantum recipients only

THE repository SHALL encrypt every SOPS-managed file to hybrid post-quantum age recipients only, under a data key that was never wrapped for a classical recipient.

#### Scenario: Recipient check

- **GIVEN** `.sops.yaml` lists three `age1pq1…` recipients
- **WHEN** `.github/scripts/check-sops-encryption.py` runs
- **THEN** every encrypted file carries all three post-quantum recipients and no classical `age1` recipient

#### Scenario: Fresh data key

- **GIVEN** a file encrypted before this change
- **WHEN** it is re-encrypted by `rekey.sh`
- **THEN** its `sops.mac` and every `ENC[...]` value differ from the previous commit, and its decrypted content is unchanged

#### Scenario: Cluster decrypts

- **GIVEN** the change is merged
- **WHEN** Flux reconciles every layer
- **THEN** all layers are Ready at the merge revision and the hash of every applied Secret matches before and after
