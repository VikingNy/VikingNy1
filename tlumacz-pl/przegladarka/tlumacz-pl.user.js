// ==UserScript==
// @name         Tłumacz PL dla Claude
// @namespace    tlumacz-pl
// @version      0.1.0
// @description  Tłumaczy zakładki, menu i przyciski claude.ai na polski (przycisk PL: włącz/wyłącz)
// @match        https://claude.ai/*
// @run-at       document-idle
// @grant        none
// ==/UserScript==
// Słownik interfejsu claude.ai (czat, Claude Code w przeglądarce, ustawienia).
// Klucz: dokładny tekst etykiety po angielsku. Wartość: polski odpowiednik.
// Brakującą etykietę dopisz tutaj: tekst nieznany słownikowi zostaje bez zmian.
var SLOWNIK_PL = {
  // Pasek boczny
  'New chat': 'Nowy czat',
  'New session': 'Nowa sesja',
  'New project': 'Nowy projekt',
  'Chats': 'Czaty',
  'Projects': 'Projekty',
  'Artifacts': 'Artefakty',
  'Code': 'Kod',
  'Recents': 'Ostatnie',
  'Recent': 'Ostatnie',
  'Starred': 'Oznaczone gwiazdką',
  'Search': 'Szukaj',
  'Search chats': 'Szukaj czatów',
  'Search sessions': 'Szukaj sesji',
  'View all': 'Pokaż wszystko',
  'Sessions': 'Sesje',
  'Archived': 'Zarchiwizowane',
  'Scheduled': 'Zaplanowane',
  'Scheduled tasks': 'Zaplanowane zadania',
  'Environments': 'Środowiska',
  'Repositories': 'Repozytoria',
  'Connectors': 'Konektory',
  'Skills': 'Umiejętności',
  'Plugins': 'Wtyczki',
  'Customize': 'Dostosuj',
  'Library': 'Biblioteka',
  'Explore': 'Odkrywaj',
  'Upgrade': 'Ulepsz plan',
  'Upgrade plan': 'Ulepsz plan',
  'Open sidebar': 'Otwórz pasek boczny',
  'Close sidebar': 'Zamknij pasek boczny',
  'Collapse sidebar': 'Zwiń pasek boczny',
  'Expand sidebar': 'Rozwiń pasek boczny',

  // Menu konta i ustawienia
  'Settings': 'Ustawienia',
  'General': 'Ogólne',
  'Profile': 'Profil',
  'Account': 'Konto',
  'Privacy': 'Prywatność',
  'Billing': 'Płatności',
  'Usage': 'Wykorzystanie',
  'Capabilities': 'Możliwości',
  'Appearance': 'Wygląd',
  'Language': 'Język',
  'Notifications': 'Powiadomienia',
  'Integrations': 'Integracje',
  'Organization': 'Organizacja',
  'Members': 'Członkowie',
  'Help': 'Pomoc',
  'Get help': 'Uzyskaj pomoc',
  'Learn more': 'Dowiedz się więcej',
  'Log out': 'Wyloguj się',
  'Sign out': 'Wyloguj się',
  'Theme': 'Motyw',
  'Light': 'Jasny',
  'Dark': 'Ciemny',
  'System': 'Systemowy',
  'Chat font': 'Czcionka czatu',
  'Default': 'Domyślny',
  'Memory': 'Pamięć',
  'Download apps': 'Pobierz aplikacje',
  'Keyboard shortcuts': 'Skróty klawiszowe',

  // Okno czatu
  'Reply to Claude...': 'Odpowiedz Claude…',
  'How can I help you today?': 'W czym mogę dziś pomóc?',
  'Send message': 'Wyślij wiadomość',
  'Stop response': 'Zatrzymaj odpowiedź',
  'Add files': 'Dodaj pliki',
  'Add content': 'Dodaj treść',
  'Attach': 'Załącz',
  'Upload a file': 'Prześlij plik',
  'Take a screenshot': 'Zrób zrzut ekranu',
  'Choose model': 'Wybierz model',
  'Extended thinking': 'Rozszerzone myślenie',
  'Research': 'Badanie',
  'Web search': 'Wyszukiwanie w sieci',
  'Tools': 'Narzędzia',
  'Copy': 'Kopiuj',
  'Copied': 'Skopiowano',
  'Copied!': 'Skopiowano!',
  'Retry': 'Ponów',
  'Edit': 'Edytuj',
  'Share': 'Udostępnij',
  'Rename': 'Zmień nazwę',
  'Delete': 'Usuń',
  'Star': 'Oznacz gwiazdką',
  'Unstar': 'Usuń gwiazdkę',
  'Add to project': 'Dodaj do projektu',
  'Archive': 'Archiwizuj',
  'Cancel': 'Anuluj',
  'Save': 'Zapisz',
  'Close': 'Zamknij',
  'Done': 'Gotowe',
  'Continue': 'Kontynuuj',
  'Back': 'Wstecz',
  'Next': 'Dalej',
  'Open': 'Otwórz',
  'Download': 'Pobierz',
  'Publish': 'Opublikuj',
  'Preview': 'Podgląd',
  'Good response': 'Dobra odpowiedź',
  'Bad response': 'Zła odpowiedź',
  'Give positive feedback': 'Oceń pozytywnie',
  'Give negative feedback': 'Oceń negatywnie',
  'Today': 'Dzisiaj',
  'Yesterday': 'Wczoraj',
  'Previous 7 days': 'Ostatnie 7 dni',
  'Previous 30 days': 'Ostatnie 30 dni',
  'Older': 'Starsze',

  // Claude Code w przeglądarce
  'Ask Claude to write code...': 'Poproś Claude o napisanie kodu…',
  'Select repository': 'Wybierz repozytorium',
  'Select environment': 'Wybierz środowisko',
  'Select branch': 'Wybierz gałąź',
  'Default environment': 'Środowisko domyślne',
  'Create PR': 'Utwórz PR',
  'Open in CLI': 'Otwórz w CLI',
  'View PR': 'Zobacz PR',
  'Diff': 'Zmiany',
  'Files': 'Pliki',
  'Terminal': 'Terminal',
  'Changes': 'Zmiany',
  'Running': 'W toku',
  'Completed': 'Ukończone',
  'Failed': 'Niepowodzenie',
  'Waiting for you': 'Czeka na ciebie',
  'Ready for review': 'Gotowe do przeglądu',
  'Allow': 'Zezwól',
  'Deny': 'Odmów',
  'Allow once': 'Zezwól raz',
  'Always allow': 'Zawsze zezwalaj',
  'Approve': 'Zatwierdź',
  'Reject': 'Odrzuć',
}

// Wzorce dla tekstów ze zmienną częścią („3 days ago”, „Last message 2 hours ago”).
var WZORCE_PL = [
  [/^(\d+) minutes? ago$/, function (m, n) { return n + ' min temu' }],
  [/^(\d+) hours? ago$/, function (m, n) { return n + ' godz. temu' }],
  [/^(\d+) days? ago$/, function (m, n) { return n + ' dni temu' }],
  [/^just now$/i, function () { return 'przed chwilą' }],
  [/^Last message (.+)$/, function (m, r) { return 'Ostatnia wiadomość ' + tlumaczTekst(r) }],
  [/^Updated (.+)$/, function (m, r) { return 'Zaktualizowano ' + tlumaczTekst(r) }],
  [/^(\d+) files? changed$/, function (m, n) { return 'Zmienione pliki: ' + n }],
]

function tlumaczTekst(t) {
  var s = t.trim()
  if (!s) return t
  if (Object.prototype.hasOwnProperty.call(SLOWNIK_PL, s)) return t.replace(s, SLOWNIK_PL[s])
  for (var i = 0; i < WZORCE_PL.length; i++) {
    if (WZORCE_PL[i][0].test(s)) return t.replace(s, s.replace(WZORCE_PL[i][0], WZORCE_PL[i][1]))
  }
  return t
}

// Tłumacz PL dla claude.ai: tłumaczy zakładki, menu i przyciski interfejsu.
// Treść rozmowy (wiadomości, kod, pole wpisywania) zostaje nietknięta.
// Wymaga slownik.js (tlumaczTekst) załadowanego wcześniej.
;(function () {
  if (window.__tlumaczPL) return
  window.__tlumaczPL = true

  var KLUCZ = 'tlumacz-pl:wlaczone'
  var ATRYBUTY = ['placeholder', 'aria-label', 'title', 'data-placeholder']
  // Tu nie wchodzimy: wiadomości, kod, edytory, sam przycisk moda.
  var POMIN =
    'pre, code, textarea, script, style, [contenteditable="true"], .ProseMirror, ' +
    '[data-testid="user-message"], .font-claude-message, .font-user-message, ' +
    '[data-is-streaming], .standard-markdown, .progressive-markdown, #tlumacz-pl-przycisk'

  var oryginalTekst = new WeakMap() // węzeł tekstowy → tekst przed tłumaczeniem
  var oryginalAttr = new WeakMap() // element → { atrybut: wartość }
  var przetlumaczone = new Set()
  var wlaczone = localStorage.getItem(KLUCZ) !== '0'
  var obserwator = null
  var trwa = false

  function pominiety(el) {
    return !el || (el.closest && el.closest(POMIN))
  }

  function tekst(wezel) {
    if (pominiety(wezel.parentElement)) return
    var teraz = wezel.nodeValue
    var orig = oryginalTekst.get(wezel)
    // Aplikacja zmieniła tekst sama: to nowy oryginał.
    if (orig !== undefined && teraz !== orig.pl) orig = undefined
    var en = orig ? orig.en : teraz
    var pl = tlumaczTekst(en)
    if (pl === en) return
    oryginalTekst.set(wezel, { en: en, pl: pl })
    przetlumaczone.add(wezel)
    if (teraz !== pl) wezel.nodeValue = pl
  }

  function atrybuty(el) {
    if (pominiety(el) && !el.matches('textarea, [contenteditable="true"], .ProseMirror')) return
    for (var i = 0; i < ATRYBUTY.length; i++) {
      var a = ATRYBUTY[i]
      var v = el.getAttribute(a)
      if (!v) continue
      var zap = oryginalAttr.get(el) || {}
      var en = zap[a] && zap[a].pl === v ? zap[a].en : v
      var pl = tlumaczTekst(en)
      if (pl === en) continue
      zap[a] = { en: en, pl: pl }
      oryginalAttr.set(el, zap)
      przetlumaczone.add(el)
      if (v !== pl) el.setAttribute(a, pl)
    }
  }

  function przejdz(korzen) {
    if (korzen.nodeType === 3) return tekst(korzen)
    if (korzen.nodeType !== 1) return
    atrybuty(korzen)
    var it = document.createTreeWalker(korzen, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      acceptNode: function (n) {
        if (n.nodeType === 1 && n.matches(POMIN) && !n.matches('textarea, [contenteditable="true"], .ProseMirror')) {
          return NodeFilter.FILTER_REJECT
        }
        return NodeFilter.FILTER_ACCEPT
      },
    })
    var n
    while ((n = it.nextNode())) {
      if (n.nodeType === 3) tekst(n)
      else atrybuty(n)
    }
  }

  function przywroc() {
    przetlumaczone.forEach(function (w) {
      if (w.nodeType === 3) {
        var o = oryginalTekst.get(w)
        if (o && w.nodeValue === o.pl) w.nodeValue = o.en
      } else {
        var zap = oryginalAttr.get(w) || {}
        Object.keys(zap).forEach(function (a) {
          if (w.getAttribute(a) === zap[a].pl) w.setAttribute(a, zap[a].en)
        })
      }
    })
    przetlumaczone.clear()
  }

  function start() {
    trwa = true
    przejdz(document.body)
    trwa = false
    obserwator = new MutationObserver(function (zmiany) {
      if (trwa) return
      trwa = true
      for (var i = 0; i < zmiany.length; i++) {
        var z = zmiany[i]
        if (z.type === 'characterData') tekst(z.target)
        else if (z.type === 'attributes') atrybuty(z.target)
        else for (var j = 0; j < z.addedNodes.length; j++) przejdz(z.addedNodes[j])
      }
      trwa = false
    })
    obserwator.observe(document.body, {
      childList: true,
      subtree: true,
      characterData: true,
      attributes: true,
      attributeFilter: ATRYBUTY,
    })
  }

  function stop() {
    if (obserwator) obserwator.disconnect()
    obserwator = null
    przywroc()
  }

  // ── Przycisk włącz / wyłącz ──────────────────────────────────────────
  var przycisk = document.createElement('button')
  przycisk.id = 'tlumacz-pl-przycisk'
  przycisk.type = 'button'
  przycisk.style.cssText =
    'position:fixed;right:14px;bottom:14px;z-index:2147483647;padding:6px 10px;border-radius:999px;' +
    'font:600 12px/1 system-ui,sans-serif;cursor:pointer;border:1px solid #d97757;box-shadow:0 2px 8px rgba(0,0,0,.2);'

  function rysujPrzycisk() {
    przycisk.textContent = wlaczone ? 'PL ✓' : 'PL'
    przycisk.title = wlaczone
      ? 'Tłumaczenie interfejsu: włączone (kliknij lub Alt+Shift+P, aby wyłączyć)'
      : 'Polish translation: off (click or Alt+Shift+P to turn on)'
    przycisk.style.background = wlaczone ? '#d97757' : '#fff'
    przycisk.style.color = wlaczone ? '#fff' : '#d97757'
  }

  function ustaw(v) {
    wlaczone = v
    localStorage.setItem(KLUCZ, v ? '1' : '0')
    if (v) start()
    else stop()
    rysujPrzycisk()
  }

  przycisk.addEventListener('click', function () {
    ustaw(!wlaczone)
  })
  document.addEventListener('keydown', function (e) {
    if (e.altKey && e.shiftKey && (e.key === 'P' || e.key === 'p')) {
      e.preventDefault()
      ustaw(!wlaczone)
    }
  })

  function montuj() {
    document.body.appendChild(przycisk)
    rysujPrzycisk()
    if (wlaczone) start()
  }
  if (document.body) montuj()
  else document.addEventListener('DOMContentLoaded', montuj)

  window.tlumaczPL = { ustaw: ustaw, czyWlaczone: function () { return wlaczone } }
})()
