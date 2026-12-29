#pragma once
struct Servo{int a=-1,pin=-1;bool wl=false;unsigned long od=0;void write(int x);void attach(int p);void detach();bool attached(){return wl;}};
