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

-- a5e35561c8a7618cf240b1426dd3e154c9653586d805652c7ba6997a67c0b85f
inductive Q where | s0
def move : Q → Act → Q
  | Q.s0, R => Q.s0
  | Q.s0, P => Q.s0
  | Q.s0, F => Q.s0
  | Q.s0, L => Q.s0
  | Q.s0, X => Q.s0
def useOld : Q → Bool
  | Q.s0 => false
def decode : Q → Phase
  | Q.s0 => cold
theorem all_events (events : List Act) :
    trace move useOld Q.s0 events =
    trace (specStep direct) (specView direct) cold events := by
  exact lift_trace move useOld direct decode
    (by intro q a; cases q <;> cases a <;> rfl)
    (by intro q; cases q <;> rfl) Q.s0 events
#print axioms all_events
