#pragma once
#include <stdint.h>

// Dry-run reference policy only. No electrical output or motor control.
class WatchdogLogic {
public:
    enum State { DISARMED, ARMED, PERMITTED, LATCHED };
    static constexpr uint32_t LEASE_MS = 250;
    State state = DISARMED;

    bool arm(uint32_t now, bool local_reset, bool interlocks) {
        if (!local_reset || !interlocks || state == ARMED || state == PERMITTED)
            return stop();
        state = ARMED;
        refreshed = now;
        seen = false;
        return true;
    }

    bool tick(uint32_t now, bool interlocks) {
        if (!interlocks) return stop();
        if ((state == ARMED || state == PERMITTED) &&
            uint32_t(now - refreshed) >= LEASE_MS) return stop();
        return state == PERMITTED;
    }

    bool heartbeat(uint32_t now, uint32_t seq, bool interlocks, bool request) {
        tick(now, interlocks);
        if (state != ARMED && state != PERMITTED) return false;
        if (!request || (seen && seq <= last_seq)) return stop();
        seen = true;
        last_seq = seq;
        refreshed = now;
        state = PERMITTED;
        return true;
    }

    bool stop() {
        state = LATCHED;
        return false;
    }

private:
    uint32_t refreshed = 0, last_seq = 0;
    bool seen = false;
};
