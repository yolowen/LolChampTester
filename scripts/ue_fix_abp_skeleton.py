"""ue_fix_abp_skeleton.py — run INSIDE the Unreal editor (not PIE) to re-link ABP_KitChampion to its skeleton.

Why: the AnimBlueprint was created over MCP, which cannot set `TargetSkeleton`; it worked in the session that made it, but
after an editor restart it fails to compile ("The skeleton asset for this animation Blueprint is missing") and the champion
stands in the bind pose. Editor console (backtick), one line:

    py "C:/Champ Tester/scripts/ue_fix_abp_skeleton.py"

Read-modify-save of ONE asset (+ recompile/save of BP_KitChampion, which uses the anim class). Prints KITFIX lines to the log.
"""
import unreal

ABP = "/Game/KitChampion/ABP_KitChampion"
SKEL = "/Game/KitChampion/SK_KitChampion_Skeleton"
MESH = "/Game/KitChampion/SK_KitChampion"
CHAR = "/Game/KitArena/BP_KitChampion"


def log(msg):
    unreal.log("KITFIX " + msg)


abp = unreal.load_asset(ABP)
skel = unreal.load_asset(SKEL)
mesh = unreal.load_asset(MESH)
assert abp and skel, "KITFIX missing asset: abp=%s skel=%s" % (abp, skel)
log("before target_skeleton=%s" % abp.get_editor_property("target_skeleton"))
abp.set_editor_property("target_skeleton", skel)
try:
    abp.set_preview_mesh(mesh)          # cosmetic: lets the ABP editor show Kit
except Exception as e:                  # not fatal
    log("preview mesh not set: %s" % e)
unreal.BlueprintEditorLibrary.compile_blueprint(abp)
log("after target_skeleton=%s" % abp.get_editor_property("target_skeleton"))
log("abp saved=%s" % unreal.EditorAssetLibrary.save_loaded_asset(abp, only_if_is_dirty=False))

char = unreal.load_asset(CHAR)
if char:
    unreal.BlueprintEditorLibrary.compile_blueprint(char)
    log("char saved=%s" % unreal.EditorAssetLibrary.save_loaded_asset(char, only_if_is_dirty=False))
log("DONE")
