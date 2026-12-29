// The film's tune, made by script: a warm electric piano, a soft bass and brushes. 92 beats a minute, 22 bars, 57 seconds.
inst("ep", { wave: "fm", fm: { ratio: 1, index: 1.1, decay: 0.7 }, env: [0.006, 0.9, 0.35, 0.7], vol: 0.16, tremolo: { rate: 4.6, depth: 0.12 } })
inst("bell", { wave: "fm", fm: { ratio: 3, index: 0.8, decay: 0.35 }, env: [0.004, 0.5, 0.12, 0.8], vol: 0.13 })
inst("bass", { wave: "triangle", env: [0.008, 0.2, 0.7, 0.12], vol: 0.34, filter: { type: "lp", cutoff: 520 } })
inst("air", { wave: "sine", env: [0.9, 0.4, 0.7, 1.4], vol: 0.05 })
const R = ". . . . . . . . . . . . . . . . |", rep = (s, n) => Array(n).fill(s).join(" ")
const C = ["Dm9", "G7", "Cmaj7", "Am7"], ch = (n, o = 3) => { try { return chord(n, o) } catch { return chord(n.replace("9", "7"), o) } }
const comp = n => `${ch(n)} - - - - . . ${ch(n)} - - . . . . ${ch(n)} . |`, hold = n => `${ch(n)} - - - - - - - - - - - - - - - |`
const low = { Dm9: ["D2", "A2"], G7: ["G2", "D3"], Cmaj7: ["C2", "G2"], Am7: ["A2", "E2"] }, walk = n => `${low[n][0]} - - - . . ${low[n][0]} - ${low[n][1]} - - . . . ${low[n][0]} . |`
const four = f => C.map(f).join(" "), end = `${ch("Cmaj7")} - - - - - - - - - - - - - - - | - - - - - - - - - - - - . . . . |`
const tune = "A4 - - C5 - - E5 - D5 - - - . . . . | . . B4 - D5 - - F5 - - E5 - D5 - . . | E5 - - - - - G4 - B4 - - - . . . . | . . C5 - E5 - - D5 - - C5 - A4 - - . |"
const reply = "F5 - - E5 - - D5 - A4 - - - . . . . | . . F5 - - E5 - D5 - - B4 - - - . . | G5 - - - E5 - - D5 - - E5 - - - . . | . . E5 - D5 - C5 - - - A4 - - - . . |"
song("film", { bpm: 92, vol: 0.8, loop: false, fx: [chorus({ mix: 0.18 }), reverb({ mix: 0.2 }), limiter({ ceiling: 0.9 })] },
  track("ep", [four(hold), four(comp), four(comp), four(comp), four(comp), end].join(" ")),
  track("air", [rep(R, 8), four(n => hold(n).replaceAll("3", "4")), rep(R, 4), four(n => hold(n).replaceAll("3", "4")), rep(R, 2)].join(" ")),
  track("bass", [rep(R, 4), four(walk), four(walk), four(walk), four(walk), "C2 - - - - - - - - - - - - - - - | - - - - - - - - . . . . . . . . |"].join(" ")),
  track("bell", [rep(R, 4), tune, rep(R, 4), reply, tune, "E5 - - - G5 - - - B5 - - - - - - - |", R].join(" ")),
  track("hat", [rep(R, 6), rep("x . x . x . x x x . x . x . x . |", 14), rep(R, 2)].join(" "), { vol: 0.16 }),
  track("kick", [rep(R, 8), rep("x . . . . . . x . . x . . . . . |", 12), rep(R, 2)].join(" "), { vol: 0.42 }),
  track("snare", [rep(R, 8), rep(". . . . x . . . . . . . x . . . |", 12), rep(R, 2)].join(" "), { vol: 0.13 }))
