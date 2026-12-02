/-
  FLORA × TOE-SYLVA —— 契约不变量的形式化骨架 (specification sketch)

  状态：类型与命题为真，证明多为 `sorry`。用途是把「要证什么」钉死，
  接进 TOE-SYLVA 后逐步消 sorry。请勿作为已完成证明引用。
-/
import Std

namespace Flora.Contracts

inductive RestraintType where
  | distance_bound | angle_bound | pocket_enclosure | interface_contact | rg_compaction
  deriving Repr, DecidableEq

inductive PrecisionClass where
  | exact | bounded | vague
  deriving Repr, DecidableEq

structure AtomSelector where
  chain : String
  resIndex : Nat      -- 1-based
  atomName : String   -- 默认 "CA"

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
  schedule : String                 -- cosine_warmup | late_stage | constant
  smcParticles : Nat
  smcCheckpoints : List Float

/-- 链长环境：chainId ↦ 残基数。 -/
def SeqLen := List (String × Nat)

def chainLen (env : SeqLen) (c : String) : Option Nat :=
  (env.find? (fun p => p.fst == c)).map Prod.snd

/-! ## R1–R5 判定谓词（把 G0 门禁写成可判定的布尔函数） -/

def wellFormedCheckpoint (cps : List Float) : Bool :=
  (∀ x ∈ cps, 0 < x && x <= 1) &&
  (cps.zip cps.drop 1).all (fun (a, b) => a < b)

def selectorInRange (env : SeqLen) (s : AtomSelector) : Bool :=
  match chainLen env s.chain with
  | some len => 1 <= s.resIndex && s.resIndex <= len
  | none => false

def termValid (env : SeqLen) (maxW : Float) (t : PotentialTerm) : Bool :=
  (t.rationale.length >= 20) &&                                   -- R1
  (¬ (t.precisionClass == .vague && t.weight > 0.2 * maxW)) &&    -- R2
  (¬ (t.precisionClass == .vague && t.type == .angle_bound)) &&   -- R2
  t.citation.isNonempty &&                                        -- R3（真实版应联网校验）
  (t.selectors.all (selectorInRange env))                          -- R4

/-- G0 门禁：整份 spec 是否合法。sequenceHash 匹配由外部 oracle 提供。 -/
def gateG0 (env : SeqLen) (hashActual : String) (spec : GuidancePotentialSpec) : Bool :=
  (spec.sequenceHash == hashActual) &&                            -- R4 顶层
  wellFormedCheckpoint spec.smcCheckpoints &&                      -- R5
  (let ws := spec.terms.map (·.weight); let mx := ws.foldl max 0.0;
    spec.terms.all (termValid env mx))

/-! ## 待证性质（接进 TOE-SYLVA 后清 sorry） -/

/-- G0 健全性：被放行的 spec，其每条 term 都满足硬约束。 -/
theorem g0_soundness
    (env : SeqLen) (h : String) (spec : GuidancePotentialSpec)
    (acc : gateG0 env h spec = true) :
    ∀ t ∈ spec.terms, ∃ maxW, termValid env maxW t = true := by
  sorry

/-- 谱系 content-addressed：id 是内容的单射函数 ⟹ 无哈希碰撞即无重复语义。 -/
structure LineageRecord where
  id : String
  parentId : Option String
  content : String                 -- canonicalJson(record \ {id})

/-- append-only 谱系是树：不存在成环（以 parentId 深度归纳）。 -/
axiom depth : LineageRecord → Nat
theorem lineage_acyclic (r : LineageRecord) (p : r.parentId.map depth = some (depth r - 1)) :
    True := by simp  -- 占位：真正刻画需 inductive 树

end Flora.Contracts
