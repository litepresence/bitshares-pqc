#include <fc/io/raw.hpp>
#include <fc/crypto/sha256.hpp>
#include <graphene/protocol/operations.hpp>
#include <graphene/protocol/transaction.hpp>
#include <graphene/protocol/block.hpp>
#include <graphene/protocol/authority.hpp>
#include <graphene/protocol/account.hpp>
#include <graphene/protocol/memo.hpp>
#include <graphene/protocol/pq_signature.hpp>
#include <graphene/protocol/pq_key.hpp>
#include <graphene/protocol/chain_parameters.hpp>
#include <graphene/protocol/pq_authorization.hpp>
#include <boost/property_tree/json_parser.hpp>
#include <boost/property_tree/ptree.hpp>
#include <iostream>
#include <iomanip>
#include <fstream>
#include <sstream>
#include <vector>
#include <ctime>
#include <cstring>

using namespace graphene::protocol;
using namespace std;

static string bytes_to_hex( const vector<char>& data )
{
   ostringstream oss;
   oss << hex << setfill( '0' );
   for ( auto c : data )
      oss << setw( 2 ) << static_cast<unsigned int>( static_cast<unsigned char>( c ) );
   return oss.str();
}

static vector<char> hex_to_bytes( const string& hex )
{
   vector<char> out;
   out.reserve( hex.size() / 2 );
   for ( size_t i = 0; i < hex.size(); i += 2 )
   {
      string byteString = hex.substr( i, 2 );
      char byte = static_cast<char>( stoul( byteString, nullptr, 16 ) );
      out.push_back( byte );
   }
   return out;
}

static time_point_sec parse_iso_time( const string& s )
{
   struct tm tm = {};
   sscanf( s.c_str(), "%d-%d-%dT%d:%d:%d",
           &tm.tm_year, &tm.tm_mon, &tm.tm_mday,
           &tm.tm_hour, &tm.tm_min, &tm.tm_sec );
   tm.tm_year -= 1900;
   tm.tm_mon -= 1;
   time_t tt = mktime( &tm );
   return fc::time_point_sec( static_cast<uint32_t>( tt ) );
}

static fc::ripemd160 parse_ripemd160_hex( const string& hex )
{
   vector<char> data = hex_to_bytes( hex );
   fc::ripemd160 h;
   memset( h.data(), 0, h.data_size() );
   memcpy( h.data(), data.data(), min( data.size(), h.data_size() ) );
   return h;
}

static account_id_type parse_account_id( const string& s )
{
   size_t first = s.find('.');
   size_t second = s.find('.', first + 1);
   uint8_t space = static_cast<uint8_t>( stoul( s.substr( 0, first ) ) );
   uint8_t type = static_cast<uint8_t>( stoul( s.substr( first + 1, second - first - 1 ) ) );
   uint64_t instance = stoul( s.substr( second + 1 ) );
   return account_id_type( object_id_type( space, type, instance ) );
}

static asset_id_type parse_asset_id( const string& s )
{
   size_t first = s.find('.');
   size_t second = s.find('.', first + 1);
   uint8_t space = static_cast<uint8_t>( stoul( s.substr( 0, first ) ) );
   uint8_t type = static_cast<uint8_t>( stoul( s.substr( first + 1, second - first - 1 ) ) );
   uint64_t instance = stoul( s.substr( second + 1 ) );
   return asset_id_type( object_id_type( space, type, instance ) );
}

static public_key_type make_test_public_key()
{
   fc::ecc::public_key_data d;
   memset( d.data(), 0x42, 33 );
   return public_key_type( d );
}

static pq_kem_key_type make_test_kem_key()
{
   vector<char> data( fc::ML_KEM_1024_ENCAP_KEY_SIZE, 0x42 );
   return pq_kem_key_type( data );
}

int main( int argc, char** argv )
{
   namespace pt = boost::property_tree;
   pt::ptree root;
   pt::read_json( "tests/fixtures/wire/cases.json", root );

   auto& cases = root.get_child( "cases" );

   cout << "{\n";
   bool first = true;
   for ( auto& c : cases )
   {
      if ( !first ) cout << ",\n";
      first = false;

      int id = c.second.get<int>( "id" );
      string name = c.second.get<string>( "name" );
      string type = c.second.get<string>( "type" );
      string format = c.second.get<string>( "format" );
      auto fields = c.second.get_child( "fields" );

      vector<char> packed;
      bool ok = true;

      try
      {
         if ( type == "transfer_operation" )
         {
            transfer_operation op;
            op.fee.amount = fields.get<int64_t>( "fee.amount" );
            op.fee.asset_id = parse_asset_id( fields.get<string>( "fee.asset_id" ) );
            op.from = account_id_type( object_id_type( 1, 2, 1 ) );
            op.to = account_id_type( object_id_type( 1, 2, 2 ) );
            op.amount.amount = fields.get<int64_t>( "amount.amount" );
            op.amount.asset_id = parse_asset_id( fields.get<string>( "amount.asset_id" ) );
            packed = fc::raw::pack( op );
         }
         else if ( type == "account_create_operation" )
         {
            account_create_operation op;
            op.fee.amount = fields.get<int64_t>( "fee.amount" );
            op.fee.asset_id = parse_asset_id( fields.get<string>( "fee.asset_id" ) );
            op.registrar = account_id_type( object_id_type( 1, 2, 1 ) );
            op.referrer = account_id_type( object_id_type( 1, 2, 1 ) );
            op.referrer_percent = fields.get<uint16_t>( "referrer_percent" );
            op.name = fields.get<string>( "name" );
            authority auth;
            auth.weight_threshold = 1;
            flat_map<public_key_type, weight_type> ka;
            ka[ make_test_public_key() ] = 1;
            auth.key_auths = ka;
            op.owner = auth;
            op.active = auth;
            account_options ao;
            ao.memo_key = make_test_public_key();
            op.options = ao;
            packed = fc::raw::pack( op );
         }
         else if ( type == "account_update_operation" )
         {
            account_update_operation op;
            op.fee.amount = fields.get<int64_t>( "fee.amount" );
            op.fee.asset_id = parse_asset_id( fields.get<string>( "fee.asset_id" ) );
            op.account = parse_account_id( fields.get<string>( "account" ) );
            account_options ao;
            ao.memo_key = make_test_public_key();
            op.new_options = ao;
            packed = fc::raw::pack( op );
         }
         else if ( type == "witness_create_operation" )
         {
            witness_create_operation op;
            op.fee.amount = fields.get<int64_t>( "fee.amount" );
            op.fee.asset_id = parse_asset_id( fields.get<string>( "fee.asset_id" ) );
            op.witness_account = parse_account_id( fields.get<string>( "witness_account" ) );
            op.url = fields.get<string>( "url" );
            op.block_signing_key = make_test_public_key();
            packed = fc::raw::pack( op );
         }
         else if ( type == "signed_transaction" && format == "legacy" )
         {
            signed_transaction tx;
            tx.ref_block_num = fields.get<uint16_t>( "ref_block_num" );
            tx.ref_block_prefix = fields.get<uint32_t>( "ref_block_prefix" );
            tx.expiration = parse_iso_time( fields.get<string>( "expiration" ) );
            account_create_operation acop;
            acop.fee.amount = 1000000;
            acop.registrar = account_id_type( object_id_type( 1, 2, 1 ) );
            acop.referrer = account_id_type( object_id_type( 1, 2, 1 ) );
            acop.referrer_percent = 0;
            acop.name = "test";
            authority auth;
            auth.weight_threshold = 1;
            flat_map<public_key_type, weight_type> ka;
            ka[ make_test_public_key() ] = 1;
            auth.key_auths = ka;
            acop.owner = auth;
            acop.active = auth;
            account_options ao;
            ao.memo_key = make_test_public_key();
            acop.options = ao;
            tx.operations.push_back( acop );
            fc::ecc::compact_signature cs;
            memset( cs.data(), 0x42, 65 );
            tx.signatures.push_back( cs );
            packed = fc::raw::pack( tx );
         }
         else if ( type == "signed_block_header" && format == "legacy" )
         {
            signed_block_header h;
            h.previous = parse_ripemd160_hex( fields.get<string>( "previous" ) );
            h.timestamp = parse_iso_time( fields.get<string>( "timestamp" ) );
            h.witness = witness_id_type( object_id_type( 1, 6, 1 ) );
            h.transaction_merkle_root = parse_ripemd160_hex( fields.get<string>( "transaction_merkle_root" ) );
            packed = fc::raw::pack( h );
         }
         else if ( type == "pq_public_key_type" )
         {
            pq_public_key_type key;
            key._tag = fields.get<int>( "tag" );
            key._data = hex_to_bytes( fields.get<string>( "data" ) );
            packed = fc::raw::pack( key );
         }
         else if ( type == "pq_signature_type" )
         {
            pq_signature_type sig;
            sig._tag = fields.get<int>( "tag" );
            sig._key_ref = fc::sha256( fields.get<string>( "key_ref" ) );
            sig._sig = hex_to_bytes( fields.get<string>( "sig" ) );
            packed = fc::raw::pack( sig );
         }
         else if ( type == "account_migrate_pq_operation" )
         {
            account_migrate_pq_operation op;
            op.fee.amount = fields.get<int64_t>( "fee.amount" );
            op.account = parse_account_id( fields.get<string>( "account" ) );
            op.new_memo_key = make_test_kem_key();
            packed = fc::raw::pack( op );
         }
         else if ( type == "authority" )
         {
            authority auth;
            auth.weight_threshold = fields.get<uint32_t>( "weight_threshold" );
            pq_public_key_type pk;
            pk._tag = 0;
            pk._data = vector<char>( 32, 0x42 );
            auth.pq_key_auths.value[ pk ] = 1;
            fc::raw::scoped_pq_format fmt( fc::raw::pq_format::current );
            packed = fc::raw::pack( auth );
         }
         else if ( type == "signed_transaction" && format == "current" )
         {
            signed_transaction tx;
            tx.ref_block_num = fields.get<uint16_t>( "ref_block_num" );
            tx.ref_block_prefix = fields.get<uint32_t>( "ref_block_prefix" );
            tx.expiration = parse_iso_time( fields.get<string>( "expiration" ) );
            auto& pqs_node = fields.get_child( "pq_signatures" );
            for ( auto& ps_entry : pqs_node )
            {
               pq_signature_type ps;
               ps._tag = ps_entry.second.get<int>( "tag" );
               ps._key_ref = fc::sha256( ps_entry.second.get<string>( "key_ref" ) );
               ps._sig = hex_to_bytes( ps_entry.second.get<string>( "sig" ) );
               tx.pq_signatures.value.push_back( ps );
            }
            fc::raw::scoped_pq_format fmt( fc::raw::pq_format::current );
            packed = fc::raw::pack( tx );
         }
         else if ( type == "signed_block_header" && format == "current" )
         {
            signed_block_header h;
            h.previous = parse_ripemd160_hex( fields.get<string>( "previous" ) );
            h.timestamp = parse_iso_time( fields.get<string>( "timestamp" ) );
            h.witness = witness_id_type( object_id_type( 1, 6, 1 ) );
            h.transaction_merkle_root = parse_ripemd160_hex( fields.get<string>( "transaction_merkle_root" ) );
            pq_signature_type ps;
            ps._tag = 0;
            ps._key_ref = fc::sha256( string( "0000000000000000000000000000000000000000000000000000000000000000" ) );
            ps._sig = vector<char>( 64, 0x42 );
            h.witness_pq_signature.value = ps;
            fc::raw::scoped_pq_format fmt( fc::raw::pq_format::current );
            packed = fc::raw::pack( h );
         }
         else if ( type == "unblind_to_pq_account_operation" )
         {
            unblind_to_pq_account_operation op;
            op.fee.amount = fields.get<int64_t>( "fee.amount" );
            op.fee.asset_id = parse_asset_id( fields.get<string>( "fee.asset_id" ) );
            op.amount.amount = fields.get<int64_t>( "amount.amount" );
            op.amount.asset_id = parse_asset_id( fields.get<string>( "amount.asset_id" ) );
            op.inputs = vector<blind_input>(); // empty
            op.to = parse_account_id( fields.get<string>( "to" ) );
            op.pq_memo_key = make_test_kem_key();
            fc::sha256 bf;
            memset( bf.data(), 0, 32 );
            op.blinding_factor = bf;
            packed = fc::raw::pack( op );
         }
         else
         {
            cout << "//   Unknown type: " << type << endl;
            ok = false;
         }
      }
      catch ( const std::exception& e )
      {
         cout << "//   Case " << id << " (" << name << ") ERROR: " << e.what() << endl;
         ok = false;
      }

      cout << "   \"" << name << "\": ";
      if ( ok )
         cout << "\"" << bytes_to_hex( packed ) << "\"";
      else
         cout << "null";
   }
   cout << "\n}\n";

   return 0;
}
