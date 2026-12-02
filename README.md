# Belt Tuner – VZ-Bot 330

Aplikacja w przeglądarce telefonu do pomiaru naciągu pasków GT2 6 mm w drukarce **VZ-Bot 330 (AWD, 4 silniki)**
na podstawie częstotliwości drgań paska zbieranej mikrofonem. / *Phone web app that measures 3D-printer belt
tension from the belt's pluck frequency using the microphone (Polish + English UI).*

**Cel:** 130 Hz na odcinku 150 mm (przelicza się automatycznie dla innej długości odcinka).

## Aplikacja na Androida (APK)
Plik **`BeltTuner.apk`** to gotowa aplikacja na Androida 7.0+ (działa offline, z dostępem do mikrofonu).
1. Pobierz `BeltTuner.apk` na telefon (na GitHubie: kliknij plik → **Download raw file**).
2. Otwórz go z powiadomienia lub aplikacji **Pliki** i zezwól na instalację z tego źródła.
3. Jeśli Play Protect ostrzeże o nieznanym wydawcy, wybierz **Zainstaluj mimo to**.
4. Uruchom **Belt Tuner**, naciśnij **Włącz mikrofon** i zezwól na dostęp do mikrofonu.

## Jak używać
1. Otwórz stronę aplikacji (GitHub Pages) w telefonie – wymagane HTTPS dla mikrofonu.
   Możesz dodać ją do ekranu głównego, działa też offline.
2. Wyłącz silniki i wentylatory, naciśnij **Włącz mikrofon** i odczekaj 2 s (nauka szumu tła).
3. Wybierz **Lewy** pasek, przyłóż mikrofon 2–5 cm od środka odcinka i szarpnij pasek 3–5 razy.
4. Powtórz dla **Prawego** paska. Aplikacja pokazuje medianę, szacunkowy naciąg w N,
   odchyłkę od celu (dokręć / popuść) i różnicę L–P.

## Jak to działa
- Wykrywanie szarpnięcia po skoku głośności ponad adaptacyjny poziom szumu.
- 0,5 s sygnału → okno Hanna → FFT 65536 punktów → wybór tonu podstawowego z uwzględnieniem
  harmonicznych → interpolacja paraboliczna (dokładność ~0,1 Hz).
- Widmo szumu tła (np. brum 50/100 Hz) jest odejmowane przed analizą.
- Naciąg: `T = μ · (2 · L · f)²`, μ dla GT2 6 mm ≈ 7,7 g/m (wartość szacunkowa, do zmiany w ustawieniach).

## Pliki
- `index.html`, `app.js` – interfejs, mikrofon, wykrywanie szarpnięć
- `dsp.js` – analiza sygnału (FFT, detekcja częstotliwości)
- `sw.js`, `manifest.webmanifest`, ikony – instalacja jako aplikacja / offline
- `BeltTuner.apk` – aplikacja na Androida (ta sama aplikacja w natywnym oknie WebView)
- `test/dsp.test.js` – testy na syntetycznych sygnałach: `node test/dsp.test.js`
