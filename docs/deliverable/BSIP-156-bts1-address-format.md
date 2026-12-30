# BSIP-156: BTS-1 Address Format (BTS-KA-1 Address Encoding)

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Informational  
**Created:** 2026-12-29  
**Spec Section:** 4.6 (Key-Addressed Transfer Address Format), §6.2 (PQ Key Address Codec)

## Abstract

This BSIP defines the `bts1` bech32m address format for post-quantum key hashes in BitShares Fork 3. A `bts1` address encodes a 20-byte PQ key hash (SHA-384([tag][data])[:20]) using bech32m encoding with HRP `bts`. The address is used in `key_transfer` operations (op 81) to identify the recipient PQ key hash without publishing the raw PQ public key.

## Motivation

BitShares classical addresses use base58 with a `BTS` prefix and RIPEMD-160 checksum. Post-quantum keys use SHA-384-based key hashes with a different checksum construction. The `bts1` bech32m format provides:

- **Error detection:** Bech32m checksum detects character substitutions, transpositions, and insertions
- **Case insensitivity:** Lowercase-only encoding avoids case confusion
- **Human readability:** HRP `bts` prefix identifies the address as a BitShares PQ key hash
- **Forward compatibility:** Bech32m is designed for future extensibility

## Address Format

A `bts1` address encodes a 20-byte PQ key hash:

```
bts1<38 alphanumeric characters>
```

Total length: 42 characters (3-character HRP + `1` separator + 38 data characters).

The 20-byte payload is the SHA-384 truncated key hash: `SHA-384([tag_byte][key_data])[:20]`.

## Encoding

1. Compute the PQ key hash: `hash20 = SHA-384([tag][data])[:20]`
2. Convert to 5-bit groups: `convertbits(hash20, 8, 5)`
3. Compute bech32m checksum: `poly = polymod(hrp_expand("bts") || data_5bit || [0,0,0,0,0,0]) ^ 0x2bc830a3`
4. Append 6 checksum symbols in 5-bit form
5. Encode: `hrp + "1" + charset[data_symbol]` for each symbol

## Decoding

1. Verify HRP is `bts` (case-insensitive, normalized to lowercase)
2. Find the `1` separator
3. Decode all characters after `1` using the bech32m charset
4. Verify the bech32m checksum: `polymod(hrp_expand("bts") || all_symbols) == 1`
5. Convert 5-bit groups back to 8-bit bytes
6. Verify the result is exactly 20 bytes

## Examples

| Description | Address |
|-------------|---------|
| ML-DSA-87 key hash (example) | bts1q... |
| SLH-DSA-128s key hash | bts1q... |
| SHA-256 commitment hash | bts1q... |

## Security Considerations

- **Checksum strength:** Bech32m checksum detects all substitution errors, all transposition errors, and all insertion/deletion errors of up to 4 characters
- **Case folding:** Lowercase-only encoding prevents case confusion attacks
- **HRP verification:** The `bts` HRP prevents confusion with other bech32m address formats (Bitcoin `bc1`, Ethereum `0x`, etc.)

## Implementation

Implemented in `repos/bitshares-js`:
- `lib/ecc/src/pqAddress.js` — `derivePqAddress(pq_key)` and `parsePqAddress(addr)`

Implemented in `repos/python-bitshares`:
- `bitsharesbase/pq/address.py` — `derive_pq_address(pub_key)` and `parse_pq_address(addr)`

## Test Vectors

| Input | Output |
|-------|--------|
| ML-DSA-87 public key (2592 bytes) | bts1q... |
| SHA-384([0x00][mldsa_pk])[:20] | 20-byte key hash |

## References

- [BIP-350: bech32m address format](https://github.com/bitcoin/bips/blob/master/bip-0350.mediawiki)
- [BSIP-154: Key-Addressed Transfers](./BSIP-154-key-addressed-transfers.md)
- [BSIP-137: Variant Public Key and Signature Types](./BSIP-137-variant-types.md)