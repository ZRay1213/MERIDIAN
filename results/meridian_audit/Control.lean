-- Independent semantics for post-discovery checking. No input to inference.
-- The observable stream selects current RAM (false) or prior read (true).
inductive Act where | R | P | F | L | X
inductive Rule where | direct | persistent | consume
inductive Phase where | cold | observed | pending
open Act Phase Rule

def specStep (r : Rule) (p : Phase) (e : Act) : Phase :=
  match r, e, p with
  | direct, _, _ => cold
  | _, L, _ | _, F, _ => cold
  | consume, R, pending => cold
  | _, R, _ => observed
  | consume, P, observed => pending
  | _, _, _ => p

def specView (r : Rule) (p : Phase) : Bool :=
  match r, p with
  | persistent, observed => true
  | consume, pending => true
  | _, _ => false

def trace {σ : Type} (step : σ → Act → σ) (view : σ → Bool)
    (q : σ) : List Act → List Bool
  | [] => []
  | e :: es =>
    let rest := trace step view (step q e) es
    match e with
    | R => view q :: rest
    | _ => rest

-- Local commuting squares imply equal selectors for every finite action list.
theorem lift_trace {σ : Type} (step : σ → Act → σ) (view : σ → Bool)
    (r : Rule) (decode : σ → Phase)
    (next : ∀ q e, decode (step q e) = specStep r (decode q) e)
    (read : ∀ q, view q = specView r (decode q))
    (q : σ) (es : List Act) :
    trace step view q es = trace (specStep r) (specView r) (decode q) es := by
  induction es generalizing q with
  | nil => rfl
  | cons e es ih =>
    cases e <;> simp only [trace, ih, read, next]

inductive Finding where | consistent | spec | rtl | monitor | ambiguous
open Finding

-- The bits mean agreement with a trusted oracle at the disputed read.
def decideSite (s r a : Bool) : Finding :=
  match s, r, a with
  | true, true, true => consistent
  | false, false, false => spec
  | true, false, true => rtl
  | true, true, false => monitor
  | _, _, _ => ambiguous

theorem double_mismatch_abstains : decideSite true false false = ambiguous := by rfl
theorem rtl_only (s r a : Bool) : decideSite s r a = rtl ↔
    s = true ∧ r = false ∧ a = true := by
  cases s <;> cases r <;> cases a <;> simp [decideSite]
theorem monitor_only (s r a : Bool) : decideSite s r a = monitor ↔
    s = true ∧ r = true ∧ a = false := by
  cases s <;> cases r <;> cases a <;> simp [decideSite]

-- Pairwise agreement among the three wrong values is an additional guard.
def unanimousWrong (s r a y : Nat) : Prop :=
  s = r ∧ r = a ∧ a ≠ y

theorem shared_error (s r a y : Nat) (h : unanimousWrong s r a y) :
    s ≠ y ∧ r ≠ y ∧ a ≠ y := by
  obtain ⟨h1,h2,h3⟩ := h
  exact ⟨by rw [h1,h2]; exact h3, by rw [h2]; exact h3, h3⟩

-- Model A, extracted from A/learn/spec.json, sha256 a5e35561c8a7618cf240b1426dd3e154c9653586d805652c7ba6997a67c0b85f
inductive QA where | s0
def moveA : QA → Act → QA
  | QA.s0, R => QA.s0
  | QA.s0, P => QA.s0
  | QA.s0, F => QA.s0
  | QA.s0, L => QA.s0
  | QA.s0, X => QA.s0
def useA : QA → Bool
  | QA.s0 => false
def decodeA : QA → Phase
  | QA.s0 => cold
theorem all_A (events : List Act) :
    trace moveA useA QA.s0 events =
    trace (specStep direct) (specView direct) cold events := by
  exact lift_trace moveA useA direct decodeA
    (by intro q a; cases q <;> cases a <;> rfl)
    (by intro q; cases q <;> rfl) QA.s0 events
#print axioms all_A

-- Model B, extracted from B/learn/spec.json, sha256 f44d7d866c37e5b1fd96a6747e88cad3ab611fbee854714ca753127ba50ed859
inductive QB where | s0 | s1
def moveB : QB → Act → QB
  | QB.s0, R => QB.s1
  | QB.s0, P => QB.s0
  | QB.s0, F => QB.s0
  | QB.s0, L => QB.s0
  | QB.s0, X => QB.s0
  | QB.s1, R => QB.s1
  | QB.s1, P => QB.s1
  | QB.s1, F => QB.s0
  | QB.s1, L => QB.s0
  | QB.s1, X => QB.s1
def useB : QB → Bool
  | QB.s0 => false
  | QB.s1 => true
def decodeB : QB → Phase
  | QB.s0 => cold
  | QB.s1 => observed
theorem all_B (events : List Act) :
    trace moveB useB QB.s0 events =
    trace (specStep persistent) (specView persistent) cold events := by
  exact lift_trace moveB useB persistent decodeB
    (by intro q a; cases q <;> cases a <;> rfl)
    (by intro q; cases q <;> rfl) QB.s0 events
#print axioms all_B

-- Model C, extracted from C/learn/spec.json, sha256 69c15d3b442c474837c16ddc8de8cf1ed4d2409ec13b07ee7cf5d232bd6f2c07
inductive QC where | s0 | s1 | s2
def moveC : QC → Act → QC
  | QC.s0, R => QC.s1
  | QC.s0, P => QC.s0
  | QC.s0, F => QC.s0
  | QC.s0, L => QC.s0
  | QC.s0, X => QC.s0
  | QC.s1, R => QC.s1
  | QC.s1, P => QC.s2
  | QC.s1, F => QC.s0
  | QC.s1, L => QC.s0
  | QC.s1, X => QC.s1
  | QC.s2, R => QC.s0
  | QC.s2, P => QC.s2
  | QC.s2, F => QC.s0
  | QC.s2, L => QC.s0
  | QC.s2, X => QC.s2
def useC : QC → Bool
  | QC.s0 => false
  | QC.s1 => false
  | QC.s2 => true
def decodeC : QC → Phase
  | QC.s0 => cold
  | QC.s1 => observed
  | QC.s2 => pending
theorem all_C (events : List Act) :
    trace moveC useC QC.s0 events =
    trace (specStep consume) (specView consume) cold events := by
  exact lift_trace moveC useC consume decodeC
    (by intro q a; cases q <;> cases a <;> rfl)
    (by intro q; cases q <;> rfl) QC.s0 events
#print axioms all_C

theorem separating_trace :
    trace moveB useB QB.s0 [R,P,R,R] = [false,true,true] ∧
    trace moveC useC QC.s0 [R,P,R,R] = [false,true,false] := by
  exact ⟨rfl,rfl⟩
#print axioms separating_trace
#print axioms rtl_only
#print axioms monitor_only
#print axioms shared_error

example : trace moveC useC QC.s0 [R,P,R,R] = [false,true,true] := by rfl
