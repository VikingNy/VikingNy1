# Asystent druku AI dla OrcaSlicer

Wtyczka do OrcaSlicer (2.5.0 lub nowszy). Opisujesz problem z wydrukiem, a agent AI sam przeszukuje
**Wiki OrcaSlicer**, w razie potrzeby sprawdza Twoje bieżące ustawienia drukarki, filamentu i procesu,
a potem podaje diagnozę i rozwiązanie krok po kroku, z odnośnikami do stron Wiki.
Rozmawia i odpowiada w języku, w którym działa OrcaSlicer.

Plik do instalacji: [`dist/orca_ai_assistant-1.0.0-py3-none-any.whl`](dist/orca_ai_assistant-1.0.0-py3-none-any.whl)

## Jak to działa

- **Przycisk na pasku:** wtyczka dodaje na górnym pasku OrcaSlicer kartę **AI Assistant**, obok
  Przygotuj / Podgląd / Urządzenie. Kliknięcie otwiera okno czatu.
- **Osobne okno:** przycisk **⧉ Otwórz w oknie** (albo spacja → Szybki dostęp → „AI Assistant window”)
  otwiera czat w pływającym oknie, które może leżeć obok widoku 3D. Karta i okno pokazują tę samą rozmowę.
- **Agent:** model Claude (Anthropic) dostaje trzy narzędzia:
  `search_wiki` (wyszukiwanie w Wiki), `read_wiki_page` (czytanie strony) i `get_current_settings`
  (wartości z aktualnie wybranych presetów). Sam decyduje, czego szukać i co przeczytać.
- **Wiedza:** cała Wiki OrcaSlicer (158 stron, stan z 4.12.2026) jest wbudowana we wtyczkę,
  więc wyszukiwanie działa bez internetu. Kliknięcie źródła pod odpowiedzią otwiera tę stronę Wiki w podglądzie.
- **Język:** wtyczka odczytuje język interfejsu OrcaSlicer. Odpowiedzi agenta są w tym języku
  (wszystkie 23 języki Orca). Napisy interfejsu są przetłumaczone na 16 języków, w tym polski;
  pozostałe pokazują napisy po angielsku.

## Czego potrzebujesz

1. **OrcaSlicer 2.5.0 lub nowszy** (od tej wersji Orca obsługuje wtyczki Python).
2. **Klucz API Anthropic.** Utwórz go na <https://console.anthropic.com> (Settings → API Keys).
   Rozmowy z asystentem są płatne według cennika API Anthropic (płacisz za zużyte tokeny).
3. Internet: przy instalacji (Orca pobiera pakiet `anthropic`) i podczas rozmowy.

## Instalacja krok po kroku

1. **Pobierz plik wtyczki.** Otwórz w przeglądarce
   [`orca-ai-asystent/dist/orca_ai_assistant-1.0.0-py3-none-any.whl`](dist/orca_ai_assistant-1.0.0-py3-none-any.whl)
   w tym repozytorium i kliknij **Download raw file** (ikona pobierania). Zapisz plik, np. w *Pobranych*.
   Nie zmieniaj nazwy pliku ani go nie rozpakowuj.
2. **Uruchom OrcaSlicer** (wersja 2.5.0 lub nowsza; numer wersji: *Pomoc → O programie*).
3. **Otwórz okno wtyczek:** menu główne (ikona ☰ w lewym górnym rogu) → **Wtyczki** (*Plugins*),
   albo **Plik → Wtyczki**.
4. **Zainstaluj plik:** kliknij **strzałkę ▾** przy przycisku przeglądania wtyczek (*Browse plugins*)
   → **Zainstaluj wtyczkę lokalną** → wskaż pobrany plik `.whl`.
   Orca zainstaluje wtyczkę i automatycznie pobierze potrzebny pakiet `anthropic` (może to potrwać chwilę).
5. **Włącz wtyczkę:** na liście pojawi się **orca-ai-assistant** ze stanem *Nieaktywna*.
   Zaznacz pole w kolumnie **Aktywuj**.
6. **Zezwól na dostęp:** Orca pokaże okno uprawnień. Wtyczka prosi o dwie rzeczy:
   połączenie z `https://api.anthropic.com` (tam wysyła pytania do modelu) i utworzenie wątku
   (żeby Orca nie zamarzała, gdy agent myśli). Kliknij **Tak**. Bez zgody wtyczka się nie wczyta.
7. **Sprawdź funkcje:** rozwiń wiersz wtyczki. Powinny być dwie funkcje, obie zaznaczone:
   **AI Assistant** (karta na pasku) i **AI Assistant window** (osobne okno). Stan: *Aktywna*.
8. **Zamknij okno wtyczek.** Na górnym pasku, za kartami OrcaSlicer, pojawi się karta **AI Assistant**.
9. **Wpisz klucz API:** kliknij kartę. Przy pierwszym uruchomieniu otworzą się **Ustawienia (⚙)**.
   Wklej klucz `sk-ant-…`, wybierz model i głębokość analizy, kliknij **Zapisz**.
   Klucz jest zapisany tylko na Twoim komputerze, w folderze danych wtyczki
   (`orca_plugins/plugin_data/…/assistant_settings.json` w folderze danych OrcaSlicer).
10. **Gotowe.** Opisz problem i naciśnij **Enter** (Shift+Enter = nowa linia).

### Szybki dostęp z klawiatury (opcjonalnie)

Naciśnij **spację** w OrcaSlicer (otworzy się *Szybki dostęp*), wpisz `AI`, zaznacz **AI Assistant window** i naciśnij
**Ctrl+B**, aby przypiąć je do ulubionych. Od tej chwili **Alt+1** otwiera okno asystenta.

## Wskazówki

- Im więcej szczegółów, tym trafniejsza diagnoza: jak wygląda wada, gdzie na modelu, jaki materiał,
  drukarka, od kiedy występuje.
- **Model:** *Claude Opus 5.5* (domyślny) daje najlepsze analizy; *Sonnet 5.5* jest tańszy,
  *Haiku 5.5* najtańszy i najszybszy.
- **Głębokość analizy:** *Szybka* oszczędza tokeny, *Dokładna* bardziej wnikliwie przegląda Wiki.
- Wyłącz w Ustawieniach pole „Pozwól asystentowi odczytać moje bieżące ustawienia”,
  jeśli nie chcesz wysyłać wartości swoich presetów do API.
- **Nowa rozmowa** czyści historię. Przycisk **Zatrzymaj** przerywa bieżącą analizę.

## Co wysyła wtyczka

Do API Anthropic trafia tylko: Twoja wiadomość, fragmenty Wiki, które agent przeczytał, oraz,
jeśli na to pozwolisz, nazwy wybranych presetów, wartości ustawień, o które zapyta agent,
i nazwy/wymiary obiektów na stole. Pliki modeli i G-code nie są wysyłane.

## Rozwiązywanie problemów

| Objaw | Co zrobić |
|---|---|
| Brak karty **AI Assistant** | W oknie Wtyczki sprawdź, czy wtyczka i funkcja **AI Assistant** są zaznaczone. Przy wielu wtyczkach karta może być w liście rozwijanej ostatniej karty wtyczek (Preferencje → Ogólne → Wtyczki → Widoczne strony wtyczek). |
| Stan **Error** | Karta **Diagnostyka** w oknie Wtyczki pokazuje przyczynę. Najczęściej: odmowa uprawnień albo brak internetu przy instalacji pakietu `anthropic`. Kliknij wtyczkę prawym przyciskiem → **Zainstaluj ponownie**. |
| „Klucz API został odrzucony” | Sprawdź klucz w Ustawieniach (⚙) i czy konto w console.anthropic.com ma środki. |
| „Brak połączenia z API Anthropic” | Sprawdź internet i czy uprawnienie sieciowe nie zostało cofnięte (okno Wtyczki → **Uprawnienia**). |
| Szczegóły błędu | Logi Pythona: folder danych OrcaSlicer → `log/python_*.log`. |

Folder danych OrcaSlicer: Windows `%APPDATA%\OrcaSlicer`, macOS `~/Library/Application Support/OrcaSlicer`,
Linux `~/.config/OrcaSlicer`.

## Odinstalowanie

Okno **Wtyczki** → prawy przycisk na **orca-ai-assistant** → **Usuń**.

## Dla programistów

```
orca-ai-asystent/
├── src/orca_ai_assistant/
│   ├── __init__.py          # integracja z OrcaSlicer: karta, okno, wiadomości, uprawnienia
│   ├── agent.py             # agent: pętla narzędzi Claude, prompt systemowy, narzędzia
│   ├── knowledge.py         # wyszukiwarka BM25 po Wiki (czysty Python)
│   ├── i18n.py              # napisy interfejsu i nazwy języków Orca
│   ├── ui.html              # interfejs czatu (motyw jasny/ciemny z OrcaSlicer)
│   └── wiki_index.json.gz   # wbudowana Wiki OrcaSlicer
├── tests/                   # testy offline z atrapą modułu `orca` i API
├── tools/build_wiki_index.py
└── tools/build_wheel.sh     # odświeża Wiki, uruchamia testy, buduje dist/*.whl
```

Aktualizacja wiedzy do najnowszej Wiki i przebudowanie wtyczki:

```bash
./tools/build_wheel.sh
```

Treść Wiki pochodzi z <https://github.com/OrcaSlicer/OrcaSlicer_WIKI> (projekt OrcaSlicer, AGPL-3.0).
