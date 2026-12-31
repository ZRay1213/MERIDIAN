import Audit

set_option autoImplicit false
namespace Route
abbrev Assignment := Nat → Bool
abbrev Edges := List (Nat × Nat)
structure Net where
  id : Nat
  fast : Nat
  polished : Nat

-- x i = true places the node on the source side.
def fee (x : Assignment) (v : Net) := if x v.id then v.polished else v.fast
def base (v : Net) := min v.fast v.polished
def arc (x : Assignment) (v : Net) :=
  if x v.id then v.polished - v.fast else v.fast - v.polished

theorem split_fee (x : Assignment) (v : Net) : fee x v = base v + arc x v := by
  unfold fee base arc
  cases x v.id <;> simp <;> omega

def total (f : Net → Nat) : List Net → Nat
  | [] => 0
  | v :: vs => f v + total f vs

theorem split_total (x : Assignment) (vs : List Net) :
    total (fee x) vs = total base vs + total (arc x) vs := by
  induction vs with
  | nil => rfl
  | cons v vs ih =>
    simp only [total, split_fee, ih]
    omega

-- An edge i -> j forbids the pair (polished i, fast j).
def legal (x : Assignment) (es : Edges) : Prop :=
  ∀ e ∈ es, x e.1 = true → x e.2 = true

def penalty (m : Nat) (x : Assignment) : Edges → Nat
  | [] => 0
  | e :: es => (if x e.1 = true ∧ x e.2 = false then m else 0) + penalty m x es

theorem clean (m : Nat) (x : Assignment) (es : Edges) (h : legal x es) :
    penalty m x es = 0 := by
  induction es with
  | nil => rfl
  | cons e es ih =>
    have he := h e (by simp)
    have ht : legal x es := fun a ha => h a (by simp [ha])
    have hn : ¬(x e.1 = true ∧ x e.2 = false) := by
      intro p
      have := he p.1
      simp [this] at p
    simp [penalty, hn, ih ht]

theorem forced (m : Nat) (x : Assignment) (es : Edges) (h : penalty m x es < m) :
    legal x es := by
  induction es with
  | nil => simp [legal]
  | cons e es ih =>
    simp only [penalty] at h
    have ht : penalty m x es < m := by omega
    intro a ha hx
    rcases List.mem_cons.mp ha with eq | tail
    · subst a
      cases hb : x e.2 with
      | true => rfl
      | false => simp [hx,hb] at h; omega
    · exact ih ht a tail hx

def big (vs : List Net) := total (fun v => (v.fast - v.polished) + (v.polished - v.fast)) vs + 1
def cut (vs : List Net) (es : Edges) (x : Assignment) :=
  total (arc x) vs + penalty (big vs) x es

theorem off_bound (vs : List Net) :
    total (arc (fun _ => false)) vs < big vs := by
  unfold big
  induction vs with
  | nil => decide
  | cons v vs ih =>
    simp only [total]
    have h : arc (fun _ => false) v = v.fast - v.polished := rfl
    omega

-- Exact for arbitrary finite candidate lists and directed conflict lists.
theorem cut_correct (vs : List Net) (es : Edges) (x : Assignment)
    (hm : ∀ y, cut vs es x ≤ cut vs es y) :
    legal x es ∧ ∀ y, legal y es → total (fee x) vs ≤ total (fee y) vs := by
  have off : legal (fun _ => false) es := by simp [legal]
  have hx : legal x es := by
    apply forced (big vs)
    have h := hm (fun _ => false)
    unfold cut at h
    rw [clean _ _ _ off] at h
    have := off_bound vs
    omega
  refine ⟨hx, ?_⟩
  intro y hy
  have h := hm y
  unfold cut at h
  rw [clean _ _ _ hx, clean _ _ _ hy] at h
  rw [split_total x, split_total y]
  omega

-- Explicit external obligation. The physical implementation still needs
-- to be shown to simulate the decoded memory interface.
theorem compose_A (vs : List Net) (es : Edges) (x : Assignment)
    (hm : ∀ y, cut vs es x ≤ cut vs es y)
    (observe : Assignment → List Act → List Bool)
    (sim : legal x es → ∀ ev, observe x ev = trace moveA useA QA.s0 ev) :
    (legal x es ∧ ∀ y, legal y es → total (fee x) vs ≤ total (fee y) vs) ∧
    ∀ ev, observe x ev = trace (specStep Rule.direct) (specView Rule.direct) Phase.cold ev := by
  have h := cut_correct vs es x hm
  exact ⟨h, fun ev => (sim h.1 ev).trans (all_A ev)⟩

#print axioms cut_correct
#print axioms compose_A

-- Implications force all choices inside an SCC to coincide.
inductive Path (es : Edges) : Nat → Nat → Prop where
  | refl (i : Nat) : Path es i i
  | next {i j k : Nat} : Path es i j → (j,k) ∈ es → Path es i k

theorem along {es : Edges} {x : Assignment} (h : legal x es)
    {i j : Nat} (path : Path es i j) : x i = true → x j = true := by
  induction path with
  | refl => exact id
  | next _ edge ih => exact fun h0 => h _ edge (ih h0)

theorem scc_equal {es : Edges} {x : Assignment} (h : legal x es)
    {i j : Nat} (f : Path es i j) (b : Path es j i) : x i = x j := by
  have hf := along h f
  have hb := along h b
  cases hi : x i <;> cases hj : x j <;> simp_all

-- A representative map that sends each vertex into its own SCC preserves
-- the objective of every feasible assignment.
theorem scc_fee (es : Edges) (vs : List Net) (rep : Nat → Nat)
    (same : ∀ i, Path es i (rep i) ∧ Path es (rep i) i)
    (x : Assignment) (h : legal x es) :
    total (fee (fun i => x (rep i))) vs = total (fee x) vs := by
  have hx : (fun i => x (rep i)) = x := by
    funext i
    exact scc_equal h (same i).2 (same i).1
  rw [hx]

-- Zero-flow implications can be omitted from the dual witness when
-- the chosen assignment is separately checked on the original edges.
theorem support_optimal (vs : List Net) (small bigGraph : Edges)
    (sub : ∀ e ∈ small, e ∈ bigGraph) (x : Assignment)
    (feasible : legal x bigGraph) (hm : ∀ y, cut vs small x ≤ cut vs small y) :
    legal x bigGraph ∧ ∀ y, legal y bigGraph → total (fee x) vs ≤ total (fee y) vs := by
  refine ⟨feasible, ?_⟩
  intro y hy
  exact (cut_correct vs small x hm).2 y (fun e he => hy e (sub e he))

#print axioms scc_fee
#print axioms support_optimal

-- Placement pass. The dual price bounds the sum of any k selected
-- proposal gains, even before spatial conflicts are imposed.
namespace Placement
abbrev Offer := Nat × Nat
def tally (f : Offer → Nat) : List Offer → Nat
  | [] => 0
  | o :: os => f o + tally f os
def count (x : Assignment) (o : Offer) := if x o.1 then 1 else 0
def gain (x : Assignment) (o : Offer) := if x o.1 then o.2 else 0
def excess (price : Nat) (o : Offer) := o.2 - price

theorem price_bound (os : List Offer) (price : Nat) (x : Assignment) :
    tally (gain x) os ≤ tally (count x) os * price + tally (excess price) os := by
  induction os with
  | nil => simp [tally]
  | cons o os ih =>
    simp only [tally, Nat.add_mul]
    have hs : gain x o ≤ count x o * price + excess price o := by
      unfold gain count excess
      cases x o.1 <;> simp <;> omega
    omega

theorem optimum (os : List Offer) (k price : Nat) (x : Assignment)
    (hx : tally (count x) os ≤ k)
    (tight : tally (gain x) os = k * price + tally (excess price) os) :
    tally (count x) os ≤ k ∧
    ∀ y, tally (count y) os ≤ k → tally (gain y) os ≤ tally (gain x) os := by
  refine ⟨hx, ?_⟩
  intro y hy
  rw [tight]
  exact Nat.le_trans (price_bound os price y)
    (Nat.add_le_add_right (Nat.mul_le_mul_right price hy) _)
#print axioms optimum
end Placement
end Route