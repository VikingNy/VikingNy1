# Belt Tuner – VZ-Bot 330

Aplikacja w przeglądarce telefonu do pomiaru naciągu pasków GT2 6 mm w drukarce **VZ-Bot 330 (AWD, 4 silniki)**
na podstawie częstotliwości drgań paska zbieranej mikrofonem. / *Phone web app that measures 3D-printer belt
tension from the belt's pluck frequency using the microphone (Polish + English UI).*

**Cel:** 130 Hz na odcinku 150 mm (przelicza się automatycznie dla innej długości odcinka).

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
- `test/dsp.test.js` – testy na syntetycznych sygnałach: `node test/dsp.test.js`

---

# Asystent druku AI dla OrcaSlicer

Wtyczka do OrcaSlicer 2.5+: karta **AI Assistant** na górnym pasku programu, czat z agentem AI, który
diagnozuje problemy z wydrukiem (także ze zdjęć) na podstawie Wiki OrcaSlicer, forów i poradników z internetu, i odpowiada w języku programu.
Działa w ramach abonamentu Claude przez Claude Code, bez opłat za API.
Instrukcja instalacji i opis: [`orca-ai-asystent/README.md`](orca-ai-asystent/README.md).
