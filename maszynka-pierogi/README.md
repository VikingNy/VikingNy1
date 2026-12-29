# Maszynka do pierogów – program

Program na Arduino Nano (2× TMC2209, 2× MG996R) do drukowanej maszynki do pierogów.
Piny, kalibracja i obsługa są opisane na początku pliku `firmware/maszynka_pierogi/maszynka_pierogi.ino`.

**Prototyp, sprawdzony tylko na komputerze.** Znane braki po kontroli bezpieczeństwa:
- zacięte serwo zostaje pod prądem, dopóki nie otworzysz osłony lub nie odłączysz zasilacza,
- silniki krokowe grzeją się przez cały czas włączenia,
- pokrywa leja nie ma wyłącznika, a bez niej i ślimaka palec sięga do noża i klapy.

Test na komputerze:

    cd firmware/test && g++ -std=c++17 -I. test.cpp -o /tmp/test && /tmp/test
