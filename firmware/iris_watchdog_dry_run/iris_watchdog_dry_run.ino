#include "watchdog_logic.h"

// USB/serial-only diagnostic: NEVER connect a relay or motor to this sketch.
// No pinMode, digitalWrite, Wi-Fi, or motor commands.
WatchdogLogic watchdog;
bool running = false;
bool timeoutReported = false;
uint32_t started = 0;
uint32_t lastBeat = 0;
uint32_t sequence = 0;
String inputLine;

void setup() {
  Serial.begin(115200);
  Serial.println("IRIS ESP32 WATCHDOG DRY RUN");
  Serial.println("NO GPIO OUTPUT. NO RELAY OR MOTOR CONNECTION.");
  Serial.println("State: DISARMED. Type TEST then Enter; STOP cancels.");
}

void loop() {
  uint32_t now = millis();
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      inputLine.trim();
      if (inputLine == "TEST" && !running) {
        watchdog.stop();
        watchdog.arm(now, true, true);  // simulated operator action only
        running = true;
        timeoutReported = false;
        sequence = 0;
        started = lastBeat = now;
        watchdog.heartbeat(now, sequence++, true, true);
        Serial.println("SIMULATED PERMIT: ON; internal test heartbeats");
      } else if (inputLine == "STOP") {
        watchdog.stop();
        running = false;
        Serial.println("SIMULATED PERMIT: OFF (latched)");
      }
      inputLine = "";
    } else if (inputLine.length() < 32) {
      inputLine += c;
    }
  }

  now = millis();
  if (running) {
    if (uint32_t(now - started) < 1000 && uint32_t(now - lastBeat) >= 100) {
      if (watchdog.heartbeat(now, sequence++, true, true)) {
        lastBeat = now;
      }
    }
    if (!watchdog.tick(now, true) && !timeoutReported) {
      timeoutReported = true;
      running = false;
      Serial.print("SIMULATED PERMIT: OFF; heartbeat age ms: ");
      Serial.println(uint32_t(now - lastBeat));
      bool accepted = watchdog.heartbeat(now, sequence++, true, true);
      Serial.print("Late heartbeat rejected: ");
      Serial.println(accepted ? "FAIL" : "PASS");
      Serial.println("No physical output was switched.");
    }
  }
  delay(2);
}
