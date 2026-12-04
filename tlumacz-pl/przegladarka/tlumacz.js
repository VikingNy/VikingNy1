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
