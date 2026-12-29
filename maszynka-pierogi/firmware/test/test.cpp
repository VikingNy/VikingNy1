// Test programu na komputerze: model klapy z twardym oporem, drzwiczek i serw.
#include "../maszynka_pierogi/maszynka_pierogi.ino"
S Serial; unsigned long us=0; int pin[32]; double klapa=0; double slimak=0; int bledy=0; double kmin=99,kmax=-99; double vmaxK=0; unsigned long ostK=0;
bool zatarcie=false,kranc=true; bool drzwi=true,lej=true,pokrywa=true,btn=false; unsigned long najdluzejSerwo=0; int zlepiony=0; long stopPoKrokach=-1, otworzPoKrokach=-1; long kroki=0; double dokladny=0; unsigned long odEn[2]={0,0},sumaEn[2]={0,0}; int napiecie=759;
void chk(bool ok,const char*m){ printf("%s %s\n",ok?"OK  ":"BLAD",m); if(!ok)bledy++; }
#define STOP (pin[PIN_EN_KLAPA]==1&&pin[PIN_EN_FARSZ]==1)
#define MUSI(c,m) do{ if(!(c)){printf("BLAD w trakcie: %s (klapa %.1f)\n",m,klapa);bledy++;} }while(0)
void pinMode(uint8_t p,int m){ if(m==INPUT_PULLUP)pin[p]=1; }
void digitalWrite(uint8_t p,int v){
  if(v&&!pin[p]&&(p==PIN_KLAPA_KROK||p==PIN_FARSZ_KROK)){
    kroki++; MUSI(drzwi&&lej&&pokrywa,"krok przy otwartej oslonie"); MUSI(!serwoNoz.wl&&!serwoWyp.wl,"serwo pod pradem w czasie ruchu silnika"); MUSI(pin[p==PIN_KLAPA_KROK?PIN_EN_KLAPA:PIN_EN_FARSZ]==0,"krok przy wylaczonym sterowniku"); MUSI(p!=PIN_KLAPA_KROK||pin[PIN_EN_FARSZ]==1,"silnik farszu grzeje sie bez potrzeby");
    int d=pin[p==PIN_KLAPA_KROK?PIN_KLAPA_KIER:PIN_FARSZ_KIER]?1:-1;
    if(p==PIN_KLAPA_KROK){ klapa+=d/KROKI_STOPIEN; if(klapa<-121.3)klapa=-121.3; if(zatarcie&&klapa<-100)klapa=-100;
      kmin=std::min(kmin,klapa);kmax=std::max(kmax,klapa);
      MUSI(serwoWyp.a==SERWO_SRODEK,"klapa rusza przy wysunietym wypychaczu"); MUSI(serwoNoz.a==SERWO_SRODEK,"klapa rusza przy otwartym nozu");
      if(us>ostK){double v=1e6/(us-ostK)/KROKI_STOPIEN; if(v>vmaxK)vmaxK=v;} ostK=us;
    } else { slimak+=d/KROKI_OBR; MUSI(serwoNoz.a!=SERWO_SRODEK||!wyzerowana,"slimak przy zamknietym nozu"); }
    if(kroki==otworzPoKrokach)drzwi=false; if(kroki==stopPoKrokach)btn=true;
  }
  if(p==PIN_EN_KLAPA||p==PIN_EN_FARSZ){int k=p==PIN_EN_FARSZ; if(!v&&pin[p])odEn[k]=us; if(v&&!pin[p])sumaEn[k]+=us-odEn[k];}
  pin[p]=v; }
int digitalRead(uint8_t p){ us+=4; if(p==PIN_START)return btn?0:1; if(p==PIN_ZA_DRZWI)return drzwi||zlepiony==1; if(p==PIN_ZA_LEJEM)return (drzwi||zlepiony==1)&&(lej||zlepiony==2); if(p==PIN_OSLONY)return (drzwi||zlepiony==1)&&(lej||zlepiony==2)&&(pokrywa||zlepiony==3); if(p==PIN_KRANCOWY)return (kranc&&klapa>=59)?0:1; return pin[p]; }
int pokretlo=512;
int analogRead(uint8_t p){return p==PIN_OSLONY?(drzwi&&lej&&pokrywa?napiecie:0):p==PIN_POT?pokretlo:0;}
unsigned long micros(){us+=4;return us;} unsigned long millis(){us+=4;return us/1000;}
void delay(unsigned long m){us+=m*1000;} void delayMicroseconds(unsigned u){us+=u;}
void Servo::write(int x){ if(pin==PIN_SERWO_WYP&&x!=SERWO_SRODEK)MUSI(klapa>55||!wyzerowana,"wypychacz przy zamknietej formie"); MUSI(drzwi,"serwo przy otwartych drzwiczkach"); a=x; }
void Servo::attach(int p){ MUSI(!wl,"podwojne attach"); pin=p; wl=true; od=us; }
void Servo::detach(){ wl=false; najdluzejSerwo=std::max(najdluzejSerwo,us-od); }
void wyjmij(){ drzwi=false; loop(); drzwi=true; loop(); }
void proba(){ drzwi=false;loop();drzwi=true;loop(); lej=false;loop();lej=true;loop(); pokrywa=false;loop();pokrywa=true;loop(); }
int main(){
  setup(); chk(STOP&&!serwoNoz.wl&&!serwoWyp.wl,"po starcie silniki i serwa wylaczone");
  loop(); przyciskStart(true); chk(kroki==0&&brakujacaProba()==1,"bez proby oslon START nic nie robi");
  zlepiony=2; proba(); przyciskStart(true); chk(kroki==0&&brakujacaProba()==2,"zlepiony wylacznik leja blokuje start");
  widzianeDrzwi=widzianyLej=widzianaPokrywa=false; zlepiony=3; proba(); przyciskStart(true); chk(kroki==0&&brakujacaProba()==3,"zlepiony wylacznik pokrywy blokuje start");
  widzianeDrzwi=widzianyLej=widzianaPokrywa=false; zlepiony=1; proba(); przyciskStart(true); chk(kroki==0&&brakujacaProba()==1,"zlepiony wylacznik drzwiczek blokuje start");
  widzianeDrzwi=widzianyLej=widzianaPokrywa=false; zlepiony=0; proba(); chk(brakujacaProba()==0,"proba trzech oslon zaliczona");
  przyciskStart(false); chk(kroki==0,"krotki START bez zerowania nie rusza klapy");
  pokrywa=false; przyciskStart(true); chk(kroki==0,"otwarta pokrywa blokuje start"); pokrywa=true;
  drzwi=false; przyciskStart(true); chk(kroki==0,"otwarte drzwiczki blokuja start"); drzwi=true;
  for(double s:{-110.,2.5,40.,60.}){klapa=s; wyzerowana=false; przyciskStart(true); chk(wyzerowana&&std::fabs(klapa)<0.6,"zerowanie z dowolnej pozycji");}
  slimak=0;kmin=99;kmax=-99;vmaxK=0; sumaEn[0]=sumaEn[1]=0; unsigned long t=us; przyciskStart(false); printf("cykl %.1f s, klapa pod pradem %.1f s, farsz %.1f s\n",(us-t)/1e6,sumaEn[0]/1e6,sumaEn[1]/1e6); chk(sumaEn[0]/1e6<13&&sumaEn[1]/1e6<7,"krotki czas pod pradem"); chk(STOP,"po cyklu oba silniki bez pradu");
  chk(std::fabs(kmin+120)<0.6&&std::fabs(kmax-60)<0.6,"klapa -120..60 st."); chk(std::fabs(klapa)<0.6,"klapa wraca do ladowania");
  chk(std::fabs(slimak-(porcja()-FARSZ_COFNIJ))<0.01,"porcja zgodna z pokretlem");
  for(int w:{0,512,1023}){ pokretlo=w; wyjmij(); slimak=0; przyciskStart(false); double ma=w==0?1.35:w==512?2.80:4.25; chk(std::fabs(slimak-ma)<0.02,"pokretlo zmienia porcje"); printf("     pokretlo %d: slimak netto %.2f obr\n",w,slimak); } pokretlo=512;
  {long k0=kroki; przyciskStart(false); chk(kroki==k0,"bez otwarcia drzwiczek nie robi kolejnego");}
  for(int i=0;i<200;i++){wyjmij();long k0=kroki;przyciskStart(false);if(kroki==k0){printf("BLAD brak cyklu\n");bledy++;}} chk(std::fabs(klapa)<0.6,"200 pierogow bez dryfu");
  wyjmij(); otworzPoKrokach=kroki+9000; przyciskStart(false); long k=kroki; chk(!drzwi&&przerwana&&STOP&&k==otworzPoKrokach,"otwarcie drzwiczek zatrzymuje w 1 krok");
  przyciskStart(false); chk(kroki==k,"dalej stoi przy otwartych"); drzwi=true; przyciskStart(false); chk(std::fabs(klapa)<0.6&&!przerwana,"potem wraca do ladowania");
  wyjmij(); stopPoKrokach=kroki+9000; przyciskStart(false); chk(przerwana&&kroki==stopPoKrokach,"START w ruchu zatrzymuje"); btn=false; przyciskStart(false); chk(std::fabs(klapa)<0.6,"powrot po stopie");
  Serial.in="s\nk5\n?\n"; serwis(); chk(std::fabs(klapa-5)<0.6,"serwis k5");
  klapa=0;wyzerowana=false;przyciskStart(true); wyjmij(); zatarcie=true; przyciskStart(false); zatarcie=false; chk(!wyzerowana&&STOP,"zaciecie wykryte przy wysypie"); chk(klapa<61,"klapa nie przejezdza za krancowy po zacieciu");
  przyciskStart(true); chk(wyzerowana&&std::fabs(klapa)<0.6,"START 3 s zeruje");
  wyjmij(); for(int n:{563,955,1023}){napiecie=n; long k0=kroki; przyciskStart(false); chk(kroki==k0&&STOP,"zly zasilacz (9, 15 i 19 V) nie rusza");} napiecie=759;
  for(int n:{700,759,848}){napiecie=n; wyjmij(); long k0=kroki; przyciskStart(false); chk(kroki>k0,"zasilacz 12 V z tolerancja dziala");} napiecie=759;
  wyjmij(); us+=119000000UL; loop(); chk(wyzerowana&&STOP,"po 119 s dalej wyzerowana, silniki bez pradu");
  us+=2000000UL; loop(); chk(!wyzerowana&&STOP,"po 2 min trzeba zerowac");
  {long k0=kroki; przyciskStart(false); chk(kroki==k0,"po bezczynnosci krotki START nie rusza"); przyciskStart(true); chk(wyzerowana&&std::fabs(klapa)<0.6,"a START 3 s zeruje");}
  // pokrywa zdjeta w czasie ruchu, i stop w czasie pracy serwa
  wyjmij(); otworzPoKrokach=-1; {long k0=kroki; przyciskStart(false); chk(kroki>k0&&katNoz==SERWO_SRODEK&&katWyp==SERWO_SRODEK,"po cyklu noz zamkniety, wypychacz schowany");}
  klapa=60; pozKlapa=lround(60*KROKI_STOPIEN); // wypychacz pracuje tylko przy wysypie
  btn=true; startPuszczony=true; {bool ok=wypychacz(true); chk(!ok&&!serwoWyp.wl,"stop odlacza serwo");} btn=false;
  katWyp=SERWO_SRODEK+20; serwoWyp.a=katWyp; przerwana=true; przyciskStart(false); chk(serwoWyp.a==SERWO_SRODEK&&!przerwana&&std::fabs(klapa)<0.6,"po stopie wypychacz wraca przed klapa");
  chk(!serwoNoz.wl&&!serwoWyp.wl,"serwa odlaczone w spoczynku"); printf("serwo pod pradem najdluzej %.2f s\n",najdluzejSerwo/1e6); chk(najdluzejSerwo<1000000,"serwo pod pradem krocej niz 1 s");
  kranc=false; wyzerowana=false; przyciskStart(true); chk(!wyzerowana,"odlaczony wylacznik krancowy: blad");
  printf("bledy: %d\n",bledy); return bledy; }
