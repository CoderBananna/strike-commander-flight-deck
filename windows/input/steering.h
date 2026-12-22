/* Flight Deck joystick filter. Shared by the SDL WinMM build and the replay.
   Coordinates are signed SDL counts relative to the player's measured centre.
   No queue or look-ahead. Always pass deliberate full diagonals and reversals. */
#ifndef FLIGHT_STEERING_H
#define FLIGHT_STEERING_H
typedef struct {
    int axis, anchor, releasing;
    unsigned int mark;
} FlightStick;

static int fd_mag(int x) { return x < 0 ? -x : x; }

static void fd_steer(FlightStick *s, unsigned int ms, int *xp, int *yp) {
    int x = *xp, y = *yp;
    int ax = fd_mag(x), ay = fd_mag(y);
    int axis = ax >= ay ? 1 : 2;
    int major = axis == 1 ? x : y;
    int hi = axis == 1 ? ax : ay, lo = axis == 1 ? ay : ax;
    int along = s->axis == 1 ? x : y;
    int across = s->axis == 1 ? y : x;
    unsigned int age = ms - s->mark;

    /* A rapidly falling cardinal input can briefly become diagonal or
       spring through centre. Suppress only the short release transient. */
    if (s->axis && age <= 42u) {
        int a = fd_mag(s->anchor);
        if (!s->releasing && fd_mag(along)*100 < a*84) {
            s->releasing = 1; s->mark = ms;
        }
        if (s->releasing && fd_mag(along)*100 < a*90 &&
            fd_mag(across) < 18350 && ((along < 0)==(s->anchor < 0) || fd_mag(along)<18350)) {
            if ((along < 0)!=(s->anchor < 0) || fd_mag(along)<3200) along = 0;
            *xp = s->axis == 1 ? along : 0;
            *yp = s->axis == 2 ? along : 0;
            return;
        }
    }
    s->releasing = 0;
    s->axis = 0;
    if (hi >= 18022 && lo*100 <= hi*32) {
        s->axis = axis; s->anchor = major; s->mark = ms;
    }
    /* Roll is unchanged. A smaller vertical movement during a roll
       now passes through earlier. Full diagonals need no blending. */
    int start = axis == 1 ? 26 : 32;
    int end   = axis == 1 ? 40 : 62;
    if (hi > 4096 && lo*100 < hi*end) {
        double t = (lo*100.0/hi - start)/(end-start);
        double w = hi >= 13107 ? 1.0 : (hi-4096)/9011.0;
        double gain;
        if (t < 0.0) t = 0.0;
        gain = 1.0 - w*(1.0-t*t*(3.0-2.0*t));
        if (axis == 1) *yp = (int)(y*gain);
        else *xp = (int)(x*gain);
    }
}

/* Keep the pilot's physical deadzone, then map remaining Y travel onto
   the original two neutral counts plus full pitch range. Values are in
   signed SDL counts. Each 512 counts equals one untimed gameport step. */
static int fd_pitch(int y, int zone, int edge) {
    int mag = fd_mag(y);
    if (zone <= 512 || edge <= zone || edge > 65536 || mag >= edge) return y;
    if (mag < zone) return 0;
    double t = (mag-zone)/(double)(edge-zone);
    double response = t + 0.16*t*(1.0-t);
    int v = 512 + (int)((edge-512)*response);
    return y < 0 ? -v : v;
}
#endif
