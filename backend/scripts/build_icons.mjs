// Copies a curated set of Lucide icons (ISC license) into app/motion/icons.json.
// Run from the repo root after `npm install` in frontend/:
//   node backend/scripts/build_icons.mjs
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const lucide = join(here, '../../frontend/node_modules/lucide-react/dist/esm/icons')
const NAMES = [
  'sparkles', 'bot', 'brain', 'cpu', 'code', 'terminal', 'laptop', 'smartphone', 'monitor', 'video',
  'film', 'camera', 'image', 'mic', 'music', 'audio-waveform', 'headphones', 'play', 'scissors',
  'wand-sparkles', 'palette', 'pen-tool', 'type', 'file-text', 'folder-open', 'search', 'globe', 'link',
  'mail', 'message-circle', 'bell', 'calendar', 'clock', 'timer', 'rocket', 'zap', 'trending-up',
  'chart-column', 'dollar-sign', 'wallet', 'shopping-cart', 'gift', 'heart', 'star', 'thumbs-up', 'users',
  'user', 'lock', 'shield-check', 'settings', 'circle-check', 'circle-x', 'lightbulb', 'target', 'book-open',
  'graduation-cap', 'coffee', 'map-pin', 'download', 'upload', 'cloud', 'database', 'layers', 'puzzle',
  'trophy', 'flame', 'eye', 'hand', 'house', 'car', 'plane', 'leaf', 'sun', 'moon', 'dumbbell', 'utensils',
  'list-checks', 'scale', 'newspaper', 'quote', 'chef-hat', 'shirt', 'stethoscope', 'baby', 'paw-print', 'gamepad-2',
  'briefcase', 'mountain', 'store', 'package', 'wrench', 'megaphone', 'mic-vocal', 'tv', 'languages', 'calculator',
]
const esc = (v) => String(v).replace(/&/g, '&amp;').replace(/"/g, '&quot;')
const out = {}
for (const name of NAMES) {
  let src = readFileSync(join(lucide, `${name}.mjs`), 'utf8')
  const alias = src.match(/from '\.\/([\w-]+)\.mjs'/)
  if (alias && !src.includes('node:')) src = readFileSync(join(lucide, `${alias[1]}.mjs`), 'utf8')
  const m = src.match(/const __iconData = (\{[\s\S]*?\n\});/)
  if (!m) throw new Error(`cannot read icon ${name}`)
  const items = Function(`return ${m[1]}`)().node
  out[name] = items
    .map(([tag, attrs]) => `<${tag} ${Object.entries(attrs).filter(([k]) => k !== 'key').map(([k, v]) => `${k}="${esc(v)}"`).join(' ')}/>`)
    .join('')
}
writeFileSync(join(here, '../app/motion/icons.json'), JSON.stringify(out, null, 0) + '\n')
console.log(`${Object.keys(out).length} icons`)
