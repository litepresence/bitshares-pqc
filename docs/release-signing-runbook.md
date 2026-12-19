# Release signing runbook

This runbook covers the dual LMS and ML-DSA-87 release signing pipeline. It
explains the key ceremony, the daily signing flow, backup and recovery, key
rotation, and incident response.

The design is in `docs/working/superpowers/specs/2026-12-13-release-signing-hsm-design.md`.
The ordered build steps are in
`docs/working/superpowers/plans/2026-12-13-release-signing-hsm-plan.md`.

## 1. What the pipeline protects

Every release artifact carries two signatures:

- LMS/HSS over SHA-256 (RFC 8554, SP 800-208), a stateful hash-based signature
  that stays secure against a quantum computer.
- ML-DSA-87 (FIPS 204), a stateless lattice signature.

Both signatures must verify before a record counts as a real release
signature. A missing backend fails closed by default. Placeholders require
`--allow-placeholder` and are refused by `--require-real` with exit code 3.

Private keys never sit on disk in plaintext. The LMS private key and its
index ledger are sealed with a non-extractable AES-256-GCM key inside a
PKCS#11 token. SoftHSM 2.6.1 is the token for now. A hardware PKCS#11 module
that supports AES-GCM replaces it without code changes.

## 2. Host requirements

| Item | Version | Notes |
|------|---------|-------|
| OpenSSL | 3.5.0+ | Must list `ML-DSA-87` in `openssl list -signature-algorithms` |
| SoftHSM 2 | 2.6.1 | Provides the PKCS#11 token and the AES-GCM vault key |
| pyhsslms | 2.0.1 | LMS/HSS implementation |
| python-pkcs11 | 0.10.1 | PKCS#11 bindings |

Install the Python packages with the pinned hashes:

```
python3 -m pip install --require-hashes -r tooling/requirements-release-signing.txt
```

Check the host before any ceremony:

```
openssl version
openssl list -signature-algorithms | grep ML-DSA-87
python3 -c "import pyhsslms, pkcs11; print('ok')"
softhsm2-util --module "$BTS_PKCS11_MODULE" --show-slots
```

`REQUIREMENTS.md` has the fallback extraction commands for a host without
root.

## 3. One-time token setup

Run this once on the release-signer host. The PIN is stored in a file that
only the signer account can read.

```
install -m 700 -d /var/lib/bitshares-release/tokens
cat > /etc/bitshares/softhsm2.conf <<'EOF'
directories.tokendir = /var/lib/bitshares-release/tokens
objectstore.backend = file
log.level = ERROR
EOF
export SOFTHSM2_CONF=/etc/bitshares/softhsm2.conf

read -r -s -p "token PIN: " TOKEN_PIN
printf '%s' "$TOKEN_PIN" > /etc/bitshares/hsm-pin
chmod 600 /etc/bitshares/hsm-pin

softhsm2-util --module /usr/lib/softhsm/libsofthsm2.so \
  --init-token --free --label bitshares-release \
  --so-pin "$TOKEN_PIN" --pin "$TOKEN_PIN"
unset TOKEN_PIN
```

Split the PIN with Shamir so a single person cannot unlock the token alone:

```
python3 tooling/secret_sharing.py split \
  --secret-file /etc/bitshares/hsm-pin \
  --threshold 3 --shares 5 \
  --out-dir /media/offline/pin-shares
```

Give one share to each of five custodians. Destroy the plaintext PIN file
after the splits are stored, or keep it in the offline safe. To rebuild the
PIN from any three shares:

```
python3 tooling/secret_sharing.py combine \
  --share /media/a/share-1.bin \
  --share /media/b/share-3.bin \
  --share /media/c/share-5.bin \
  --out /etc/bitshares/hsm-pin
chmod 600 /etc/bitshares/hsm-pin
```

The same procedure protects the backup recovery secret in section 5.

## 4. Key generation ceremony

Do this once per signing key set, in a room with at least two people, on the
offline host. Record who attended.

```
export SOFTHSM2_CONF=/etc/bitshares/softhsm2.conf
export BTS_PKCS11_MODULE=/usr/lib/softhsm/libsofthsm2.so
export BTS_HSM_TOKEN_LABEL=bitshares-release
export BTS_HSM_PIN_FILE=/etc/bitshares/hsm-pin

python3 tooling/release_sign.py keygen \
  --lms-key /var/lib/bitshares-release/keys/lms-release \
  --mldsa-key /var/lib/bitshares-release/keys/mldsa-release \
  --lms-params h10 \
  --out-dir /var/lib/bitshares-release/keygen
```

`h10` allows 1024 signatures. `h5` allows 32 and suits test keys. The
command writes:

- `lms-release.pub` and `mldsa-release.pub`, the public keys.
- `lms-release.prv.enc`, the sealed LMS private key.
- `lms-release.ledger.enc`, the sealed index ledger.
- `mldsa-release.key.enc`, the sealed ML-DSA-87 private key.
- `lms-release.json`, `mldsa-release.json`, and `keygen/release-keys.json`
  with fingerprints and parameters.

Verify the manifest:

```
python3 tooling/release_sign.py inspect \
  --lms-key /var/lib/bitshares-release/keys/lms-release \
  --mldsa-key /var/lib/bitshares-release/keys/mldsa-release
```

Check three things before leaving the room:

1. `lms.max_signatures` is the expected value for the parameter set.
2. `lms.used` is `0`.
3. The `mldsa87.public_key_sha256` in `inspect` matches `release-keys.json`.

Publish the two `.pub` files and `release-keys.json` in the release
repository. Never publish a `.enc` file.

## 5. Backup

Back up the whole key directory, including the sealed `.enc` files and the
ledger. The vault key lives inside the token, so a backup without the token
cannot decrypt anything. That is the point.

```
tar -C /var/lib/bitshares-release -czf /media/offline/keys-$(date +%F).tgz keys
sha256sum /media/offline/keys-$(date +%F).tgz > /media/offline/keys-$(date +%F).sha256
```

Encrypt the archive with a recovery secret split 3-of-5 the same way as the
PIN:

```
head -c 32 /dev/urandom > /media/offline/recovery.key
python3 tooling/secret_sharing.py split \
  --secret-file /media/offline/recovery.key \
  --threshold 3 --shares 5 \
  --out-dir /media/offline/recovery-shares
openssl enc -aes-256-gcm -pbkdf2 -iter 200000 \
  -pass file:/media/offline/recovery.key \
  -in /media/offline/keys-$(date +%F).tgz \
  -out /media/offline/keys-$(date +%F).tgz.enc
```

Store one copy off site. Rehearse a restore every quarter on a scratch host.

## 6. Signing a release

Signing runs through the manual `Release signing` workflow
(`.github/workflows/release-sign.yml`). It only runs on the self-hosted
`release-signer` runner in the `release-signing` environment, so the keys
never touch a GitHub-hosted machine.

Required repository variables:

| Variable | Meaning |
|----------|---------|
| `BTS_PKCS11_MODULE` | Path to the PKCS#11 module |
| `BTS_HSM_TOKEN_LABEL` | Token label, for example `bitshares-release` |
| `BTS_HSM_PIN_FILE` | Path to the PIN file on the runner |
| `SOFTHSM2_CONF` | SoftHSM configuration path |
| `BTS_LMS_KEY_PATH` | LMS key base path |
| `BTS_MLDSA_KEY_PATH` | ML-DSA-87 key base path |

Dispatch the workflow with the version, the ref, and the artifact list. The
job signs every artifact, verifies both signatures with public keys only,
and uploads `release-signatures-<version>`.

To sign by hand on the host:

```
python3 tooling/release_sign.py sign \
  --artifact dist/witness_node \
  --artifact dist/cli_wallet \
  --lms-key "$BTS_LMS_KEY_PATH" \
  --mldsa-key "$BTS_MLDSA_KEY_PATH" \
  --out-dir release_signatures \
  --vault softhsm \
  --require-real
```

Each artifact produces three files: `NAME.lms.sig`, `NAME.mldsa.sig`, and
`NAME.dual.json`. The JSON record holds both digests, both fingerprints,
`real_signatures`, `placeholder_legs`, and the LMS index.

Verify independently with only public keys:

```
python3 tooling/verify_release.py \
  --artifacts-dir release_signatures \
  --artifact-dir dist \
  --lms-pub "$BTS_LMS_KEY_PATH.pub" \
  --mldsa-pub "$BTS_MLDSA_KEY_PATH.pub"
```

Exit code 0 means every artifact passed size, SHA-256, SHA-384, both
signatures, and both fingerprints.

## 7. LMS state management

An LMS key must never sign two different messages with the same one-time
index. `pyhsslms` rewrites the `.prv` file on every signature. The signer
adds a sealed ledger that records the highest reserved index:

1. Reserve the next index in the ledger and seal it.
2. Sign, and seal the advanced private key.
3. Mark the reservation as signed.

A crash between steps burns an index. Burning is safe because a discarded
signature is never released.

A restored `.prv` that is behind the ledger is a rollback. If the gap is four
indices or fewer, the signer burns forward and continues. A larger gap stops
with `LMS rollback detected` and needs a human.

Watch `remaining`. At `h10` there are 1024 signatures. When `remaining` falls
below 100, generate the next key set and publish the new public keys so
clients trust both during the overlap.

## 8. Key rotation

Rotate on schedule or after any suspected exposure.

1. Run the ceremony in section 4 under a new base path, for example
   `lms-release-2027`.
2. Publish the new public keys and fingerprint manifest.
3. Sign the next release with the new keys and, during the overlap, with the
   old keys as well.
4. After the overlap, archive the old sealed keys and destroy the token
   object that sealed them.

Removing the token vault key makes archived `.enc` files unreadable, which
is the intended end state. Keep the public keys and the old dual records so
historical releases still verify.

## 9. Incident response

Suspected token compromise:

1. Stop the release-signing workflow and disable the environment.
2. Generate a new key set on a clean host.
3. Publish a revocation notice naming the old fingerprints.
4. Re-sign the affected release with the new keys.
5. Audit the sealed ledger for unused or reused indices.

Suspected LMS index reuse:

1. Stop signing with that key immediately.
2. Compare the sealed ledger with the published release history.
3. If an index signed two artifacts, treat every artifact at or below that
   index as untrusted and re-release with a new key.

Lost token or lost PIN:

1. Rebuild three PIN shares.
2. Restore the key archive and the token configuration.
3. Run `inspect` and confirm the fingerprints match the manifest before
   signing.

Lost key archive:

The sealed private keys are gone. Generate a new key set, publish the new
public keys, and re-sign the supported releases.

## 10. Verification checklist before publishing

- `verify_release.py` exits 0 for every artifact.
- Every `dual.json` has `"real_signatures": true` and an empty
  `placeholder_legs`.
- The LMS `remaining` value matches the number of signatures since the last
  key generation.
- The published `.pub` fingerprints match `release-keys.json`.
- No `.enc` file or PIN file is in the release output.

## 11. Automated checks

`tooling/tests/test_release_signing.py` runs against a real SoftHSM token,
real `pyhsslms` keys, and real OpenSSL ML-DSA-87 signatures. It covers:

- Vault round-trip, tamper rejection, and non-extractable key attributes.
- ML-DSA-87 sign, verify, one-bit tamper rejection, and private file mode.
- LMS signing, persistence, exhaustion, reserved-index burn, and rollback
  refusal.
- Dual record creation, v1 compatibility, placeholder rules, and fingerprint
  mismatch.
- CLI exit codes 0, 1, 2, and 3.

The `release-signing` job in `.github/workflows/ci.yml` runs these tests on a
clean Debian image with pinned dependencies.
