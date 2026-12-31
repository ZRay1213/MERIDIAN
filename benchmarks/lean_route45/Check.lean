import Route
open Route
set_option autoImplicit false

-- The executable validates a witness on the finite projection. It is not
-- a kernel proof of the extraction of geometry from DEF.
def ensureOk (ok : Bool) (why : String) : IO Unit := do
  unless ok do throw (IO.userError why)

def numbers (s : String) : IO (List Nat) :=
  (s.trim.splitOn " ").mapM fun x => do
    let some v := x.toNat? | throw (IO.userError "bad number")
    return v

def checkFlow (file : String) : IO Unit := do
  let rows ← IO.FS.lines file
  let [n,m] ← numbers rows[0]! | throw (IO.userError "size")
  ensureOk (rows.size == n + m + 1) "record count"
  let mut balance := Array.mkArray n (0 : Int)
  let mut side := Array.mkArray n false
  let mut supply := 0
  let mut demand := 0
  let mut cap := 1
  let mut value := 0
  let mut offset := 0
  for i in [0:n] do
    let [a,b,k,f] ← numbers rows[i+1]! | throw (IO.userError "node")
    let width := (a-b) + (b-a)
    ensureOk (k ≤ 1 && f ≤ width) "unary arc"
    cap := cap + width
    let right := k == 1
    side := side.set! i right
    if b < a then
      supply := supply + f
      balance := balance.set! i (Int.ofNat f)
    else
      demand := demand + f
      balance := balance.set! i (-(Int.ofNat f))
    let v : Net := ⟨i,a,b⟩
    value := value + fee (fun _ => right) v
    offset := offset + base v
  for t in [0:m] do
    let [i,j,f] ← numbers rows[n+1+t]! | throw (IO.userError "edge")
    ensureOk (i < n && j < n && f ≤ cap) "edge capacity"
    ensureOk (!side[i]! || side[j]!) "implication"
    let bi := balance[i]!
    balance := balance.set! i (bi - Int.ofNat f)
    let bj := balance[j]!
    balance := balance.set! j (bj + Int.ofNat f)
  ensureOk (balance.all (· == 0)) "flow conservation"
  ensureOk (supply == demand && value == offset + supply) "duality gap"
  IO.println s!"CUT_OK {n} {m} {value} {supply}"

def decodeEvent (c : Char) : IO Act := do
  match c with
  | 'R' => return .R
  | 'P' => return .P
  | 'L' => return .L
  | 'F' => return .F
  | 'X' => return .X
  | _ => throw (IO.userError "bad action")

-- The second-address probe X returns a word, but emits no selector in trace.
def hexWord (s : String) : IO Nat := do
  ensureOk (s.length == 8) "hex width"
  let mut v := 0
  for c in s.toList do
    let d := if '0' ≤ c && c ≤ '9' then c.toNat - 48 else
             if 'a' ≤ c && c ≤ 'f' then c.toNat - 87 else 16
    ensureOk (d < 16) "hex digit"
    v := 16*v+d
  return v

def replay (ev : List Act) (selectors : List Bool) : IO (Array Nat) := do
  let mut bus := 0x12345600
  let mut prior := 0
  let mut q := selectors
  let mut output := #[]
  let mut j := 0
  for a in ev do
    j := j+1
    match a with
    | .L => bus := 0x67000000+j
    | .F => bus := 0x9abc0000+j
    | .P => bus := (bus/256)*256+j
    | .X => output := output.push 0
    | .R =>
      let usePrev :: rest := q | throw (IO.userError "missing selector")
      prior := if usePrev then prior else bus
      q := rest
      output := output.push prior
  ensureOk q.isEmpty "extra selector"
  return output

def checkFront (file : String) : IO Unit := do
  let rows ← IO.FS.lines file
  ensureOk (rows.size == 4419 && rows[0]!.trim == "set,word,answer") "holdout"
  for row in rows.toList.drop 1 do
    let [_,word,answers] := row.trim.splitOn "," | throw (IO.userError "history")
    let ev ← word.toList.mapM decodeEvent
    let seen := trace moveA useA QA.s0 ev
    let expected := trace (specStep Rule.direct) (specView Rule.direct) Phase.cold ev
    let actual ← (answers.splitOn " ").mapM hexWord
    let predicted ← replay ev seen
    ensureOk (seen == expected && predicted.toList == actual) "history mismatch"
  IO.println "FRONT_OK 4418"

def checkPlacement (path : String) : IO Unit := do
  let rows ← IO.FS.lines path
  let [n,k,price,target] ← numbers rows[0]! | throw (IO.userError "placement header")
  ensureOk (rows.size == n+1 && k > 0 && k ≤ n) "placement size"
  let mut gain := 0
  let mut used := 0
  let mut bound := k * price
  for row in rows.toList.drop 1 do
    let [w,b] ← numbers row | throw (IO.userError "placement offer")
    ensureOk (w > 0 && b ≤ 1) "placement values"
    used := used + b
    gain := gain + b * w
    bound := bound + (w-price)
  ensureOk (used == k && gain == target && gain == bound) "placement duality"
  IO.println s!"PLACE_OK {n} {k} {gain}"

def main (args : List String) : IO Unit := do
  match args with
  | [history, cert] =>
    checkFront history
    checkFlow cert
  | [history, cert, offers] =>
    checkFront history
    checkPlacement offers
    checkFlow cert
  | _ => throw (IO.userError "expected histories, flow and optional placement")
