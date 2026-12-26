import { play, rounds, shuffle } from './case.js'
import { desk } from './scene.js'
import D from './data.json'
const day = s => new Date(s + 'T00:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }); for (const r of D) { r.day = day(r.date); r.old.forEach(o => o.day = day(o.date)) }
const bad = r => r.kind !== 'none', money = x => '₹' + Math.round(x).toLocaleString('en-IN'), PASS = ['PAID', '#1f6b45'], HOLD = ['HOLD', '#a3221b'], lim = D.find(r => r.kind === 'threshold'), dup = D.find(r => r.kind === 'duplicate'), fine = D.find(r => r.kind === 'none')
play({
  repo: 'internal-audit-analytics-engine', world: desk, look: { exposure: 1.1, bloom: .34, threshold: 1.1 }, bakeAt: [0, 1.4, 1], first: { pay: lim, show: 'x' }, replay: 'Check ten payments', free: .3,
  views: { intro: t => t ? [[.5, 3.3, 4.4], [-.1, -.9, 0], 52] : [[.7, 2.2, 4.4], [-1.05, .72, 0], 46], play: t => t ? [[-.75, 6.4, 2.6], [-.75, -.6, 1.25], 50] : [[-.6, 3.5, 2.75], [-.6, -.4, .72], 47], story: t => t ? [[.3, 3.6, 4.2], [0, -1.2, .2], 52] : [[.1, 2.5, 4.1], [1.35, .28, 0], 46] },
  game(api, turn) {
    const d = shuffle(D.filter(r => r.kind === 'duplicate'), turn + 1).slice(0, 2), t = shuffle(D.filter(r => r.kind === 'threshold'), turn + 2).slice(0, 3), o = shuffle(D.filter(r => !bad(r) && r.sum < 5e4), turn + 3).slice(0, 3), h = shuffle(D.filter(r => !bad(r) && r.sum >= 5e4), turn + 4).slice(0, 2), L = shuffle([...d, ...t, ...o, ...h], turn + 7)
    rounds(api, L.map((r, i) => ({ scene: { pay: r, show: 0 }, msg: i ? 'Pay it, or hold it for a closer look?' : 'Read the slip and the page beside it. From ₹50,000 a second person must sign. Pay it, or hold it?', dials: [], judge: k => { const ok = !!k === bad(r); return { ok, scene: { stamp: k ? HOLD : PASS, show: bad(r) ? r.kind : 0 }, head: bad(r) ? k ? 'Good eye' : 'That one got through' : k ? 'Nothing wrong here' : 'Correct', msg: r.kind === 'duplicate' ? 'The same amount went to the same vendor a few days ago. It was paid twice.' : r.kind === 'threshold' ? `${money(r.sum)} is just under the limit, so nobody else had to sign. Once is chance. Many times is a pattern.` : r.sum >= 5e4 ? 'It is large, but it is over the limit, so a second person has signed it.' : 'An ordinary payment. Large or small is not the point.' } } })), {
      name: 'Payment', choices: [['Pay', 'go'], ['Hold', 'stop']], next: 'Next payment', end(ok) {
        const y = ok.filter(Boolean).length, c = L.filter(r => !!r.flag === bad(r)).length; api.say(`${y} of 10 right`, 'You needed about a minute. The ledger has 15,350 payments, and two simple tests read them all.'); api.dials([['You', y, ' of 10', y / 10], ['Two simple tests', c, ' of 10', c / 10]]); api.acts([['See the answer from 15,350', api.story, 'go'], ['Ten more', api.again]])
      }
    })
  },
  steps: [
    ['1 in 44', 'payments had a problem', 'I built a ledger of 15,350 payments to 80 vendors and hid 350 problems in it: 150 paid twice, and 200 just under the approval limit. Nobody can read that by hand.', { pay: fine, show: 0 }],
    ['241', 'payments sit just under ₹50,000', 'Between ₹47,000 and ₹50,000. The ₹3,000 below that hold 57, and the ₹3,000 above the limit 45. People who avoid a signature leave a pile right under the line.', { pay: lim, show: 'x' }],
    ['350 of 350', 'found by two short tests', 'Same vendor and same amount within a week. Or within 5% below the limit. They also stop 39 honest payments, about one false alarm for every nine real ones.', { pay: dup, show: 'x' }],
    ['11 or 14', 'of the 14 risky vendors', 'Count the flags and you catch 11, because big vendors collect flags just by being busy. Ask how often it happens for each vendor, and all 14 come out on top.', { pay: lim, show: 'x' }],
    ['463', 'weekend payments, and no answer', 'That test flags a lot and proves nothing here. Also, I hid the problems myself, so the tests fit them well. A real ledger will be messier. The tests choose what a person reads first.', { pay: fine, show: 0 }]]
})
