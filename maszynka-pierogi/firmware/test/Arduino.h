#pragma once
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <algorithm>
#include <string>
using std::min;
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define INPUT_PULLUP 2
#define F(x) x
#define constrain(a,l,h) ((a)<(l)?(l):((a)>(h)?(h):(a)))
const uint8_t A0=14,A1=15,A2=16,A3=17;
void digitalWrite(uint8_t,int); int digitalRead(uint8_t); int analogRead(uint8_t); void pinMode(uint8_t,int);
unsigned long micros(); unsigned long millis(); void delay(unsigned long); void delayMicroseconds(unsigned);
struct S{ std::string in; void begin(long){} int available(){return in.size();} char read(){char c=in[0];in.erase(0,1);return c;}
 void print(const char*s){printf("%s",s);} void print(double v){printf("%.2f",v);} void println(const char*s){printf("%s\n",s);} void println(double v){printf("%.2f\n",v);} };
extern S Serial;
