import { expect, test } from 'claude-code/testing'

// How a command typed at the prompt reaches the hooks.
const TYPED = { origin: { kind: 'composer' }, presentation: { isFullscreen: false, columns: 80 } } as const

const DRAWN = { value: { isDrawn: true, requestId: 'r1' } } as const

function sceneOf(e: { backdrop?: unknown }): string {
  const backdrop = e.backdrop as { scene?: unknown } | undefined

  return backdrop !== undefined && backdrop.scene !== undefined ? String(backdrop.scene) : 'none'
}

test('Neon Tokyo puts up the animated wallpaper at session start', async ($, on) => {
  const scenes: string[] = []

  on('command.register', (_, e) => ({ value: { command: e.name } }))
  on('store.get', () => ({ value: undefined }))
  on('theme.set', (_, e) => {
    scenes.push(sceneOf(e))

    return DRAWN
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })

  expect(scenes).toEqual(['neon'])
})

test('/neon-still and /neon switch the wallpaper', async ($, on) => {
  const scenes: string[] = []

  on('command.run', () => ({ text: 'engine' }))
  on('store.set', () => ({ value: undefined }))
  on('theme.set', (_, e) => {
    scenes.push(sceneOf(e))

    return DRAWN
  })

  await $.command.run({ command: 'neon-still', args: '', ...TYPED })
  await $.command.run({ command: 'neon', args: '', ...TYPED })

  expect(scenes).toEqual(['neon-still', 'neon'])
})

test('the wallpaper goes up again when the desktop app attaches, not the terminal', async ($, on) => {
  const scenes: string[] = []

  on('store.get', () => ({ value: undefined }))
  on('theme.set', (_, e) => {
    scenes.push(sceneOf(e))

    return DRAWN
  })
  on('session.attach', (_, e) => ({ clientId: e.clientId }))

  await $.session.attach({ surface: 'desktop', clientId: 'desktop:default' })
  await $.session.attach({ surface: 'terminal', clientId: 'terminal:default' })

  expect(scenes).toEqual(['neon'])
})

test('the wallpaper fits the size limit, animates only when asked, and crops right on the phone', async $ => {
  for (const surface of ['desktop', 'mobile'] as const) {
    for (const scene of ['neon', 'neon-still']) {
      const ui = await $.ui.mount({
        plugin: 'neon-tokyo',
        component: 'Backdrop',
        surface,
        props: { scene, plugin: 'neon-tokyo', glass: false },
      } as never)
      const svg = (await ui.find({ type: 'Svg' })) as { props?: { source?: string } } | undefined
      const source = svg?.props?.source ?? ''
      const root = source.slice(0, source.indexOf('>') + 1)

      expect(source.length).toBeGreaterThan(10000)
      expect(source.length).toBeLessThan(100000)
      expect(root).toContain('viewBox="0 0 320 180"')
      expect(root).toContain(surface === 'mobile' ? 'xMaxYMax slice' : 'xMidYMax slice')
      expect(source.includes('@keyframes rain')).toBe(scene === 'neon')
      await ui.unmount()
    }
  }
})

test('/neon says so when no app draws the wallpaper', async ($, on) => {
  on('command.run', () => ({ text: 'engine' }))
  on('store.set', () => ({ value: undefined }))
  on('theme.set', () => ({ value: { isDrawn: false, reason: 'no desktop or mobile app is attached' } }))

  const ran = JSON.stringify(await $.command.run({ command: 'neon', args: '', ...TYPED }))

  expect(ran).toContain('no app draws it yet: no desktop or mobile app is attached')
  expect(ran).not.toContain('animated wallpaper on')
})
