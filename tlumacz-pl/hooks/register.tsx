import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import {
  KOMENDY,
  KONIEC,
  PO_POLSKU,
  SPINNER,
  cel,
  czas,
  nazwaNarzedzia,
  przetlumacz,
  wybierz,
} from './slownik'

const PANEL = 'tlumacz'
const TYTUL = 'Tłumacz PL'
const KLUCZ = 'enabled'

/** Czy tłumaczenie jest włączone: stan sesji, zapisany też w $.store. */
const wlaczone = atom({ plugin: 'tlumacz-pl', key: 'enabled' } as const, true)

async function ustaw($: EngineInterface, wartosc: boolean) {
  await update($, wlaczone, () => wartosc)
  await $.store.set(KLUCZ, wartosc)
  $.ui.status(wartosc ? 'PL' : undefined)
  $.ui.toast(wartosc ? 'Tłumaczenie PL włączone' : 'Polish translation off')
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const zapisane = await $.store.get(KLUCZ)
    const jest = zapisane === undefined ? true : zapisane === true
    await update($, wlaczone, () => jest)
    $.ui.status(jest ? 'PL' : undefined)

    await $.command.register({
      name: 'tlumacz',
      description: 'Tłumaczenie interfejsu na polski: /tlumacz wł | wył | panel',
    })
    void $.ui.open({ id: PANEL, title: TYTUL })

    return next(e)
  })

  // ── Komenda /tlumacz ────────────────────────────────────────────────
  on('command.run', { command: 'tlumacz' }, async ($, e) => {
    const arg = e.args.trim().toLowerCase()
    if (['wl', 'wł', 'on', 'wlacz', 'włącz', '1'].includes(arg)) {
      await ustaw($, true)
      return { text: 'Tłumaczenie na polski: WŁĄCZONE.' }
    }
    if (['wyl', 'wył', 'off', 'wylacz', 'wyłącz', '0'].includes(arg)) {
      await ustaw($, false)
      return { text: 'Polish translation: OFF (tłumaczenie wyłączone).' }
    }
    if (arg === 'panel') {
      await $.ui.open({ id: PANEL, title: TYTUL })
      return { text: 'Otwarto panel „Tłumacz PL”.' }
    }
    const teraz = await read($, wlaczone)
    await ustaw($, !teraz)
    return { text: `Tłumaczenie na polski: ${!teraz ? 'WŁĄCZONE' : 'WYŁĄCZONE'}.` }
  })

  // ── Model odpowiada po polsku ──────────────────────────────────────
  on('prompt.compose', async ($, e, next) => {
    const wynik = await next(e)
    if (!(await read($, wlaczone))) return wynik
    return {
      sections: [...wynik.sections, { id: 'tlumacz-pl:jezyk', text: PO_POLSKU, scope: 'session' as const }],
    }
  })

  // ── Panel boczny z przełącznikiem ──────────────────────────────────
  on('ui.render', { component: 'Pane', requestId: PANEL }, async ($, e) => {
    const { Box, Text, Button } = $.ui.resolve(e)
    const jest = await read($, wlaczone)
    const miejsce = Math.max(3, (e.viewport?.rows ?? 30) - 8)

    return (
      <Box flexDirection="column" gap={1}>
        <Box flexDirection="column">
          <Text bold>{jest ? 'Tłumaczenie: WŁĄCZONE' : 'Tłumaczenie: WYŁĄCZONE'}</Text>
          <Text dimColor>
            {jest
              ? 'Interfejs i odpowiedzi Claude są po polsku.'
              : 'Interfejs w oryginale (angielski).'}
          </Text>
        </Box>
        <Button
          key="przelacz"
          hotkey="t"
          variant="primary"
          label={jest ? 'Wyłącz tłumaczenie' : 'Włącz tłumaczenie'}
          onPress={() => ustaw($, !jest)}
        />
        <Box flexDirection="column">
          <Text bold>Komendy</Text>
          {KOMENDY.slice(0, miejsce).map(([k, opis]) => (
            <Text>
              {k} <Text dimColor>{jest ? opis : ''}</Text>
            </Text>
          ))}
        </Box>
      </Box>
    )
  })

  // ── Wiersz wywołania narzędzia ─────────────────────────────────────
  on('ui.render', { component: 'ToolUse' }, async ($, e, next) => {
    if (!(await read($, wlaczone)) || e.props.isExpanded) return next(e)
    const { Box, Text } = $.ui.resolve(e)
    const p = e.props
    const stan = p.isInterrupted
      ? 'przerwano'
      : p.isErrored
        ? 'błąd'
        : p.isRunning
          ? 'w toku…'
          : 'gotowe'
    const co = cel(p.input)

    return (
      <Box>
        <Text color={p.isErrored ? 'red' : p.isRunning ? undefined : 'green'}>● </Text>
        <Text bold>{nazwaNarzedzia(p.tool)}</Text>
        {co ? <Text> ({co})</Text> : ''}
        <Text dimColor> · {stan}</Text>
      </Box>
    )
  })

  // ── Spinner ────────────────────────────────────────────────────────
  on('ui.render', { component: 'Spinner' }, async ($, e, next) => {
    if (!(await read($, wlaczone))) return next(e)
    const p = e.props
    return next({
      ...e,
      props: {
        ...p,
        word: wybierz(SPINNER[p.mode] ?? ['Pracuję'], p.word),
        message: p.message === null ? null : przetlumacz(p.message),
      },
    })
  })

  // ── Linia kończąca turę ────────────────────────────────────────────
  on('ui.render', { component: 'TurnDuration' }, async ($, e, next) => {
    if (!(await read($, wlaczone)) || e.props.isExpanded || e.props.waitingFor) return next(e)
    const { Text } = $.ui.resolve(e)
    return (
      <Text dimColor>
        ✻ {wybierz(KONIEC, e.props.word)} w {czas(e.props.durationMs)}
      </Text>
    )
  })

  // ── Podpowiedzi pod promptem ───────────────────────────────────────
  on('ui.render', { component: 'PromptHint' }, async ($, e, next) => {
    if (!(await read($, wlaczone))) return next(e)
    return next({ ...e, props: { ...e.props, hint: przetlumacz(e.props.hint) } })
  })

  on('ui.render', { component: 'SessionMode' }, async ($, e, next) => {
    if (!(await read($, wlaczone))) return next(e)
    return next({ ...e, props: { ...e.props, modes: e.props.modes.map(przetlumacz) } })
  })

  on('ui.render', { component: 'ToolProgress' }, async ($, e, next) => {
    if (!(await read($, wlaczone))) return next(e)
    return next({ ...e, props: { ...e.props, hint: przetlumacz(e.props.hint) } })
  })

  on('ui.render', { component: 'InfoNotice' }, async ($, e, next) => {
    if (!(await read($, wlaczone))) return next(e)
    return next({ ...e, props: { ...e.props, text: przetlumacz(e.props.text) } })
  })

  on('ui.render', { component: 'Placeholder' }, async ($, e, next) => {
    if (!(await read($, wlaczone))) return next(e)
    const text = e.props.file
      ? `Spróbuj: „wyjaśnij, co robi ${e.props.file}”`
      : 'Spróbuj: „napraw testy” albo „opisz ten projekt”'
    return next({ ...e, props: { ...e.props, text } })
  })
}
