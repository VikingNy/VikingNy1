<img src="logo.png" alt="Logo Asystenta druku AI" width="96" align="right">

# Asystent druku AI dla OrcaSlicer

Wtyczka do OrcaSlicer (2.5.0 lub nowszy). Opisujesz problem z wydrukiem i możesz dołączyć
**zdjęcia wadliwego wydruku**. Agent AI ogląda zdjęcia, sam przeszukuje **Wiki OrcaSlicer**
i **internet** (fora, poradniki druku, YouTube), w razie potrzeby sprawdza Twoje bieżące
ustawienia drukarki, filamentu i procesu, a potem podaje diagnozę i rozwiązanie krok po kroku
z odnośnikami do źródeł.
Rozmawia i odpowiada w języku, w którym działa OrcaSlicer.

**Działa w ramach Twojego abonamentu Claude (Pro / Max / Team / Enterprise), bez opłat za API.**

Plik do instalacji: [`dist/orca_ai_assistant-1.2.0-py3-none-any.whl`](dist/orca_ai_assistant-1.2.0-py3-none-any.whl)

> **Masz wersję 1.1.0 lub 1.0.0? Zainstaluj 1.2.0.** Wersja 1.1.0 nie działała w OrcaSlicer:
> zabezpieczenia programu blokowały uruchamianie Claude Code. 1.2.0 to naprawia.

## Jak to działa

- **Przycisk na pasku:** na górnym pasku OrcaSlicer, obok kart Przygotuj / Podgląd / Urządzenie,
  pojawia się karta **AI Assistant** z logo asystenta. Kliknięcie otwiera czat.
- **Osobne okno:** przycisk **⧉ Otwórz w oknie** (albo spacja → Szybki dostęp → „AI Assistant window”)
  otwiera czat w pływającym oknie. Karta i okno pokazują tę samą rozmowę.
- **Zdjęcia:** przycisk 📷 obok pola wiadomości, wklejenie ze schowka (Ctrl+V) albo przeciągnięcie
  plików do okna. Do 4 zdjęć na wiadomość; wtyczka sama je zmniejsza. Można wysłać samo zdjęcie.
- **Agent:** wtyczka uruchamia na Twoim komputerze **Claude Code** (oficjalny program Anthropic),
  zalogowany Twoim kontem Claude. Claude Code dostaje folder z całą Wiki OrcaSlicer, Twoimi
  bieżącymi ustawieniami i zdjęciami, ale **może tylko czytać** (narzędzia Read, Grep, Glob):
  nie uruchamia poleceń i nie zapisuje plików. Do internetu służą mu dwa narzędzia:
  wyszukiwarka (WebSearch) i odczyt publicznych stron (WebFetch).
- **Wiedza:** cała Wiki OrcaSlicer (158 stron, stan z 4.12.2026) jest wbudowana we wtyczkę.
  Kliknięcie źródła pod odpowiedzią otwiera tę stronę Wiki w podglądzie.
- **Internet:** przy każdym nowym problemie agent szuka też poza Wiki. Możesz to wyłączyć
  w Ustawieniach (⚙) → „Szukaj także w internecie”. Kliknięcie źródła 🌐 kopiuje link, który
  wklejasz w przeglądarce (Orca otworzyłaby stronę w miejscu czatu). Co jest dostępne:

  | Źródło | Co agent może zrobić |
  |---|---|
  | Fora (Bambu Lab, Prusa, Reddit, Klipper, GitHub OrcaSlicer) | Wyszukać i przeczytać wątki. Część stron, np. Reddit, może odmówić odczytu; wtedy zostają tytuł i streszczenie z wyszukiwarki. |
  | Poradniki druku (All3DP, Prusa, Bambu Wiki, Ellis, producenci filamentów) | Wyszukać i przeczytać. |
  | YouTube | Znaleźć i polecić filmy. **Nie ogląda ich**: zna tytuł i to, co widać na stronie filmu. |
  | Discord | **Serwerów nie czyta**, bo wymagają logowania. Może trafić tylko na publiczne kopie wątków, np. na answeroverflow.com. |

- **Język:** odpowiedzi w języku interfejsu OrcaSlicer (wszystkie 23 języki Orca);
  napisy okna przetłumaczone na 16 języków, w tym polski.

## Abonament zamiast płatnego API: jakie są zabezpieczenia

Wtyczka nie zna żadnego klucza API ani hasła i sama nie łączy się z internetem (robi to Claude Code).
Rozmowy idą przez Twój zalogowany Claude Code i zużywają limity Twojego abonamentu Claude.
Żeby nigdy nie doszło do rozliczenia za API:

1. Przed pierwszą wiadomością wtyczka pyta Claude Code (`claude auth status`), jak jest zalogowany.
   Akceptuje tylko logowanie kontem Claude (abonament). Klucz API, konto Console albo
   dostawca chmurowy (Bedrock, Vertex, Foundry) blokują wysyłanie.
2. Z uruchamianego Claude Code usuwane są zmienne, które przełączyłyby go na płatne API
   (`ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `CLAUDE_CODE_USE_BEDROCK` i podobne).
3. Claude Code działa w trybie `--restricted`, który pomija pliki ustawień użytkownika
   (więc także ewentualny `apiKeyHelper`).
4. Jeśli mimo to sesja Claude Code zgłosi użycie klucza API, wtyczka natychmiast ją przerywa.

5. Claude pozwala włączyć na koncie płatne **dodatkowe środki (usage credits)**, z których
   korzysta po wyczerpaniu limitu abonamentu. Wtyczka przerywa analizę, gdy limit jest zużyty
   w 95%, a te środki są włączone, i blokuje wysyłanie do odnowienia limitu.

> **Zrób to raz, dla całkowitej pewności:** wejdź na <https://claude.ai/settings/usage>
> i sprawdź, że **Usage credits** są **wyłączone**. To jedyna blokada po stronie Anthropic.
> Zabezpieczenie nr 5 reaguje dopiero na informację o limicie, którą Claude odsyła w trakcie
> rozmowy, więc przy włączonych środkach pojedyncze zapytanie mogłoby zostać naliczone.

Po wyczerpaniu limitu abonamentu asystent pokazuje komunikat i czeka na odnowienie limitu;
niczego nie dokupuje. Szukanie w internecie wydłuża analizę (zwykle do 1-2 minut) i zużywa
więcej limitu. Model *Opus* daje najlepsze analizy, ale szybciej zużywa limity;
*Sonnet* i *Haiku* są oszczędniejsze (Ustawienia ⚙).

> Wtyczka jest do Twojego osobistego użytku z Twoim własnym kontem Claude. Zasady Anthropic
> pozwalają używać abonamentu w niezmodyfikowanym Claude Code, ale nie pozwalają udostępniać
> go innym osobom przez własną aplikację. Jeśli przekażesz wtyczkę komuś, ta osoba musi
> zainstalować własny Claude Code i zalogować się własnym kontem.

## Czego potrzebujesz

1. **OrcaSlicer 2.5.0 lub nowszy** (od tej wersji Orca obsługuje wtyczki Python).
2. **Abonament Claude:** Pro, Max, Team lub Enterprise (konto na claude.ai).
3. **Claude Code** zainstalowany na tym samym komputerze i zalogowany tym kontem.

## Instalacja krok po kroku

### Część 1: Claude Code (jednorazowo)

1. **Zainstaluj Claude Code.** Otwórz terminal:
   - Windows: menu Start → wpisz *PowerShell* → Enter, i wklej:
     ```powershell
     irm https://claude.ai/install.ps1 | iex
     ```
   - macOS / Linux: otwórz *Terminal* i wklej:
     ```bash
     curl -fsSL https://claude.ai/install.sh | bash
     ```
   Aktualną instrukcję znajdziesz na <https://code.claude.com/docs/en/setup>.
2. **Zaloguj się abonamentem.** W tym samym terminalu wpisz `claude` i naciśnij Enter.
   Wybierz logowanie **kontem Claude (Claude account with subscription)**, nie kontem Console/API.
   Otworzy się przeglądarka: zaloguj się na swoje konto claude.ai i zatwierdź.
3. **Sprawdź logowanie:** wpisz `/status` w Claude Code. Powinno być widać logowanie kontem
   Claude (Pro/Max). Zamknij Claude Code (`/exit`).
4. Jeśli kiedyś ustawiłeś zmienną `ANTHROPIC_API_KEY`, nie musisz jej usuwać: wtyczka i tak
   jej nie przekaże do Claude Code.

### Część 2: wtyczka w OrcaSlicer

5. **Pobierz plik wtyczki:** otwórz
   [`orca-ai-asystent/dist/orca_ai_assistant-1.2.0-py3-none-any.whl`](dist/orca_ai_assistant-1.2.0-py3-none-any.whl)
   i kliknij **Download raw file**. Nie zmieniaj nazwy pliku i go nie rozpakowuj.
   Jeśli masz starszą wersję, Orca zapyta przy instalacji o zastąpienie: kliknij **Nadpisz**.
6. **Uruchom (lub zrestartuj) OrcaSlicer**, już po instalacji Claude Code. Wtyczka szuka
   programu `claude` przy wczytywaniu.
7. **Otwórz okno wtyczek:** menu główne (☰ w lewym górnym rogu) → **Wtyczki**.
8. **Zainstaluj plik:** kliknij strzałkę **▾** przy przycisku przeglądania wtyczek (*Browse plugins*)
   → **Zainstaluj wtyczkę lokalną** → wskaż pobrany plik `.whl`.
9. **Włącz:** przy **orca-ai-assistant** (stan *Nieaktywna*) zaznacz pole **Aktywuj**.
10. **Zezwól na dostęp:** Orca pokaże jedno okno z **5 poleceniami `claude …`** i prośbą
    o **utworzenie wątku**. Kliknij **Tak**. Polecenia są długie, bo Orca wymaga podania ich
    co do znaku: jedno sprawdza logowanie, cztery to rozmowa (nowa lub kontynuowana,
    z internetem lub bez). Jeśli okno nie pokazuje poleceń `claude`, Orca nie znalazła Claude Code:
    wróć do części 1 i zrestartuj OrcaSlicer.
11. **Sprawdź:** rozwiń wiersz wtyczki. Obie funkcje, **AI Assistant** i **AI Assistant window**,
    powinny być zaznaczone, a stan to *Aktywna*.
12. **Zamknij okno Wtyczki** i kliknij kartę **AI Assistant** na górnym pasku.
    W Ustawieniach (⚙) w sekcji *Abonament Claude* powinno być ✅ „Claude Code jest zalogowany
    Twoim abonamentem Claude”. Jeśli jest ⚠️, zrób to, co napisano w komunikacie,
    i kliknij **Sprawdź ponownie**.
13. **Gotowe.** Opisz problem, dołącz zdjęcie (📷, Ctrl+V lub przeciągnij) i naciśnij **Enter**
    (Shift+Enter = nowa linia). Pierwsza odpowiedź trwa trochę dłużej, bo wtyczka przygotowuje Wiki.

### Szybki dostęp z klawiatury (opcjonalnie)

Naciśnij **spację** w OrcaSlicer (otworzy się *Szybki dostęp*), wpisz `AI`, zaznacz
**AI Assistant window** i naciśnij **Ctrl+B**, aby przypiąć je do ulubionych.
Od tej chwili **Alt+1** otwiera okno asystenta.

## Wskazówki

- Najlepsze zdjęcia: ostre, dobrze oświetlone, z bliska na wadę, najlepiej pod kątem do światła.
  Dobrze dodać jedno zdjęcie całego wydruku.
- Im więcej szczegółów w opisie, tym trafniejsza diagnoza: materiał, drukarka, gdzie na modelu,
  od kiedy występuje.
- Wyłącz w Ustawieniach pole „Pozwól asystentowi odczytać moje bieżące ustawienia”,
  jeśli nie chcesz, żeby asystent widział wartości Twoich presetów.
- **Nowa rozmowa** czyści historię i usuwa zdjęcia tej rozmowy z dysku. **Zatrzymaj** przerywa analizę.

## Co trafia do Claude

Twoja wiadomość, dołączone zdjęcia, fragmenty Wiki i stron, które agent przeczytał, oraz, jeśli na to
pozwolisz, nazwy wybranych presetów, wartości ustawień i nazwy/wymiary obiektów na stole.
Do wyszukiwarki trafiają zapytania ułożone przez agenta (np. „Bambu P1S PETG stringing”).
Pliki modeli i G-code nie są wysyłane. Rozmowy obsługuje Claude Code na zasadach Twojego
konta Claude.

## Rozwiązywanie problemów

| Objaw | Co zrobić |
|---|---|
| „Claude Code nie jest zainstalowany” | Zainstaluj go (część 1) i **zrestartuj OrcaSlicer**. Jeśli instalowałeś przez npm, sprawdź, czy polecenie `claude` działa w terminalu. |
| „Claude Code nie jest zalogowany” | W terminalu: `claude`, potem `/login`, wybierz konto Claude. We wtyczce: **Sprawdź ponownie**. |
| „ustawiony na klucz API lub dostawcę chmurowego” | W terminalu: `claude`, `/logout`, potem `/login` i wybierz **konto Claude z abonamentem**. |
| „Wyczerpano limit użycia abonamentu” | Poczekaj na odnowienie limitu albo wybierz w Ustawieniach tańszy model (Sonnet/Haiku). |
| „Zatrzymano, żeby nic nie zostało dodatkowo naliczone” | Limit abonamentu się kończy, a na koncie są włączone płatne środki. Wyłącz je na <https://claude.ai/settings/usage> albo poczekaj do podanej godziny. |
| Orca prosi o pozwolenie przy każdym pytaniu albo pisze „without permission” | Zainstaluj plik `.whl` jeszcze raz (**Nadpisz**) i kliknij **Tak** w oknie uprawnień. Pojawia się też po przeniesieniu programu `claude` w inne miejsce. |
| Brak karty **AI Assistant** | W oknie Wtyczki sprawdź, czy wtyczka i funkcja **AI Assistant** są zaznaczone. Przy wielu wtyczkach karta może być w liście rozwijanej ostatniej karty wtyczek. |
| Stan **Error** | Karta **Diagnostyka** w oknie Wtyczki pokazuje przyczynę, najczęściej odmowę uprawnień. Zainstaluj plik `.whl` jeszcze raz (**Nadpisz**) i kliknij **Tak**. |
| Szczegóły błędu | Logi Pythona: folder danych OrcaSlicer → `log/python_*.log`. |

Folder danych OrcaSlicer: Windows `%APPDATA%\OrcaSlicer`, macOS `~/Library/Application Support/OrcaSlicer`,
Linux `~/.config/OrcaSlicer`. Folder roboczy asystenta (Wiki, ustawienia, zdjęcia):
`orca_plugins/plugin_data/<wtyczka>/workspace` w folderze danych.

## Odinstalowanie

Okno **Wtyczki** → prawy przycisk na **orca-ai-assistant** → **Usuń**.

## Dla programistów

```
orca-ai-asystent/
├── src/orca_ai_assistant/
│   ├── __init__.py          # integracja z OrcaSlicer: karta, okno, wiadomości, uprawnienia
│   ├── agent.py             # agent: uruchamianie Claude Code, blokady rozliczeń API, folder roboczy
│   ├── knowledge.py         # Wiki: wczytywanie, podgląd stron, wyszukiwarka BM25
│   ├── i18n.py              # napisy interfejsu i nazwy języków Orca
│   ├── ui.html              # interfejs czatu (motyw jasny/ciemny z OrcaSlicer, zdjęcia)
│   ├── logo.svg             # logo asystenta (też ikona karty)
│   └── wiki_index.json.gz   # wbudowana Wiki OrcaSlicer
├── tests/                   # testy offline z atrapą modułu `orca` i procesu Claude Code
│   └── audit_check.py       # cała rozmowa pod regułami uprawnień OrcaSlicer 2.5.4 (Python 3.12)
├── tools/build_wiki_index.py
└── tools/build_wheel.sh     # odświeża Wiki, uruchamia testy, buduje dist/*.whl
```

Aktualizacja wiedzy do najnowszej Wiki i przebudowanie wtyczki:

```bash
./tools/build_wheel.sh
```

Treść Wiki pochodzi z <https://github.com/OrcaSlicer/OrcaSlicer_WIKI> (projekt OrcaSlicer, AGPL-3.0).
