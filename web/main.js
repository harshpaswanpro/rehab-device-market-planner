import { play, num } from './case.js'
import { orbit } from './scene.js'
import D from './data.json'
const C = Object.fromEntries(D.top.map(c => [c[0], c])), Q = [['Mumbai', 'Bengaluru'], ['Hyderabad', 'Delhi NCR'], ['Indore', 'Mumbai'], ['Surat', 'Chennai'], ['Pune', 'Nagpur']], fit = n => C[n][4], WHY = ['Mumbai is bigger, but fewer clinics that fit are on the map there: 108 against 168.', 'Hyderabad has 193 places, and 139 of them lie close together in 14 zones. In Delhi NCR it is only 47 of 148, so you would spend your days in traffic.', 'Indore wins on paper. But be careful: volunteers mapped Indore very well, with more places than Mumbai. The real gap may be smaller.', 'Chennai has more places, and more of them do physiotherapy, rehabilitation or bones and joints.', 'Pune ranks fourth in India. Nagpur is tenth, and even that place is not certain.']
play({
  repo: 'rehab-device-market-planner', world: orbit, look: { exposure: 1.05, bloom: .45, threshold: .85, vignette: .5 }, env: .25, bakeAt: [0, 0, 3], first: { ab: null, zoom: null, now: true }, replay: 'Choose the cities',
  views: { intro: t => t ? [[0, 0, 8.6], [0, -1.2, 0], 58] : [[-.5, 0, 7.0], [-1.9, 0, 0], 50], play: t => t ? [[0, .2, 8.4], [0, -2.1, 0], 58] : [[0, 0, 6.9], [0, -1.0, 0], 50], story: t => t ? [[0, 0, 8.6], [0, -1.4, 0], 58] : [[.6, 0, 6.6], [2.0, 0, 0], 50] },
  game(api) {
    let i = 0; const ok = [], city = (n, k, r) => { const c = C[n]; return `<button class="cy ${r ? r === n ? 'win' : 'no' : ''}" data-n="${n}" ${r ? 'disabled' : ''}><b><i>${'AB'[k]}</i>${n}</b><small>${r ? `${c[3]} clinics, ${c[5]} of them close together` : 'Go here first'}</small></button>` }
    const ask = () => { const q = Q[i]; api.dots(5, i, ok); api.set({ ab: q.map(n => C[n]), zoom: null }); const e = api.html(q.map((n, k) => city(n, k)).join('')); api.say(i ? 'And now?' : 'One sales trip, two cities', i ? 'Where do you sell first?' : 'You sell a small device that measures muscles and joints. Physiotherapists and bone clinics need it most. Which city do you visit first?'); api.acts([], false); e.querySelectorAll('.cy').forEach(b => b.onclick = () => take(b.dataset.n)) }
    const take = n => { const q = Q[i], best = fit(q[0]) > fit(q[1]) ? q[0] : q[1], good = n === best; ok.push(good); api.dots(5, i, ok); api.html(q.map((m, k) => city(m, k, best)).join('')); api.set({ zoom: C[best] }); api.snd[good ? 'good' : 'bad'](); api.say(good ? `${best}, yes` : `${best} comes first`, WHY[i]); api.acts([[i === 4 ? 'See the result' : 'Next trip', () => { i++; i < 5 ? ask() : end() }, 'go']]) }
    const end = () => { const n = ok.filter(Boolean).length; api.set({ ab: null, zoom: null }); api.dials([['Right choices', n, ' of 5', n / 5]]); api.say(n === 5 ? 'All five trips were right' : `${n} of 5 trips were right`, 'A big city is not always a big market. Count the clinics that need you, and check how close together they are.'); api.acts([['See the answer', api.story, 'go'], ['Play again', api.again]]) }
    ask()
  },
  steps: [
    ['4,159', 'clinics that could use the device', 'I sorted 136,004 health places on the open map of India. Every bright light here is one that fits. The faint glow is all the others.', { ab: null, zoom: null }],
    ['5 cities', 'come first', 'Bengaluru, Hyderabad, Delhi NCR, Pune and Chennai. I changed my scoring 2,000 times, and the top nine cities always stayed in the top ten.', { ab: null, zoom: C.Bengaluru }],
    ['139 of 193', 'clinics close together in Hyderabad', 'They form 14 zones of near neighbours. In Delhi NCR only 47 of 148 lie in zones, so a trip there means more driving.', { ab: null, zoom: C.Hyderabad }],
    ['Indore', 'may be too good to be true', 'It has three of the five best zones. But volunteers drew 2,333 health places there, against 1,745 in Mumbai. The map may be better, not the market.', { ab: null, zoom: C.Indore }],
    ['How much', 'each clinic type counts is my guess', 'Physiotherapy counts 1.0 and a general hospital 0.4. <a href="tool/">Open the full map</a> to change that, fly to a city and plan the visits. Not every clinic is on the map.', { ab: null, zoom: null }]]
})
