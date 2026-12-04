# Tłumacz PL dla Claude

Dwie części, każda z przyciskiem włącz/wyłącz:

| Część | Co tłumaczy | Gdzie działa |
| --- | --- | --- |
| Mod Claude Code (`.claude-plugin/`, `hooks/`) | wiersze narzędzi, spinner, podpowiedzi, tryby, komendy (panel z polską ściągą), odpowiedzi Claude | Claude Code: terminal, desktop, VS Code, aplikacje mobilne |
| Dodatek do przeglądarki (`przegladarka/`) | zakładki paska bocznego, menu konta, ustawienia, przyciski, podpowiedzi i etykiety claude.ai (czat i Claude Code w przeglądarce) | claude.ai w Chrome, Edge, Firefox |

## Mod Claude Code

Komenda `/tlumacz` przełącza tłumaczenie (`/tlumacz wł`, `/tlumacz wył`, `/tlumacz panel`).
Panel „Tłumacz PL” ma przycisk **Włącz/Wyłącz tłumaczenie** (klawisz `t`).

Uruchomienie z tego folderu: `claude --plugin-dir ./tlumacz-pl`.

## Dodatek do przeglądarki

Przycisk **PL** w prawym dolnym rogu strony albo **Alt+Shift+P** włącza i wyłącza tłumaczenie.
Treści rozmów, kodu i pola wpisywania dodatek nie zmienia.

- **Chrome / Edge:** `chrome://extensions` → Tryb dewelopera → „Załaduj rozpakowane” → folder `przegladarka/`.
- **Tampermonkey / Violentmonkey (dowolna przeglądarka):** zainstaluj `przegladarka/tlumacz-pl.user.js`.
  Po zmianie słownika przebuduj go: `sh przegladarka/buduj-userscript.sh`.

Brakującą etykietę dopisz do `przegladarka/slownik.js` (tekst angielski → polski).

### Aplikacja desktopowa Claude

Aplikacja desktopowa nie przyjmuje dodatków, a modyfikowanie jej plików jest niewspierane
i znika przy każdej aktualizacji. Żeby mieć polskie zakładki, otwórz claude.ai w przeglądarce
z dodatkiem (można zainstalować ją jako aplikację: menu przeglądarki → „Zainstaluj stronę jako aplikację”).

## Symulacje

- `symulacja.html`: mod w Claude Code, z modem i bez.
- `symulacja-aplikacji.html`: dodatek na makiecie okna aplikacji, z prawdziwym skryptem dodatku.
