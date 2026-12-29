/*
  Maszynka do pierogów z farszem - Arduino Nano + 2x TMC2209 + 2x MG996R

  Cykl: nóż otwiera -> ślimak podaje farsz -> nóż zamyka -> klapa skleja
        -> klapa wysypuje -> wypychacz wybija pieroga -> klapa wraca do ładowania.

  Obsługa:
    1. START po włączeniu  = zerowanie: klapa powoli otwiera się do wyłącznika
                             krańcowego i wraca do ładowania. Forma ma być pusta.
    Kolejny START          = jeden pieróg. Czeka potem za drzwiczkami: otwórz je i go wyjmij.
                             Bez otwarcia drzwiczek następny START nic nie robi.
    START w trakcie ruchu  = stop. Następny START odwozi klapę do ładowania.
    START trzymany 3 s     = ponowne zerowanie (forma musi być pusta!).

  Osłony: wyłączniki drzwiczek i leja, połączone szeregowo, fizycznie odcinają 12 V
  od obu płytek sterowników i od przetwornicy serw. Nano ma osobne zasilanie na VIN. Program tylko o tym wie i się zatrzymuje.

  Tryb serwisowy: Monitor portu szeregowego, 115200, "Nowa linia". Wpisz ? po pomoc.
*/
#include <Arduino.h>
#include <Servo.h>

// ---------------------------------------------------------------- PINY
// Nano w adapterze z zaciskami, każdy TMC2209 na osobnej płytce. Nie używaj nakładki
// CNC Shield: łączy VIN Nano z zasilaniem silników i może ominąć osłony.
const uint8_t PIN_KLAPA_KROK = 5, PIN_KLAPA_KIER = 2;   // płytka silnika klapy
const uint8_t PIN_FARSZ_KROK = 6, PIN_FARSZ_KIER = 3;   // płytka silnika farszu
const uint8_t PIN_EN         = 8;                       // LOW = silniki włączone
const uint8_t PIN_SERWO_WYP  = 9;
const uint8_t PIN_SERWO_NOZ  = 10;
const uint8_t PIN_START      = 11;                      // przycisk do GND
const uint8_t PIN_KRANCOWY   = 12;                      // wyłącznik przy krzywce do GND, zwarty przy wysypie
const uint8_t PIN_POT        = A0;
const uint8_t PIN_DRZWI      = A1;                      // 12 V za wyłącznikami osłon, przez dzielnik 10k/4,7k

// ---------------------------------------------------------- KALIBRACJA
const bool  KLAPA_ODWROC = false;   // true, jeśli klapa rusza w złą stronę
const bool  FARSZ_ODWROC = false;   // true, jeśli ślimak ciągnie farsz do góry

const float KROKI_OBR    = 200.0f * 8.0f;               // TMC2209 z MS1 i MS2 wyłączonymi = 1/8 kroku
const float PRZEKLADNIA  = (56.0f / 14.0f) * (40.0f / 14.0f);
const float KROKI_STOPIEN = KROKI_OBR * PRZEKLADNIA / 360.0f;

const float KLAPA_LADOWANIE = 0.0f;
const float KLAPA_WYSYP     = 60.0f;
const float KLAPA_ZAMKNIETA = -120.0f;  // mocniejsze sklejanie: -120.5, najwyżej -121
const float KLAPA_KRANCOWY  = 59.0f;    // przy tym kącie klika wyłącznik krzywki. Klapa za wysoko po zerowaniu: zwiększ, za nisko: zmniejsz
const float KRANCOWY_TOL    = 3.0f;     // większa różnica = zgubione kroki

const float V_KLAPA = 60.0f, V_DOCISK = 20.0f, V_ZERO = 20.0f;  // stopnie/s
const float A_KLAPA = 150.0f;                                   // stopnie/s2
const float V_FARSZ = 0.75f, A_FARSZ = 2.0f;                    // obr/s, obr/s2
const float FARSZ_MIN = 1.5f, FARSZ_MAX = 5.0f;                 // obroty na skrajach pokrętła
const float FARSZ_COFNIJ = 0.25f;                               // przeciw kapaniu
const unsigned long CZAS_SKLEJANIA = 1500;                      // ms

const int  SERWO_SRODEK = 90;       // przy tym kącie zakładasz ramiona
const int  NOZ_KAT = 24;            // ile stopni otwiera nóż
const int  WYP_KAT = 30;            // ile stopni wychyla się wypychacz
const int8_t NOZ_ZNAK = 1;          // -1, jeśli nóż idzie w złą stronę
const int8_t WYP_ZNAK = 1;          // -1, jeśli wypychacz idzie w złą stronę

// --------------------------------------------------------------- STAN
Servo serwoNoz, serwoWyp;
long  pozKlapa = 0, pozFarsz = 0;       // mikrokroki
int   katNoz = SERWO_SRODEK, katWyp = SERWO_SRODEK;
bool  wyzerowana = false;
bool  przerwana  = false;
bool  formaPelna = false;               // pieróg za drzwiczkami, znika po otwarciu osłon
bool  pilnujKrancowego = false;         // przerywa ruch, gdy wyłącznik kliknie za wcześnie
bool  startPuszczony = true;            // START musi być puszczony, zanim znów zadziała jako stop

bool drzwiZamkniete() { return digitalRead(PIN_DRZWI) == HIGH; }
bool naKrancowym()   { return digitalRead(PIN_KRANCOWY) == LOW; }
bool startWcisniety() { return digitalRead(PIN_START) == LOW; }

bool trzebaStanac() {
  if (!startWcisniety()) startPuszczony = true;
  return !drzwiZamkniete() || (startPuszczony && startWcisniety());
}

void silniki(bool wl) { digitalWrite(PIN_EN, wl ? LOW : HIGH); }

// Czeka, ale przerywa po otwarciu drzwiczek albo wciśnięciu START.
bool czekaj(unsigned long ms) {
  unsigned long t0 = millis();
  while (millis() - t0 < ms) {
    if (trzebaStanac()) return false;
    delay(1);
  }
  return true;
}

// Ruch trapezowy o n mikrokroków. Zwraca false, jeśli został przerwany.
bool ruch(uint8_t pinKrok, uint8_t pinKier, bool odwroc, long &poz, long cel, float vmax, float acc) {
  long n = cel - poz;
  if (n == 0) return true;
  bool plus = n > 0;
  long ile = plus ? n : -n;
  digitalWrite(pinKier, (plus != odwroc) ? HIGH : LOW);
  delayMicroseconds(5);
  unsigned long nastepny = micros();
  for (long i = 0; i < ile; i++) {
    if (trzebaStanac() || (pilnujKrancowego && naKrancowym())) return false;
    long doBrzegu = min(i, ile - 1 - i) + 1;
    float v = sqrt(2.0f * acc * doBrzegu);
    if (v > vmax) v = vmax;
    digitalWrite(pinKrok, HIGH);
    delayMicroseconds(3);
    digitalWrite(pinKrok, LOW);
    poz += plus ? 1 : -1;
    nastepny += (unsigned long)(1000000.0f / v);
    while ((long)(micros() - nastepny) < 0) {}
  }
  return true;
}

bool klapaDo(float stopnie, float v) {
  return ruch(PIN_KLAPA_KROK, PIN_KLAPA_KIER, KLAPA_ODWROC, pozKlapa,
              lround(stopnie * KROKI_STOPIEN), v * KROKI_STOPIEN, A_KLAPA * KROKI_STOPIEN);
}

bool farszObroty(float obr) {
  return ruch(PIN_FARSZ_KROK, PIN_FARSZ_KIER, FARSZ_ODWROC, pozFarsz,
              pozFarsz + lround(obr * KROKI_OBR), V_FARSZ * KROKI_OBR, A_FARSZ * KROKI_OBR);
}

// Serwo jedzie powoli i pojedynczo, żeby nie przeciążyć przetwornicy 5 V.
bool serwoDo(Servo &s, int &kat, int cel) {
  while (kat != cel) {
    if (trzebaStanac()) return false;
    kat += (cel > kat) ? 1 : -1;
    s.write(kat);
    delay(8);
  }
  return czekaj(120);
}
bool noz(bool otworz)       { return serwoDo(serwoNoz, katNoz, SERWO_SRODEK + (otworz ? NOZ_ZNAK * NOZ_KAT : 0)); }
bool wypychacz(bool wysun)  { return serwoDo(serwoWyp, katWyp, SERWO_SRODEK + (wysun ? WYP_ZNAK * WYP_KAT : 0)); }

float porcja() {
  return FARSZ_MIN + (FARSZ_MAX - FARSZ_MIN) * analogRead(PIN_POT) / 1023.0f;
}

// ------------------------------------------------------------- PROGRAM
// Najpierw chowa wypychacz, bo klapa mogłaby w niego uderzyć.
bool doLadowania() {
  return noz(false) && wypychacz(false) && klapaDo(KLAPA_LADOWANIE, V_DOCISK);
}

// Jedzie w górę do kliknięcia wyłącznika krzywki. false = przerwane albo nie znaleziono.
bool szukajKrancowego(float zakres, float v) {
  float cel = pozKlapa / KROKI_STOPIEN + zakres;
  while (!naKrancowym()) {
    float teraz = pozKlapa / KROKI_STOPIEN;
    if (teraz >= cel) { Serial.println(F("BLAD: brak wylacznika krancowego")); return false; }
    // Krótkie odcinki, każdy z własnym rozpędem, więc klapa staje do 0,5 st. za kliknięciem.
    if (!klapaDo(teraz + 0.5f, v)) return false;
  }
  return true;
}

bool zeruj() {
  Serial.println(F("Zerowanie: forma musi byc pusta"));
  wyzerowana = false;
  if (!noz(false) || !wypychacz(false)) return false;
  pozKlapa = 0;
  for (uint8_t i = 1; i <= 10 && naKrancowym(); i++)                 // zjedź z wyłącznika
    if (!klapaDo(-5.0f * i, V_ZERO)) return false;
  if (!klapaDo(pozKlapa / KROKI_STOPIEN - 3.0f, V_ZERO)) return false;
  if (naKrancowym()) { Serial.println(F("BLAD: wylacznik krancowy stale zwarty")); return false; }
  if (!szukajKrancowego(200.0f, V_ZERO)) return false;
  if (!klapaDo(pozKlapa / KROKI_STOPIEN - 5.0f, V_ZERO)) return false;
  if (!szukajKrancowego(8.0f, 3.0f)) return false;                   // drugi raz, wolno
  pozKlapa = lround(KLAPA_KRANCOWY * KROKI_STOPIEN);
  if (!klapaDo(KLAPA_LADOWANIE, V_KLAPA)) return false;
  wyzerowana = true;
  return true;
}

// Przy każdym wysypie sprawdza, czy silnik nie zgubił kroków.
bool wysyp() {
  pilnujKrancowego = true;
  bool ok = klapaDo(KLAPA_KRANCOWY - KRANCOWY_TOL, V_KLAPA);
  pilnujKrancowego = false;
  bool zaWczesnie = naKrancowym();
  if (!ok && !zaWczesnie) return false;
  if (ok && !klapaDo(KLAPA_WYSYP, V_DOCISK)) return false;
  if (zaWczesnie || !naKrancowym()) {
    Serial.println(F("BLAD: klapa zgubila kroki, potrzebne zerowanie"));
    wyzerowana = false;
    return false;
  }
  return true;
}

bool pierog() {
  float obr = porcja();
  formaPelna = true;                     // farsz lub pieróg jest w środku, także po przerwaniu
  Serial.print(F("Pierog, obroty slimaka: ")); Serial.println(obr);
  return noz(true)
      && farszObroty(obr)
      && farszObroty(-FARSZ_COFNIJ)
      && noz(false)
      && klapaDo(KLAPA_ZAMKNIETA + 15.0f, V_KLAPA)
      && klapaDo(KLAPA_ZAMKNIETA, V_DOCISK)
      && czekaj(CZAS_SKLEJANIA)
      && wysyp()
      && wypychacz(true)
      && wypychacz(false)
      && czekaj(400)
      && klapaDo(KLAPA_LADOWANIE, V_KLAPA);
}

void wykonaj(bool (*program)()) {
  if (!drzwiZamkniete()) { Serial.println(F("Zamknij drzwiczki i zablokuj lej")); return; }
  startPuszczony = !startWcisniety();
  silniki(true);
  delay(150);                            // sterownik wstaje po powrocie 12 V
  bool ok = program();
  przerwana = !ok;
  if (!ok) silniki(false);
  Serial.println(ok ? F("Gotowe") : F("PRZERWANO"));
}

void przyciskStart(bool dlugo) {
  if (dlugo || !wyzerowana) {
    wykonaj(zeruj);
  } else if (przerwana) {
    wykonaj(doLadowania);
  } else if (formaPelna) {
    Serial.println(F("Otworz drzwiczki, wyjmij pieroga i wloz ciasto"));
  } else {
    wykonaj(pierog);
  }
}

// ------------------------------------------------------ TRYB SERWISOWY
float argument = 0;
bool sKlapa() { return klapaDo(pozKlapa / KROKI_STOPIEN + argument, V_DOCISK); }
bool sFarsz() { return farszObroty(argument); }
bool sNoz()   { return noz(argument != 0); }
bool sWyp()   { return wypychacz(argument != 0); }

void serwis() {
  static char buf[16];
  static uint8_t n = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n') { if (n < sizeof(buf) - 1) buf[n++] = c; continue; }
    buf[n] = 0;
    bool pusty = (n == 0);
    n = 0;
    if (pusty) continue;
    argument = atof(buf + 1);
    switch (buf[0]) {
      case 'k': argument = constrain(argument, -10.0f, 10.0f); wykonaj(sKlapa); break;
      case 'f': argument = constrain(argument, -5.0f, 5.0f);   wykonaj(sFarsz); break;
      case 'n': wykonaj(sNoz); break;
      case 'w': wykonaj(sWyp); break;
      case 'z': wykonaj(zeruj); break;
      case 's':
        Serial.print(F("oslony "));  Serial.print(drzwiZamkniete() ? F("zamkniete") : F("OTWARTE"));
        Serial.print(F(", krancowy ")); Serial.print(naKrancowym() ? F("zwarty") : F("rozwarty"));
        Serial.print(F(", START "));    Serial.print(startWcisniety() ? F("wcisniety") : F("puszczony"));
        Serial.print(F(", porcja "));   Serial.print(porcja());
        Serial.print(F(" obr, klapa ")); Serial.print(pozKlapa / KROKI_STOPIEN);
        Serial.println(wyzerowana ? F(" st.") : F(" st. (niewyzerowana)"));
        break;
      default:
        Serial.println(F("s stan | k5 klapa o +5 st. (maks. 10) | f1 slimak 1 obrot | n1/n0 noz | w1/w0 wypychacz | z zerowanie"));
    }
  }
}

void setup() {
  digitalWrite(PIN_EN, HIGH);
  pinMode(PIN_EN, OUTPUT);
  pinMode(PIN_KLAPA_KROK, OUTPUT); pinMode(PIN_KLAPA_KIER, OUTPUT);
  pinMode(PIN_FARSZ_KROK, OUTPUT); pinMode(PIN_FARSZ_KIER, OUTPUT);
  pinMode(PIN_START, INPUT_PULLUP);
  pinMode(PIN_KRANCOWY, INPUT_PULLUP);
  pinMode(PIN_DRZWI, INPUT);
  serwoNoz.write(SERWO_SRODEK); serwoNoz.attach(PIN_SERWO_NOZ);
  serwoWyp.write(SERWO_SRODEK); serwoWyp.attach(PIN_SERWO_WYP);
  Serial.begin(115200);
  Serial.println(F("Maszynka do pierogow. Forma pusta, START = zerowanie. ? = pomoc"));
}

void loop() {
  serwis();
  if (!drzwiZamkniete()) formaPelna = false;
  // Klapa ma być trzymana między pierogami, a po otwarciu drzwiczek 12 V i tak znika.
  if (!startWcisniety()) return;
  delay(30);
  if (!startWcisniety()) return;
  unsigned long t0 = millis();
  while (startWcisniety() && millis() - t0 < 3000) delay(5);
  przyciskStart(startWcisniety());
  while (startWcisniety()) delay(5);     // przytrzymanie nie uruchamia kolejnego cyklu
  delay(30);
}
