// What counts as which answer: node tests/which.mjs [page folder]
import { readFileSync } from 'fs'; const s = readFileSync((process.argv[2] || 'dev') + '/asking.js', 'utf8'), a = s.indexOf('const NUM = {'), b = s.indexOf('export function create(app');
const which = new Function(s.slice(a, b).replace('export function which', 'function which') + '\nreturn which')();
const T = ['The big one', 'The small one', 'Neither'], S = ['Yes, add it', 'No shortcut'], D = ["Don't change it", 'Change it now'];
const show = (r, t) => r ? 'ABC'[r.pick] + (r.text ? '+' : '') : '-'; let bad = 0;
for (const [o, t, want] of [[T, 'the big one', 'A'], [T, 'the big one, but in red', 'A+'], [T, 'the big one please', 'A'], [T, 'okay the small one thanks', 'B'], [T, 'B', 'B'], [T, 'the second one', 'B'], [T, 'B, but smaller', 'B+'], [T, 'not the big one', '-'], [T, "I don't want the small one", '-'], [T, 'anything but the big one', '-'], [T, 'neither', 'C'], [T, 'neither, make a third', 'C+'], [T, 'make it blue', '-'], [S, 'no shortcut', 'B'], [S, 'yes add it', 'A'], [S, 'yes', 'A'], [S, 'no', 'B'], [D, "don't change it", 'A'], [D, 'change it now', 'B']]) { const r = show(which(o.map(label => ({ label })), t)); if (r !== want) { bad++; console.log('WRONG', t, 'gave', r, 'wanted', want); } }
console.log(bad ? bad + ' wrong' : 'all right');
