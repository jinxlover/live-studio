pal({ c1: "#aaa59b", c2: "#b9b4a9", c3: "#9a958b", oil: "#7b756b", joint: "#5a564f", b1: "#d9cfbf", b2: "#e6ddcf", b3: "#b98d74", mortar: "#cfc6b6", soot: "#8d7f70", o1: "#b07c4a", o2: "#c9965f", o3: "#8a5a32", gap: "#3a2414", r1: "#7a3d1c", r2: "#a45a26", r3: "#4a2413", old: "#c7702c", t1: "#a9825a", t2: "#bd9468", t3: "#8f6b47" })

// polished concrete: pale, calm, a hairline joint, the shine varies
const slab = tiles({ rows: 2, cols: 2, gap: 0.0022, bevel: 0.0015, seed: 2 }), big = noise({ scale: 2, octaves: 5, seed: 4 }), fine = noise({ scale: 64, octaves: 3, seed: 9 }), mid = noise({ scale: 9, octaves: 5, seed: 6 })
material("concrete", { size: 1024, depth: 0.0015 }, { height: slab.mul(0.6).add(fine.mul(0.03)), color: ramp(mid.mix(big, 0.6), ["c3", "c1", "c2"]).mix("oil", big.warp(mid, 0.1).levels(0.58, 0.9, 0, 0.35)).mix("joint", slab.mask.invert().mul(0.8)), rough: big.mix(mid, 0.4).levels(0.3, 0.75, 0.34, 0.20).mix(0.7, slab.mask.invert()) })

// old brick under limewash: some bricks show through
const b = bricks({ rows: 16, cols: 6, gap: 0.010, bevel: 0.016, wobble: 0.5, seed: 3 }), bg = noise({ scale: 32, octaves: 4, seed: 12 }), bp = noise({ scale: 4, octaves: 5, seed: 31 })
const show = b.id.mix(bp, 0.55).levels(0.56, 0.76, 0, 1).mul(bg.levels(0.25, 0.7, 0.35, 1)).as("show"), bH = b.mul(0.8).add(bg.mul(0.14))
material("brick", { size: 1024, depth: 0.018 }, { height: bH, color: ramp(b.id.mix(bg, 0.4), ["b1", "b2", "b1"]).mix("b3", show.mul(0.6)).mix("mortar", b.mask.invert().mul(0.7)).mix("soot", bH.cavity(0.006, 16).mul(0.25)), rough: bg.levels(0, 1, 0.8, 0.95) })

// clean painted steel: almost flat, only a faint orange peel
const pf = noise({ scale: 48, octaves: 2, seed: 41 }), pn = noise({ scale: 5, octaves: 4, seed: 40 })
material("paint", { size: 512, depth: 0.0008 }, { height: pf.mul(0.2), color: ramp(pn, ["#e9e9e9", "#ffffff"]), rough: pn.levels(0.2, 0.8, 0.40, 0.56) })

const w = planks({ rows: 6, per: 1, gap: 0.0025, bevel: 0.003, seed: 5 })
material("oak", { size: 1024, depth: 0.003 }, { height: w.mul(0.6).add(w.grain.mul(0.16)), color: ramp(w.grain.mix(w.id, 0.45), ["o3", "o1", "o2"]).mix("gap", w.mask.invert().mul(0.7)), rough: w.grain.levels(0, 1, 0.36, 0.58) })
const c = planks({ rows: 8, per: 1, gap: 0.005, bevel: 0.006, seed: 15 })
material("board", { size: 1024, depth: 0.006 }, { height: c.mul(0.7).add(c.grain.mul(0.14)), color: ramp(c.grain.mix(c.id, 0.5), ["t3", "t1", "t2"]).mix("gap", c.mask.invert().mul(0.75)), rough: c.grain.levels(0, 1, 0.55, 0.8) })

// salvaged hull: old orange paint over dark rust, for the trophies only
const hn = noise({ scale: 7, octaves: 6, seed: 60 }), hf = noise({ scale: 36, octaves: 4, seed: 61 }), hp = hn.warp(hf, 0.06).levels(0.68, 0.72, 0, 1).as("peel")
material("hull", { size: 1024, depth: 0.006 }, { height: hf.mul(0.18).add(hp.invert().mul(0.3)), color: ramp(hf.mix(hn, 0.4), ["r3", "r1", "r2"]).mix("old", hp.invert().mul(0.92)), rough: hf.levels(0, 1, 0.5, 0.85) })

const mn = noise({ scale: 60, octaves: 3, seed: 70 }), ms = noise({ scale: 4, octaves: 5, seed: 71 })
material("metal", { size: 512, depth: 0.001 }, { height: mn.mul(0.15), color: ramp(ms, ["#c9c5bd", "#efece6"]), rough: ms.levels(0.2, 0.8, 0.24, 0.46) })

const v = weave({ threads: 32 }), vn = noise({ scale: 6, octaves: 4, seed: 81 })
material("cloth", { size: 512, depth: 0.012 }, { height: v, color: ramp(v.mix(vn, 0.4), ["#a8a8a8", "#ffffff"]), rough: v.levels(0, 1, 0.98, 0.86) })

const gr = planks({ rows: 1, per: 1, gap: 0, bevel: 0, seed: 25 }), g2 = noise({ scale: 5, octaves: 5, seed: 26 })
material("grain", { size: 512, depth: 0.002 }, { height: gr.grain.mul(0.2), color: ramp(gr.grain.mix(g2, 0.35), ["o3", "o1", "o2"]), rough: gr.grain.levels(0, 1, 0.42, 0.62) })
