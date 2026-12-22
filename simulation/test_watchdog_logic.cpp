#include "watchdog_logic.h"
#include <cassert>

int main() {
    WatchdogLogic w;
    assert(!w.tick(0, true));
    assert(w.arm(100, true, true));
    assert(!w.tick(101, true));
    assert(w.heartbeat(110, 0, true, true));
    assert(w.tick(359, true));
    assert(!w.tick(360, true));
    assert(!w.heartbeat(361, 1, true, true));
    assert(!w.arm(362, false, true));
    assert(w.arm(363, true, true));
    assert(w.heartbeat(364, 0, true, true));
    assert(!w.heartbeat(365, 0, true, true));
    assert(w.arm(366, true, true));
    assert(w.heartbeat(367, 0, true, true));
    assert(!w.tick(368, false));
    // Unsigned millis wraparound remains valid.
    WatchdogLogic wrap;
    assert(wrap.arm(UINT32_MAX-20, true, true));
    assert(wrap.heartbeat(UINT32_MAX-10, 0, true, true));
    assert(wrap.tick(100, true));
    assert(!wrap.tick(240, true));
}
