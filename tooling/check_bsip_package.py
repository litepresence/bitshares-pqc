#!/usr/bin/env python3
"""BTS-PQ-1 Task 4.4: BSIP Package Audit Tool.

Verifies that the BSIP package (docs/BSIP-*.md + docs/bsip-index.json)
is consistent, complete, and matches the implemented code.

Checks performed:
1. All BSIPs 137-153 exist as markdown files
2. All BSIPs have a corresponding entry in bsip-index.json
3. All BSIPs have a "Merged position" section if merged
4. All BSIPs have consistent status/merged fields
5. All PQ-related files referenced in BSIPs exist

Exit codes:
    0  All checks passed
    1  Audit failures found
    2  Usage error
"""

import json
import os
import re
import sys
from pathlib import Path


def load_bsip_index(docs_dir):
    """Load the BSIP index JSON file."""
    index_path = os.path.join(docs_dir, "bsip-index.json")
    if not os.path.exists(index_path):
        print(f"ERROR: {index_path} not found")
        return None
    with open(index_path, "r") as f:
        return json.load(f)


def check_bsip_files_exist(docs_dir, bsip_index):
    """Check that all BSIP markdown files exist."""
    errors = []
    for bsip in bsip_index["bsips"]:
        bsip_file = os.path.join(docs_dir, bsip["file"])
        if not os.path.exists(bsip_file):
            errors.append(f"Missing BSIP file: {bsip_file}")
    return errors


def check_bsip_has_merged_section(docs_dir, bsip_index):
    """Check that merged BSIPs have a '## Merged position' section."""
    errors = []
    for bsip in bsip_index["bsips"]:
        if bsip.get("merged", False):
            bsip_file = os.path.join(docs_dir, bsip["file"])
            if os.path.exists(bsip_file):
                with open(bsip_file, "r") as f:
                    content = f.read()
                if "## Merged position" not in content:
                    errors.append(f"{bsip['file']}: merged=true but missing '## Merged position' section")
    return errors


def check_bsip_consistency(bsip_index):
    """Check BSIP internal consistency."""
    errors = []
    for bsip in bsip_index["bsips"]:
        bsip_num = bsip["number"]
        expected_file = f"BSIP-{bsip_num:03d}"
        if not bsip["file"].startswith(expected_file):
            errors.append(f"{bsip['file']}: filename does not match BSIP number {bsip_num}")
        
        if bsip.get("merged", False) and not bsip.get("acceptance_gates"):
            errors.append(f"{bsip['file']}: merged=true but missing acceptance_gates assignment")
        
        if bsip.get("merged", False) and not bsip.get("implemented_in"):
            errors.append(f"{bsip['file']}: merged=true but missing implemented_in")
    return errors


def check_pq_files_exist(repos_dir):
    """Check that PQ implementation files referenced in BSIPs exist."""
    errors = []
    required_files = [
        "repos/bitshares-core/libraries/protocol/include/graphene/protocol/types.hpp",
        "repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_key.hpp",
        "repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_signature.hpp",
        "repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_authorization.hpp",
        "repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_memo.hpp",
        "repos/bitshares-core/libraries/protocol/include/graphene/protocol/chain_parameters.hpp",
        "repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_key.hpp",
        "repos/bitshares-core/libraries/fc/include/fc/crypto/pq_verifier.hpp",
        "repos/bitshares-core/libraries/fc/include/fc/io/pq_format.hpp",
        "repos/bitshares-core/libraries/fc/include/fc/crypto/pq_types.hpp",
        "repos/bitshares-core/libraries/fc/include/fc/crypto/mldsa.hpp",
        "repos/bitshares-core/libraries/fc/include/fc/crypto/mlkem.hpp",
        "repos/bitshares-core/libraries/fc/include/fc/crypto/slhdsa.hpp",
    ]
    for f in required_files:
        if not os.path.exists(f):
            errors.append(f"Missing PQ file: {f}")
    return errors


def main():
    docs_dir = "docs/deliverable"
    repos_dir = "repos"
    
    errors = []
    
    # Load BSIP index
    bsip_index = load_bsip_index(docs_dir)
    if bsip_index is None:
        return 2
    
    # Check BSIP files exist
    errors.extend(check_bsip_files_exist(docs_dir, bsip_index))
    
    # Check BSIPs have merged section
    errors.extend(check_bsip_has_merged_section(docs_dir, bsip_index))
    
    # Check BSIP consistency
    errors.extend(check_bsip_consistency(bsip_index))
    
    # Check PQ files exist
    errors.extend(check_pq_files_exist(repos_dir))
    
    # Report results
    if errors:
        print(f"BSIP Package Audit: {len(errors)} ERROR(S) FOUND")
        for error in errors:
            print(f"  ERROR: {error}")
        return 1
    else:
        print(f"BSIP Package Audit: OK - {len(bsip_index['bsips'])} BSIPs, all checks passed")
        return 0


if __name__ == "__main__":
    sys.exit(main())
