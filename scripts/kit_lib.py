"""kit_lib — reusable helpers for the Kit Champion blend. Load inside Blender with:
    exec(open(r"C:\\Champ Tester\\scripts\\kit_lib.py").read())
Then: kit.render_views("mypass", ["body34","front","side","moba","face34"]); kit.contact_sheet("mypass")
      kit.set_scatter("KitBody","BodyCoat", density=900.0, size=0.075); kit.scene_dump(); kit.save()
All numbers passed to geometry-nodes sockets are cast to float (see TECH_RULES)."""
import bpy, os, math, time
from mathutils import Vector
import numpy as np

class _Kit:
    ROOT = r"C:\Champ Tester"
    RENDERS = os.path.join(ROOT, "renders", "current")
    REVIEW = os.path.join(ROOT, "review")
    DOCS = os.path.join(ROOT, "docs")
    # view presets: (azimuth deg from front, elevation deg, distance, target, lens)
    VIEWS = {
        "front":  (0,   8, 7.5, (0, 0.2, 0.9), 50),
        "body34": (40, 18, 8.5, (0, 0.2, 0.9), 50),
        "side":   (90, 10, 8.0, (0, 0.2, 0.9), 50),
        "rear34": (140,18, 8.5, (0, 0.2, 0.9), 50),
        "moba":   (45, 55, 9.0, (0, 0.3, 0.9), 45),
        "face34": (35, 12, 2.6, (0, -1.1, 1.85), 70),
        "facefront": (0, 5, 2.6, (0, -1.1, 1.85), 70),
    }
    SOCKETS = {"density": "Socket_2", "size": "Socket_3", "flow": "Socket_4", "lift": "Socket_5", "seed": "Socket_6", "tip": "Socket_8"}

    def save(self):
        bpy.ops.wm.save_mainfile(); return "saved"

    def _cam(self):
        sc = bpy.context.scene
        cam = sc.camera or bpy.data.objects.get("Camera")
        tgt = bpy.data.objects.get("CamTarget")
        return sc, cam, tgt

    def set_view(self, name):
        az, el, dist, target, lens = self.VIEWS[name]
        sc, cam, tgt = self._cam()
        t = Vector(target); tgt.location = t
        a, e = math.radians(az), math.radians(el)
        # creature faces -Y; "front" camera sits at -Y looking +Y
        cam.location = t + Vector((math.sin(a)*math.cos(e)*dist, -math.cos(a)*math.cos(e)*dist, math.sin(e)*dist))
        cam.data.lens = lens
        bpy.context.view_layer.update()

    def render_views(self, passname, views=("body34","front","side","moba"), hide=()):
        """Render the named views to renders/current/<passname>_<view>.png. hide = object names hidden for all views."""
        sc, cam, tgt = self._cam()
        os.makedirs(self.RENDERS, exist_ok=True)
        hidden = []
        for n in hide:
            o = bpy.data.objects.get(n)
            if o and not o.hide_render: o.hide_render = True; hidden.append(o)
        out = []
        try:
            for v in views:
                self.set_view(v)
                p = os.path.join(self.RENDERS, f"{passname}_{v}.png")
                sc.render.filepath = p
                t0 = time.time(); bpy.ops.render.render(write_still=True)
                out.append((p, round(time.time()-t0, 1)))
        finally:
            for o in hidden: o.hide_render = False
        return out

    def contact_sheet(self, passname, views=None, cols=2, scale=0.5, out=None):
        """Tile renders/current/<passname>_*.png into review/<passname>.png (and review/latest.png)."""
        import glob
        files = [os.path.join(self.RENDERS, f"{passname}_{v}.png") for v in views] if views else \
                sorted(glob.glob(os.path.join(self.RENDERS, f"{passname}_*.png")))
        imgs = []
        for f in files:
            im = bpy.data.images.load(f, check_existing=False)
            w, h = im.size; im.scale(int(w*scale), int(h*scale))
            px = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
            imgs.append(px); bpy.data.images.remove(im)
        if not imgs: return "no renders"
        h, w = imgs[0].shape[:2]; rows = math.ceil(len(imgs)/cols)
        # empty cells (odd count) take the scene background: top-left corner pixel of the first render
        bg = imgs[0][h-1, 0].copy(); bg[3] = 1
        sheet = np.empty((rows*h, cols*w, 4), dtype=np.float32); sheet[:] = bg
        for i, px in enumerate(imgs):
            r, c = divmod(i, cols); r = rows-1-r   # blender pixel rows are bottom-up
            sheet[r*h:(r+1)*h, c*w:c*w+px.shape[1]] = px[:h, :w]
        os.makedirs(self.REVIEW, exist_ok=True)
        out = out or os.path.join(self.REVIEW, f"{passname}.png")
        img = bpy.data.images.new("_sheet", cols*w, rows*h, alpha=True)
        img.pixels = sheet.ravel(); img.filepath_raw = out; img.file_format = "PNG"; img.save()
        img.filepath_raw = os.path.join(self.REVIEW, "latest.png"); img.save()
        bpy.data.images.remove(img)
        return out

    def set_scatter(self, obj_name, mod_name, **kw):
        """kw: density, size, lift, seed (floats), flow=(x,y,z), mask='vgroup'. Casts to float; update_tag()s."""
        o = bpy.data.objects[obj_name]; md = o.modifiers[mod_name]
        for k, v in kw.items():
            if k == "mask":
                sock = [i for i in md.node_group.interface.items_tree if i.item_type == "SOCKET" and i.name == "Mask"][0].identifier
                md.properties.inputs[sock]['value'] = str(v); continue
            if k == "flow":
                md.properties.inputs[self.SOCKETS[k]]['value'] = [float(x) for x in v]; continue
            md.properties.inputs[self.SOCKETS[k]]['value'] = float(v)
        o.update_tag(); bpy.context.view_layer.update()
        return {k: self._sock(md, self.SOCKETS[k]) if k in self.SOCKETS else v for k, v in kw.items()}

    def _sock(self, md, s):
        try: return md.properties.inputs[s]['value']
        except Exception:
            try: return md[s]
            except Exception: return None

    def scene_dump(self, objects=("KitBody","HeadA","HeadA_eye_L","HeadA_beak","wingF_L","wingH_L","antenna_L","TailTuft","KitChampionRig")):
        """Write docs/SCENE.md: objects, parents, vgroups, modifiers (+ scatter values), particle systems, materials, bones."""
        lines = ["# SCENE — auto-generated by kit_lib.scene_dump(); do not hand-edit", f"_{time.strftime('%Y-%m-%d %H:%M')}_", ""]
        for n in objects:
            o = bpy.data.objects.get(n)
            if not o: lines.append(f"## {n} — MISSING"); continue
            par = f" (parent {o.parent.name}{'/'+o.parent_bone if o.parent_bone else ''})" if o.parent else ""
            lines.append(f"## {n}{par}  loc {tuple(round(x,2) for x in o.location)} rot° {tuple(round(math.degrees(x)) for x in o.rotation_euler)} scale {round(o.scale[0],3)}")
            if o.type == "MESH":
                lines.append(f"- verts {len(o.data.vertices)}, mats {[m.name for m in o.data.materials if m]}, "
                             f"color attrs {[(a.name,a.domain) for a in o.data.color_attributes]}")
                if o.vertex_groups: lines.append("- vgroups: " + ", ".join(g.name for g in o.vertex_groups))
                for md in o.modifiers:
                    extra = ""
                    if md.type == "NODES" and md.node_group:
                        vals = {k: self._sock(md, s) for k, s in self.SOCKETS.items() if self._sock(md, s) is not None}
                        vals = {k: (round(v,3) if isinstance(v,float) else v if isinstance(v,(str,int)) else (tuple(round(x,2) for x in v) if hasattr(v,'__len__') else v)) for k,v in vals.items()}
                        extra = f" {md.node_group.name} {vals}"
                    elif md.type == "PARTICLE_SYSTEM":
                        ps = md.particle_system; st = ps.settings
                        extra = f" count {st.count} len {st.hair_length} vgroup '{ps.vertex_group_density}' mat {st.material}"
                    elif md.type == "SUBSURF": extra = f" levels {md.levels}/{md.render_levels}"
                    lines.append(f"- mod {md.name} [{md.type}]{extra}{'' if md.show_render else ' (render OFF)'}")
                kids = [c.name for c in o.children]
                if kids: lines.append("- children: " + ", ".join(kids))
            elif o.type == "ARMATURE":
                lines.append("- bones: " + ", ".join(b.name for b in o.data.bones))
            lines.append("")
        cols = [(c.name, c.exclude) for c in bpy.context.view_layer.layer_collection.children]
        lines.append("## Collections (name, excluded): " + ", ".join(f"{n}{'×' if e else ''}" for n, e in cols))
        ng = [g.name for g in bpy.data.node_groups]; lines.append("## Node groups: " + ", ".join(ng))
        p = os.path.join(self.DOCS, "SCENE.md")
        open(p, "w", encoding="utf-8").write("\n".join(lines)); return p

kit = _Kit()
