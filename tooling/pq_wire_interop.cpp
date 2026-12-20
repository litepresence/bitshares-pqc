// pq_wire_interop.cpp — core-side wire oracle for the JS serializer (AX-J1).
//
// Packs a fixed set of post-quantum protocol values with the current PQ format
// and prints canonical hex for each. The JS interop test
// (repos/bitshares-js/test/serializer/pq_wire_interop_test.js) builds the same
// values and asserts byte equality.
//
// Build with tooling/build_pq_wire_interop.sh.

#include <fc/io/raw.hpp>
#include <fc/io/pq_format.hpp>
#include <fc/crypto/sha256.hpp>
#include <graphene/protocol/pq_signature.hpp>
#include <graphene/protocol/authority.hpp>
#include <graphene/protocol/account.hpp>
#include <graphene/protocol/transaction.hpp>
#include <graphene/protocol/confidential.hpp>

#include <iostream>

namespace {

template <typename T>
std::string pack_hex(const T& value) {
    // Stream form, matching how the chain packs blocks and transactions.
    fc::datastream<size_t> probe;
    fc::raw::pack(probe, value);
    std::vector<char> bytes(probe.tellp());
    fc::datastream<char*> stream(bytes.data(), bytes.size());
    fc::raw::pack(stream, value);
    static const char* digits = "0123456789abcdef";
    std::string out;
    out.reserve(bytes.size() * 2);
    for (unsigned char c : bytes) {
        out.push_back(digits[c >> 4]);
        out.push_back(digits[c & 0x0f]);
    }
    return out;
}

}  // namespace

int main() {
    using namespace graphene::protocol;
    fc::raw::set_pq_format(fc::raw::pq_format::current);

    // ML-DSA-87 public key (tag 0) filled with 0x11 — for pq_key_auths.
    pq_public_key_type pq_key(0, std::vector<char>(2592, 0x11));
    // ML-KEM-1024 encapsulation key (tag 0) filled with 0x11 — for memo fields.
    pq_kem_key_type pq_kem_key(0, std::vector<char>(1568, 0x11));

    authority auth;
    auth.set_weight_threshold(1);
    auth.add_authority(pq_key, 1);

    signed_transaction trx;
    trx.ref_block_num = 1;
    trx.ref_block_prefix = 12345;
    trx.expiration = fc::time_point_sec(1767225600);  // 2026-01-01T00:00:00Z
    // ML-DSA-87 signature (tag 0), zero key_ref, 4627 bytes of 0x42.
    const pq_signature_type trx_sig(0, fc::sha256(), std::vector<char>(4627, 0x42));
    trx.pq_signatures.value.push_back(trx_sig);

    unblind_to_pq_account_operation unblind;
    unblind.fee = asset(0, asset_id_type(0));
    unblind.amount = asset(1000000, asset_id_type(0));
    unblind.to = account_id_type(3);
    unblind.pq_memo_key = pq_kem_key;
    unblind.blinding_factor = fc::sha256();

    account_migrate_pq_operation migrate;
    migrate.fee = asset(0, asset_id_type(0));
    migrate.account = account_id_type(3);
    migrate.owner = auth;
    migrate.active = auth;
    migrate.new_memo_key = pq_kem_key;

    std::cout << "{\n";
    std::cout << "  \"authority_pq\": \"" << pack_hex(auth) << "\",\n";
    std::cout << "  \"signed_transaction_pq\": \"" << pack_hex(trx) << "\",\n";
    std::cout << "  \"unblind_to_pq_account\": \"" << pack_hex(unblind) << "\",\n";
    std::cout << "  \"account_migrate_pq\": \"" << pack_hex(migrate) << "\"\n";
    std::cout << "}\n";
    return 0;
}
