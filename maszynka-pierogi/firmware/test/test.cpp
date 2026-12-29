// Test programu na komputerze: model klapy z twardym oporem, drzwiczek i serw.
#include "../maszynka_pierogi/maszynka_pierogi.ino"
S Serial; unsigned long us=0; int pin[32]; double klapa=0; double slimak=0; int bledy=0; double kmin=99,kmax=-99; double vmaxK=0; unsigned long ostK=0;
bool zatarcie=false,kranc=true; bool drzwi=true,btn=false; long stopPoKrokach=-1, otworzPoKrokach=-1; long kroki=0; double dokladny=0;
void chk(bool ok,const char*m){ printf("%s %s\n",ok?"OK  ":"BLAD",m); if(!ok)bledy++; }
#define MUSI(c,m) do{ if(!(c)){printf("BLAD w trakcie: %s (klapa %.1f)\n",m,klapa);bledy++;} }while(0)
void pinMode(uint8_t p,int m){ if(m==INPUT_PULLUP)pin[p]=1; }
void digitalWrite(uint8_t p,int v){
  if(v&&!pin[p]&&(p==PIN_KLAPA_KROK||p==PIN_FARSZ_KROK)){
    kroki++; MUSI(drzwi,"krok przy otwartych drzwiczkach"); MUSI(pin[PIN_EN]==0,"krok przy wylaczonych sterownikach");
    int d=pin[p==PIN_KLAPA_KROK?PIN_KLAPA_KIER:PIN_FARSZ_KIER]?1:-1;
    if(p==PIN_KLAPA_KROK){ klapa+=d/KROKI_STOPIEN; if(klapa<-121.3)klapa=-121.3; if(zatarcie&&klapa<-100)klapa=-100;
      kmin=std::min(kmin,klapa);kmax=std::max(kmax,klapa);
      MUSI(serwoWyp.a==SERWO_SRODEK,"klapa rusza przy wysunietym wypychaczu"); MUSI(serwoNoz.a==SERWO_SRODEK,"klapa rusza przy otwartym nozu");
      if(us>ostK){double v=1e6/(us-ostK)/KROKI_STOPIEN; if(v>vmaxK)vmaxK=v;} ostK=us;
    } else { slimak+=d/KROKI_OBR; MUSI(serwoNoz.a!=SERWO_SRODEK||!wyzerowana,"slimak przy zamknietym nozu"); }
    if(kroki==otworzPoKrokach)drzwi=false; if(kroki==stopPoKrokach)btn=true;
  }
  pin[p]=v; }
int digitalRead(uint8_t p){ us+=4; if(p==PIN_START)return btn?0:1; if(p==PIN_DRZWI)return drzwi; if(p==PIN_KRANCOWY)return (kranc&&klapa>=59)?0:1; return pin[p]; }
int analogRead(uint8_t){return 512;}
unsigned long micros(){us+=4;return us;} unsigned long millis(){us+=4;return us/1000;}
void delay(unsigned long m){us+=m*1000;} void delayMicroseconds(unsigned u){us+=u;}
void Servo::write(int x){ if(pin==PIN_SERWO_WYP&&x!=SERWO_SRODEK)MUSI(klapa>55||!wyzerowana,"wypychacz przy zamknietej formie"); MUSI(drzwi,"serwo przy otwartych drzwiczkach"); a=x; }
void wyjmij(){ drzwi=false; loop(); drzwi=true; }
int main(){
  setup(); chk(pin[PIN_EN]==1,"po starcie silniki wylaczone");
  drzwi=false; przyciskStart(false); chk(kroki==0,"otwarte drzwiczki blokuja start"); drzwi=true;
  for(double s:{-110.,2.5,40.,60.}){klapa=s; wyzerowana=false; przyciskStart(false); chk(wyzerowana&&std::fabs(klapa)<0.6,"zerowanie z dowolnej pozycji");}
  slimak=0;kmin=99;kmax=-99;vmaxK=0; unsigned long t=us; przyciskStart(false); printf("cykl %.1f s\n",(us-t)/1e6);
  chk(std::fabs(kmin+120)<0.6&&std::fabs(kmax-60)<0.6,"klapa -120..60 st."); chk(std::fabs(klapa)<0.6,"klapa wraca do ladowania");
  chk(std::fabs(slimak-(porcja()-FARSZ_COFNIJ))<0.01,"porcja zgodna z pokretlem");
  {long k0=kroki; przyciskStart(false); chk(kroki==k0,"bez otwarcia drzwiczek nie robi kolejnego");}
  for(int i=0;i<200;i++){wyjmij();long k0=kroki;przyciskStart(false);if(kroki==k0){printf("BLAD brak cyklu\n");bledy++;}} chk(std::fabs(klapa)<0.6,"200 pierogow bez dryfu");
  wyjmij(); otworzPoKrokach=kroki+9000; przyciskStart(false); long k=kroki; chk(!drzwi&&przerwana&&pin[PIN_EN]==1&&k==otworzPoKrokach,"otwarcie drzwiczek zatrzymuje w 1 krok");
  przyciskStart(false); chk(kroki==k,"dalej stoi przy otwartych"); drzwi=true; przyciskStart(false); chk(std::fabs(klapa)<0.6&&!przerwana,"potem wraca do ladowania");
  wyjmij(); stopPoKrokach=kroki+9000; przyciskStart(false); chk(przerwana&&kroki==stopPoKrokach,"START w ruchu zatrzymuje"); btn=false; przyciskStart(false); chk(std::fabs(klapa)<0.6,"powrot po stopie");
  Serial.in="s\nk5\n?\n"; serwis(); chk(std::fabs(klapa-5)<0.6,"serwis k5");
  klapa=0;wyzerowana=false;przyciskStart(false); wyjmij(); zatarcie=true; przyciskStart(false); zatarcie=false; chk(!wyzerowana&&pin[PIN_EN]==1,"zaciecie wykryte przy wysypie"); chk(klapa<61,"klapa nie przejezdza za krancowy po zacieciu");
  przyciskStart(false); chk(wyzerowana&&std::fabs(klapa)<0.6,"nastepny START zeruje");
  kranc=false; wyzerowana=false; przyciskStart(false); chk(!wyzerowana,"odlaczony wylacznik krancowy: blad");
  printf("bledy: %d\n",bledy); return bledy; }
