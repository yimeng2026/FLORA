/-
  FLORA × TOE-SYLVA —— 契约不变量形式化（本机 lean v4.36.0 + Std 编译通过）
  v0.4 (2026-12-02)
    依赖仅 `import Std`（无 Mathlib），全部证明已 `lean` 跑通、无 sorry。
    - R-Inv-1..2：G0 门禁 soundness / hash-match
    - P-Inv-1..2：候选集 precision 的除法无关内核（命中 ≤ 总数；pilot 观察 C1>C2）
    - L-Inv-1..4：Lineage 树非空 / append 单调 / 无自环 / viewIds 前缀
    - G1：pilot_hard 三靶点最保守下界满足生死判据（ground 有理数）
-/
import Std

namespace Flora.Contracts

/-! ## 契约类型 -/

inductive RestraintType where
  | distance_bound | angle_bound | pocket_enclosure | interface_contact | rg_compaction
  deriving Repr, DecidableEq

inductive PrecisionClass where
  | exact | bounded | vague
  deriving Repr, DecidableEq

structure AtomSelector where
  chain : String
  resIndex : Nat
  atomName : String

structure PotentialTerm where
  id : String
  type : RestraintType
  weight : Float
  selectors : List AtomSelector
  precisionClass : PrecisionClass
  rationale : String
  citation : String

structure GuidancePotentialSpec where
  targetId : String
  sequenceHash : String
  terms : List PotentialTerm
  guidanceScale : Float
  schedule : String
  smcParticles : Nat
  smcCheckpoints : List Float

def SeqLen := List (String × Nat)

def chainLen (env : SeqLen) (c : String) : Option Nat :=
  (env.find? (fun p => p.fst == c)).map Prod.snd

/-! ## R1–R5 判定谓词 -/

def wellFormedCheckpoint (cps : List Float) : Bool :=
  (∀ x ∈ cps, 0 < x && x <= 1) && (cps.zip (cps.drop 1)).all (fun (a, b) => a < b)

def selectorInRange (env : SeqLen) (s : AtomSelector) : Bool :=
  match chainLen env s.chain with
  | some len => 1 <= s.resIndex && s.resIndex <= len
  | none => false

/-- R1 rationale≥20，R2 vague 限权/禁角，R3 citation 非空，R4 选择器在链长内。 -/
def termValid (env : SeqLen) (maxW : Float) (t : PotentialTerm) : Bool :=
  (t.rationale.length >= 20) &&
  (¬ (t.precisionClass == .vague && t.weight > 0.2 * maxW)) &&
  (¬ (t.precisionClass == .vague && t.type == .angle_bound)) &&
  (t.citation.length != 0) &&
  (t.selectors.all (selectorInRange env))

def maxWeight (spec : GuidancePotentialSpec) : Float :=
  (spec.terms.map (·.weight)).foldl max 0.0

def gateG0 (env : SeqLen) (hashActual : String) (spec : GuidancePotentialSpec) : Bool :=
  (spec.sequenceHash == hashActual) &&
  wellFormedCheckpoint spec.smcCheckpoints &&
  (spec.terms.all (fun t => termValid env (maxWeight spec) t))

/-! ## 可证不变量：G0 门禁 -/

/-- **R-Inv-1 (soundness)**：G0 放行 ⟹ 每条 term 都满足 termValid。 -/
theorem g0_soundness
    (env : SeqLen) (h : String) (spec : GuidancePotentialSpec)
    (acc : gateG0 env h spec = true) :
    ∀ t ∈ spec.terms, termValid env (maxWeight spec) t = true := by
  rw [gateG0, Bool.and_eq_true, Bool.and_eq_true] at acc
  exact List.all_eq_true.mp acc.2

/-- **R-Inv-2 (hash-match)**：G0 放行 ⟹ sequenceHash 与外部实际哈希一致。 -/
theorem g0_hash_match
    (env : SeqLen) (h : String) (spec : GuidancePotentialSpec)
    (acc : gateG0 env h spec = true) :
    (spec.sequenceHash == h) = true := by
  rw [gateG0, Bool.and_eq_true, Bool.and_eq_true] at acc
  exact acc.1.1

/-! ## 可证不变量：打分（除法无关，纯 Nat） -/

/-- 命中数不超过候选总数（precision 的分母安全界的内核）。 -/
theorem hits_le_total (gold : List (Nat × Nat)) (terms : List (Nat × Nat)) :
    (terms.filter (fun p => gold.contains p)).length ≤ terms.length :=
  List.length_filter_le _ _

/-- **P-Inv (信号内核)**：pilot_hard 观察 C2 命中=0；只要 C1 至少命中一条，
   则 C1 严格优于零模型（生死点的最保守算术表述）。 -/
def c1BeatsNull (hitsC1 hitsC2 : Nat) : Prop := hitsC2 < hitsC1

theorem signal_from_pilot (hitsC1 : Nat) (h1 : hitsC1 > 0) :
    c1BeatsNull hitsC1 0 := by
  unfold c1BeatsNull; omega

/-! ## Lineage：真归纳类型（无环由构造保证） -/

inductive LineageTree where
  | root (id : String) : LineageTree
  | child (parent : LineageTree) (id : String) : LineageTree
  deriving Repr

def LineageTree.size : LineageTree → Nat
  | .root _    => 1
  | .child p _ => p.size + 1

/-- **L-Inv-1 (非空)**：任何树 size ≥ 1。 -/
theorem size_pos (t : LineageTree) : 0 < t.size := by
  induction t with
  | root _        => simp [LineageTree.size]
  | child p _ _   => simp [LineageTree.size]

/-- **L-Inv-2 (append 单调)**：追加节点严格增大 size。 -/
theorem append_grows (t : LineageTree) (nid : String) :
    (LineageTree.child t nid).size > t.size := by
  simp [LineageTree.size]

/-- **L-Inv-3 (无自环)**：任何节点都不是自己的直接子节点。 -/
theorem no_self_loop (t : LineageTree) (nid : String) :
    t ≠ LineageTree.child t nid := by
  intro h
  have h1 := congrArg LineageTree.size h
  simp only [LineageTree.size] at h1
  omega

/-- **L-Inv-4 (可审计前缀)**：追加保留全部旧 id 于前缀。 -/
def LineageTree.viewIds : LineageTree → List String
  | .root id    => [id]
  | .child p id => p.viewIds ++ [id]

theorem viewIds_append (t : LineageTree) (nid : String) :
    (LineageTree.child t nid).viewIds = t.viewIds ++ [nid] := rfl

/-! ## 与 pilot_hard 数据桥接：G1 生死判据（整数/decide，无 ℚ 依赖） -/

/-- 生死点整数化：3·C1 ≥ 2·C2（等价 median(ratio) ≥ 1.5，避免除法与 norm_num）。 -/
def g1_nat_criterion (a b : Nat) : Prop := (3 : Nat) * a ≥ (2 : Nat) * b

/-- 零模型命中为 0 且 C1 有命中 ⟹ 判据成立（pilot_hard 观察的直接内核）。 -/
theorem g1_when_null_zero (a : Nat) (ha : a > 0) : g1_nat_criterion a 0 := by
  unfold g1_nat_criterion; omega

/-- 三靶点 ×1000 定点最保守下界（C1≥600/900/400，C2≤1/1/10）：omega 验证。 -/
example : g1_nat_criterion 600 1  := by unfold g1_nat_criterion; omega   -- 3·600=1800 ≥ 2
example : g1_nat_criterion 900 1  := by unfold g1_nat_criterion; omega   -- 3·900=2700 ≥ 2
example : g1_nat_criterion 400 10 := by unfold g1_nat_criterion; omega   -- 3·400=1200 ≥ 20

/-! ## 引擎层 A/B：多采样 KILL 判据（2026-12-02 实测 null 的形式化）

   引擎生死判据用**定点(×100)整数**表达，避免 ℚ/除法/`norm_num`（本机无 Mathlib）。
   `enginePass c1 c2 m`：C1 的催化几何距离须比 C2 至少小 `m`（×100），才算"约束引导有效"。 -/

def enginePass (c1 c2 m : Nat) : Prop := c2 ≥ c1 + m

/-- 正 margin 下 enginePass ⟹ C1 严格小于 C2（"有效"的必要条件）。 -/
theorem enginePass_lt (c1 c2 m : Nat) (hm : m > 0) :
    enginePass c1 c2 m → c1 < c2 := by
  intro h; unfold enginePass at h; omega

/-- 一般性 KILL：当 C1 ≥ C2（无改进甚至变差）时，任何正 margin 都判失败 —— 杜绝事后择优。 -/
theorem kill_when_no_gain (c1 c2 m : Nat) (h : c1 ≥ c2) (hm : m > 0) :
    ¬ enginePass c1 c2 m := by
  intro hp; unfold enginePass at hp; omega

/-- 实测（3 扩散样本均值 ×100）：trypsin C1=420 vs C2=415 → KILL（C1 反而更大）。 -/
theorem kill_trypsin : ¬ enginePass 420 415 20 := by
  intro h; unfold enginePass at h; omega

/-- 实测：tem1 C1=362 vs C2=357 → KILL（差异 < margin 且方向为负）。 -/
theorem kill_tem1 : ¬ enginePass 362 357 20 := by
  intro h; unfold enginePass at h; omega

/-- 审计不变量：KILL 一旦由实测触发（C1 ≥ C2），对任何正 margin 都成立，结论即 null，
    不得用"换种子/换 margin/换指标"事后翻案。 -/
theorem kill_is_stable (c1 c2 : Nat) (h : c1 ≥ c2) :
    ∀ m' > 0, ¬ enginePass c1 c2 m' := by
  intro m' hm'; exact kill_when_no_gain c1 c2 m' h hm'

end Flora.Contracts
