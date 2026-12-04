// Słownik moda tlumacz-pl: wszystko, co mod tłumaczy, w jednym miejscu.

/** Nazwy narzędzi, jak pokazuje je wiersz wywołania. */
export const NARZEDZIA: Record<string, string> = {
  Bash: 'Polecenie powłoki',
  Read: 'Odczyt pliku',
  Write: 'Zapis pliku',
  Edit: 'Edycja pliku',
  NotebookEdit: 'Edycja notatnika',
  Glob: 'Szukanie plików',
  Grep: 'Szukanie w plikach',
  LSP: 'Serwer języka',
  WebFetch: 'Pobranie strony',
  WebSearch: 'Wyszukiwanie w sieci',
  Agent: 'Agent pomocniczy',
  Task: 'Agent pomocniczy',
  TodoWrite: 'Lista zadań',
  TaskCreate: 'Nowe zadanie',
  TaskUpdate: 'Aktualizacja zadania',
  TaskGet: 'Odczyt zadania',
  TaskList: 'Lista zadań',
  TaskStop: 'Zatrzymanie zadania',
  Skill: 'Umiejętność',
  ToolSearch: 'Szukanie narzędzi',
  AskUserQuestion: 'Pytanie do ciebie',
  EnterPlanMode: 'Tryb planowania',
  ExitPlanMode: 'Koniec planowania',
  EnterWorktree: 'Wejście do worktree',
  ExitWorktree: 'Wyjście z worktree',
  Monitor: 'Obserwacja',
  CronCreate: 'Nowy harmonogram',
  CronDelete: 'Usunięcie harmonogramu',
  CronList: 'Lista harmonogramów',
  ScheduleWakeup: 'Zaplanowane wybudzenie',
  SendMessage: 'Wiadomość do agenta',
  SendUserFile: 'Wysłanie pliku',
  PushNotification: 'Powiadomienie',
  ListMcpResourcesTool: 'Zasoby MCP',
  ReadMcpResourceTool: 'Odczyt zasobu MCP',
}

/** Nazwa narzędzia po polsku; narzędzie MCP: `serwer › narzędzie`. */
export function nazwaNarzedzia(tool: string): string {
  if (NARZEDZIA[tool]) return NARZEDZIA[tool]
  const mcp = /^mcp__(.+?)__(.+)$/.exec(tool)
  if (mcp) return `MCP ${mcp[1]} › ${mcp[2]}`
  return tool
}

/** Krótki opis tego, na czym działa wywołanie, z jego wejścia. */
export function cel(input: unknown): string {
  if (!input || typeof input !== 'object') return ''
  const i = input as Record<string, unknown>
  for (const k of ['command', 'file_path', 'notebook_path', 'pattern', 'url', 'query', 'description', 'skill', 'prompt']) {
    const v = i[k]
    if (typeof v === 'string' && v.trim()) {
      const one = v.replace(/\s+/g, ' ').trim()
      return one.length > 80 ? `${one.slice(0, 79)}…` : one
    }
  }
  return ''
}

/** Słowa spinnera według tego, co robi tura. */
export const SPINNER: Record<string, string[]> = {
  thinking: ['Myślę', 'Rozważam', 'Kombinuję', 'Analizuję'],
  requesting: ['Łączę się', 'Pytam model', 'Czekam'],
  responding: ['Piszę', 'Odpowiadam', 'Układam odpowiedź'],
  'tool-input': ['Przygotowuję narzędzie', 'Składam polecenie'],
  'tool-use': ['Pracuję', 'Wykonuję', 'Działam'],
}

/** Słowa zamykające turę: „Upieczono w 3s”. */
export const KONIEC = ['Gotowe', 'Upieczono', 'Zrobione', 'Skończone', 'Ugotowane']

/** Wybór słowa stały dla jednego ziarna, żeby nie migało przy każdym rysowaniu. */
export function wybierz(lista: readonly string[], ziarno: string): string {
  let h = 0
  for (const c of ziarno) h = (h * 31 + c.charCodeAt(0)) | 0
  return lista[Math.abs(h) % lista.length] ?? ''
}

/** Czas trwania jak w silniku: `3s`, `1m 4s`. */
export function czas(ms: number): string {
  const s = Math.max(0, Math.round(ms / 1000))
  const m = Math.floor(s / 60)
  return m > 0 ? `${m}m ${s % 60}s` : `${s}s`
}

/**
 * Frazy interfejsu: podpowiedzi pod promptem, tryby sesji, komunikaty.
 * Dłuższe najpierw, żeby krótsza fraza nie zjadła kawałka dłuższej.
 */
const FRAZY: Array<[RegExp, string]> = [
  [/\? for shortcuts/gi, '? skróty klawiszowe'],
  [/esc to interrupt/gi, 'esc – przerwij'],
  [/esc to cancel/gi, 'esc – anuluj'],
  [/esc again to clear/gi, 'esc ponownie – wyczyść'],
  [/esc to go back/gi, 'esc – wstecz'],
  [/ctrl\+b to run in background/gi, 'ctrl+b – uruchom w tle'],
  [/ctrl\+o to expand/gi, 'ctrl+o – rozwiń'],
  [/ctrl\+r to expand/gi, 'ctrl+r – rozwiń'],
  [/ctrl\+c to exit/gi, 'ctrl+c – wyjście'],
  [/press ctrl-c again to exit/gi, 'naciśnij ponownie ctrl+c, aby wyjść'],
  [/shift\+tab to cycle/gi, 'shift+tab – zmień tryb'],
  [/enter to confirm/gi, 'enter – zatwierdź'],
  [/enter to send/gi, 'enter – wyślij'],
  [/tab to toggle/gi, 'tab – przełącz'],
  [/accept edits on/gi, 'akceptuj edycje: wł.'],
  [/auto-accept edits on/gi, 'auto-akceptacja edycji: wł.'],
  [/bypass permissions on/gi, 'pomijanie uprawnień: wł.'],
  [/plan mode on/gi, 'tryb planowania: wł.'],
  [/auto mode on/gi, 'tryb auto: wł.'],
  [/memory paused/gi, 'pamięć wstrzymana'],
  [/\bfocus\b/gi, 'skupienie'],
  [/\bthinking on\b/gi, 'myślenie: wł.'],
  [/\bthinking off\b/gi, 'myślenie: wył.'],
  [/\bfast mode\b/gi, 'tryb szybki'],
  [/Interrupted/g, 'Przerwano'],
  [/Waiting for (\d+) background agents? to finish/gi, 'Czekam, aż skończy agentów w tle: $1'],
  [/Waiting for/gi, 'Czekam na'],
  [/to run in background/gi, 'uruchom w tle'],
  [/for shortcuts/gi, 'skróty'],
  [/\bto interrupt\b/gi, '– przerwij'],
  [/\bRun \/(\S+) to\b/gi, 'Użyj /$1, aby'],
  [/\bUse \/(\S+) to\b/gi, 'Użyj /$1, aby'],
  [/\bchange\b/gi, 'zmienić'],
  [/\bsettings\b/gi, 'ustawienia'],
]

/** Tłumaczy znane frazy; reszta zostaje jak była. */
export function przetlumacz(text: string): string {
  let out = text
  for (const [wzor, pl] of FRAZY) out = out.replace(wzor, pl)
  return out
}

/** Wbudowane komendy Claude Code z polskim opisem: ściąga w panelu. */
export const KOMENDY: Array<[string, string]> = [
  ['/help', 'Pomoc i lista komend'],
  ['/clear', 'Wyczyść rozmowę i zacznij od nowa'],
  ['/compact', 'Streść rozmowę, by zwolnić kontekst'],
  ['/resume', 'Wznów wcześniejszą rozmowę'],
  ['/model', 'Wybierz model'],
  ['/config', 'Ustawienia (motyw, model, …)'],
  ['/permissions', 'Uprawnienia narzędzi'],
  ['/memory', 'Edytuj pliki pamięci CLAUDE.md'],
  ['/init', 'Utwórz CLAUDE.md dla projektu'],
  ['/review', 'Przegląd zmian w kodzie'],
  ['/cost', 'Koszt i zużycie tokenów'],
  ['/context', 'Co zajmuje kontekst'],
  ['/agents', 'Zarządzaj agentami pomocniczymi'],
  ['/mcp', 'Serwery MCP'],
  ['/plugin', 'Wtyczki i mody'],
  ['/hooks', 'Hooki narzędzi'],
  ['/login', 'Zaloguj się'],
  ['/logout', 'Wyloguj się'],
  ['/doctor', 'Diagnostyka instalacji'],
  ['/status', 'Stan sesji'],
  ['/exit', 'Zakończ'],
  ['/tlumacz', 'Ten mod: włącz / wyłącz tłumaczenie'],
]

/** Polecenie dla modelu, gdy tłumaczenie jest włączone. */
export const PO_POLSKU =
  'Język interfejsu: polski. Odpowiadaj użytkownikowi po polsku, także w krótkich komunikatach ' +
  'o postępie pracy i w opisach wywołań narzędzi (pole description). Kod, nazwy plików, ' +
  'komendy i komunikaty commitów zostaw w ich oryginalnej postaci.'
