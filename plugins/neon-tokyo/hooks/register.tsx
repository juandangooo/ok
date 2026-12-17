import type { EngineInterface, Register, ThemeResult, ThemeSetArgs, ThemeMessageRule } from 'claude-code'

import { makeColors } from './make-colors.js'
import { SCENE } from './scene'

// The still wallpaper is the same picture with its animations taken out.
const STILL_SCENE = SCENE.replace(/<style>[\s\S]*?<\/style>/, '')

// The phone is tall and narrow, so it shows the right-hand towers (two neon
// signs and the rooftop billboard) instead of the empty middle of the street.
const toPhone = (svg: string) => svg.replace('preserveAspectRatio="xMidYMax slice"', 'preserveAspectRatio="xMaxYMax slice"')
const PHONE_SCENE = toPhone(SCENE)
const PHONE_STILL = toPhone(STILL_SCENE)

// Night indigo surfaces, cool white text, hot pink accent, cyan for success.
const { theme, problems } = makeColors({
  label: 'Neon Tokyo',
  only: 'dark',
  roles: {
    accent: { seed: '#ff3fa4', fillShade: 400 },
    danger: { seed: '#ff5a6e', fillShade: 400 },
    success: { seed: '#3fe0d0', fillShade: 400 },
    warning: '#ffb347',
    pro: { seed: '#a46bff', fillShade: 400 },
  },
  dark: {
    gray: {
      anchors: {
        'surface-0': '#0b0818',
        'surface-1': '#100c20',
        'surface-2': '#161128',
        'surface-3': '#1d1632',
        'text-primary': '#f3f0ff',
        'text-secondary': '#d3cde8',
        'text-muted': '#9e95bd',
      },
    },
  },
})

// Messages sit on dark glass tiles with a thin neon edge, so they read over
// the rain and the signs.
const tile: ThemeMessageRule = {
  backgroundColor: '#0b0818e6',
  color: '#e6e1f7',
  borderColor: '#3a2a63',
  borderWidth: 1,
  radius: 4,
  padding: 14,
}

const GLASS = { blur: 0, opacity: 0 }

const LOOK: ThemeSetArgs = {
  colors: theme,
  overrideColorScheme: 'dark',
  backdrop: { scene: 'neon', glass: GLASS },
  style: {
    Heading: { fontWeight: 'bold', letterSpacing: 1, color: '#7ff5ff' },
    UserMessage: { ...tile, borderColor: '#ff3fa4', color: '#f3f0ff' },
    AssistantMessage: tile,
    ToolUse: { fontFamily: ['mono'], color: '#3ff0ff', backgroundColor: '#0b0818dd', radius: 2, paddingX: 8 },
  },
}

const STILL: ThemeSetArgs = { ...LOOK, backdrop: { scene: 'neon-still', glass: GLASS } }

// Sets the look and says what the app said, so a command never claims the
// wallpaper is up when nothing draws it.
async function report($: EngineInterface, look: ThemeSetArgs, done: string): Promise<string> {
  let result: ThemeResult

  try {
    result = await $.theme.set(look)
  } catch (error) {
    return `Neon Tokyo: the theme was refused: ${String(error)}`
  }

  return result.isDrawn ? done : `Neon Tokyo: the theme is set, but no app draws it yet: ${result.reason}`
}

async function putUp($: EngineInterface) {
  const still = (await $.store.get('wallpaper')) === 'still'

  try {
    await $.theme.set(still ? STILL : LOOK)
  } catch (error) {
    $.ui.toast(`Neon Tokyo: the theme was refused: ${String(error)}`)
  }
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const unpainted = problems.find(line => line.startsWith("Desktop won't paint"))

    if (unpainted !== undefined) {
      $.ui.toast(unpainted)
    }
    await $.command.register({ name: 'neon', description: 'Neon Tokyo: the animated rainy night wallpaper' })
    await $.command.register({ name: 'neon-still', description: 'Neon Tokyo: the same wallpaper, standing still' })
    await putUp($)

    return next(e)
  })

  // In a cloud session the app connects after session.start, so put the look
  // up again each time the desktop or mobile app attaches.
  on('session.attach', async ($, e, next) => {
    const result = await next(e)

    if (e.surface === 'desktop' || e.surface === 'mobile') {
      await putUp($)
    }

    return result
  })

  on('command.run', { command: 'neon' }, async $ => {
    await $.store.set('wallpaper', 'neon')

    return { text: await report($, LOOK, 'Neon Tokyo: animated wallpaper on.') }
  })

  on('command.run', { command: 'neon-still' }, async $ => {
    await $.store.set('wallpaper', 'still')

    return { text: await report($, STILL, 'Neon Tokyo: still wallpaper on. /neon brings the rain back.') }
  })

  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') {
      return next(e)
    }
    const { Svg } = $.ui.resolve(e)
    const phone = e.surface === 'mobile'
    const still = e.props.scene === 'neon-still'
    const source = phone ? (still ? PHONE_STILL : PHONE_SCENE) : still ? STILL_SCENE : SCENE

    return (
      <Svg
        source={source}
        alt="Pixel art of a rainy Tokyo night: towers of lit windows with vertical neon signs, an elevated expressway with traffic, and neon reflected in the wet street"
        isInteractive
      />
    )
  })
}
