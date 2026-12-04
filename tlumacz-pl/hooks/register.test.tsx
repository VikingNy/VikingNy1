import { expect, test } from 'claude-code/testing'

const PANE = {
  plugin: 'tlumacz-pl',
  component: 'Pane',
  requestId: 'tlumacz',
  props: { title: 'Tłumacz PL', isFocused: false, bodyColumns: 40, placement: 'dock', scroll: { offset: 0, bodyRows: 30 }, view: {} },
} as const

const TOOL = {
  plugin: 'tlumacz-pl',
  component: 'ToolUse',
  requestId: 't1',
  props: { tool_use_id: 't1', tool: 'Bash', input: { command: 'ls -la' }, isRunning: false, isErrored: false, isInterrupted: false },
} as const

function silnik(on: any) {
  on('command.register', () => ({ value: { command: 'tlumacz' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('session.start', (_: unknown, e: any) => ({ cwd: e.cwd }))
  on('ui.render', ($: any, e: any) => {
    const { Text } = $.ui.resolve(e)
    return <Text>ENGINE</Text>
  })
  on('store.get', () => ({ value: undefined }))
  on('store.set', () => ({ value: undefined }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
}

test('wiersz narzędzia jest po polsku, a po wyłączeniu w oryginale', async ($, on) => {
  silnik(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

  const ui = await $.ui.mount({ ...TOOL, surface: 'terminal' })
  expect((await ui.find({ type: 'Text', text: /Polecenie powłoki/ }))?.text).toBe('Polecenie powłoki')
  await ui.unmount()

  await $.command.run({ command: 'tlumacz', args: 'wył' } as any)
  const ui2 = await $.ui.mount({ ...TOOL, surface: 'terminal' })
  expect((await ui2.find({ type: 'Text', text: /ENGINE/ }))?.text).toBe('ENGINE')
  await ui2.unmount()
})

test('przycisk w panelu przełącza tłumaczenie', async ($, on) => {
  silnik(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /Tłumaczenie:/ }))?.text).toBe('Tłumaczenie: WŁĄCZONE')
  await ui.press({ key: 'przelacz' } as any)
  expect((await ui.find({ type: 'Text', text: /Tłumaczenie:/ }))?.text).toBe('Tłumaczenie: WYŁĄCZONE')
  await ui.unmount()
})
