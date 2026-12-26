export default {
  slug: 'internal-audit-analytics-engine', title: 'Just under the limit', h1: 'Just under <em>the limit</em>', layout: '', start: 'Check ten payments', alt: 'A desk at night with a violet lamp, a payment slip, a ledger page and a stamp.',
  desc: '15,350 payments, 350 with a problem. Hold the right ones, then see how two short tests find them all.',
  intro: 'It is late, and ten payments wait for your stamp. Some were paid twice. Some stop just short of a second signature. Which ones do you hold?',
  src: 'A made-up ledger of 15,350 payments, with 350 problems hidden inside.',
  theme: '--back:#05060c;--fog:6 5 14;--text:#f3ecf8;--soft:#b9adca;--panel:#120d1df5;--btn:#33264d;--go:#b48bff;--goink:#160a2c;--hot:#c4303a;--mark:#7dff9a;--rail:#33264d;--read:#c8a9ff;--dlg:#1a1329;--hw:700;--ls:-.02em;--rad:6px;--h1:6.4vw;--h1m:13vw',
  css: '#num{letter-spacing:-.03em}',
  how: '<p>Every payment in the game is a row of the ledger. Half of the ten have a problem. In the ledger it is 1 in 44.</p><h3>The two tests</h3><p>Paid twice: the same vendor and the same amount within seven days. Under the limit: from ₹47,500 up to ₹50,000. Neither test sees which rows I planted.</p><h3>The vendor score</h3><p>It uses the share of a vendor\'s payments that are flagged, not the number, plus how far its first digits are from the usual pattern (Benford\'s law).</p><h3>What to be careful about</h3><p>The ledger is synthetic. I wrote the problems and the tests, so finding all 350 is a check of the code and not a promise. A payment just under a limit is not proof of anything. It is a reason to ask.</p>'
}
