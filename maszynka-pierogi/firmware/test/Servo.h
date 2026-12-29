#pragma once
struct Servo{int a=-1,pin=-1;void write(int x);void attach(int p){pin=p;}};
