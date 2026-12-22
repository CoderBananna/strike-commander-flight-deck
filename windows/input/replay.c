#include <stdio.h>
#include "steering.h"
/* Feed timestamp in ms, signed SDL X, signed SDL Y. A gap resets the filter. */
#include <string.h>
int main(int argc, char **argv) {
    int pitch = argc == 2 && strcmp(argv[1],"--pitch")==0;
    if (argc > 1 && !pitch) return 2;
    FlightStick s = {0};
    unsigned int ms;
    int x, y;
    while (scanf("%u%d%d", &ms, &x, &y) == 3) {
        fd_steer(&s,ms,&x,&y);
        /* Optional default 12.5% pitch calibration, matching the Windows launcher. */
        if (pitch) y = fd_pitch(y,4096,32768);
        printf("%d %d\n",x,y);
    }
    return 0;
}
