/** Gives a model's memory on the graphics card back: shapes, materials, pictures and bone tables of everything under `root`. three.js never does this by itself.
 *  Something that is made once and used by many (the heart-jelly's shape) says so with `shared()` and is left alone. */
export const shared = thing => { thing.userData.shared = true; return thing; };
export function release(root) {
  const all = new Set(); root.traverse(o => {
    if (o.geometry) all.add(o.geometry); if (o.skeleton) all.add(o.skeleton);
    for (const m of [o.material].flat()) if (m && !m.userData.shared) { all.add(m); for (const v of Object.values(m)) if (v?.isTexture) all.add(v); }
  });
  for (const x of all) if (!x.userData?.shared) x.dispose();
}
