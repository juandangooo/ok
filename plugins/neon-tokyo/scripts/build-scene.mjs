// Draws the Neon Tokyo wallpaper and writes it to hooks/scene.ts.
//
//   node plugins/neon-tokyo/scripts/build-scene.mjs
//
// A rainy Tokyo night in pixel art, 320 by 180 pixels: a far skyline under a
// violet haze, tall towers on both sides covered in lit windows and vertical
// neon signs, an elevated expressway with traffic, a wet street that mirrors
// the neon, an airship drifting across with a glowing ad, and rain over it all.
// The middle third is kept to sky and far skyline so the conversation stays
// readable. Everything is seeded, so a rebuild draws the same picture.
//
// Slow movements use steps() timing and nothing is blurred, to keep CPU low.
// The app refuses a backdrop over 100,000 characters, so the build stops if
// the picture gets that big.

import { writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const W = 320
const H = 180
const HORIZON = 128
const DECK = 136
const STREET = 147
const LIMIT = 100_000

// A small seeded random number generator (mulberry32).
let seed = 0x7a17c0de
function rand() {
  seed = (seed + 0x6d2b79f5) | 0
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296
}
const int = (lo, hi) => lo + Math.floor(rand() * (hi - lo + 1))
const pick = list => list[Math.floor(rand() * list.length)]

// Still pixels are collected by colour and written as one path per colour.
const layers = []
function layer() {
  const paths = new Map()
  const add = (x, y, w, h, fill) => {
    if (w <= 0 || h <= 0) return
    paths.set(fill, (paths.get(fill) ?? '') + `M${x} ${y}h${w}v${h}h${-w}z`)
  }
  const svg = () => [...paths].map(([fill, d]) => `<path fill="${fill}" d="${d}"/>`).join('')
  layers.push(svg)
  return add
}

const PINK = '#ff3fa4'
const CYAN = '#3ff0ff'
const VIOLET = '#a46bff'
const AMBER = '#ffb347'
const LIME = '#8dff6a'
const NEONS = [PINK, CYAN, VIOLET, AMBER, PINK, CYAN, LIME]

const out = []
const anim = [] // animated pieces, drawn on top of the layer they belong to

// Sky: banded from deep indigo to a magenta haze on the horizon, with a few
// dithered pixels at each band edge so the steps look hand-placed.
const sky = layer()
const SKY = ['#06041a', '#090620', '#0c0827', '#110a2f', '#170c37', '#1f0e3f', '#291147', '#36144f', '#461755', '#581a5a']
{
  let y = 0
  SKY.forEach((colour, i) => {
    // bands grow taller toward the horizon and add up to exactly HORIZON
    const h = i < SKY.length - 1 ? Math.round((HORIZON * (4 + i)) / 85) : HORIZON - y
    sky(0, y, W, h, colour)
    if (i > 0) {
      for (let n = 0; n < 34; n++) sky(int(0, W - 1), y - 1 - int(0, 1), 1, 1, colour)
    }
    y += h
  })
}

// The ground between the skyline and the street, under the expressway.
sky(0, HORIZON, W, STREET - HORIZON, '#110a22')

// Stars, a few of them twinkling.
const stars = layer()
const twinkles = []
for (let n = 0; n < 46; n++) {
  const x = int(0, W - 1)
  const y = int(1, 62)
  const colour = pick(['#ffffff', '#cfe9ff', '#ffd6f2', '#9fb2ff'])
  if (n % 4 === 0) twinkles.push(`<rect class="tw" x="${x}" y="${y}" width="1" height="1" fill="${colour}" style="animation-delay:-${(rand() * 4).toFixed(1)}s"/>`)
  else stars(x, y, 1, 1, colour)
}

// Far skyline: a low line of blocks in dusky violet with sparse dim windows
// and red warning lights on the tallest roofs.
const far = layer()
const farLights = []
{
  let x = -2
  while (x < W) {
    const w = int(6, 18)
    const top = HORIZON - int(10, 34) + (x > 110 && x < 210 ? 6 : 0)
    far(x, top, w, HORIZON - top + 2, '#1e1338')
    far(x, top, 1, HORIZON - top, '#281a48')
    for (let wy = top + 3; wy < HORIZON - 1; wy += 3) {
      for (let wx = x + 2; wx < x + w - 1; wx += 3) {
        if (rand() < 0.16) far(wx, wy, 1, 1, pick(['#5a3f7e', '#6b4b6e', '#3e5a86']))
      }
    }
    if (HORIZON - top > 28 && rand() < 0.7) {
      farLights.push(`<rect class="wl" x="${x + Math.floor(w / 2)}" y="${top - 1}" width="1" height="1" fill="#ff4057" style="animation-delay:-${(rand() * 2).toFixed(1)}s"/>`)
    }
    x += w + int(0, 2)
  }
}

// The airship: drifts right to left across the top in two minutes, its side
// panel cycling through neon colours.
const ship = (() => {
  const body = []
  const r = (x, y, w, h, fill) => body.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"/>`)
  r(4, 0, 22, 1, '#2b2140')
  r(2, 1, 26, 1, '#342850')
  r(0, 2, 30, 6, '#2b2140')
  r(2, 8, 26, 1, '#231a36')
  r(4, 9, 22, 1, '#1c1530')
  r(30, 3, 3, 4, '#231a36')
  r(12, 10, 6, 2, '#1c1530')
  body.push('<rect class="ad" x="5" y="3" width="20" height="4"/>')
  r(7, 4, 2, 2, '#0b0718')
  r(11, 4, 1, 2, '#0b0718')
  r(13, 4, 3, 1, '#0b0718')
  r(18, 4, 1, 2, '#0b0718')
  r(20, 5, 3, 1, '#0b0718')
  body.push('<rect class="wl" x="33" y="4" width="1" height="1" fill="#ff4057"/>')
  return `<g class="ship"><g transform="translate(0 24)">${body.join('')}</g></g>`
})()

// Near towers on both sides: tall, dark, with grids of lit windows, roof
// clutter and vertical neon signs hanging off their faces.
const towers = layer()
const windows = layer()
const signs = layer()
const signAnim = []
const reflections = []
const flickers = []

function tower(x, w, top) {
  towers(x, top, w, DECK - top + 2, '#0e0920')
  towers(x, top, w, 1, '#2a1d4a')
  towers(x + w - 1, top, 1, DECK - top, '#1b1234')
  // roof clutter
  if (rand() < 0.6) towers(x + int(2, w - 8), top - 4, 6, 4, '#150e2a')
  if (rand() < 0.7) {
    const ax = x + int(2, w - 3)
    towers(ax, top - int(8, 14), 1, 14, '#2a1d4a')
  }
  const lit = ['#ffcf6b', '#ffe6a3', '#ffcf6b', '#7fe9ff', '#ff9bd1']
  for (let wy = top + 4; wy < DECK - 4; wy += 4) {
    for (let wx = x + 2; wx < x + w - 3; wx += 4) {
      const p = rand()
      if (p < 0.3) windows(wx, wy, 2, 2, pick(lit))
      else if (p < 0.55) windows(wx, wy, 2, 2, '#1a1233')
      else if (p < 0.57) flickers.push(`<rect class="fl" x="${wx}" y="${wy}" width="2" height="2" fill="#ffe6a3" style="animation-delay:-${(rand() * 7).toFixed(1)}s"/>`)
    }
  }
}

// A vertical neon sign: a frame, a faint glow box, and a column of made-up
// block glyphs. Some signs flicker.
function sign(x, y, rows, colour, flicker) {
  const w = 9
  const h = rows * 8 + 3
  const parts = []
  const p = (px, py, pw, ph, fill, op) => parts.push(`<rect x="${px}" y="${py}" width="${pw}" height="${ph}" fill="${fill}"${op ? ` opacity="${op}"` : ''}/>`)
  p(x - 2, y - 2, w + 4, h + 4, colour, '0.12')
  p(x - 1, y - 1, w + 2, h + 2, colour, '0.18')
  p(x, y, w, h, '#0a0616')
  p(x, y, w, 1, colour)
  p(x, y + h - 1, w, 1, colour)
  p(x, y, 1, h, colour)
  p(x + w - 1, y, 1, h, colour)
  for (let r = 0; r < rows; r++) {
    const gy = y + 2 + r * 8
    for (let gx = 0; gx < 5; gx++) {
      for (let g = 0; g < 6; g++) {
        if (rand() < 0.45) p(x + 2 + gx, gy + g, 1, 1, '#ffffff', null)
      }
    }
  }
  const glyphs = parts.join('').replace(/fill="#ffffff"/g, `fill="${colour}"`)
  if (flicker) signAnim.push(`<g class="nf" style="animation-delay:-${(rand() * 9).toFixed(1)}s">${glyphs}</g>`)
  else signAnim.push(`<g>${glyphs}</g>`)
  // its reflection in the wet street, broken into ripples
  for (let ry = STREET + 2 + (DECK - y - h) / 6; ry < H; ry += 2) {
    const fade = 1 - (ry - STREET) / (H - STREET)
    const jitter = int(-1, 1)
    reflections.push(`<rect x="${x + jitter}" y="${Math.round(ry)}" width="${w - int(0, 3)}" height="1" fill="${colour}" opacity="${(0.32 * fade).toFixed(2)}"/>`)
  }
}

// left side
tower(-4, 34, 22)
tower(28, 26, 48)
tower(52, 30, 66)
tower(80, 22, 88)
// right side
tower(218, 24, 84)
tower(240, 30, 58)
tower(268, 26, 34)
tower(292, 32, 14)

sign(20, 34, 6, PINK, true)
sign(44, 60, 5, CYAN, false)
sign(72, 80, 4, AMBER, true)
sign(236, 70, 4, VIOLET, false)
sign(262, 62, 6, CYAN, true)
sign(298, 26, 7, PINK, false)

// A wide rooftop billboard on the right with a scrolling stripe of light.
const billboard = (() => {
  const x = 243
  const y = 47
  return (
    `<rect x="${x - 1}" y="${y - 1}" width="24" height="9" fill="${LIME}" opacity="0.15"/>` +
    `<rect x="${x}" y="${y}" width="22" height="7" fill="#0a0616"/>` +
    `<rect x="${x}" y="${y}" width="22" height="1" fill="${LIME}"/><rect x="${x}" y="${y + 6}" width="22" height="1" fill="${LIME}"/>` +
    `<clipPath id="bb"><rect x="${x + 1}" y="${y + 1}" width="20" height="5"/></clipPath>` +
    `<g clip-path="url(#bb)"><g class="scroll">` +
    [0, 1].map(k => [3, 4, 6, 9, 11, 12, 15, 18].map(i => `<rect x="${x + k * 20 + i}" y="${y + 2}" width="1" height="3" fill="${LIME}"/>`).join('')).join('') +
    `</g></g>` +
    `<rect x="${x + 4}" y="${y + 7}" width="1" height="8" fill="#2a1d4a"/><rect x="${x + 17}" y="${y + 7}" width="1" height="8" fill="#2a1d4a"/>`
  )
})()

// The elevated expressway: deck, rail, pillars and lamps.
const road = layer()
road(0, DECK, W, 6, '#160f2b')
road(0, DECK, W, 1, '#3b2a63')
road(0, DECK + 5, W, 1, '#0b0718')
for (let x = 6; x < W; x += 40) {
  road(x, DECK + 6, 5, STREET - DECK - 6, '#120c24')
  road(x, DECK + 6, 1, STREET - DECK - 6, '#211640')
}
for (let x = 18; x < W; x += 32) {
  road(x, DECK - 6, 1, 6, '#2a1d4a')
  road(x - 1, DECK - 7, 3, 1, '#ffd27a')
  reflections.push(`<rect x="${x - 1}" y="${STREET + 3}" width="3" height="1" fill="#ffd27a" opacity="0.25"/>`)
}

// Traffic: headlights heading right in the near lane, tail lights heading
// left in the far one.
const cars = []
for (let n = 0; n < 7; n++) {
  cars.push(`<rect class="cr" x="0" y="${DECK + 3}" width="5" height="1" fill="#fff4d0" style="animation-delay:-${(n * 1.6 + rand()).toFixed(1)}s"/>`)
  cars.push(`<rect class="cl" x="0" y="${DECK + 1}" width="4" height="1" fill="#ff3b5c" style="animation-delay:-${(n * 1.9 + rand()).toFixed(1)}s"/>`)
}

// The wet street.
const street = layer()
street(0, STREET, W, H - STREET, '#0a0718')
street(0, STREET, W, 1, '#2a1d4a')
for (let n = 0; n < 70; n++) street(int(0, W - 4), int(STREET + 2, H - 1), int(2, 6), 1, '#120c26')

// Rain: thin slanted streaks, drawn twice one screen apart and slid down in a
// loop.
let drops = ''
for (let n = 0; n < 110; n++) {
  const x = int(0, W + 40)
  const y = int(0, H)
  drops += `M${x} ${y}l-1 4`
}
const rain = `<g class="rain" fill="none" stroke="#9cc2ff" stroke-width="0.5" opacity="0.28"><path d="${drops}"/><path transform="translate(0 -${H})" d="${drops}"/></g>`

const style =
  '<style>' +
  '.tw{animation:tw 4s steps(1) infinite}@keyframes tw{0%,100%{opacity:1}50%{opacity:.2}}' +
  '.wl{animation:wl 2s steps(1) infinite}@keyframes wl{0%,100%{opacity:1}50%{opacity:0}}' +
  '.fl{animation:fl 7s steps(1) infinite}@keyframes fl{0%,60%,100%{opacity:0}61%,90%{opacity:1}}' +
  '.nf{animation:nf 9s steps(1) infinite}@keyframes nf{0%,100%{opacity:1}40%{opacity:.25}41%{opacity:1}43%{opacity:.4}44%{opacity:1}}' +
  `.ship{animation:ship 120s steps(480) -45s infinite}@keyframes ship{from{transform:translateX(${W + 10}px)}to{transform:translateX(-50px)}}` +
  `.ad{animation:ad 6s steps(1) infinite;fill:${PINK}}@keyframes ad{0%{fill:${PINK}}33%{fill:${CYAN}}66%{fill:${AMBER}}}` +
  '.scroll{animation:scroll 4s steps(20) infinite}@keyframes scroll{from{transform:translateX(0)}to{transform:translateX(-20px)}}' +
  `.cr{animation:cr 11s linear infinite}@keyframes cr{from{transform:translateX(-10px)}to{transform:translateX(${W + 10}px)}}` +
  `.cl{animation:cl 13s linear infinite}@keyframes cl{from{transform:translateX(${W + 10}px)}to{transform:translateX(-10px)}}` +
  `.rain{animation:rain .9s steps(9) infinite}@keyframes rain{from{transform:translate(0,0)}to{transform:translate(-45px,${H}px)}}` +
  '</style>'

const [skySvg, starSvg, farSvg, towerSvg, windowSvg, , roadSvg, streetSvg] = layers.map(f => f())

const scene =
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMax slice" shape-rendering="crispEdges">` +
  style +
  skySvg +
  starSvg +
  twinkles.join('') +
  ship +
  farSvg +
  farLights.join('') +
  streetSvg +
  reflections.join('') +
  towerSvg +
  windowSvg +
  flickers.join('') +
  signAnim.join('') +
  billboard +
  roadSvg +
  cars.join('') +
  rain +
  '</svg>'

if (scene.length > LIMIT) {
  throw new Error(`Neon Tokyo scene is ${scene.length} characters; the app's limit is ${LIMIT}.`)
}

const file =
  '// The Neon Tokyo wallpaper, drawn by scripts/build-scene.mjs. Edit that script\n' +
  '// and run it again rather than changing this file by hand.\n' +
  `export const SCENE = \`${scene}\`\n`

writeFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'hooks', 'scene.ts'), file)
console.log(`scene.ts written: ${scene.length} characters`)
