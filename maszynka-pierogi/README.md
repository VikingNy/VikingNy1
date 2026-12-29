# Maszynka do pierogów z farszem

**Prototyp, sprawdzony tylko na komputerze.** Przed użyciem niech obejrzy go ktoś z odpowiednimi kwalifikacjami.

- `instrukcja_montazu_i_schemat.pdf` – druk, lakierowanie, montaż, schemat, połączenia
- `3mf/`, `stl/`, `czesci.csv` – druk (stół 310 × 310 mm). Zacznij od `3mf/probka_pasowan.3mf`
- `wytrzymalosc.csv` – obliczony zapas wytrzymałości części. **Trzy przypadki nadal nie spełniają wymagań** (otwarte drzwiczki odginane za boczek, formy w 55 °C, pokrywa z obręczą 50 °C)
- `firmware/maszynka_pierogi/` – program na Arduino Nano
- `zakupy.csv`, `polaczenia.csv`, `maszynka_calosc.step`

Silnik klapy: NEMA 17 40 mm (1,0 A RMS). Silnik farszu: 17HS8401 (1,2 A RMS), do miękkiego farszu. Serwa: 2× MG996R.

Test programu na komputerze:

    cd firmware/test && g++ -std=c++17 -I. test.cpp -o /tmp/test && /tmp/test
