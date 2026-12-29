-- Lean-checked projection from workload context to a backend constraint.
-- The Python emitter records the same fields and includes this file's check
-- result in the evidence manifest.

structure Context where
  clockPeriodPs : Nat
  maxDelayPs : Nat
  inputWidth : Nat
  outputWidth : Nat

structure Constraint where
  clockPeriodPs : Nat
  maxDelayPs : Nat
  inputWidth : Nat
  outputWidth : Nat

def toConstraint (ctx : Context) : Constraint :=
  { clockPeriodPs := ctx.clockPeriodPs
    maxDelayPs := ctx.maxDelayPs
    inputWidth := ctx.inputWidth
    outputWidth := ctx.outputWidth }

def Valid (c : Constraint) : Prop :=
  0 < c.clockPeriodPs ∧
  0 < c.maxDelayPs ∧
  c.maxDelayPs ≤ c.clockPeriodPs ∧
  0 < c.inputWidth ∧
  0 < c.outputWidth

theorem projection_preserves_clock (ctx : Context) :
    (toConstraint ctx).clockPeriodPs = ctx.clockPeriodPs := by rfl

theorem projection_preserves_delay (ctx : Context) :
    (toConstraint ctx).maxDelayPs = ctx.maxDelayPs := by rfl

theorem projection_is_valid (ctx : Context)
    (hClock : 0 < ctx.clockPeriodPs)
    (hDelay : 0 < ctx.maxDelayPs)
    (hOrder : ctx.maxDelayPs ≤ ctx.clockPeriodPs)
    (hInput : 0 < ctx.inputWidth)
    (hOutput : 0 < ctx.outputWidth) :
    Valid (toConstraint ctx) := by
  exact ⟨hClock, hDelay, hOrder, hInput, hOutput⟩

theorem invalid_delay_rejected (ctx : Context)
    (h : ctx.clockPeriodPs < ctx.maxDelayPs) :
    ¬ Valid (toConstraint ctx) := by
  intro valid
  rcases valid with ⟨_, _, hOrder, _, _⟩
  exact (Nat.not_lt_of_ge hOrder) h
