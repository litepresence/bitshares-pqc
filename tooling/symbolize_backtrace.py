#!/usr/bin/env python3
"""symbolize_backtrace.py — map PIE runtime offsets to function names.

Usage:
    nm -C -S --defined-only <binary> > nm.txt
    python3 symbolize_backtrace.py nm.txt0xf88de60x1664d5c ...

Finds the symbol whose [address, address+size) range contains each offset,
falling back to the nearest preceding symbol. Prints one line per offset.
"""
import bisect
import sys


def parse_nm(path):
    syms =[] # (addr, size, name)
    with open(path) as f:
        for line in f:
            toks = line.split()
            if len(toks) < 4:
                continue
            # nm -S -C format: addr size typechar name(with spaces)
            try:
                addr = int(toks[0],16)
                size = int(toks[1],16)
            except ValueError:
                continue
            typ = toks[2]
            if typ not in "TtWw":  # code symbols
                continue
            name = " ".join(toks[3:])
            syms.append((addr, size, name))
    syms.sort()
    return syms


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    syms = parse_nm(sys.argv[1])
    addrs = [s[0] for s in syms]
    offsets = []
    for arg in sys.argv[2:]:
        offsets.extend(a for a in arg.split(",") if a)
    for off_s in offsets:
        off = int(off_s, 16)
        i = bisect.bisect_right(addrs, off) - 1
        if i < 0:
            print(f"{off_s}: <no symbol>")
            continue
        addr, size, name = syms[i]
        if size and off >= addr + size:
            print(f"{off_s}: ~{name}+{off - addr:#x} (past size, nearest sym)")
        else:
            print(f"{off_s}: {name}+{off - addr:#x}")


if __name__ == "__main__":
    main()
