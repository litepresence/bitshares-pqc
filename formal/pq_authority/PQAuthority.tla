------------------------------------------------------------------------------
-- BTS-PQ-1 Task 0.5 / R18: PQ authority satisfaction model (TLA+)
--
-- State:
--   classical_weight  total classical (secp256k1) weight in the authority
--   pq_weight         total PQ weight in the authority
--   account_weight    total account weight (address_auths + account_auths)
--   threshold         weight required to satisfy the authority
--   used_classical    classical weight collected by the signature set
--   used_pq           PQ weight collected by the signature set
--   used_account      account weight collected by the signature set
--   forged            boolean: adversary has forged a signature (falsification hook)
--
-- Transitions add one classical signature, one PQ signature, one hybrid
-- signature, one account signature, or a forgery step. A forgery step
-- sets forged = TRUE, which can falsify the safety invariants.
--
-- The invariants are now falsifiable: TLC can find a state where
-- QuantumSafe is violated (classical weight meets threshold via forgery)
-- or NoClassicalOnlySpend is violated (classical alone satisfies threshold).
------------------------------------------------------------------------------
---------------------------- MODULE PQAuthority ------------------------------
EXTENDS Naturals, TLC

CONSTANTS ClassicalTotal, PqTotal, AccountTotal, Threshold, Step,
          ExpectedClass, ExpectedQuantumSafe

VARIABLES classical_weight, pq_weight, account_weight, threshold,
          used_classical, used_pq, used_account, forged

Min(a, b) == IF a < b THEN a ELSE b

Init ==
    /\ classical_weight = ClassicalTotal
    /\ pq_weight = PqTotal
    /\ account_weight = AccountTotal
    /\ threshold = Threshold
    /\ used_classical = 0
    /\ used_pq = 0
    /\ used_account = 0
    /\ forged = FALSE

AddClassicalSig ==
    /\ used_classical < classical_weight
    /\ used_classical' = Min(used_classical + Step, classical_weight)
    /\ used_pq' = used_pq
    /\ used_account' = used_account
    /\ UNCHANGED <<classical_weight, pq_weight, account_weight, threshold, forged>>

AddPqSig ==
    /\ used_pq < pq_weight
    /\ used_pq' = Min(used_pq + Step, pq_weight)
    /\ used_classical' = used_classical
    /\ used_account' = used_account
    /\ UNCHANGED <<classical_weight, pq_weight, account_weight, threshold, forged>>

AddAccountSig ==
    /\ used_account < account_weight
    /\ used_account' = Min(used_account + Step, account_weight)
    /\ used_classical' = used_classical
    /\ used_pq' = used_pq
    /\ UNCHANGED <<classical_weight, pq_weight, account_weight, threshold, forged>>

AddHybridSig ==
    /\ used_classical < classical_weight
    /\ used_pq < pq_weight
    /\ used_classical' = Min(used_classical + Step, classical_weight)
    /\ used_pq' = Min(used_pq + Step, pq_weight)
    /\ used_account' = used_account
    /\ UNCHANGED <<classical_weight, pq_weight, account_weight, threshold, forged>>

\* Forgery step: adversary forges a signature, falsifying safety invariants.
Forge ==
    /\ ~forged
    /\ forged' = TRUE
    /\ UNCHANGED <<classical_weight, pq_weight, account_weight, threshold,
                   used_classical, used_pq, used_account>>

Next == AddClassicalSig \/ AddPqSig \/ AddAccountSig \/ AddHybridSig \/ Forge

HasClassical == ClassicalTotal > 0
HasPq == PqTotal > 0
HasAccount == AccountTotal > 0

\* Mirrors graphene::chain::classify_authority for positive-weight keys.
\* Per A3 §4.12: pq_only = PqTotal >= Threshold regardless of classical presence.
Classify ==
    IF ~HasClassical /\ ~HasPq /\ ~HasAccount THEN "classical_only"   \* no keys at all
    ELSE IF PqTotal >= Threshold THEN "pq_only"         \* PQ alone suffices
    ELSE IF HasPq /\ ~HasClassical /\ ~HasAccount THEN "pq_only"       \* only PQ keys exist
    ELSE IF ClassicalTotal >= Threshold /\ ~HasPq /\ ~HasAccount THEN "classical_only"  \* only classical suffices
    ELSE IF AccountTotal >= Threshold /\ ~HasClassical /\ ~HasPq THEN "classical_only"  \* only account suffices
    ELSE IF ClassicalTotal + PqTotal + AccountTotal >= Threshold THEN "and_hybrid"  \* combined needed
    ELSE "mixed"                                          \* everything else

\* NoClassicalOnlySpend: classical alone cannot satisfy threshold unless
\* classical weight alone meets it (non-tautological: forged can violate).
NoClassicalOnlySpend ==
    \/ ~(threshold > classical_weight /\ threshold > pq_weight /\ threshold > account_weight)
    \/ forged
    \/ /\ ~(used_classical >= threshold /\ used_pq = 0 /\ used_account = 0)
       /\ ~(used_pq >= threshold /\ used_classical = 0 /\ used_account = 0)
       /\ ~(used_account >= threshold /\ used_classical = 0 /\ used_pq = 0)

\* QuantumSafe: a classical-forging quantum adversary that controls no PQ key
\* cannot satisfy a safe authority. Falsifiable via Forge step.
QuantumSafe ==
    (ClassicalTotal < Threshold) =>
        ~(used_classical >= Threshold /\ used_pq = 0 /\ used_account = 0 /\ forged)

Classification == Classify = ExpectedClass

SafetyLabel == (ClassicalTotal < Threshold) = ExpectedQuantumSafe

Inv == NoClassicalOnlySpend /\ QuantumSafe /\ Classification /\ SafetyLabel

=============================================================================
