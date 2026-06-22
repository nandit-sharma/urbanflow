enum LaneIndex {
  NORTH = 0,
  EAST = 1,
  SOUTH = 2,
  WEST = 3
};

const int RED_PINS[] = { 14, 27, 26, 25 };
const int YELLOW_PINS[] = { 33, 32, 21, 19 };
const int GREEN_PINS[] = { 18, 5, 17, 16 };
const char* LANE_IDS[] = { "NORTH", "EAST", "SOUTH", "WEST" };

const unsigned long YELLOW_MS = 3000;
const unsigned long ALL_RED_MS = 1000;

void setup() {
  Serial.begin(115200);

  for (int lane = 0; lane < 4; lane++) {
    pinMode(RED_PINS[lane], OUTPUT);
    pinMode(YELLOW_PINS[lane], OUTPUT);
    pinMode(GREEN_PINS[lane], OUTPUT);
  }

  setAllRed();
  Serial.println("READY,URBANFLOW");
}

void loop() {
  if (!Serial.available()) {
    return;
  }

  String command = Serial.readStringUntil('\n');
  command.trim();

  if (command.startsWith("SIGNAL,")) {
    handleSignalCommand(command);
  } else {
    Serial.println("ERR,UNKNOWN_COMMAND");
  }
}

void handleSignalCommand(String command) {
  int firstComma = command.indexOf(',');
  int secondComma = command.indexOf(',', firstComma + 1);

  if (firstComma < 0 || secondComma < 0) {
    Serial.println("ERR,BAD_FORMAT");
    return;
  }

  String laneId = command.substring(firstComma + 1, secondComma);
  int greenSeconds = command.substring(secondComma + 1).toInt();
  int lane = laneIndexFor(laneId);

  if (lane < 0 || greenSeconds <= 0) {
    Serial.println("ERR,BAD_SIGNAL");
    return;
  }

  runSignal(lane, greenSeconds);
  Serial.print("OK,SIGNAL,");
  Serial.print(laneId);
  Serial.print(",");
  Serial.println(greenSeconds);
}

int laneIndexFor(String laneId) {
  for (int lane = 0; lane < 4; lane++) {
    if (laneId == LANE_IDS[lane]) {
      return lane;
    }
  }
  return -1;
}

void runSignal(int activeLane, int greenSeconds) {
  setAllRed();
  delay(ALL_RED_MS);

  for (int lane = 0; lane < 4; lane++) {
    digitalWrite(RED_PINS[lane], lane == activeLane ? LOW : HIGH);
    digitalWrite(YELLOW_PINS[lane], LOW);
    digitalWrite(GREEN_PINS[lane], lane == activeLane ? HIGH : LOW);
  }
  delay((unsigned long)greenSeconds * 1000UL);

  digitalWrite(GREEN_PINS[activeLane], LOW);
  digitalWrite(YELLOW_PINS[activeLane], HIGH);
  delay(YELLOW_MS);

  setAllRed();
}

void setAllRed() {
  for (int lane = 0; lane < 4; lane++) {
    digitalWrite(RED_PINS[lane], HIGH);
    digitalWrite(YELLOW_PINS[lane], LOW);
    digitalWrite(GREEN_PINS[lane], LOW);
  }
}

