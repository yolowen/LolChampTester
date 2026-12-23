# Generates the BP_KitChampion graphs as DSL (source of truth for them since 2026-12-07; attack cycle 2026-12-11).
# Usage: python scripts/ue_gen_kitchampion_dsl.py scripts/bp_kitchampion_dec07.dsl.txt
#   -> that file = EventGraph, plus scripts/bp_kitchampion_fn_<Name>.dsl.txt for the function graphs
#      DbgLine (one-line DBG print), DbgScript1 (self-test 1), DbgAtkTest (self-test 2, the attack cycle).
# Landing it in the editor (StopPIE first, see docs/UNREAL.md):
#   1. function graphs first (the EventGraph calls them): BlueprintTools.add_function_graph (+ add_function_param for
#      DbgLine: Label string, V1..V8 float); to REWRITE one, delete every node except its entry node, then write_graph_dsl.
#   2. EventGraph: find_nodes title "" -> delete_node each, then write_graph_dsl(graph=BP_KitChampion:EventGraph).
#   3. compile_blueprint(warnings_as_errors=true), save BP_KitChampion (+ BP_KitDummy / BP_KitHUD if dirty).
# New BP variables must exist before a write (BlueprintTools.add_variable / add_object_variable).
import itertools
import sys

_n = itertools.count(1)


def G(v):
    return f"(Variables|Default|Get{v})"


def S(v, x):
    return f"(Variables|Default|Set{v} {x})"


# ======================= BASIC ATTACK TABLE (anim pass 5, 2026-12-11) =======================
# The ONLY place the attack-cycle numbers live. League cycle: attack timer P = windup + cooldown.
# The clip is played at rate = clip length / P (capped), so it spans exactly P; the hit lands at
# hit-time / rate after the start; Kit is movement-locked only from the start to the hit.
ATK_P_GROUND = 1.47            # attack period on the ground = 1 / attack speed 0.68
ATK_P_AIR = 0.92               # attack period while flying (+60 % attack speed)
ATK_LEN_GROUND = 1.4667        # attack1 / attack2 / attack3: 45 frames at 30 fps
ATK_LEN_AIR = 0.9333           # attack_air1 / attack_air2: 29 frames
ATK_HIT_GROUND = 0.300         # hit frame inside the ground clips at rate 1
ATK_HIT_AIR = 0.200            # hit frame inside the air clips at rate 1
ATK_RATE_CAP = 1.6             # never play an attack clip faster than this; beyond it the settle is cut
#                                (BP variable AtkSpeedMul, 1.0 at BeginPlay, divides both periods: the hook for
#                                 attack-speed items/levels; above ~1.6x on the ground the cap takes over)
ATK_BLEND_FIRST_GROUND = 0.12  # idle / run -> first attack
ATK_BLEND_FIRST_AIR = 0.09     # fly loop -> air attack
ATK_BLEND_CHAIN = 0.03         # attack -> next attack (the clips start and end on the same stance)
ATK_BLEND_CUT = 0.10           # attack -> next attack when the rate cap cut the settle short
ATK_BLEND_REST_GROUND = 0.28   # clip played out -> idle
ATK_BLEND_REST_AIR = 0.15      # clip played out -> fly loop
ATK_BLEND_MOVE = 0.10          # move command (windup cancel or stutter-step) -> run / fly loop
ATK3_CHANCE = 0.25             # chance that a ground attack is attack3 (never twice in a row)
ATK_FRESH_GAP = 3.0            # this long without attacking -> the next string starts on attack1 / air1
ATK_FIDGET_GAP = 2.0           # no idle fidget during an attack clip or this long after one
ATK_QUEUE_GRACE = 0.25         # a queued left click may fire up to this long after the timer elapses
ATK_HOLD = 30.0                # attack montages: blend-out trigger 0 + this blend-out time = the last
#                                frame is HELD at full weight after the clip ends, until the next clip
#                                takes the slot with its own blend-in (no empty-slot pop when chaining)
ATK_CLIPS = ['attack1', 'attack2', 'attack3', 'attack_air1', 'attack_air2']   # AtkVariant 1..5


def play(a, loops, blend_in="0.12", blend_out="0.12", rate="1.0", trigger="(- 1.0)"):
    return (f'(Animation|Montage|PlaySlotAnimationasDynamicMontage :self ai :Asset "/Game/KitChampion/SK_KitChampion_Anim_{a}.SK_KitChampion_Anim_{a}" '
            f':SlotNodeName "DefaultSlot" :BlendInTime {blend_in} :BlendOutTime {blend_out} :InPlayRate {rate} :LoopCount {loops} :BlendOutTriggerTime {trigger} :InTimeToStartMontageAt 0.0)')


def pr(s):
    return f'(Development|PrintString :InString "{s}")'


def MV(x, y, z="0.0"):
    return f"(Math|Vector|MakeVector :X {x} :Y {y} :Z {z})"


def LEN2(dx, dy):
    return f"(Math|Vector|VectorLength {MV(dx, dy)})"


def MAX(a, b):
    return f"(Math|Float|Max(Float) {a} {b})"


def MIN(a, b):
    return f"(Math|Float|Min(Float) {a} {b})"


def state_loop():
    k = next(_n)
    return f"""(if {G('Flying')}
  {play('fly', 9999)}
  (elif (> spd 20.0)
    (bind wm{k} {play('walk', 9999)})
    {S('WalkMontage', f'wm{k}')}
    {S('Walking', 'true')}
    (else
      {play('idle', 9999)}
      {S('Walking', 'false')})))"""


def cat(parts):
    out = parts[-1]
    for p in reversed(parts[:-1]):
        out = f"(Utilities|String|Append :A {p} :B {out})"
    return out


def F(x):
    return f"(Utilities|String|ToString(Float) {x})"


def I(x):
    return f"(Utilities|String|ToString(Integer) {x})"


def B(x):
    return f"(Utilities|String|ToString(Boolean) {x})"


def VS(x):
    return f"(Utilities|String|ToString(Vector) {x})"


def dbg(label, extra=()):
    parts = [f'"DBG {label} t="', F('now'), '" pos="', VS('loc'), '" phase="', I(G('Phase'))]
    for name, e in extra:
        parts += [f'" {name}="', e]
    return f"(Development|PrintString :InString {cat(parts)} :bPrintToScreen false :bPrintToLog true)"


def d0():
    return LEN2(f"(- (.x loc) (.x {G('DbgP0')}))", f"(- (.y loc) (.y {G('DbgP0')}))")


def predash(length):
    """Clamp a dash of `length` cm along the aim direction so it stops short of walls, face the aim."""
    k = next(_n)
    end = MV(f'(+ (.x loc) (* dirx {length}))', f'(+ (.y loc) (* diry {length}))', '(.z loc)')
    hitd = LEN2(f'(- (.x hl{k}) (.x loc))', f'(- (.y hl{k}) (.y loc))')
    travel = f"(select ob{k} {MAX('0.0', MIN(length, f'(- {hitd} 6.0)'))} {length})"
    tgt = MV(f"(+ (.x loc) (* dirx {G('DashTravel')}))", f"(+ (.y loc) (* diry {G('DashTravel')}))", '(.z loc)')
    return f"""(bind (oh{k} ob{k}) (Collision|SphereTraceByChannel :Start loc :End {end} :Radius 40.0 :TraceChannel "TraceTypeQuery2" :bTraceComplex false))
(bind (_pa{k} _pb{k} _pc{k} _pd{k} hl{k}) (Collision|BreakHitResult oh{k}))
{S('DashTravel', travel)}
{S('DashTarget', tgt)}
(Transformation|SetActorRotation :NewRotation aimRot)"""


def dd(d):
    """2D distance from Kit to dummy d."""
    return LEN2(f"(- (.x (Transformation|GetActorLocation :self {d})) (.x loc))",
                f"(- (.y (Transformation|GetActorLocation :self {d})) (.y loc))")


def ddot(d):
    """cos of the angle between Kit's forward and the direction to dummy d."""
    return (f"(/ (+ (* (- (.x (Transformation|GetActorLocation :self {d})) (.x loc)) (.x fwd)) "
            f"(* (- (.y (Transformation|GetActorLocation :self {d})) (.y loc)) (.y fwd))) {MAX(dd(d), '1.0')})")


def hit(d, amt, magic="false", ku="0.0", stun="0.0"):
    return f"(Class|BPKitDummy|TakeHit :self {d} :Amount {amt} :BMagic {magic} :KnockupDur {ku} :StunDur {stun})"


def indent(s, n):
    return "\n".join((" " * n + line) if line else line for line in s.split("\n"))


WHITE = '"(R=1.000000,G=1.000000,B=1.000000,A=1.000000)"'

# ---------------- basic attack helpers (anim pass 5) ----------------
# AtkStage: 0 = no attack clip, 1 = windup (start -> hit, movement-locked, `bAttacking` true),
#           2 = after the hit: the clip is still playing out its settle, Kit is free to act.
ATK_ACTIVE = f"(Animation|Montage|MontageIsActive :self ai :Montage {G('AtkMontage')})"   # our clip still owns the slot
ANY_ACTIVE = "(Animation|Montage|MontageIsActive :self ai)"                              # any montage not blending out
SLOT_W = '(Animation|Montage|GetSlotLocalWeight :self ai :SlotNodeName "DefaultSlot")'
HP_T = f"(Class|BPKitDummy|GetHP :self {G('DbgDummy')})"


ATK_POS = f"(Animation|Montage|MontageGetPosition :self ai :Montage {G('AtkMontage')})"


def bone_fwd(b):
    """Forward offset in cm of bone b from the capsule centre, along Kit's facing (needs mesh, loc, fwd bound)."""
    sk = f'(Transformation|GetSocketLocation :self mesh :InSocketName "{b}")'
    return f"(+ (* (- (.x {sk}) (.x loc)) (.x fwd)) (* (- (.y {sk}) (.y loc)) (.y fwd)))"


def bone_z(b):
    """Height in cm of bone b above the capsule centre."""
    return f'(- (.z (Transformation|GetSocketLocation :self mesh :InSocketName "{b}")) (.z loc))'


def BF(x):
    """bool -> 1.0 / 0.0 for a DbgLine value pin."""
    return f"(select {x} 1.0 0.0)"


def dl(label, vals=()):
    """One DBG log line through the BP function DbgLine(Label, V1..V8):
    'DBG <label> [name,name,...] | t=<game time> | v1 | ... | v8'.  Far fewer nodes than an inline Append chain."""
    assert len(vals) <= 8, label
    names = ",".join(n for n, _ in vals)
    pins = "".join(f" :V{i + 1} {e}" for i, (_, e) in enumerate(vals))
    return f'(CallFunction|DbgLine :Label "{label} [{names}]"{pins})'


def dl2(label, vals=()):
    """DbgLine printed only by self-test 2 (it may read DbgDummy, which only that script sets)."""
    return f"(if (== {G('DebugScript')} 2)\n  {dl(label, vals)})"


def dl_any(label, vals=()):
    """DbgLine printed by any self-test."""
    return f"(if (> {G('DebugScript')} 0)\n  {dl(label, vals)})"


def mon_probe(label):
    """Two DBG lines: the numbers of the attack montage, and the object names of the active / attack montage."""
    names = cat([f'"DBG {label} names active="', "(Utilities|GetObjectName (Animation|Montage|GetCurrentActiveMontage :self ai))",
                 '" atkMontage="', f"(Utilities|GetObjectName {G('AtkMontage')})"])
    return [dl(label, [("atkActive", BF(ATK_ACTIVE)), ("atkPos", ATK_POS), ("slotW", SLOT_W), ("stage", G('AtkStage')), ("variant", G('AtkVariant')),
                       ("sinceStart", f"(- now {G('AtkStart')})"), ("sinceHit", f"(- now {G('AtkUntil')})"), ("hipsZ", bone_z("hips"))]),
            f"(Development|PrintString :InString {names} :bPrintToScreen false :bPrintToLog true)"]


def break_to_run():
    """A move command takes the slot from an attack clip: run (or the fly loop) in ATK_BLEND_MOVE."""
    k = next(_n)
    return f"""(if {G('Flying')}
  {play('fly', 9999, blend_in=ATK_BLEND_MOVE)}
  (else
    (bind wb{k} {play('walk', 9999, blend_in=ATK_BLEND_MOVE)})
    {S('WalkMontage', f'wb{k}')}
    {S('Walking', 'true')}
    {S('WalkHoldUntil', '(+ now 0.15)')}))"""


def atk_rest_loop():
    """The attack clip has played out to its end (the combat-ready stance): ease to the rest clip."""
    k = next(_n)
    return f"""(if {G('Flying')}
  {play('fly', 9999, blend_in=ATK_BLEND_REST_AIR)}
  (elif (> spd 20.0)
    (bind wr{k} {play('walk', 9999, blend_in=ATK_BLEND_MOVE)})
    {S('WalkMontage', f'wr{k}')}
    {S('Walking', 'true')}
    (else
      {play('idle', 9999, blend_in=ATK_BLEND_REST_GROUND)}
      {S('Walking', 'false')})))"""


def atk_play():
    """Play the clip of AtkVariant at AtkRate with AtkBlend, keep the montage in AtkMontage."""
    def one(i):
        k = next(_n)
        return (f"(bind am{k} {play(ATK_CLIPS[i], 1, blend_in=G('AtkBlend'), blend_out=ATK_HOLD, rate=G('AtkRate'), trigger='0.0')})\n"
                f"{S('AtkMontage', f'am{k}')}")
    v = G('AtkVariant')
    return f"""(if (== {v} 1)
{indent(one(0), 2)}
  (elif (== {v} 2)
{indent(one(1), 4)}
    (elif (== {v} 3)
{indent(one(2), 6)}
      (elif (== {v} 4)
{indent(one(3), 8)}
        (else
{indent(one(4), 10)})))))"""


def ground():
    """A move command on the ground: sets the move target; cancels a windup or breaks out of the settle."""
    return f"""{S('MoveTarget', G('CurLoc'))}
{S('HasTarget', 'true')}
{S('HasTargetDummy', 'false')}
{S('AttackReq', 'false')}
{S('AtkQueueUntil', '(- 1.0)')}
(if (== {G('AtkStage')} 1)
  ; move command during the windup: the attack is cancelled (no hit, no stack, no energy) and the attack timer resets
  {indent(dl2("ATK windup cancelled by move", [("sinceStart", f"(- now {G('AtkStart')})"), ("hpT", HP_T), ("hits", G('DbgHits'))]), 2).lstrip()}
  {S('Attacking', 'false')}
  {S('AtkStage', '0')}
  {S('NoMove', 'false')}
  {S('NextAttackTime', 'now')}
{indent(break_to_run(), 2)}
  (elif (== {G('AtkStage')} 2)
    ; after the hit Kit is free: stutter-step. The attack timer (NextAttackTime) keeps running.
    {indent(dl_any("ATK settle broken by move", [("sinceHit", f"(- now {G('AtkUntil')})"), ("timerLeft", f"(- {G('NextAttackTime')} now)")]), 4).lstrip()}
    {S('AtkStage', '0')}
{indent(break_to_run(), 4)}))"""

begin = f"""(event EventBeginPlay
  (bind ai (Components|SkeletalMesh|GetAnimInstance (Variables|Character|GetMesh)))
  (bind now (Utilities|Time|GetGameTimeinSeconds))
  ; CharMoveComp has bTickBeforeOwner false on the CDO, and this makes it tick AFTER this actor, so a move
  ; command issued in Tick is consumed in the same frame. On 2026-12-07 this one node was added with
  ; create_node and connect_pins, not through the DSL, so this line is untested as DSL text.
  (Components|Tick|AddTickPrerequisiteActor :self (Variables|Character|GetCharacterMovement) :PrerequisiteActor self)
  {S('Walking', 'false')}
  {S('HasTarget', 'false')}
  {S('Casting', 'true')}
  {S('Attacking', 'false')}
  {S('Dashing', 'false')}
  {S('NoMove', 'true')}
  {S('Recalling', 'false')}
  {S('Flying', 'false')}
  {S('RRecast', 'false')}
  {S('HasTargetDummy', 'false')}
  {S('AttackReq', 'false')}
  {S('RecallTime', '0.0')}
  {S('IdleTime', '0.0')}
  {S('FlyStacks', '0')}
  {S('WCharges', '0')}
  {S('DashKind', '0')}
  {S('FlightReq', '0.0')}
  {S('FlightUntil', '0.0')}
  {S('RRecastUntil', '0.0')}
  {S('DashId', '0')}
  {S('HitCount', '0')}
  {S('HealAcc', '0.0')}
  {S('NextAttackTime', '0.0')}
  {S('MaxHP', '650.0')}
  {S('HP', '650.0')}
  {S('MaxMana', '200.0')}
  {S('Mana', '200.0')}
  {S('Level', '1')}
  {S('ZoomTarget', '2250.0')}
  {S('CdQ', '0.0')}
  {S('CdW', '0.0')}
  {S('CdE', '0.0')}
  {S('CdR', '0.0')}
  {S('MeshZ', '(- 77.0)')}
  {S('QBufUntil', '(- 1.0)')}
  {S('AtkStage', '0')}
  {S('AtkUntil', '0.0')}
  {S('DashMinUntil', '0.0')}
  {S('DashTravel', '0.0')}
  {S('AtkVariant', '0')}
  {S('AtkAlt', '1')}
  {S('AtkAirAlt', '1')}
  {S('AtkStart', '(- 10.0)')}
  {S('AtkEnd', '(- 10.0)')}
  {S('AtkPeriod', str(ATK_P_GROUND))}
  {S('AtkSpeedMul', '1.0')}
  {S('AtkRate', '1.0')}
  {S('AtkBlend', str(ATK_BLEND_FIRST_GROUND))}
  {S('AtkRoll', '1.0')}
  {S('AtkQueueUntil', '(- 1.0)')}
  {S('AtkQueueYaw', '0.0')}
  {S('WalkHoldUntil', '0.0')}
  {S('DbgRoll', '(- 1.0)')}
  {S('DbgAtkN', '0')}
  {S('DbgHits', '0')}
  {S('DbgMark', '0')}
  {S('DbgReal', '0.0')}
  {S('DbgNoFly', 'false')}
  {S('GroundCmd', 'false')}
  {S('DbgStep', '0')}
  {S('DbgUntil', '2.0')}
  {S('DbgHold', 'false')}
  {S('DbgCur', 'false')}
  {S('BaseSpeed', '(Class|CharacterMovementComponent|GetMaxWalkSpeed :self (Variables|Character|GetCharacterMovement))')}
  {play('spawn', 1)}
  {pr('Spawn')}
  {S('Phase', '20')}
  {S('PhaseUntil', '(+ now 1.2)')}
  {S('NextClip', '2')}
  {S('ClipUntil', '(+ now 1.2)')})
"""


# ---------------- scripted self-test, runs only when the DebugScript default is above 0 ----------------
def cur_rel(dx, dy):
    return S('DbgCursor', MV(f"(+ (.x loc) {dx})", f"(+ (.y loc) {dy})", "(.z loc)"))


steps = [
    # (seconds to wait before the NEXT step, statements)
    ("0.0", [cur_rel("(- 600.0)", "0.0"), S('DbgCur', 'true'), S('DbgHold', 'true'), S('DbgP0', 'loc'),
             "(Utilities|Time|SetGlobalTimeDilation :TimeDilation 0.5)",
             dbg("S0 move command issued, RMB down and held", [("dt", F("DeltaSeconds")), ("spd", F("spd"))])]),
    ("0.0", ["(Utilities|Time|SetGlobalTimeDilation :TimeDilation 1.0)",
             dbg("S1 one tick after command", [("moved", F(d0())), ("spd", F("spd")), ("dt", F("DeltaSeconds"))])]),
    ("0.4", [dbg("S2 two ticks after command", [("moved", F(d0())), ("spd", F("spd")), ("dt", F("DeltaSeconds"))])]),
    ("0.4", [dbg("S3 RMB still held 0.4 s", [("moved", F(d0())), ("spd", F("spd"))]),
             S('DbgCursor', MV(f"(- (.x {G('DbgP0')}) 600.0)", f"(+ (.y {G('DbgP0')}) 200.0)", "(.z loc)"))]),
    ("1.6", [dbg("S4 RMB released after cursor moved +200 Y", [("moved", F(d0())), ("target", VS(G('MoveTarget')))]),
             S('DbgHold', 'false')]),
    ("0.6", [dbg("S5 after release", [("spd", F("spd")), ("target", VS(G('MoveTarget'))), ("hasTarget", B(G('HasTarget')))]),
             cur_rel("(- 500.0)", "0.0"), S('DbgP0', 'loc'), S('DbgQ', 'true'),
             dbg("S5 Q press 1 idle", [("cdQ", F(G('CdQ')))])]),
    ("0.1", [dbg("S6 after Q 1", [("hop", F(d0())), ("cdQ", F(G('CdQ')))]),
             S('CdQ', '0.0'), S('DbgLmb', 'true'),
             dbg("S6 attack issued by LMB")]),
    ("0.6", [dbg("S7 Q press 2 during attack windup", [("attacking", B(G('Attacking'))), ("atkStage", I(G('AtkStage'))), ("stacks", I(G('FlyStacks')))]),
             S('DbgP0', 'loc'), S('DbgQ', 'true')]),
    ("1.3", [dbg("S8 after Q 2", [("hop", F(d0())), ("attacking", B(G('Attacking'))), ("stacks", I(G('FlyStacks')))]),
             S('CdQ', '0.0'), S('DbgW', 'true'),
             dbg("S8 W press first cast")]),
    ("0.72", [cur_rel("(- 500.0)", "0.0"), S('DbgP0', 'loc'), S('DbgW', 'true'),
              dbg("S9 W recast with cursor 500 cm ahead", [("flying", B(G('Flying'))), ("charges", I(G('WCharges')))])]),
    ("0.8", [dbg("S10 Q press 3 during landing lockout", [("dive", F(d0())), ("cdQ", F(G('CdQ')))]),
             S('DbgP0', 'loc'), S('DbgQ', 'true')]),
    ("1.0", [dbg("S11 after buffered Q 3", [("hop", F(d0())), ("cdQ", F(G('CdQ')))]),
             cur_rel("(- 750.0)", "0.0"), S('DbgP0', 'loc'), S('DbgR', 'true'),
             dbg("S11 R press")]),
    ("1.0", [dbg("S12 after R", [("dash", F(d0())), ("flying", B(G('Flying'))), ("charges", I(G('WCharges')))]),
             cur_rel("(- 550.0)", "0.0"), S('DbgP0', 'loc'), S('DbgW', 'true'),
             dbg("S12 W recast into the end wall whose face is at x -2975")]),
    ("1.0", [dbg("S13 after wall dive", [("dive", F(d0()))]),
             S('DbgCur', 'false'),
             dbg("S14 script done")]),
]


def build_steps(step_list):
    """(extra condition or None, seconds to wait before the NEXT step, statements) -> one `if` per step.
    Highest step first, so a step that advances DbgStep cannot trigger the next one in the same tick."""
    out = ""
    for k in reversed(range(len(step_list))):
        cond, wait, body = step_list[k]
        due = f"(>= now {G('DbgUntil')})"
        if cond is not None:
            due = f"(and {due} {cond})"
        out += (f"(if (and (== {G('DbgStep')} {k}) {due})\n" + indent("\n".join(body), 2)
                + f"\n  {S('DbgStep', str(k + 1))}\n  {S('DbgUntil', f'(+ now {wait})')})\n")
    return out


dbg_block = build_steps([(None, w, b) for w, b in steps])

# ---------------- self-test 2 (DebugScript = 2): the basic-attack cycle ----------------
# Drives the same latches as the mouse: a right-click on a dummy = TargetDummy + bHasTargetDummy, a move command =
# DbgCursor + bDbgHold (RMB), a left click = bDbgLmb.  Extras a player does not have: bDbgNoFly zeroes the flight
# stacks so a ground string is not interrupted by the passive, DbgRoll forces the attack3 roll for attacks 3 and 4
# (expected: attack3, then NOT attack3), FlightReq 8 gives a long flight, AtkAlt is poked to 2 before a fresh string,
# AtkSpeedMul 2.1 exercises the rate cap, and two 30 s real-time freezes (time dilation 0.001) with the camera
# zoomed in to 650 let the PM capture the play window at a known moment (poll the log for "CAP1 hold begin").
REAL = "(Utilities|Time|GetRealTimeSeconds)"
HOLD_DONE = f"(>= {REAL} (+ {G('DbgReal')} 30.0))"
t_since_start = ("sinceStart", f"(- now {G('AtkStart')})")
t_since_hit = ("sinceHit", f"(- now {G('AtkUntil')})")
t_timer = ("timerLeft", f"(- {G('NextAttackTime')} now)")
t_hp = ("hpT", HP_T)
t_hits = ("hits", G('DbgHits'))
t_atkn = ("atkN", G('DbgAtkN'))
t_spd = ("spd", "spd")
t_stage = ("stage", G('AtkStage'))
t_flying = ("flying", BF(G('Flying')))


def t_moved():
    return ("moved", d0())


def dbg_target(x, y):
    """Right-click on the dummy standing at (x, y)."""
    k = next(_n)
    near = LEN2(f"(- (.x (Transformation|GetActorLocation :self dk{k})) {x})", f"(- (.y (Transformation|GetActorLocation :self dk{k})) {y})")
    return [f"(for dk{k} dummies\n  (if (< {near} 60.0)\n    {S('DbgDummy', f'dk{k}')}\n    {S('TargetDummy', f'dk{k}')}))",
            S('HasTargetDummy', 'true'), S('HasTarget', 'false')]


def hold_begin(label):
    return (["(Utilities|Time|SetGlobalTimeDilation :TimeDilation 0.001)", S('DbgReal', REAL)] + mon_probe(label)
            + [dl(label + " pose", [("x", "(.x loc)"), ("y", "(.y loc)"), ("z", "(.z loc)"), ("yaw", "(.yaw (Transformation|GetActorRotation))"),
                                    ("pawRfwd", bone_fwd("leg_FL_paw")), ("pawLfwd", bone_fwd("leg_FR_paw")), ("hipsFwd", bone_fwd("hips")), ("hipsZ", bone_z("hips"))])])


def hold_end(label):
    return ["(Utilities|Time|SetGlobalTimeDilation :TimeDilation 1.0)"] + mon_probe(label)


AFTER_LANDING_HIT = f"(and (not {G('Flying')}) (and (== {G('AtkStage')} 2) (<= {G('AtkVariant')} 3)))"
steps2 = [
    # ---- (a) auto-attack string on dummy d0
    (None, "0.0", [S('DbgNoFly', 'true'), S('ZoomTarget', '650.0')] + dbg_target("450.0", "(- 130.0)")
     + [dl("A0 right-click on dummy d0, flight stacks suppressed, camera zoomed in to 650 for the captures", [t_hp])]),
    (f"(and (== {G('AtkVariant')} 3) (and (== {G('AtkStage')} 1) (>= now (+ {G('AtkStart')} 0.26))))", "0.0",
     hold_begin("CAP1 hold begin, attack3 0.26 s into its windup")),
    (HOLD_DONE, "0.0", hold_end("CAP1 hold end")),
    # ---- (b) nothing queued after attack 7: the clip must play out, then idle
    (f"(and (>= {G('DbgAtkN')} 7) (== {G('AtkStage')} 2))", "0.0",
     [S('HasTargetDummy', 'false'), dl("A1 target cleared after the hit of attack 7, nothing queued", [t_since_hit, t_hp, t_hits])]),
    (f"(>= now (+ {G('AtkUntil')} 0.8))", "0.0", hold_begin("B0 probe and CAP2 hold begin, 0.8 s after the hit")),
    (HOLD_DONE, "0.0", hold_end("CAP2 hold end") + [S('ZoomTarget', '2250.0')]),
    (f"(>= now (+ {G('AtkEnd')} 0.5))", "1.0", mon_probe("B1 probe 0.5 s after the clip end")),
    # ---- (c) move command 0.15 s into a windup
    (None, "0.0", dbg_target("560.0", "0.0") + [dl("C0 right-click on dummy d1", [t_hp, t_hits, t_atkn])]),
    (f"(and (== {G('AtkStage')} 1) (>= now (+ {G('AtkStart')} 0.15)))", "0.0",
     [cur_rel("(- 400.0)", "0.0"), S('DbgCur', 'true'), S('DbgHold', 'true'), S('DbgP0', 'loc'),
      dl("C1 move command 0.15 s into the windup", [t_since_start, t_hp, t_hits, t_spd, t_timer])]),
    (None, "0.5", [dl("C2 one tick after the move command", [t_spd, t_moved(), t_stage, ("attacking", BF(G('Attacking'))), t_timer, t_hp, t_hits])]),
    (None, "0.3", [dl("C3 0.5 s later", [t_spd, t_moved(), t_stage, t_hp, t_hits, t_atkn]), S('DbgHold', 'false')]),
    # ---- (d) move command 0.1 s after a hit, then the attack is re-issued
    (None, "0.0", [S('DbgCur', 'false')] + dbg_target("560.0", "0.0") + [dl("D0 right-click on dummy d1 again", [t_hp, t_atkn])]),
    (f"(and (== {G('AtkStage')} 2) (>= now (+ {G('AtkUntil')} 0.1)))", "0.0",
     [cur_rel("(- 300.0)", "0.0"), S('DbgCur', 'true'), S('DbgHold', 'true'), S('DbgP0', 'loc'),
      dl("D1 move command 0.1 s after the hit", [t_since_hit, t_since_start, t_spd, t_timer, t_hp])]),
    (None, "0.25", [dl("D2 one tick after the move command", [t_spd, t_moved(), t_stage, t_timer])]),
    (None, "0.0", [S('DbgHold', 'false'), S('DbgCur', 'false'), S('DbgMark', G('DbgAtkN'))] + dbg_target("560.0", "0.0")
     + [dl("D3 attack re-issued by a right-click on d1", [t_since_start, t_timer, t_atkn])]),
    (f"(and (> {G('DbgAtkN')} {G('DbgMark')}) (== {G('AtkStage')} 2))", "2.5",
     [S('HasTargetDummy', 'false'), dl("D4 target cleared after the re-issued attack hit", [t_since_start, t_hp])]),
    # ---- (f) left clicks: one now, two more during the cooldown -> exactly one queued attack
    (None, "0.0", [S('DbgCursor', f"(Transformation|GetActorLocation :self {G('DbgDummy')})"), S('DbgCur', 'true'), S('DbgLmb', 'true'),
                   S('DbgMark', G('DbgAtkN')), dl("F0 left click 1 toward d1, attack timer elapsed", [t_timer, t_atkn, t_hp])]),
    (f"(and (> {G('DbgAtkN')} {G('DbgMark')}) (and (== {G('AtkStage')} 2) (>= now (+ {G('AtkUntil')} 0.2))))", "0.2",
     [S('DbgLmb', 'true'), dl("F1 left click 2, 0.2 s after the hit", [t_timer, t_atkn])]),
    (None, "0.0", [S('DbgLmb', 'true'), dl("F2 left click 3, 0.4 s after the hit", [t_timer, t_atkn, ("queueUntil", G('AtkQueueUntil'))])]),
    (f"(and (>= {G('DbgAtkN')} (+ {G('DbgMark')} 2)) (>= now (+ {G('AtkStart')} 2.2)))", "3.5",
     [dl("F3 2.2 s after the queued attack started", [("attacksSinceF0", f"(- {G('DbgAtkN')} {G('DbgMark')})"), t_stage, t_timer, t_hp]),
      S('DbgCur', 'false')]),
    # ---- (e) attack string while flying, then the first ground attack after landing
    (None, "1.3", [S('FlightReq', '8.0'), dl("E0 flight requested for 8 s")]),
    (None, "0.0", dbg_target("450.0", "130.0") + [S('DbgMark', G('DbgAtkN')),
                                                  dl("E1 right-click on dummy d2 while flying", [t_flying, t_hp, t_atkn])]),
    (AFTER_LANDING_HIT, "5.0", [S('HasTargetDummy', 'false'), dl("E2 target cleared after the first ground attack after landing", [t_atkn, t_hp])]),
    # ---- flight started by the passive in the middle of a ground string.  The alternation is poked to attack2 first:
    # more than 3 s have passed without attacking, so the string must still open on attack1.
    (None, "0.0", [S('DbgNoFly', 'false'), S('AtkAlt', '2')] + dbg_target("450.0", "(- 130.0)")
     + [dl("G0 right-click on dummy d0, flight stacks live, AtkAlt poked to 2", [("stacks", G('FlyStacks')), t_hp, t_atkn, ("sinceTimer", f"(- now {G('NextAttackTime')})")])]),
    (G('Flying'), "0.0", [dl("G1 flight started by 4 stacks", [t_since_hit, t_since_start, t_stage, t_atkn])]),
    (AFTER_LANDING_HIT, "5.0", [S('HasTargetDummy', 'false'), dl("G2 target cleared after the first ground attack after landing", [t_atkn])]),
    # ---- rate cap: attack speed x2.1 -> P 0.70 s, the clip would need rate 2.1, is capped at 1.6 and its settle is cut
    (None, "0.0", [S('DbgNoFly', 'true'), S('AtkSpeedMul', '2.1'), S('DbgMark', G('DbgAtkN'))] + dbg_target("560.0", "0.0")
     + [dl("H0 right-click on dummy d1 with AtkSpeedMul 2.1", [t_hp, t_atkn])]),
    (f"(and (>= {G('DbgAtkN')} (+ {G('DbgMark')} 4)) (== {G('AtkStage')} 2))", "2.5",
     [S('HasTargetDummy', 'false'), S('AtkSpeedMul', '1.0'), dl("H1 target cleared after 4 capped attacks, AtkSpeedMul back to 1", [t_atkn, t_hp])]),
    (None, "0.0", [S('DbgNoFly', 'false'), dl("S2 script done", [t_atkn, t_hits])]),
]
dbg_block2 = (f"(if {G('DbgNoFly')}\n  {S('FlyStacks', '0')})\n"
              + S('DbgRoll', f"(select (< {G('DbgAtkN')} 2) 1.0 (select (< {G('DbgAtkN')} 4) 0.0 (- 1.0)))") + "\n"
              + build_steps(steps2))

# ---------------- function graphs (written to their own graphs of BP_KitChampion, see main) ----------------
# The self-tests live in function graphs so the EventGraph stays small (its write time grows with its size) and a
# test can be changed without rewriting the EventGraph.  They re-derive the few tick values they read.
FN_PRELUDE = """  (bind now (Utilities|Time|GetGameTimeinSeconds))
  (bind loc (Transformation|GetActorLocation))
  (bind spd (Math|Vector|VectorLength (Transformation|GetVelocity)))
"""
_dl_parts = ['"DBG "', 'Label', '" | t="', F('(Utilities|Time|GetGameTimeinSeconds)')]
for _i in range(1, 9):
    _dl_parts += ['" | "', F(f'V{_i}')]
FUNCTIONS = {
    # name: (list of (param, type), DSL)
    'DbgLine': ([('Label', 'string')] + [(f'V{i}', 'float') for i in range(1, 9)],
                "(fn DbgLine (Label V1 V2 V3 V4 V5 V6 V7 V8)\n"
                f"  (Development|PrintString :InString {cat(_dl_parts)} :bPrintToScreen false :bPrintToLog true))\n"),
    'DbgScript1': ([], "(fn DbgScript1 ()\n" + FN_PRELUDE + "  (bind DeltaSeconds (Utilities|Time|GetWorldDeltaSeconds))\n"
                   + indent(dbg_block.rstrip(), 2) + ")\n"),
    'DbgAtkTest': ([], "(fn DbgAtkTest ()\n" + FN_PRELUDE
                   + "  (bind mesh (Variables|Character|GetMesh))\n"
                   + "  (bind fwd (Transformation|GetActorForwardVector))\n"
                   + "  (bind ai (Components|SkeletalMesh|GetAnimInstance mesh))\n"
                   + '  (bind dummies (Actor|GetAllActorsOfClass :ActorClass "/Game/KitArena/BP_KitDummy.BP_KitDummy_C"))\n'
                   + indent(dbg_block2.rstrip(), 2) + ")\n"),
}

# a spell that cancels a windup resets the attack timer, like a move command does
cast_flags = "\n".join([f"(if (== {G('AtkStage')} 1)\n  {S('NextAttackTime', 'now')})",
                        S('Attacking', 'false'), S('AtkStage', '0'), S('AtkQueueUntil', '(- 1.0)'), S('Casting', 'true'), S('NoMove', 'true'),
                        S('HasTarget', 'false'), S('Walking', 'false')])

# no attack for ATK_FRESH_GAP since the attack timer last elapsed (read before NextAttackTime is rewritten)
ATK_FRESH = f"(>= (- now {G('NextAttackTime')}) {ATK_FRESH_GAP})"

walk_scale = MIN('1.0', f"(/ mdist {MAX('(* (Class|CharacterMovementComponent|GetMaxWalkSpeed :self cm) DeltaSeconds)', '1.0')})")

rest = f"""; ---- walk to the move target, on the same tick as the command and with no facing gate
(if (and {G('HasTarget')} (and (not {G('Dashing')}) (not {G('NoMove')})))
  (if (> mdist 10.0)
    (Pawn|Input|AddMovementInput :WorldDirection (Math|Vector|Normalize {MV('mdx', 'mdy')}) :ScaleValue {walk_scale})
    (else
      {S('HasTarget', 'false')})))
; ---- chase and auto-attack the right-clicked dummy
(if (and {G('HasTargetDummy')} (and (not busy) (and (not {G('Dashing')}) (not {G('NoMove')}))))
  (if (> {LEN2('tdx', 'tdy')} arange)
    (Pawn|Input|AddMovementInput :WorldDirection (Math|Vector|Normalize {MV('tdx', 'tdy')}))
    (elif (>= now {G('NextAttackTime')})
      (Transformation|SetActorRotation :NewRotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw (.yaw (Math|Rotator|FindLookatRotation loc tloc))))
      {S('AttackReq', 'true')})))
; ---- locomotion clip switch
(if (and (not busy) (not {G('Flying')}))
  (if (and (> spd 20.0) (not {G('Walking')}))
    ; moving during an attack settle (stage 2) breaks out of it in ATK_BLEND_MOVE
    (bind wmL {play('walk', 9999, blend_in=f"(select (== {G('AtkStage')} 2) {ATK_BLEND_MOVE} 0.12)")})
    {S('WalkMontage', 'wmL')}
    {S('Walking', 'true')}
    {S('AtkStage', '0')}
    (if (== {G('NextClip')} 3)
      {S('NextClip', '0')})
    (elif (and (<= spd 20.0) (and {G('Walking')} (>= now {G('WalkHoldUntil')})))
      {play('idle', 9999)}
      {S('Walking', 'false')})))
(if {G('Walking')}
  (Animation|Montage|MontageSetPlayRate :self ai :Montage {G('WalkMontage')} :NewPlayRate (/ spd 345.0)))
; ---- B recall
(if (and (Game|Player|WasInputKeyJustPressed pc "B") (and (not busy) (and (not {G('Flying')}) (not (Movement|IsFalling cm)))))
  {S('Recalling', 'true')}
  {S('RecallTime', '0.0')}
  {S('HasTarget', 'false')}
  {S('HasTargetDummy', 'false')}
  {S('Walking', 'false')}
  {play('recall', 9999)}
  {pr('Recalling')})
; ---- W Dogfight
(if (and {G('InW')} (== {G('Phase')} 0))
  (if (and {G('Flying')} (> {G('WCharges')} 0))
    {S('WCharges', f"(- {G('WCharges')} 1)")}
{indent(cast_flags, 4)}
{indent(predash('wlen'), 4)}
    {S('DashSpeed', MIN('1500.0', f"(/ {G('DashTravel')} 0.28)"))}
    {S('DashKind', '1')}
    {S('Phase', '1')}
    {S('PhaseUntil', '(+ now 0.32)')}
    {S('MeshZ', '73.0')}
    {play('climb', 1)}
    {pr('Dogfight - dive!')}
    (elif (<= {G('CdW')} 0.0)
      {S('CdW', '14.0')}
      (if (== {G('AtkStage')} 1)
        {S('NextAttackTime', 'now')})
      {S('Attacking', 'false')}
      {S('AtkStage', '0')}
      {S('Casting', 'false')}
      {S('NoMove', 'false')}
      {S('WCharges', f"(select (< {G('WCharges')} 1) 1 {G('WCharges')})")}
      {S('FlightReq', '3.0')}
      {pr('Dogfight - airborne, dive armed')})))
; ---- R Aerial Ace
(if (and {G('InR')} (== {G('Phase')} 0))
  (if (and {G('RRecast')} (< now {G('RRecastUntil')}))
    {S('RRecast', 'false')}
{indent(cast_flags, 4)}
{indent(predash('750.0'), 4)}
    {S('DashSpeed', '1900.0')}
    {S('DashKind', '4')}
    {S('Phase', '2')}
    {S('PhaseUntil', 'now')}
    {pr('Aerial Ace - recast')}
    (elif (<= {G('CdR')} 0.0)
      {S('CdR', '90.0')}
{indent(cast_flags, 6)}
{indent(predash('750.0'), 6)}
      {S('DashSpeed', '1900.0')}
      {S('DashKind', '2')}
      {S('Phase', '2')}
      {S('PhaseUntil', '(+ now 0.3)')}
      {play('brace', 1)}
      {pr('Aerial Ace - bracing')})))
; ---- Q Tailflip: press is buffered 0.35 s, cancels an attack, casts whenever Phase is 0 and off cooldown
(if (and (>= {G('QBufUntil')} now) (and (<= {G('CdQ')} 0.0) (and (== {G('Phase')} 0) (not {G('Recalling')}))))
  {S('QBufUntil', '(- 1.0)')}
  {S('CdQ', '7.0')}
{indent(cast_flags, 2)}
{indent(predash('120.0'), 2)}
  {S('DashSpeed', f"(/ {G('DashTravel')} 0.225)")}
  {S('DashMinUntil', '(+ now 0.225)')}
  {S('DashKind', '3')}
  {S('Phase', '10')}
  {S('Dashing', 'true')}
  (Collision|SetCollisionResponsetoChannel :self cap :Channel "ECC_Pawn" :NewResponse "ECR_Ignore")
  {play('tailflip', 1)}
  {S('NextClip', '3')}
  {S('ClipUntil', '(+ now 0.37)')}
  {pr('Tailflip')})
; ---- E Icicle Feathers, unchanged placeholder
(if (and {G('InE')} (and (<= {G('CdE')} 0.0) (and (>= {G('Mana')} 50.0) (not busy))))
  {S('CdE', '0.6')}
  {S('Mana', f"(- {G('Mana')} 50.0)")}
  (Transformation|SetActorRotation :NewRotation aimRot)
  {S('HealAcc', '0.0')}
  (if {G('Flying')}
    {play('cast_air', 1)}
    (else
      {play('cast', 1)}))
  {S('NextClip', '3')}
  {S('ClipUntil', '(+ now 0.32)')}
  (Rendering|Debug|DrawDebugCone :Origin loc :Direction {MV('dirx', 'diry')} :Length 520.0 :AngleWidth 0.436 :AngleHeight 0.25 :NumSides 16 :LineColor {WHITE} :Duration 0.4 :Thickness 2.0)
  (for de dummies
    (if (and (<= {dd('de')} 520.0) (>= {ddot('de')} 0.906))
      {hit('de', '88.0', 'true')}
      {S('HealAcc', f"(+ {G('HealAcc')} 17.6)")}))
  {S('HP', MIN(G('MaxHP'), f"(+ {G('HP')} (* 0.2 {G('HealAcc')}))"))}
  {pr('Icicle Feathers')})
; ---- basic attack (League cycle, see the BASIC ATTACK TABLE at the top of the generator)
; a left click while the attack timer is still running after a hit queues exactly ONE attack toward that click
(if (and {G('InLmb')} (and (< now {G('NextAttackTime')}) (!= {G('AtkStage')} 1)))
  {S('AtkQueueUntil', f"(+ {G('NextAttackTime')} {ATK_QUEUE_GRACE})")}
  {S('AtkQueueYaw', '(.yaw aimRot)')})
; start: an auto-attack request, a left click or a queued click, once the attack timer has elapsed
(if (and (or {G('AttackReq')} (or {G('InLmb')} (>= {G('AtkQueueUntil')} now))) (and (>= now {G('NextAttackTime')}) (not busy)))
  (if (and {G('InLmb')} {G('CurOK')})
    (Transformation|SetActorRotation :NewRotation aimRot)
    (elif (and (not {G('InLmb')}) (>= {G('AtkQueueUntil')} now))
      (Transformation|SetActorRotation :NewRotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw {G('AtkQueueYaw')}))))
  {S('AtkQueueUntil', '(- 1.0)')}
  ; blend-in, latched before the state changes: clip-to-clip when the previous attack clip still owns the slot
  {S('AtkBlend', f"(select (== {G('AtkStage')} 2) (select (< now (- {G('AtkEnd')} 0.05)) {ATK_BLEND_CUT} {ATK_BLEND_CHAIN}) (select {G('Flying')} {ATK_BLEND_FIRST_AIR} {ATK_BLEND_FIRST_GROUND}))")}
  ; variant: ground alternates 1 <-> 2 with an ATK3_CHANCE roll for 3 (never twice in a row, alternation untouched);
  ; air alternates 4 <-> 5; a string that starts after ATK_FRESH_GAP without attacking starts on 1 / 4
  {S('AtkRoll', f"(select (>= {G('DbgRoll')} 0.0) {G('DbgRoll')} (Math|Random|RandomFloat))")}
  (if {G('Flying')}
    (if {ATK_FRESH}
      {S('AtkAirAlt', '1')})
    {S('AtkVariant', f"(+ 3 {G('AtkAirAlt')})")}
    {S('AtkAirAlt', f"(- 3 {G('AtkAirAlt')})")}
    (else
      (if {ATK_FRESH}
        {S('AtkAlt', '1')})
      (if (and (not {ATK_FRESH}) (and (!= {G('AtkVariant')} 3) (< {G('AtkRoll')} {ATK3_CHANCE})))
        {S('AtkVariant', '3')}
        (else
          {S('AtkVariant', G('AtkAlt'))}
          {S('AtkAlt', f"(- 3 {G('AtkAlt')})")}))))
  ; timing: rate = clip length / P (capped), hit at clip-hit-time / rate, clip end at clip length / rate
  {S('AtkPeriod', f"(/ (select {G('Flying')} {ATK_P_AIR} {ATK_P_GROUND}) {MAX(G('AtkSpeedMul'), '0.1')})")}
  {S('AtkRate', MIN(str(ATK_RATE_CAP), f"(/ (select {G('Flying')} {ATK_LEN_AIR} {ATK_LEN_GROUND}) {G('AtkPeriod')})"))}
  (if (> {G('DebugScript')} 0)
    {S('DbgAtkN', f"(+ {G('DbgAtkN')} 1)")}
    {dl("ATK start", [("n", G('DbgAtkN')), ("variant", G('AtkVariant')), ("sincePrev", f"(- now {G('AtkStart')})"), ("late", f"(- now {G('NextAttackTime')})"),
                      ("blend", G('AtkBlend')), ("rate", G('AtkRate')), ("roll", G('AtkRoll')), ("flying", BF(G('Flying')))])}
    {dl("ATK start prev clip", [("prevActive", BF(ATK_ACTIVE)), ("prevPos", ATK_POS), ("slotW", SLOT_W), ("period", G('AtkPeriod'))])})
  ; the attack timer: a chained attack counts from the moment it was due, so the average interval is exactly P
  {S('NextAttackTime', f"(+ (select (< (- now {G('NextAttackTime')}) 0.05) {G('NextAttackTime')} now) {G('AtkPeriod')})")}
  {S('AtkStart', 'now')}
  {S('AtkUntil', f"(+ now (/ (select {G('Flying')} {ATK_HIT_AIR} {ATK_HIT_GROUND}) {G('AtkRate')}))")}
  {S('AtkEnd', f"(+ now (/ (select {G('Flying')} {ATK_LEN_AIR} {ATK_LEN_GROUND}) {G('AtkRate')}))")}
  {S('Attacking', 'true')}
  {S('NoMove', 'true')}
  {S('HasTarget', 'false')}
  {S('Walking', 'false')}
  (if (!= {G('NextClip')} 2)
    {S('NextClip', '0')})
  {S('AtkStage', '1')}
{indent(atk_play(), 2)}
  {pr('Attack')})
{S('AttackReq', 'false')}
; ---- attack settle (stage 2), checked AFTER the start block so a chained attack never sees an idle frame
(if (== {G('AtkStage')} 2)
  (if (>= now {G('AtkEnd')})
    ; the clip has played out and holds its last frame: ease to the rest clip, unless another clip owns the slot
    (if (or {ATK_ACTIVE} (not {ANY_ACTIVE}))
      {indent(dl_any("ATK clip played out, rest clip starts", [("sinceHit", f"(- now {G('AtkUntil')})"), ("sinceStart", f"(- now {G('AtkStart')})"), ("flying", BF(G('Flying'))),
                                                              ("slotW", SLOT_W), ("atkPos", ATK_POS)]), 6).lstrip()}
{indent(atk_rest_loop(), 6)})
    {S('AtkStage', '0')}
    (elif (and (< now (- {G('AtkEnd')} (+ 0.1 (* 2.0 DeltaSeconds)))) (not {ATK_ACTIVE}))
      ; another clip (E cast, recall, ...) took the slot during the settle: the attack no longer owns it
      {S('AtkStage', '0')})))
; ---- idle fidget, cosmetic only: never during an attack clip or within ATK_FIDGET_GAP after one
(if (and (not busy) (and (not {G('Flying')}) (and (not {G('Walking')}) (and (>= {G('IdleTime')} 10.0) (and (== {G('AtkStage')} 0) (>= now (+ {G('AtkEnd')} {ATK_FIDGET_GAP})))))))
  {S('IdleTime', '0.0')}
  {play('idle2', 1)}
  {pr('Fidget')}
  {S('NextClip', '3')}
  {S('ClipUntil', '(+ now 2.35)')})"""

arm = (f"(Class|SpringArmComponent|SetTargetArmLength :self {G('CameraBoom')} :TargetArmLength "
       f"(Math|Interpolation|FInterpTo :Current (Class|SpringArmComponent|GetTargetArmLength :self {G('CameraBoom')}) "
       f":Target {G('ZoomTarget')} :DeltaTime DeltaSeconds :InterpSpeed 8.0))")
meshz = (f"(Transformation|SetRelativeLocation :self mesh :NewLocation "
         + MV('(.x rl)', '(.y rl)', f"(Math|Interpolation|FInterpTo :Current (.z rl) :Target {G('MeshZ')} :DeltaTime DeltaSeconds :InterpSpeed 10.0)")
         + " :bSweep false :bTeleport false)")
arrive_loc = MV(f"(.x {G('DashTarget')})", f"(.y {G('DashTarget')})", '(.z loc)')
step_loc = MV(f"(+ (.x loc) (* (/ ddx {MAX('ddist', '1.0')}) dstep))", f"(+ (.y loc) (* (/ ddy {MAX('ddist', '1.0')}) dstep))", '(.z loc)')

tick = f"""(event EventTick (DeltaSeconds)
  (bind pc (Game|GetPlayerController 0))
  (bind mesh (Variables|Character|GetMesh))
  (bind ai (Components|SkeletalMesh|GetAnimInstance mesh))
  (bind cm (Variables|Character|GetCharacterMovement))
  (bind cap (Variables|Character|GetCapsuleComponent))
  (bind now (Utilities|Time|GetGameTimeinSeconds))
  (bind loc (Transformation|GetActorLocation))
  (bind fwd (Transformation|GetActorForwardVector))
  (bind spd (Math|Vector|VectorLength (Transformation|GetVelocity)))
  (bind rl (Class|SceneComponent|GetRelativeLocation :self mesh))
  (bind (chit cok) (Game|Player|GetHitResultUnderCursorbyChannel pc "TraceTypeQuery1" false))
  (bind (_c1 _c2 _c3 _c4 cloc _c6 _c7 _c8 _c9 cactor) (Collision|BreakHitResult chit))
  (bind busy (or {G('Casting')} (or {G('Recalling')} {G('Attacking')})))
  (bind anyKey (or {G('InQ')} (or {G('InW')} (or {G('InE')} (or {G('InR')} (or {G('InLmb')} {G('InRmb')}))))))
  (bind adx (- (.x {G('CurLoc')}) (.x loc)))
  (bind ady (- (.y {G('CurLoc')}) (.y loc)))
  (bind adist {LEN2('adx', 'ady')})
  (bind aok (and {G('CurOK')} (> adist 1.0)))
  (bind dirx (select aok (/ adx {MAX('adist', '1.0')}) (.x fwd)))
  (bind diry (select aok (/ ady {MAX('adist', '1.0')}) (.y fwd)))
  (bind aimRot (Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw (.yaw (Math|Rotator|FindLookatRotation loc (+ loc {MV('dirx', 'diry')})))))
  (bind wlen (select {G('CurOK')} {MIN('adist', G('WDiveRange'))} {G('WDiveRange')}))
  (bind ddx (- (.x {G('DashTarget')}) (.x loc)))
  (bind ddy (- (.y {G('DashTarget')}) (.y loc)))
  (bind ddist {LEN2('ddx', 'ddy')})
  (bind dstep (* {G('DashSpeed')} DeltaSeconds))
  (bind mdx (- (.x {G('MoveTarget')}) (.x loc)))
  (bind mdy (- (.y {G('MoveTarget')}) (.y loc)))
  (bind mdist {LEN2('mdx', 'mdy')})
  (bind tloc (Transformation|GetActorLocation :self {G('TargetDummy')}))
  (bind tdx (- (.x tloc) (.x loc)))
  (bind tdy (- (.y tloc) (.y loc)))
  (bind arange (select {G('Flying')} 250.0 150.0))
  (bind dummies (Actor|GetAllActorsOfClass :ActorClass "/Game/KitArena/BP_KitDummy.BP_KitDummy_C"))
  {S('Mana', MIN(G('MaxMana'), f"(+ {G('Mana')} (* 10.0 DeltaSeconds))"))}
  {S('CdQ', MAX('0.0', f"(- {G('CdQ')} DeltaSeconds)"))}
  {S('CdW', MAX('0.0', f"(- {G('CdW')} DeltaSeconds)"))}
  {S('CdE', MAX('0.0', f"(- {G('CdE')} DeltaSeconds)"))}
  {S('CdR', MAX('0.0', f"(- {G('CdR')} DeltaSeconds)"))}
  (if (Game|Player|WasInputKeyJustPressed pc "MouseScrollUp")
    {S('ZoomTarget', MAX('1000.0', f"(- {G('ZoomTarget')} 125.0)"))})
  (if (Game|Player|WasInputKeyJustPressed pc "MouseScrollDown")
    {S('ZoomTarget', MIN('2250.0', f"(+ {G('ZoomTarget')} 125.0)"))})
  {arm}
  ; ---- scripted self-test, OFF unless the DebugScript default is set above 0
  {S('DbgQ', 'false')}
  {S('DbgW', 'false')}
  {S('DbgR', 'false')}
  {S('DbgLmb', 'false')}
  (if (== {G('DebugScript')} 1)
    (CallFunction|DbgScript1)
    (elif (== {G('DebugScript')} 2)
      (CallFunction|DbgAtkTest)))
  {S('DbgRmb', G('DbgHold'))}
  ; ---- latch this tick's inputs once, so every later node sees the same values
  {S('CurOK', f"(or cok {G('DbgCur')})")}
  {S('CurLoc', f"(select {G('DbgCur')} {G('DbgCursor')} cloc)")}
  {S('InQ', f'(or (Game|Player|WasInputKeyJustPressed pc "Q") {G("DbgQ")})')}
  {S('InW', f'(or (Game|Player|WasInputKeyJustPressed pc "W") {G("DbgW")})')}
  {S('InE', '(Game|Player|WasInputKeyJustPressed pc "E")')}
  {S('InR', f'(or (Game|Player|WasInputKeyJustPressed pc "R") {G("DbgR")})')}
  {S('InLmb', f'(or (Game|Player|WasInputKeyJustPressed pc "LeftMouseButton") {G("DbgLmb")})')}
  {S('InRmb', f'(or (or (Game|Player|IsInputKeyDown pc "RightMouseButton") (Game|Player|WasInputKeyJustPressed pc "RightMouseButton")) {G("DbgRmb")})')}
  (if {G('InQ')}
    {S('QBufUntil', '(+ now 0.35)')})
  (if (or anyKey (or (> spd 20.0) (or busy (!= {G('AtkStage')} 0))))
    {S('IdleTime', '0.0')}
    (else
      {S('IdleTime', f"(+ {G('IdleTime')} DeltaSeconds)")}))
  ; ---- flight requests
  (if (and (> {G('FlightReq')} 0.0) (!= {G('AtkStage')} 1))
    (if {G('Flying')}
      {S('FlightUntil', MAX(G('FlightUntil'), f"(+ now {G('FlightReq')})"))}
      (else
        {S('Flying', 'true')}
        {S('FlightUntil', f"(+ now {G('FlightReq')})")}
        {S('MeshZ', '(- 17.0)')}
        {S('Walking', 'false')}
        {indent(dl_any("flight starts", [("stage", G('AtkStage')), ("sinceHit", f"(- now {G('AtkUntil')})")]), 8).lstrip()}
        {S('AtkStage', '0')}
        (Class|CharacterMovementComponent|SetMaxWalkSpeed :self cm :MaxWalkSpeed (* {G('BaseSpeed')} 1.1))
        (if (not (and (== {G('Phase')} 10) (or (== {G('DashKind')} 2) (== {G('DashKind')} 4))))
          {play('takeoff', 1)}
          {S('NextClip', '1')}
          {S('ClipUntil', '(+ now 1.05)')})
        {pr('Flying!')}))
    {S('FlightReq', '0.0')})
  ; ---- end of a timed lockout: slam landing, spawn
  (if (and (== {G('Phase')} 20) (>= now {G('PhaseUntil')}))
    {S('Phase', '0')}
    {S('Casting', 'false')}
    {S('NoMove', 'false')})
  ; ---- queued clip: 1 fly loop, 2 loop by state and release the clip owner, 3 loop by state
  (if (and (!= {G('NextClip')} 0) (and (>= now {G('ClipUntil')}) (== {G('Phase')} 0)))
    (if (== {G('NextClip')} 1)
      {play('fly', 9999)}
      (elif (== {G('NextClip')} 2)
{indent(state_loop(), 8)}
        {S('Casting', 'false')}
        (else
{indent(state_loop(), 10)})))
    {S('NextClip', '0')})
  ; ---- flight ends
  (if (and {G('Flying')} (and (>= now {G('FlightUntil')}) (and (== {G('Phase')} 0) (!= {G('AtkStage')} 1))))
    {indent(dl_any("flight ends", [("stage", G('AtkStage')), ("late", f"(- now {G('FlightUntil')})"), ("sinceHit", f"(- now {G('AtkUntil')})")]), 4).lstrip()}
    {S('Flying', 'false')}
    {S('WCharges', '0')}
    {S('MeshZ', '(- 77.0)')}
    (Class|CharacterMovementComponent|SetMaxWalkSpeed :self cm :MaxWalkSpeed {G('BaseSpeed')})
    {S('Casting', 'true')}
    {S('Attacking', 'false')}
    {S('AtkStage', '0')}
    {S('NoMove', 'false')}
    {play('land', 1)}
    {S('NextClip', '2')}
    {S('ClipUntil', '(+ now 0.85)')}
    {pr('Flight ended')})
  {meshz}
  ; ---- W climb finished, start the fall
  (if (and (== {G('Phase')} 1) (>= now {G('PhaseUntil')}))
    {S('Phase', '10')}
    {S('DashMinUntil', '(+ now 0.28)')}
    {S('MeshZ', '(- 17.0)')}
    {S('Dashing', 'true')}
    {S('NoMove', 'false')}
    (Collision|SetCollisionResponsetoChannel :self cap :Channel "ECC_Pawn" :NewResponse "ECR_Ignore")
    {play('dive', 9999)}
    (if (> {G('DebugScript')} 0)
      {dbg("dive fall start", [("travel", F(G('DashTravel'))), ("speed", F(G('DashSpeed')))])}))
  ; ---- R brace finished, start the dash
  (if (and (== {G('Phase')} 2) (>= now {G('PhaseUntil')}))
    {S('Phase', '10')}
    {S('DashMinUntil', '0.0')}
    {S('Dashing', 'true')}
    {S('NoMove', 'false')}
    (Collision|SetCollisionResponsetoChannel :self cap :Channel "ECC_Pawn" :NewResponse "ECR_Ignore")
    {play('dash', 9999)}
    {S('DashId', f"(+ {G('DashId')} 1)")}
    (Rendering|Debug|DrawDebugLine :LineStart loc :LineEnd {G('DashTarget')} :Duration 0.6 :Thickness 140.0)
    {pr('Aerial Ace - stun 0.25 s')}
    (if (> {G('DebugScript')} 0)
      {dbg("R dash start", [("travel", F(G('DashTravel')))])})
    (if (== {G('DashKind')} 2)
      {S('FlightReq', '6.0')}
      {S('WCharges', '2')}
      {S('RRecast', 'true')}
      {S('RRecastUntil', '(+ now 6.0)')}))
  ; ---- dash step: straight line to DashTarget, which the cast already clamped short of any wall
  (if (== {G('Phase')} 10)
    (if (<= ddist dstep)
      (if (>= now {G('DashMinUntil')})
        (Transformation|SetActorLocation :NewLocation {arrive_loc} :bSweep false :bTeleport true)
        {S('Phase', '11')})
      (else
        (Transformation|SetActorLocation :NewLocation {step_loc} :bSweep false :bTeleport true)))
    (if (or (== {G('DashKind')} 2) (== {G('DashKind')} 4))
      (for dr dummies
        (if (and (<= {dd('dr')} 90.0) (!= (Class|BPKitDummy|GetLastRDashId :self dr) {G('DashId')}))
          (Class|BPKitDummy|SetLastRDashId :self dr :LastRDashId {G('DashId')})
          {hit('dr', '210.0', 'false', '0.0', '0.25')}))))
  ; ---- dash arrival
  (if (== {G('Phase')} 11)
    {S('Dashing', 'false')}
    (Collision|SetCollisionResponsetoChannel :self cap :Channel "ECC_Pawn" :NewResponse "ECR_Block")
    (if (> {G('DebugScript')} 0)
      {dbg("dash arrived", [("kind", I(G('DashKind'))), ("travel", F(G('DashTravel')))])})
    (if (== {G('DashKind')} 1)
      (Rendering|Debug|DrawDebugSphere :Center {MV('(.x loc)', '(.y loc)', '(- (.z loc) 77.0)')} :Radius 200.0 :Segments 24 :LineColor {WHITE} :Duration 0.6 :Thickness 3.0)
      {pr('Dive landed - knock-up 0.75 s')}
      (for ds dummies
        (if (<= {dd('ds')} 200.0)
          {hit('ds', '122.0', 'false', '0.75', '0.0')}))
      {play('slam', 1)}
      {S('NextClip', '1')}
      {S('ClipUntil', '(+ now 0.45)')}
      {S('Phase', '20')}
      {S('PhaseUntil', '(+ now 0.2)')}
      {S('NoMove', 'true')}
      (elif (== {G('DashKind')} 3)
        (Rendering|Debug|DrawDebugCone :Origin loc :Direction fwd :Length 325.0 :AngleWidth 0.698 :AngleHeight 0.3 :NumSides 16 :LineColor {WHITE} :Duration 0.5 :Thickness 2.0)
        {pr('Tailflip impact')}
        {S('HitCount', '0')}
        {S('SweetHit', 'false')}
        (for dq dummies
          (if (and (<= {dd('dq')} 325.0) (>= {ddot('dq')} 0.766))
            {hit('dq', f"(select (>= {dd('dq')} 195.0) 177.0 118.0)")}
            {S('HitCount', f"(+ {G('HitCount')} 1)")}
            (if (>= {dd('dq')} 195.0)
              {S('SweetHit', 'true')})))
        (if (and (> {G('HitCount')} 0) (not {G('Flying')}))
          {S('FlyStacks', f"(+ {G('FlyStacks')} (select {G('SweetHit')} 2 1))")})
        {S('Phase', '0')}
        {S('Casting', 'false')}
        {S('NoMove', 'false')}
        (else
          {S('NextClip', '1')}
          {S('ClipUntil', 'now')}
          {S('Phase', '0')}
          {S('Casting', 'false')}
          {S('NoMove', 'false')}))))
  (if (and (>= {G('FlyStacks')} 4) (not {G('Flying')}))
    {S('FlyStacks', '0')}
    {S('FlightReq', '4.0')})
  ; ---- recall channel
  (if {G('Recalling')}
    (if anyKey
      {S('Recalling', 'false')}
      {play('idle', 9999)}
      {pr('Recall cancelled')}
      (else
        {S('RecallTime', f"(+ {G('RecallTime')} DeltaSeconds)")}
        (Development|PrintString :InString "Recalling" :Duration 0.0)
        (if (>= {G('RecallTime')} 8.0)
          {S('Recalling', 'false')}
          (Transformation|SetActorLocation :NewLocation {MV('(- 200.0)', '0.0', '140.0')} :bSweep false :bTeleport true)
          {S('HasTarget', 'false')}
          {S('Walking', 'false')}
          {play('idle', 9999)}
          {pr('Recalled')}))))
  ; ---- basic attack hit on world time (no Delay nodes), on the tick nearest the due time. The windup ends here:
  ; Kit is free again and the clip plays on.
  ; The start and the settle of the cycle live in the then_1 branch below.
  (if (and (== {G('AtkStage')} 1) (>= (+ now (* 0.5 DeltaSeconds)) {G('AtkUntil')}))
    {S('Attacking', 'false')}
    {S('NoMove', 'false')}
    (if (> {G('DebugScript')} 0)
      {S('DbgHits', f"(+ {G('DbgHits')} 1)")})
    {indent(dl2("ATK hit", [("n", G('DbgAtkN')), ("variant", G('AtkVariant')), ("sinceStart", f"(- now {G('AtkStart')})"), ("hpBefore", HP_T),
                            ("pawRfwd", bone_fwd("leg_FL_paw")), ("pawLfwd", bone_fwd("leg_FR_paw")), ("hipsFwd", bone_fwd("hips")), ("hipsZ", bone_z("hips"))]), 4).lstrip()}
    {S('Mana', MIN(G('MaxMana'), f"(+ {G('Mana')} (select {G('Flying')} 20.0 10.0))"))}
    (if (not {G('Flying')})
      {S('FlyStacks', f"(+ {G('FlyStacks')} 1)")})
    (for da dummies
      (if (and (<= {dd('da')} arange) (>= {ddot('da')} 0.707))
        {hit('da', '122.0')}
        (if {G('Flying')}
          {hit('da', '14.0', 'true')})))
    {S('AtkStage', '2')}
    {indent(dl2("ATK hit applied", [("hpAfter", HP_T), ("stacks", G('FlyStacks')), ("mana", G('Mana')), ("flying", BF(G('Flying')))]), 4).lstrip()})
  ; ---- right mouse: then_0 takes the command and its cast ends that branch, then_1 always runs the rest of the tick
  (Utilities|FlowControl|Sequence
    (:then_0
      (if (and {G('InRmb')} {G('CurOK')})
        (if {G('DbgCur')}
          {S('GroundCmd', 'true')}
          (else
            (bind hitDummy (Utilities|Casting|CastToBP_KitDummy :Object cactor)
              (:then
                {S('TargetDummy', 'hitDummy')}
                {S('HasTargetDummy', 'true')}
                {S('HasTarget', 'false')})
              (:CastFailed
                {S('GroundCmd', 'true')}))))))
    (:then_1
      ; ---- a move command on the ground (raised by then_0 this tick)
      (if {G('GroundCmd')}
        {S('GroundCmd', 'false')}
{indent(ground(), 8)})
{indent(rest, 6)})))
"""

code = begin + "\n" + tick

def balance(text):
    depth = 0
    instr = False
    for line in text.split("\n"):
        if line.lstrip().startswith(";"):
            continue
        for ch in line:
            if ch == '"':
                instr = not instr
            elif not instr:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
    return depth


if __name__ == "__main__":
    # argv: EventGraph output file(s).  The function graphs go next to the first one as
    # bp_kitchampion_fn_<Name>.dsl.txt (write them to BP_KitChampion:<Name> BEFORE the EventGraph).
    import os
    for p in sys.argv[1:]:
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(code)
    print("EventGraph chars", len(code), "forms", code.count("("), "paren balance", balance(code))
    if sys.argv[1:]:
        base = os.path.dirname(os.path.abspath(sys.argv[1]))
        for name, (params, text) in FUNCTIONS.items():
            with open(os.path.join(base, f"bp_kitchampion_fn_{name}.dsl.txt"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            print(name, "params", len(params), "chars", len(text), "forms", text.count("("), "paren balance", balance(text))
