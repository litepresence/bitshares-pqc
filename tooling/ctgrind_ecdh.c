/* ctgrind/valgrind harness for the secp256k1 ECDH constant-time scalar
 * multiply. Marks the private scalar undefined after parsing and runs the
 * scalar multiply + output serialization. Memcheck reports any branch or
 * memory address depending on the secret scalar.
 *
 * Build (from bitshares-core/libraries/fc):
 *   gcc -O2 -g \
 *     -I vendor/secp256k1-zkp -I vendor/secp256k1-zkp/src \
 *     -I /workspace/tooling/valgrind_local/usr/include \
 *     -DUSE_FIELD_10X26 -DUSE_FIELD_INV_BUILTIN \
 *     -DUSE_NUM_NONE -DUSE_SCALAR_8X32 -DUSE_SCALAR_INV_BUILTIN \
 *     /workspace/tooling/ctgrind_ecdh.c -o /workspace/tooling/ctgrind_ecdh
 * Run:
 *   VALGRIND_LIB=/workspace/tooling/valgrind_local/usr/libexec/valgrind \
 *     /workspace/tooling/valgrind_local/usr/bin/valgrind \
 *     --error-exitcode=42 --track-origins=yes \
 *     /workspace/tooling/ctgrind_ecdh
 */
#include <stdio.h>
#include <string.h>
#include <valgrind/memcheck.h>

#include "secp256k1.c"

static int hexval(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static int parse_hex(unsigned char *out, size_t n, const char *hex) {
    size_t i;
    for (i = 0; i < n; i++) {
        int hi = hexval(hex[2 * i]);
        int lo = hexval(hex[2 * i + 1]);
        if (hi < 0 || lo < 0) return 0;
        out[i] = (unsigned char)((hi << 4) | lo);
    }
    return 1;
}

int main(int argc, char **argv) {
    /* Vector 0 from tests/crypto/ecdh_ct_vectors.hpp plus a second key. */
    static const char *priv_hex[2] = {
        "5642bcb6036aad5761b9c43a1e71ffc41154727b5844835cf027fd8990b08135",
        "59c27b9f2d7b6f8b955c24cf5a261a1edc25de842a96139104695c5cf3ea47b7"
    };
    static const char *pub_hex[2] = {
        "0274528555f618d0fc2a0f56dd327258516438a06d4242b2fe5290f6f8054903e4",
        "03f575e2c3071be1cbe882751709f82430ccf2a631f12784a55f69c67e8497929d"
    };
    unsigned char priv[32], pub[33], output[33];
    int k;

    for (k = 0; k < 2; k++) {
        secp256k1_ge_t pt;
        secp256k1_gej_t res;
        secp256k1_scalar_t s;
        int overflow = 0;

        if (!parse_hex(priv, 32, priv_hex[k]) || !parse_hex(pub, 33, pub_hex[k])) {
            fprintf(stderr, "bad hex\n");
            return 2;
        }
        if (!secp256k1_eckey_pubkey_parse(&pt, pub, 33)) {
            fprintf(stderr, "bad pubkey\n");
            return 2;
        }
        secp256k1_scalar_set_b32(&s, priv, &overflow);
        if (overflow || secp256k1_scalar_is_zero(&s)) {
            fprintf(stderr, "bad scalar\n");
            return 2;
        }

        /* From here on the scalar is secret. */
        VALGRIND_MAKE_MEM_UNDEFINED(&s, sizeof(s));

        secp256k1_ecdh_point_multiply(&res, &pt, &s);

        secp256k1_ge_t out_ge;
        secp256k1_ge_set_gej(&out_ge, &res);
        secp256k1_fe_normalize(&out_ge.x);
        secp256k1_fe_normalize(&out_ge.y);
        secp256k1_fe_get_b32(output + 1, &out_ge.x);
        output[0] = 0x02 | (secp256k1_fe_is_odd(&out_ge.y) & 1);

        /* Declassify output before printing/comparing. */
        VALGRIND_MAKE_MEM_DEFINED(output, sizeof(output));
        printf("key%d prefix=%02x x=", k, output[0]);
        {
            int i;
            for (i = 1; i < 33; i++) printf("%02x", output[i]);
        }
        printf("\n");
    }
    return 0;
}
