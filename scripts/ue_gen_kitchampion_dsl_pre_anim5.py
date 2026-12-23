# Generates the BP_KitChampion EventGraph DSL (source of truth for that graph since 2026-12-07).
# Usage: python scripts/ue_gen_kitchampion_dsl.py <out file> [<out file> ...]
# Then, in the editor (StopPIE first): clear the graph (find_nodes title "" -> delete_node each) and
# BlueprintTools.write_graph_dsl(graph=BP_KitChampion:EventGraph, code=<file text>).  See docs/UNREAL.md.
import itertools
import sys

_n = itertools.count(1)


def G(v):
    return f"(Variables|Default|Get{v})"


def S(v, x):
    return f"(Variables|Default|Set{v} {x})"


def play(a, loops):
    return (f'(Animation|Montage|PlaySlotAnimationasDynamicMontage :self ai :Asset "/Game/KitChampion/SK_KitChampion_Anim_{a}.SK_KitChampion_Anim_{a}" '
            f':SlotNodeName "DefaultSlot" :BlendInTime 0.12 :BlendOutTime 0.12 :InPlayRate 1.0 :LoopCount {loops} :BlendOutTriggerTime (- 1.0) :InTimeToStartMontageAt 0.0)')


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
# highest step first, so a step that advances DbgStep cannot trigger the next one in the same tick
dbg_block = ""
for k in reversed(range(len(steps))):
    wait, body = steps[k]
    dbg_block += (f"(if (and (== {G('DbgStep')} {k}) (>= now {G('DbgUntil')}))\n" + indent("\n".join(body), 2)
                  + f"\n  {S('DbgStep', str(k + 1))}\n  {S('DbgUntil', f'(+ now {wait})')})\n")

ground = f"""{S('MoveTarget', G('CurLoc'))}
{S('HasTarget', 'true')}
{S('HasTargetDummy', 'false')}
{S('AttackReq', 'false')}
(if {G('Attacking')}
  {S('Attacking', 'false')}
  {S('AtkStage', '0')}
  {S('NoMove', 'false')}
  {S('Walking', 'false')}
  (if {G('Flying')}
    {play('fly', 9999)}
    (else
      {play('idle', 9999)})))"""

cast_flags = "\n".join([S('Attacking', 'false'), S('AtkStage', '0'), S('Casting', 'true'), S('NoMove', 'true'),
                        S('HasTarget', 'false'), S('Walking', 'false')])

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
      {S('NextAttackTime', f"(+ now (select {G('Flying')} 0.92 1.47))")}
      (Transformation|SetActorRotation :NewRotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw (.yaw (Math|Rotator|FindLookatRotation loc tloc))))
      {S('AttackReq', 'true')})))
; ---- locomotion clip switch
(if (and (not busy) (not {G('Flying')}))
  (if (and (> spd 20.0) (not {G('Walking')}))
    (bind wmL {play('walk', 9999)})
    {S('WalkMontage', 'wmL')}
    {S('Walking', 'true')}
    (if (== {G('NextClip')} 3)
      {S('NextClip', '0')})
    (elif (and (<= spd 20.0) {G('Walking')})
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
; ---- basic attack start: left click faces the cursor, an auto-attack request keeps facing its target
(if (and (or {G('InLmb')} {G('AttackReq')}) (not busy))
  (if (and {G('CurOK')} (not {G('AttackReq')}))
    (Transformation|SetActorRotation :NewRotation aimRot))
  {S('AttackReq', 'false')}
  {S('Attacking', 'true')}
  {S('NoMove', 'true')}
  {S('HasTarget', 'false')}
  {S('Walking', 'false')}
  (if (!= {G('NextClip')} 2)
    {S('NextClip', '0')})
  {play('attack', 1)}
  {pr('Attack')}
  {S('AtkStage', '1')}
  {S('AtkUntil', f"(+ now (select {G('Flying')} 0.19 0.3))")})
; ---- idle fidget, cosmetic only: it no longer owns the cast flag
(if (and (not busy) (and (not {G('Flying')}) (and (not {G('Walking')}) (>= {G('IdleTime')} 10.0))))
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
  (if (> {G('DebugScript')} 0)
{indent(dbg_block.rstrip(), 4)})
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
  (if (or anyKey (or (> spd 20.0) busy))
    {S('IdleTime', '0.0')}
    (else
      {S('IdleTime', f"(+ {G('IdleTime')} DeltaSeconds)")}))
  ; ---- flight requests
  (if (> {G('FlightReq')} 0.0)
    (if {G('Flying')}
      {S('FlightUntil', MAX(G('FlightUntil'), f"(+ now {G('FlightReq')})"))}
      (else
        {S('Flying', 'true')}
        {S('FlightUntil', f"(+ now {G('FlightReq')})")}
        {S('MeshZ', '(- 17.0)')}
        {S('Walking', 'false')}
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
  (if (and {G('Flying')} (and (>= now {G('FlightUntil')}) (== {G('Phase')} 0)))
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
  ; ---- basic attack timeline on world time: no Delay nodes, so a cancelled attack leaves no stale tail
  (if (and {G('Attacking')} (and (== {G('AtkStage')} 1) (>= now {G('AtkUntil')})))
    {S('NoMove', 'false')}
    {S('Mana', MIN(G('MaxMana'), f"(+ {G('Mana')} (select {G('Flying')} 20.0 10.0))"))}
    (if (not {G('Flying')})
      {S('FlyStacks', f"(+ {G('FlyStacks')} 1)")})
    (for da dummies
      (if (and (<= {dd('da')} arange) (>= {ddot('da')} 0.707))
        {hit('da', '122.0')}
        (if {G('Flying')}
          {hit('da', '14.0', 'true')})))
    {S('AtkStage', '2')}
    {S('AtkUntil', f"(+ now (select {G('Flying')} 0.23 0.37))")}
    (elif (and {G('Attacking')} (and (== {G('AtkStage')} 2) (>= now {G('AtkUntil')})))
{indent(state_loop(), 6)}
      {S('Attacking', 'false')}
      {S('AtkStage', '0')}))
  ; ---- right mouse: then_0 takes the command and its cast ends that branch, then_1 always runs the rest of the tick
  (Utilities|FlowControl|Sequence
    (:then_0
      (if (and {G('InRmb')} {G('CurOK')})
        (if {G('DbgCur')}
{indent(ground, 10)}
          (else
            (bind hitDummy (Utilities|Casting|CastToBP_KitDummy :Object cactor)
              (:then
                {S('TargetDummy', 'hitDummy')}
                {S('HasTargetDummy', 'true')}
                {S('HasTarget', 'false')})
              (:CastFailed
{indent(ground, 16)}))))))
    (:then_1
{indent(rest, 6)})))
"""

code = begin + "\n" + tick

if __name__ == "__main__":
    for p in sys.argv[1:]:
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(code)
    depth = 0
    instr = False
    for line in code.split("\n"):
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
    print("chars", len(code), "paren balance", depth)
