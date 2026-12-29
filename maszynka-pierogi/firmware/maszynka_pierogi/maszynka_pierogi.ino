/*
  Maszynka do pierogów z farszem - Arduino Nano + 2x TMC2209 + 2x MG996R

  Cykl: nóż otwiera -> ślimak podaje farsz -> nóż zamyka -> klapa skleja
        -> klapa wysypuje -> wypychacz wybija pieroga -> klapa wraca do ładowania.

  Obsługa:
    Po włączeniu zasilania   = próba osłon: lampka w START miga 1x (drzwiczki), 2x (lej)
                             albo 3x (pokrywa). Tę osłonę otwórz i zamknij, bo program
                             chce raz zobaczyć, że jej wyłącznik naprawdę się rozłącza.
    Lampka miga wolno      = potrzebne zerowanie. OPRÓŻNIJ FORMĘ i przytrzymaj START 3 s.
                             Klapa otwiera się do wyłącznika krańcowego i wraca.
    Lampka świeci          = gotowa. START = jeden pieróg. Czeka potem za drzwiczkami:
                             otwórz je i go wyjmij, inaczej następny START nic nie robi.
    START w trakcie ruchu  = stop. Następny START odwozi klapę do ładowania.
    Lampka miga szybko     = zły zasilacz: napięcie jest poza 10-14 V. Odłącz go.
    2 minuty bez użycia    = przed następnym pierogiem trzeba zerować.

  Silnik farszu dostaje prąd tylko na czas dozowania, a silnik klapy tylko na czas cyklu,
  żeby nie grzały plastiku. Przed założeniem ciasta klapę trzyma opór przekładni.

  Osłony: wyłączniki drzwiczek, leja i pokrywy, połączone szeregowo, fizycznie odcinają 12 V
  od obu płytek sterowników i od przetwornicy serw. Nano ma osobne zasilanie na VIN. Program tylko
  o tym wie i się zatrzymuje.

  Tryb serwisowy: Monitor portu szeregowego, 115200, "Nowa linia". Wpisz ? po pomoc.
*/
#include <Arduino.h>
#include <Servo.h>

// ---------------------------------------------------------------- PINY
// Nano w adapterze z zaciskami, każdy TMC2209 na osobnej płytce. Nie używaj nakładki
// CNC Shield: łączy VIN Nano z zasilaniem silników i może ominąć osłony.
const uint8_t PIN_KLAPA_KROK = 5, PIN_KLAPA_KIER = 2;   // płytka silnika klapy
const uint8_t PIN_FARSZ_KROK = 6, PIN_FARSZ_KIER = 3;   // płytka silnika farszu
const uint8_t PIN_EN_KLAPA   = 8, PIN_EN_FARSZ = 4;     // LOW = silnik włączony. Osobne przewody!
const uint8_t PIN_SERWO_WYP  = 9;
const uint8_t PIN_SERWO_NOZ  = 10;
const uint8_t PIN_START      = 11;                      // przycisk do GND
const uint8_t PIN_KRANCOWY   = 12;                      // wyłącznik przy krzywce do GND, zwarty przy wysypie
const uint8_t PIN_POT        = A0;
const uint8_t PIN_OSLONY     = A1;                      // 12 V za wszystkimi osłonami, przez dzielnik 10k/4,7k
const uint8_t PIN_ZA_DRZWI   = A2;                      // 12 V za wyłącznikiem drzwiczek, taki sam dzielnik
const uint8_t PIN_ZA_LEJEM   = A3;                      // 12 V za wyłącznikiem leja, taki sam dzielnik
const uint8_t PIN_LAMPKA     = 7;                       // lampka przycisku START 5 V, z wbudowanym rezystorem

// ---------------------------------------------------------- KALIBRACJA
const bool  KLAPA_ODWROC = false;   // true, jeśli klapa rusza w złą stronę
const bool  FARSZ_ODWROC = false;   // true, jeśli ślimak ciągnie farsz do góry

const float KROKI_OBR    = 200.0f * 8.0f;               // TMC2209 z MS1 i MS2 wyłączonymi = 1/8 kroku
const float PRZEKLADNIA  = (58.0f / 12.0f) * (40.0f / 14.0f);
const float KROKI_STOPIEN = KROKI_OBR * PRZEKLADNIA / 360.0f;

const float KLAPA_LADOWANIE = 0.0f;
const float KLAPA_WYSYP     = 60.0f;
const float KLAPA_ZAMKNIETA = -120.0f;  // mocniejsze sklejanie: -120.5, najwyżej -121
const float KLAPA_KRANCOWY  = 59.0f;    // przy tym kącie klika wyłącznik krzywki. Klapa za wysoko po zerowaniu: zwiększ, za nisko: zmniejsz
const float KRANCOWY_TOL    = 3.0f;     // większa różnica = zgubione kroki

const float V_KLAPA = 60.0f, V_DOCISK = 20.0f, V_ZERO = 20.0f;  // stopnie/s
const float A_KLAPA = 150.0f, A_POTRZAS = 400.0f;               // stopnie/s2
const float V_FARSZ = 0.75f, A_FARSZ = 2.0f;                    // obr/s, obr/s2
// Pokrętło FARSZ. Za mało: zwiększ FARSZ_MIN, pieróg pęka na największej porcji: zmniejsz FARSZ_MAX.
const float FARSZ_MIN = 1.6f, FARSZ_MAX = 4.5f;                 // obroty na skrajach pokrętła
const float FARSZ_COFNIJ = 0.25f;                               // przeciw kapaniu
const unsigned long CZAS_SKLEJANIA = 1500;                      // ms
const unsigned long BEZCZYNNOSC    = 120000;                    // ms, potem trzeba zerować
// 12 V po diodzie, przez dzielnik 10k/4,7k i przetwornik 0-5 V. 9 V i 15 V są odrzucane.
const int   ZASILANIE_MIN = 640, ZASILANIE_MAX = 890;           // około 10 V i 14 V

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

bool widzianeDrzwi = false, widzianyLej = false, widzianaPokrywa = false;  // osłona była otwarta od włączenia
unsigned long ostatniRuch = 0;

bool drzwiZamkniete() { return digitalRead(PIN_OSLONY) == HIGH; }          // cały łańcuch osłon
bool naKrancowym()   { return digitalRead(PIN_KRANCOWY) == LOW; }
bool startWcisniety() { return digitalRead(PIN_START) == LOW; }

bool trzebaStanac() {
  if (!startWcisniety()) startPuszczony = true;
  return !drzwiZamkniete() || (startPuszczony && startWcisniety());
}

void silnikKlapy(bool wl)  { digitalWrite(PIN_EN_KLAPA, wl ? LOW : HIGH); }
void silnikFarszu(bool wl) { digitalWrite(PIN_EN_FARSZ, wl ? LOW : HIGH); }

// Mierzone przy stojących silnikach. Zły zasilacz: lepiej nie ruszać wcale.
bool zasilanieDobre() {
  int u = analogRead(PIN_OSLONY);
  return u >= ZASILANIE_MIN && u <= ZASILANIE_MAX;
}

// Każdy wyłącznik ma się raz rozłączyć. Lej i pokrywę widać tylko przy zamkniętych poprzednich osłonach.
void obserwujOslony() {
  bool a = digitalRead(PIN_ZA_DRZWI) == HIGH, b = digitalRead(PIN_ZA_LEJEM) == HIGH, c = drzwiZamkniete();
  if (!a && !b && !c) widzianeDrzwi = true;
  if (a && !b && !c) widzianyLej = true;
  if (a && b && !c) widzianaPokrywa = true;
}
uint8_t brakujacaProba() {               // 0 = wszystkie sprawdzone, 1 drzwiczki, 2 lej, 3 pokrywa
  return !widzianeDrzwi ? 1 : !widzianyLej ? 2 : !widzianaPokrywa ? 3 : 0;
}

void lampka() {
  uint8_t ile = brakujacaProba();
  unsigned long t = millis();
  bool swieci = true;
  if (drzwiZamkniete() && !zasilanieDobre()) swieci = t % 200 < 100;
  else if (ile) { unsigned long f = t % 2000; swieci = f < ile * 400UL && f % 400 < 200; }
  else if (!wyzerowana) swieci = t % 1600 < 800;
  digitalWrite(PIN_LAMPKA, swieci ? HIGH : LOW);
}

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

bool klapaDo(float stopnie, float v, float a = A_KLAPA) {
  if (digitalRead(PIN_EN_KLAPA) == HIGH) { silnikKlapy(true); delay(20); }   // włącza się dopiero, gdy ma jechać
  return ruch(PIN_KLAPA_KROK, PIN_KLAPA_KIER, KLAPA_ODWROC, pozKlapa,
              lround(stopnie * KROKI_STOPIEN), v * KROKI_STOPIEN, a * KROKI_STOPIEN);
}

bool farszObroty(float obr) {
  silnikFarszu(true);
  delay(10);
  bool ok = ruch(PIN_FARSZ_KROK, PIN_FARSZ_KIER, FARSZ_ODWROC, pozFarsz,
                 pozFarsz + lround(obr * KROKI_OBR), V_FARSZ * KROKI_OBR, A_FARSZ * KROKI_OBR);
  silnikFarszu(false);
  return ok;
}

// Serwo jedzie powoli i pojedynczo, żeby nie przeciążyć przetwornicy 5 V.
// Po ruchu i po każdym przerwaniu serwo jest odłączane, więc zablokowane nie grzeje się dalej.
// Nóż i wypychacz trzyma wtedy opór przekładni serwa.
bool serwoDo(Servo &s, uint8_t pin, int &kat, int cel) {
  if (trzebaStanac()) return false;
  s.write(kat);
  s.attach(pin);
  bool ok = true;
  while (ok && kat != cel) {
    if (trzebaStanac()) { ok = false; break; }
    kat += (cel > kat) ? 1 : -1;
    s.write(kat);
    delay(8);
  }
  ok = ok && czekaj(250);                // czas na dojechanie, zanim zniknie sygnał
  s.detach();
  digitalWrite(pin, LOW);                // detach w środku impulsu zostawiłby stan wysoki
  return ok;
}
bool noz(bool otworz)       { return serwoDo(serwoNoz, PIN_SERWO_NOZ, katNoz, SERWO_SRODEK + (otworz ? NOZ_ZNAK * NOZ_KAT : 0)); }
bool wypychacz(bool wysun)  { return serwoDo(serwoWyp, PIN_SERWO_WYP, katWyp, SERWO_SRODEK + (wysun ? WYP_ZNAK * WYP_KAT : 0)); }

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

// Dwa krótkie szarpnięcia klapą, bo lepki pieróg potrafi na niej zostać.
bool potrzasnij() {
  for (uint8_t i = 0; i < 2; i++)
    if (!klapaDo(KLAPA_WYSYP - 15.0f, V_KLAPA, A_POTRZAS) || !klapaDo(KLAPA_WYSYP, V_KLAPA, A_POTRZAS)) return false;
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
      && potrzasnij()
      && czekaj(400)
      && klapaDo(KLAPA_LADOWANIE, V_KLAPA);
}

void wykonaj(bool (*program)()) {
  if (!drzwiZamkniete()) { Serial.println(F("Zamknij drzwiczki, lej i pokrywe")); return; }
  if (brakujacaProba()) {
    Serial.print(F("Proba oslon, otworz i zamknij: "));
    Serial.println(brakujacaProba() == 1 ? F("drzwiczki") : brakujacaProba() == 2 ? F("lej") : F("pokrywe"));
    return;
  }
  if (!zasilanieDobre()) { Serial.println(F("BLAD: zly zasilacz, potrzebne 12 V")); return; }
  startPuszczony = !startWcisniety();
  delay(150);                            // sterownik wstaje po powrocie 12 V
  bool ok = program();
  przerwana = !ok;
  silnikFarszu(false);
  silnikKlapy(false);                    // stojący silnik nie ma grzać obudowy
  ostatniRuch = millis();
  Serial.println(ok ? F("Gotowe") : F("PRZERWANO"));
}

void przyciskStart(bool dlugo) {
  if (dlugo) {
    wykonaj(zeruj);
  } else if (!wyzerowana) {
    Serial.println(F("Oproznij forme i przytrzymaj START 3 s"));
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
        Serial.print(F(", proba oslon ")); Serial.print(brakujacaProba() ? F("NIE") : F("tak"));
        Serial.print(F(", zasilanie ")); Serial.print(zasilanieDobre() ? F("dobre") : F("ZLE"));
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

// Po dłuższej przerwie klapa mogła się ruszyć bez prądu, więc trzeba zerować.
void pilnujBezczynnosci() {
  if (!drzwiZamkniete()) ostatniRuch = millis();                       // osłony i tak odcięły silniki
  if (!wyzerowana || millis() - ostatniRuch < BEZCZYNNOSC) return;
  wyzerowana = false;
  Serial.println(F("Dluga przerwa. Oproznij forme i przytrzymaj START 3 s"));
}

void setup() {
  silnikKlapy(false); silnikFarszu(false);
  pinMode(PIN_EN_KLAPA, OUTPUT); pinMode(PIN_EN_FARSZ, OUTPUT);
  pinMode(PIN_KLAPA_KROK, OUTPUT); pinMode(PIN_KLAPA_KIER, OUTPUT);
  pinMode(PIN_FARSZ_KROK, OUTPUT); pinMode(PIN_FARSZ_KIER, OUTPUT);
  pinMode(PIN_START, INPUT_PULLUP);
  pinMode(PIN_KRANCOWY, INPUT_PULLUP);
  pinMode(PIN_OSLONY, INPUT); pinMode(PIN_ZA_DRZWI, INPUT); pinMode(PIN_ZA_LEJEM, INPUT);
  pinMode(PIN_LAMPKA, OUTPUT);
  pinMode(PIN_SERWO_NOZ, OUTPUT); pinMode(PIN_SERWO_WYP, OUTPUT);     // bez impulsów serwo nie pracuje
  Serial.begin(115200);
  Serial.println(F("Maszynka do pierogow. Sprawdz oslony, oproznij forme, przytrzymaj START 3 s. ? = pomoc"));
}

void loop() {
  serwis();
  obserwujOslony();
  pilnujBezczynnosci();
  lampka();
  if (digitalRead(PIN_ZA_DRZWI) == LOW) formaPelna = false;             // tylko drzwiczki, nie pokrywa
  if (!startWcisniety()) return;
  delay(30);
  if (!startWcisniety()) return;
  unsigned long t0 = millis();
  while (startWcisniety() && millis() - t0 < 3000) delay(5);
  przyciskStart(startWcisniety());
  while (startWcisniety()) delay(5);     // przytrzymanie nie uruchamia kolejnego cyklu
  delay(30);
}
