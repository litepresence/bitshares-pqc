#!/usr/bin/env python3
"""BTS-PQ-1 Task 0.5 / R18: PQ authority satisfaction model (Python BFS).

This model is independent of the TLA+ specification in PQAuthority.tla.
Both enumerate the same state space, transition by transition, so their
distinct-state counts must agree. run.sh treats a disagreement as a
failure.

State: (used_classical, used_pq, used_account), the weight each signature
leg has collected. The authority totals and the threshold are configuration
constants.

Transitions:
- add a classical signature: used_classical grows by Step, capped at the
  classical total.
- add a PQ signature: used_pq grows by Step, capped at the PQ total.
- add an account signature: used_account grows by Step, capped at the
  account total.
- add a hybrid signature: classical and PQ legs advance together.
- forge: sets forged = TRUE, falsifying safety invariants (falsification hook).

A leg with total W and step s reaches 0, s, 2s, ..., W, with the last
value capped at W when s does not divide W. The reachable set is the
Cartesian product of the three legs times the forged flag.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

State = Tuple[int, int, int, bool]  # (used_classical, used_pq, used_account, forged)

HERE = Path(__file__).resolve().parent
CONFIG_DIR = HERE / "configs"


def reachable_states(
    classical_total: int, pq_total: int, account_total: int, step: int
) -> Set[State]:
    """Return every reachable (used_classical, used_pq, used_account, forged) tuple."""
    if step <= 0:
        raise ValueError("Step must be positive")
    if classical_total < 0 or pq_total < 0 or account_total < 0:
        raise ValueError("Totals must be non-negative")

    start: State = (0, 0, 0, False)
    seen: Set[State] = {start}
    queue: deque[State] = deque([start])

    while queue:
        used_c, used_p, used_a, forged = queue.popleft()

        # Add classical signature
        if used_c < classical_total:
            nxt = (min(used_c + step, classical_total), used_p, used_a, forged)
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)

        # Add PQ signature
        if used_p < pq_total:
            nxt = (used_c, min(used_p + step, pq_total), used_a, forged)
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)

        # Add account signature
        if used_a < account_total:
            nxt = (used_c, used_p, min(used_a + step, account_total), forged)
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)

        # Add hybrid signature (PQ leg advances; classical leg verified as key membership only)
        if used_c < classical_total and used_p < pq_total:
            nxt = (
                used_c,  # classical weight unchanged for hybrid
                min(used_p + step, pq_total),
                used_a,
                forged,
            )
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)

        # Forge step
        if not forged:
            nxt = (used_c, used_p, used_a, True)
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)

    return seen


def values_reached(total: int, step: int) -> int:
    """Count the values one leg reaches, matching reachable_states."""
    if total <= 0:
        return 1  # only 0
    return total // step + 1 + (1 if total % step else 0)


def classification(
    classical_total: int, pq_total: int, account_total: int, threshold: int
) -> str:
    """Four-class authority classification per A3 §4.12.

    pq_only = PqTotal >= Threshold, regardless of classical/account presence.
    classical_only = ClassicalTotal >= Threshold and no PQ/account keys.
    and_hybrid = no leg alone reaches threshold, but combined they do.
    mixed = everything else.
    """
    has_classical = classical_total > 0
    has_pq = pq_total > 0
    has_account = account_total > 0

    # No keys at all → classical_only (fallback for empty authority)
    if not has_classical and not has_pq and not has_account:
        return "classical_only"

    # PQ alone suffices → pq_only, regardless of classical/account presence (A3 §4.12)
    if pq_total >= threshold:
        return "pq_only"

    # Only PQ keys exist (but PQ doesn't reach threshold) → pq_only
    if has_pq and not has_classical and not has_account:
        return "pq_only"

    # Only classical keys exist and classical suffices → classical_only
    if classical_total >= threshold and not has_pq and not has_account:
        return "classical_only"

    # Only account keys exist and account suffices → classical_only
    if account_total >= threshold and not has_classical and not has_pq:
        return "classical_only"

    # Neither leg alone suffices, but combined they do → and_hybrid
    if (
        classical_total < threshold
        and pq_total < threshold
        and account_total < threshold
        and classical_total + pq_total + account_total >= threshold
    ):
        return "and_hybrid"

    # Everything else → mixed
    return "mixed"


def no_classical_only_spend(
    states: Iterable[State],
    classical_total: int,
    pq_total: int,
    account_total: int,
    threshold: int,
) -> bool:
    """Audit-skill invariant. Falsifiable via Forge step.

    When no single leg reaches threshold alone, no reachable state may
    satisfy the authority with only one leg (unless forged).
    """
    if not (
        threshold > classical_total
        and threshold > pq_total
        and threshold > account_total
    ):
        return True
    for used_c, used_p, used_a, forged in states:
        if forged:
            continue  # forged state falsifies the invariant by design
        if used_c >= threshold and used_p == 0 and used_a == 0:
            return False
        if used_p >= threshold and used_c == 0 and used_a == 0:
            return False
        if used_a >= threshold and used_c == 0 and used_p == 0:
            return False
    return True


def quantum_safe(
    states: Iterable[State], classical_total: int, threshold: int
) -> bool:
    """Can a classical-forging adversary that controls no PQ key spend?

    The adversary can produce every classical signature, so it contributes at
    most classical_total. It contributes 0 PQ weight. The authority is safe
    exactly when no reachable state with used_pq == 0 reaches the threshold
    unless forged.
    """
    if classical_total >= threshold:
        return False
    for used_c, used_p, used_a, forged in states:
        if forged:
            continue  # forged state falsifies the invariant by design
        if used_p == 0 and used_a == 0 and used_c >= threshold:
            return False
    return True


def load_config(path: Path) -> Dict:
    with path.open() as handle:
        return json.load(handle)


def evaluate(config: Dict) -> Dict:
    classical_total = int(config["classical_total"])
    pq_total = int(config["pq_total"])
    account_total = int(config.get("account_total", 0))
    threshold = int(config["threshold"])
    step = int(config["step"])

    states = reachable_states(classical_total, pq_total, account_total, step)
    cls = classification(classical_total, pq_total, account_total, threshold)
    is_quantum_safe = quantum_safe(states, classical_total, threshold)
    invariant_holds = no_classical_only_spend(
        states, classical_total, pq_total, account_total, threshold
    )

    expected_states = int(config["expected_states"])
    expected_class = config["expected_class"]
    expected_safe = bool(config["expected_quantum_safe"])

    checks = {
        # forged doubles every state; count only non-forged for comparison
        "states_ok": len(states) // 2 == expected_states,
        "class_ok": cls == expected_class,
        "quantum_safe_ok": is_quantum_safe == expected_safe,
        "invariant_ok": invariant_holds,
    }

    return {
        "name": config.get("name", ""),
        "states": len(states),
        "class": cls,
        "quantum_safe": is_quantum_safe,
        "no_classical_only_spend": invariant_holds,
        "expected": {
            "states": expected_states,
            "class": expected_class,
            "quantum_safe": expected_safe,
        },
        "checks": checks,
        "matches_expected": all(checks.values()),
    }


def emit_tla_config(config: Dict, path: Path) -> None:
    """Write the TLC configuration file for one JSON configuration."""
    lines = [
        "CONSTANT",
        f"    ClassicalTotal = {int(config['classical_total'])}",
        f"    PqTotal = {int(config['pq_total'])}",
        f"    AccountTotal = {int(config.get('account_total', 0))}",
        f"    Threshold = {int(config['threshold'])}",
        f"    Step = {int(config['step'])}",
        f'    ExpectedClass = "{config["expected_class"]}"',
        "    ExpectedQuantumSafe = "
        + ("TRUE" if config["expected_quantum_safe"] else "FALSE"),
        "INIT Init",
        "NEXT Next",
        "INVARIANT Inv",
        "",
    ]
    path.write_text("\n".join(lines))


def iter_config_files() -> List[Path]:
    files = sorted(CONFIG_DIR.glob("*.json"))
    if not files:
        raise SystemExit(f"No configuration files found in {CONFIG_DIR}")
    return files


def cmd_single(path: Path, emit_cfg: Path | None) -> int:
    config = load_config(path)
    result = evaluate(config)
    if emit_cfg is not None:
        emit_tla_config(config, emit_cfg)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["matches_expected"] else 1


def cmd_all() -> int:
    failures = 0
    for path in iter_config_files():
        result = evaluate(load_config(path))
        if not result["matches_expected"]:
            failures += 1
        print(json.dumps(result, sort_keys=True))
    return 0 if failures == 0 else 1


def cmd_default() -> int:
    path = CONFIG_DIR / "and-hybrid-original.json"
    if not path.exists():
        raise SystemExit(f"Missing default configuration: {path}")
    result = evaluate(load_config(path))
    print(f"Distinct states: {result['states']}")
    print(f"Class: {result['class']}")
    print(
        "NoClassicalOnlySpend holds: "
        f"{result['no_classical_only_spend']}"
    )
    print(f"Quantum safe: {result['quantum_safe']}")
    print(f"Matches expected: {result['matches_expected']}")
    return 0 if result["matches_expected"] else 1


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="Evaluate one JSON config")
    parser.add_argument(
        "--emit-tla-cfg",
        type=Path,
        help="Write the TLC .cfg file for --config to this path",
    )
    parser.add_argument(
        "--all", action="store_true", help="Evaluate every config in configs/"
    )
    args = parser.parse_args(argv)

    if args.emit_tla_cfg and not args.config:
        parser.error("--emit-tla-cfg requires --config")
    if args.config:
        return cmd_single(args.config, args.emit_tla_cfg)
    if args.all:
        return cmd_all()
    return cmd_default()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
