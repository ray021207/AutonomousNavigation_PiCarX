#include "watchdog_logic.h"

// LED-only diagnostic: NEVER connect a relay or motor to this sketch.
// GPIO25 drives only a current-limited indicator LED.
constexpr int LED_PIN = 25;
WatchdogLogic watchdog;
bool running = false;
bool hostMode = false;
bool inputOverflow = false;
bool timeoutReported = false;
uint32_t started = 0;
uint32_t lastBeat = 0;
uint32_t sequence = 0;
String inputLine;

void setup() {
  digitalWrite(LED_PIN, LOW);
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(115200);
  Serial.println("IRIS ESP32 WATCHDOG LED DEMO");
  Serial.println("GPIO25 INDICATOR LED ONLY. NO RELAY OR MOTOR CONNECTION.");
  Serial.println("State: DISARMED. Type TEST then Enter; STOP cancels.");
  Serial.println("USB host diagnostic: HOST_TEST, HB sequence, STOP, STATUS.");
}

void loop() {
  uint32_t now = millis();
  for (int budget = 64; budget > 0 && Serial.available(); --budget) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      inputLine.trim();
      now = millis();
      if (inputOverflow) {
        watchdog.stop();
        hostMode = running = false;
        Serial.println("INVALID_INPUT");
        inputOverflow = false;
      } else if (inputLine == "STATUS") {
        Serial.println("DRY_RUN_ONLY");
      } else if (inputLine == "HOST_TEST" && !running && !hostMode) {
        watchdog.stop();
        watchdog.arm(now, true, true);  // simulated reset only
        lastBeat = now;
        hostMode = true;
        Serial.println("HOST_READY");
      } else if (inputLine.startsWith("HB ")) {
        String digits = inputLine.substring(3);
        bool valid = digits.length() > 0 && digits.length() <= 9;
        for (unsigned int i = 0; i < digits.length(); ++i)
          if (digits[i] < '0' || digits[i] > '9') valid = false;
        if (hostMode && valid &&
            watchdog.heartbeat(now, uint32_t(digits.toInt()), true, true)) {
          lastBeat = now;
          Serial.println("HB_OK");
        } else {
          watchdog.stop();
          hostMode = running = false;
          Serial.println("HB_REJECTED");
        }
      } else if (inputLine == "TEST" && !running && !hostMode) {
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
        running = hostMode = false;
        Serial.println("SIMULATED PERMIT: OFF (latched)");
      }
      inputLine = "";
    } else if (inputLine.length() < 32 && !inputOverflow) {
      inputLine += c;
    } else {
      inputOverflow = true;
    }
  }

  now = millis();
  if (hostMode) {
    watchdog.tick(now, true);
    if (watchdog.state == WatchdogLogic::LATCHED) {
      hostMode = false;
      Serial.print("HOST_TIMEOUT age_ms=");
      Serial.println(uint32_t(now - lastBeat));
    }
  }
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
      Serial.println("LED demonstration only; no motor output was switched.");
    }
  }
  digitalWrite(LED_PIN, watchdog.state == WatchdogLogic::PERMITTED ? HIGH : LOW);
  delay(2);
}
