# Maszynka do pierogów – program

Program na Arduino Nano (2× TMC2209, 2× MG996R) do drukowanej maszynki do pierogów.
Piny, kalibracja i obsługa są opisane na początku pliku `firmware/maszynka_pierogi/maszynka_pierogi.ino`.

**Prototyp, sprawdzony tylko na komputerze.** Sprzęt: silniki NEMA 17 40 mm, serwa MG996R (SG90 są za słabe).
Silnik farszu radzi sobie z miękkim farszem. Na gęstym lub zimnym może stanąć.

Przed drukiem maszynki wydrukuj `probka_pasowan.3mf`, żeby sprawdzić luzy.

Test na komputerze:

    cd firmware/test && g++ -std=c++17 -I. test.cpp -o /tmp/test && /tmp/test
