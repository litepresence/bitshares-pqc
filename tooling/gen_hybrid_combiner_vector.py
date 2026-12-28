#!/usr/bin/env python3
"""Independent RFC 5869 HKDF-SHA-384 reference for the BTS hybrid combiner.

hybrid_sp800_56c_combine(classical, pq, context, party_u, party_v, L) is
specified as HKDF-SHA-384 with:
    IKM  = classical || pq
    salt = empty (RFC 5869: HashLen zero bytes)
    info = context || party_u || party_v
    L    = output_len

This script computes expected outputs from that specification using only the
Python standard library (hmac + hashlib), independent of fc/OpenSSL and of
the JS/Python SDK implementations. Outputs are pinned in
libraries/fc/tests/crypto/pq_kat_test.cpp.
"""
import hashlib
import hmac

HASH_LEN = 48


def hkdf_sha384(ikm: bytes, salt: bytes, info: bytes, length: int) -> bytes:
    if not salt:
        salt = b"\x00" * HASH_LEN
    prk = hmac.new(salt, ikm, hashlib.sha384).digest()
    okm = bytearray()
    t = b""
    counter = 1
    while len(okm) < length:
        t = hmac.new(prk, t + info + bytes([counter]), hashlib.sha384).digest()
        okm.extend(t)
        counter += 1
    return bytes(okm[:length])


def main() -> None:
    cases = [
        (
            "basic32",
            bytes([0x01, 0x02, 0x03]),
            bytes([0x04, 0x05, 0x06, 0x07]),
            b"ctx",
            b"user",
            b"verify",
            32,
        ),
        (
            "pq_only32",
            b"",
            bytes([0x04, 0x05, 0x06, 0x07]),
            b"ctx",
            b"user",
            b"verify",
            32,
        ),
        (
            "kdf_vector48",
            bytes(range(0x00, 0x20)),
            bytes(range(0x20, 0x40)),
            b"BTS-PQ-1/context",
            b"party-u",
            b"party-v",
            48,
        ),
    ]
    for name, classical, pq, context, party_u, party_v, length in cases:
        ikm = classical + pq
        info = context + party_u + party_v
        out = hkdf_sha384(ikm, b"", info, length)
        print(f"{name} ikm={ikm.hex()} info={info.hex()} out={out.hex()}")


if __name__ == "__main__":
    main()
