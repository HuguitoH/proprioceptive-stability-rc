# Decisions

Each entry records a decision that someone would ask "why?" about, or that would be costly to undo.
Entries are never rewritten. If a decision changes, a new entry supersedes the old one and the old one is marked "Superseded by Dn".

Area: hardware, firmware, process.

---

## D1 · Battery placement (2026-11-04) · hardware

**Context.** The car carries two NiMH packs: the Zeee 7.2 V 5000 mAh (423 g) and a 7.2 V 4.2 Ah pack (300 g). Their placement moves the centre of mass.

**Decision.** The Zeee powers traction from the chassis tray on the left. The 4.2 Ah pack powers the electronics from the upper deck on the right, so the two packs balance each other.

**Consequences.** The upper pack raises the centre of mass. Balance is checked on a ruler along the centreline once the deck is built.

## D2 · Raspberry Pi and distance sensor out of scope (2026-11-13) · hardware

**Context.** S1 and S2 were planned with a Raspberry Pi 5, and a VL53L1X distance sensor was considered as a safety aid.

**Decision.** S1 runs on logged data on the laptop and S2 runs on the ESP32, so the Pi is not needed. The VL53L1X is exteroceptive and conflicts with "without LiDAR", so it is not used.

**Consequences.** Recorded in Appendix C, agreed with the supervisor by email on 27 Nov 2026.

## D3 · One buck regulator, LM2596S (2026-11-14) · hardware

**Context.** Traction is fed by the ESC and its BEC. The electronics need a separate stable 5 V. Candidates were the LM2596S and the XL4016.

**Decision.** One LM2596S with display, set to 5.0 V. It passed the brownout test with zero resets in 790 s under WiFi load (#7). The XL4016 is kept as a spare.

**Consequences.** Both sides share ground. The BEC 5 V never joins the buck 5 V.

## D4 · Tests run without the body shell (2026-11-14) · hardware

**Context.** The upper deck and its cables do not fit under the original body.

**Decision.** All tests run without the body shell.

**Consequences.** Mass and aerodynamics differ from the stock car. Stated in the methods chapter.

## D5 · Transmitter settings fixed (2026-11-16) · hardware

**Context.** Trims, reversing and dual rate on the CCX transmitter change the pulses the car receives.

**Decision.** ST and TH normal, trims at zero, steering dual rate at maximum (6), switches taped.

**Consequences.** The receiver characterisation (#9) stays valid as long as the tape stays.

## D6 · Dead man's switch on the throttle trigger (2026-11-16) · hardware, firmware

**Context.** The plan put the dead man's switch on channel 3, but the transmitter has only two usable channels.

**Decision.** The controller may act only while the throttle trigger is held.

**Consequences.** Task 2.7 updated in the plan.

## D7 · Link-loss stop by a 40 ms timeout (2026-11-16) · firmware

**Context.** When the link drops, the receiver stops sending pulses instead of sending a fail-safe value. Frames arrive every 16 ms. Zero frames were lost out of about 36,900 in ten minutes at 5 m (#9).

**Decision.** A pulse older than 40 ms means the link is lost and the throttle goes to neutral. This tolerates one lost frame.

**Consequences.** A false stop is safe. Driving on without a pilot is not.

## D8 · ESP32 between the receiver and the servo and ESC (2026-11-16) · hardware, firmware

**Context.** The controller has to change what the servo and ESC receive.

**Decision.** The receiver feeds the ESP32 (CH1 and CH2), and the ESP32 drives the servo and the ESC.

**Consequences.** A hung ESP32 would keep its last PWM pulse, so a watchdog is part of task 2.7.

## D9 · ISO procedures from secondary sources (2026-11-25) · process

**Context.** ISO 7401 and ISO 3888-2 are not available through the university.

**Decision.** Procedures are scaled from FMVSS 126 and from peer-reviewed sources that reproduce the standards, cited as secondary sources. The protocol is described as adapted from the standards, not compliant with them.

**Consequences.** Limitation recorded in the methodology. Agreed by the supervisor by email on 25 Nov 2026.

## D10 · Upper deck in 3 mm foam board (2026-12-05) · hardware

**Context.** No budget for another material before Christmas.

**Decision.** The deck stays in 3 mm foam board for M1. It is replaced with 3 mm PVC foam sheet, using the foam deck as the template, only if there is time at the end or if the holes loosen or the deck bends.

**Consequences.** Risk added to the plan with the trigger "screw holes loosening or visible deck sag".

## D11 · Deck mounting (2026-12-05) · hardware

**Context.** The deck sits on the four body posts at 8.5 cm above the chassis plate. A support column under the battery was tried.

**Decision.** Body clips at the rear, screws and nuts at the front, and one central support on the blue brace. The column under the battery was dropped because it bowed the deck.

**Consequences.** Deck stiffness is checked again with the full load and when the car is driving.

## D12 · Battery voltage measurement (2026-12-05) · hardware, firmware

**Context.** Speed at a given throttle depends on the Zeee voltage, which matters for task 3.5.

**Decision.** The Zeee voltage is tapped from the existing Tamiya Y adapter, with a 100 kΩ resistor in the wire at the tap and 33 kΩ to ground on the perfboard, read on GPIO 7 (ADC1, as ADC2 stops working when WiFi is on). The divider is calibrated against a multimeter.

**Consequences.** With the resistor at the tap, a chafed wire cannot short the battery. Pin superseded by D20.

**Evidence.** Calibrated against a multimeter at two battery voltages. After the second point the factor in the firmware changed from 4.396 to 4.161 on 14 Dec, which is why the log headers of that morning and of later sessions differ.

## D13 · Electronics battery held with cable ties (2026-12-06) · hardware

**Context.** Velcro cable straps were tried and the battery moved and fell off.

**Decision.** Two cable ties through slots in the deck, with foam underneath. The battery is charged in place through its Tamiya connector.

**Consequences.** The velcro straps were bought but not used.

## D14 · ESP32 lengthwise with the antenna to the rear (2026-12-06) · hardware

**Context.** Mounted across the car, the ESP32 antenna sat less than 1 cm from the battery. Facing forward, it would sit near the receiver, which also uses 2.4 GHz.

**Decision.** The ESP32 runs along the car with the antenna to the rear, about 4 to 5 cm from the battery and away from the receiver. Its pin row with every GPIO in use faces the battery.

**Consequences.** WiFi signal strength is measured at 5 m once the car runs. All connections are on one side of the perfboard.

## D15 · Perfboard 90 × 70 mm (2026-12-06) · hardware

**Context.** A 70 × 50 mm board would fit but leaves no spare rows between the power rails.

**Decision.** Keep the 90 × 70 mm board, with empty rows between the 3V3, 5V and GND rails.

**Consequences.** Less risk of solder bridges between rails, and room to rotate the ESP32 if needed.

## D16 · microSD off the perfboard (2026-12-06) · hardware

**Context.** The module has a right-angle header and would stand upright if plugged into the perfboard.

**Decision.** The module sits flat on a foam-board frame glued to the deck, with a window for its solder joints and the card slot facing the deck edge.

**Consequences.** Six wires run from the module to the perfboard.

## D17 · 3 A fuse (2026-12-06) · hardware

**Context.** The electronics draw about 0.5 A from the 7.2 V pack at peak, and the buck capacitors draw a short surge at power-up.

**Decision.** A 3 A mini blade fuse in the positive lead, first after the battery connector.

**Consequences.** It survives the power-up surge and blows before the wiring is damaged.

## D18 · Wiring method without crimped connectors (2026-12-06) · hardware

**Context.** No crimping tool or JST connectors, and no budget before Christmas.

**Decision.** Modules keep their pins and take half Dupont jumpers grouped in heat-shrink blocks. When a jumper is too short it is spliced to 24 AWG wire. The buck output uses 18 AWG. Servo and ESC plug into male headers on the perfboard. Colour code: red 5 V, orange 3.3 V, black ground.

**Consequences.** JST-XH connectors are a later improvement, not needed for M1.

## D19 · Hall output to the GPIO (2026-12-09) · hardware

**Context.** The Hall module is a KY-003 with an A3144E (open collector). Its LED and 680 Ω resistor run from VCC to the output, so they pull it up through the LED. At 5 V the output sits at 3.4 V without a magnet. The ESP32-S3 reads a high above about 2.48 V and its pins take at most about 3.6 V. A divider would drop the high below 2.48 V.

**Decision.** A 10 kΩ pull-up to 3V3 on the perfboard and a 1 kΩ resistor in series between the module output and the GPIO. The module stays as bought.

**Consequences.** The LED stays as a visual check when aligning the sensor. With a magnet the pin sits below 0.5 V. The A3144 switches only for one field direction, so its marked face must meet the south pole of the magnets (#9).

## D20 · Pin map, BEC column and wire colours (2026-12-09) · hardware, firmware

**Context.** The perfboard layout puts every connection on the J1 row of the ESP32-S3, the row that faces the battery. With the prototype pins the servo, ESC and receiver headers were not next to each other, so the BEC would have needed a long link across other signals.

**Decision.** Pins: Hall 4, ESC 5, servo 6, RX CH1 7, RX CH2 15, IMU SDA 17 and SCL 18, Zeee voltage 8 (ADC1), SD CS 10, MOSI 11, SCK 12, MISO 13. The servo, ESC, CH1 and CH2 headers sit in four consecutive rows in the order − + S, so their middle pins form the BEC column, which touches nothing else. The 1k for the Hall sits in its wire, and its 10k pull-up goes straight to the 3V3 pin, so the board needs no 3V3 rail. Every conductor keeps one colour from end to end, and colours follow the function:

| Colour | Function | Used for |
|---|---|---|
| Red | 5 V | Module VCC |
| Black | GND | Module GND, receiver − |
| White | BEC | Receiver + |
| Yellow | Clock | IMU SCL, SD SCK |
| Blue | Data out or both ways | IMU SDA, SD MOSI |
| Green | Input to the ESP32 | Hall, RX CH1 and CH2, SD MISO |
| Brown | Select and analogue | SD CS, Zeee voltage |
| Orange | Reserved for 3.3 V | Not used |

No colour repeats inside a group.

**Consequences.** The Zeee voltage moves from GPIO 7 (D12) to GPIO 8, still on ADC1. config.h changes in the first 2.5 pull request.

**Evidence.** Perfboard connections in [docs/plans/perfboard-from-above.svg](plans/perfboard-from-above.svg) and [docs/plans/perfboard-from-below.svg](plans/perfboard-from-below.svg).

## D21 · Link loss judged on both receiver channels (2026-12-11) · firmware

**Context.** D7 assumed the receiver stops sending pulses when the link drops. rc_passthrough showed that this holds for CH1 only. CH2 keeps arriving every 16 ms at a failsafe width of about 1504 us, while the measured throttle neutral is 1462 to 1467 us.

**Decision.** The link counts as lost when either channel is older than 40 ms. When it is lost, steering goes to the measured centre and throttle to the measured neutral, whatever CH2 reports.

**Consequences.** With throttle applied and the transmitter off, the motor stops driving at once (#11). Relying on CH2 alone would have kept the car on the receiver's failsafe value. The 40 ms timeout of D7 still applies.

## D22 · Gyroscope bias calibrated at startup over about 5 s (2026-12-11) · firmware

**Context.** Night 1 (3.2, #14) gives ARW 0.22–0.25 deg/√h and bias instability 4–5 deg/h, while the static bias reaches 0.9 deg/s. Over a 10 s manoeuvre an uncorrected bias of 0.78 deg/s integrates to about 8 deg of heading error, against about 0.01 deg from white noise.

**Decision.** At startup the firmware averages the gyroscope for about 5 s with the car still and subtracts that bias. It repeats the window if the spread shows the car moved.

**Consequences.** The car must stay still for about 5 s after power-on. Beyond 5 s the Allan curve improves the estimate by less than 0.002 deg/s, which is below the thermal drift of the first 20–30 min, so a longer window buys nothing. Bias drift with temperature is not tracked (re-calibration at standstill is future work). The window length goes into config.h when the IMU joins the control task (step 4).

**Evidence.** Allan deviation of night 1 and night 2 in [docs/figures/allan/allan_gyro.png](figures/allan/allan_gyro.png) and [docs/figures/allan/allan_gyro_night2.png](figures/allan/allan_gyro_night2.png), from `data/raw/2026-12-11_imu_allan/` and `data/raw/2026-12-12_imu_allan/` (task 3.2, #14).

## D23 · Steering servo replaced by a DS3218-class servo (2026-12-13) · hardware

**Context.** The stock Jamara servo (4.5 kg·cm nominal, about four years of use) stalled short of the commanded position and buzzed. With a 20 mm horn it delivers about 2.3 kgf at the link. Measured at the right wheel, approaching 1509 us from 999 and from 2026 (task 3.4): about 18 deg of hysteresis with the rusty bellcrank, and about 9.5 deg after cleaning and oiling it.

**Decision.** Replace it with a DS3218-class digital servo (19 kg·cm at 5 V, metal gears, 25T, 13.99 EUR) before the 16 Dec session, so that all the calibration and test data come from the final hardware (no hardware changes after M4). Same 20 mm horn radius, so the steering geometry is unchanged.

**Consequences.** The steering now holds its position firmly and reaches the centre from the 999 side (0.0 and −0.1 deg). From the 2026 side it still stops about 8 deg short (−8.4 and −7.9 deg). The servo no longer stalls, so the remaining band is attributed to play accumulated along the linkage to the right wheel (ball joints, bushings, wheel play). Fixing it means new ball joints and bushings, which is left for a later version of the car. The pulse limits 999 and 2026 and the centre 1509 were checked with the new servo and kept. Limit 2026 superseded by D27. Under a hand-held stall the BEC (WP-1040, 5 V 2 A) stayed at 5.05 V with no reset of the ESC or the ESP32. The old servo is kept as a spare. The left wheel, closer to the servo, shows less: −0.1 and −0.6 deg from 999, −5.6 and −5.4 deg from 2026, about 5 deg. The play grows along the linkage away from the servo, as predicted before the measurement. The mean over both wheels, which is what the bicycle model sees, is about 6.5 deg on the bench.

**Evidence.** Sweep photos in `data/raw/2026-12-12_steering_sweep/` and the measured angles in [data/steering/angles_10bit.csv](../data/steering/angles_10bit.csv). These were taken at the 10-bit PWM resolution (D28), so the hysteresis stands but the pulse values do not. The 14-bit sweep is in [data/steering/angles_14bit.csv](../data/steering/angles_14bit.csv).The 14-bit sweep of 17 Dec measured 8.7° at the centre on the left wheel, against about 5° here. The methods differ (a jump from the lock to 1509 µs on 12 Dec, a stepwise sweep on 17 Dec) and the linkage was tightened on 15 Dec (D27), so the two values are not directly comparable. See `results/steering.json`.

## D24 · Serial status printing off during test runs (2026-12-14) · firmware

**Context.** With the SD logger running, the control task started about 490 us late roughly once every 10 s (0 overruns). The ADC read was the first suspect. Logged timing of every cycle, about 5.5 min per configuration, separated the causes: with status printing in loop() 35 late starts in 35,589 cycles, with printing off 0 in 33,616 cycles (ADC off) and 0 in 33,046 cycles (ADC on). Printing runs in loop() on core 1, the control core, and the USB serial work delays the control task's wake-up.

**Decision.** Status printing is controlled by kStatusPrintIntervalMs and is off (0) for test runs. The SD log is the source of truth for every run. Printing is turned on only for bench work, accepting the occasional late start.

**Consequences.** The control period holds within 9994–10006 us with the logger, the Hall sensor and the battery ADC all running. The battery stays at 10 Hz on core 0. A first conclusion that the ADC caused the late starts came from about 16 one-second windows on the monitor and was wrong. Short monitor observations are not used as evidence of timing.

**Evidence.** `data/raw/2026-12-14_logger_timing/`: log_0005 (printing on, 35 late starts), log_0007 (printing off, ADC off) and log_0009 (printing off, ADC on). Index in [data/sessions.csv](../data/sessions.csv).

## D25 · IMU read in its own task (2026-12-14) · firmware

**Context.** The control task read the MPU6050 itself, one 14-byte I2C burst per cycle, about 700 us of work. With the SDA wire pulled on the bench, the control task froze for 1.43 s and then spent about 7 ms on each failed read. During the freeze the servo and the ESC kept their last pulse, and the link-loss stop (D7, D21) could not act because it runs in the same task. The 2 ms Wire timeout did not bound the stall on this Arduino core. Some bursts during the fault returned invalid data marked as good (all fields at 0, -1 or 22873).

**Decision.** A reader task (priority 4, core 1, every 10 ms) reads the IMU, feeds the gyroscope bias calibrator and keeps the latest sample under a mux. The control task (priority 5) only copies that sample, so it never waits for the bus. A sample older than 25 ms counts as missing: imu_ok is 0 and the IMU columns are zero. The freshness check is a pure function in core, with unit tests that cover the micros() wraparound.

**Consequences.** SDA pulled on the bench, wheels in the air, status printing on.

| | IMU read in the control task (log_0013) | Reader task (log_0014) |
|---|---|---|
| Run length | 47 s | 180 s |
| Longest control period | 1,431,501 us | 10,476 us |
| Periods over 10.5 ms | 26 | 0 |
| Failed IMU reads | not recorded | 6,066 in about 61 s, reader kept its 100 Hz |
| IMU after reconnecting | still failing at the end of the log, 15 s after the fault (wire moved from XDA to SDA in that time) | recovered |

Control work is about 140 us per cycle again (130 to 141 us on the monitor, log_0014), against about 700 us with the read in the loop. The sample can be up to about 11 ms old when the control task takes it, which the February controller must account for together with the 4.8 ms delay of the 42 Hz gyroscope filter. The D22 calibration now runs in the reader task and overlaps the 3 s ESC arming. Because the windows are fixed blocks of 500 samples, calibration finishes 5 to 10 s after the car stops moving. Invalid bursts marked as good are still possible, as I2C has no checksum, so the analysis will drop rows that fail a plausibility check and the controller will need the same check. Why the Wire timeout does not bound the stall was not investigated, because the reader task makes it irrelevant for the control loop. A hung ESP32 is still covered only by the watchdog planned in task 2.7 (D8).

**Evidence.** `data/raw/2026-12-14_bench/log_0013.csv` (read in the control task) and `log_0014.csv` (reader task). Index in [data/sessions.csv](../data/sessions.csv). Pull request #80.

## D26 · Safety basics: deadband, task watchdog, throttle interlock and throttle caps (2026-12-15) · firmware

**Context.** Task 2.7 asks for the car to stay safe before any controller runs. Bench work on 15 Dec found four gaps. Receiver jitter around neutral reached the ESC as small throttle commands. The task watchdog was left at the Arduino default of about 7.3 s, so a hung control task would hold the last pulse for that long. After power-up or a link loss, a trigger already pulled would drive the car at once. Speed runs needed a fixed, repeatable pulse that a hand on the trigger cannot give. The same session found the receiver plugs loose and swapped, from the failsafe value seen on the wrong channel.

**Decision.** The throttle command gets a neutral deadband of 25 us, applied after the clamp. The task watchdog is rebuilt with deinit and init at about 1 s (0.87 s measured) and watches the control task. A throttle interlock holds neutral after startup and after every link loss until the trigger has been seen at neutral. Forward and reverse caps (`kThrottleForwardCapUs`, `kThrottleReverseCapUs`) limit the command, and with the cap set, full trigger sends exactly the cap, which is the fixed pulse of a speed run. The deadband and the interlock are pure functions in core with native tests.

**Consequences.** Bench logs in `data/raw/2026-12-15_safety_bench/`: the watchdog test runs end with reset reason 6 (task watchdog) in log_0021, 0023, 0024, 0026 and 0027. In log_0029 the trigger is pulled in 537 rows while the command stays at neutral, across 6 link drops. The cap is a test setting, changed per run and written in the log header, so every log states the pulse it was limited to. The dead man's switch of D6 is still open in task 2.7.

**Evidence.** `data/raw/2026-12-15_safety_bench/`, index in [data/sessions.csv](../data/sessions.csv). Native tests in `firmware/test/test_drive_command/` and `firmware/test/test_throttle_interlock/`. Pull request #82, task 2.7 (#11).

## D27 · Right steering limit lowered from 2026 to 1950 us (2026-12-15) · hardware, firmware

**Context.** With the wheels in the air at a fixed 1550 us, the wheel speed dropped by 10 to 25 % at full right lock (logs 0010 to 0018, `data/raw/2026-12-15_steering_friction/`). Oiling the steering joint did not remove it. Under drive torque the driveshaft rises and touched the Hall magnets, which were then moved. The remaining drag came from the right wheel, the inner one in a right turn, binding past about 1975 us. The steering linkage was also tightened.

**Decision.** `kServoMaxUs` goes from 2026 to 1950 us. The left limit stays at 999 us, which has no contact with the stops (D23).

**Consequences.** No usable lock is lost. Turning circles at 1570 us on 16 Dec gave 0.90 m to the left and 0.89 m to the right, at the old 10-bit resolution where 1950 was really about 1934 us (D28). The 14-bit sweep of 17 Dec gives a bicycle-model mean of +19.8 deg at 999 and -19.7 deg at 1950, so the lock is symmetric. Circles at 14 bits on 18 Dec gave R = v/ω of 0.88 m (left) and 0.85 m (right), against 0.83 m from the sweep and the 30 cm wheelbase. log_0015 of that session is unusable: the IMU wire came loose while the magnets were moved.

**Evidence.** `data/raw/2026-12-15_steering_friction/` (friction), `data/raw/2026-12-16_room/circles/` and logs 0074 and 0075 of `data/raw/2026-12-18_room_14bit/` (circles), [data/steering/angles_14bit.csv](../data/steering/angles_14bit.csv) (sweep). Photo of a Hall magnet next to the steering link in [docs/evidence/d27-magnet-near-steering-link.jpg](evidence/d27-magnet-near-steering-link.jpg). Pull request #82.

## D28 · PWM outputs at 14 bits instead of the 10-bit library default (2026-12-16) · firmware

**Context.** Speed runs in the room on 16 Dec grouped into three speeds whatever the commanded pulse: 1570 and 1580 us gave almost the same speed (1.08 and 1.17 m/s), and so did 1585 to 1600 us (1.96 to 2.03 m/s). ESP32Servo drives the LEDC timer at 10 bits by default, about 19.5 us per step, and rounds every width down. In the air, 1581 and 1583 us gave 2.82 and 4.37 m/s (logs 0029 and 0030, `data/raw/2026-12-16_air_pwm/`), because they fall on two different steps. The real widths in the room were 1562.5, 1582.0 and 1601.6 us. The steering servo was quantised the same way. The ESP32-S3 allows up to 14 bits, about 1.22 us per step. Two library behaviours get in the way: `attach()` resets the width to the default, and `setTimerWidth()` rescales the current pulse wrongly.

**Decision.** `kPwmTimerWidthBits = 14`. `actuationInit()` sets the width after `attach()`, writes the pulse again straight away, reads the width back for the servo and the ESC, and returns false if either is not 14 bits, which halts `setup()`. The log header records the width (`# pwm timer 14 bit`). The steering probe tool does the same.

**Consequences.** Verified in the air: 1570, 1575 and 1580 us gave 2.51, 3.15 and 3.46 m/s (logs 0031 to 0033). The 16 Dec room runs stay valid as measurements of the widths really sent, and `data/sessions.csv` marks them `pwm_bits = 10` so the analysis uses the real width. The speed curve, the steering sweep and the turning circles were repeated at 14 bits on 17 and 18 Dec. The ESC learns its neutral at power-up, and at 10 bits it saw 1445.3 us instead of 1462 us. That shift explains most of the speed difference between the 16 and 18 Dec runs, but not all of it, so it stays a hypothesis.

**Evidence.** `data/raw/2026-12-16_air_pwm/` (logs 0029 to 0033), `data/raw/2026-12-16_room/ESC/` (10 bits) and `data/raw/2026-12-18_room_14bit/` (14 bits). Index in [data/sessions.csv](../data/sessions.csv). Pull request #82.

## D29 · ESC powered last and never during flashing, after an unexplained full-throttle run (2026-12-17) · hardware, process

**Context.** On 17 Dec at about 00:30, right after flashing the main firmware with the ESC powered and no transmitter on, the motor ran at full speed with the wheels in the air. It was stopped by switching the ESC off. No SD card was in, so there is no log of what the firmware commanded. The ESC had been powered without a signal for some time while the steering probe ran. Three reproductions found nothing: ESC powered last, ESC powered for 1 min without a signal before the ESP32 booted, and ESC powered during a held reset. The ESC pin is GPIO 5, which is not a strapping or UART pin. Two differences remain untested: the flash itself, during which the pin floats for about 20 s, and the USB and laptop ground.

**Decision.** The ESC is never powered while the ESP32 is flashed, and it is powered last, once the firmware is sending neutral. A 10 kΩ pull-down from the ESC signal line to ground is planned, so the pin never floats during flashing, reset or power-off.

**Consequences.** The cause is not confirmed and is not claimed. The power order is part of every test procedure from 17 Dec on, and no run since has repeated the fault. The pull-down is planned for January. Any repeat must be logged with the SD card in, to show whether the firmware or the ESC caused it.

**Evidence.** No log of the event (no SD card). The reproduction attempts were not logged either. The power order is in the test procedure from 17 Dec on.

## D30 · WiFi telemetry removed, the SD card is the only log (2026-12-18) · firmware

**Context.** The first plan streamed telemetry over WiFi (UDP) from `Communication` and `Perception`, with `kTelemetryPort` and the Adafruit MPU6050 driver. The firmware that was actually built logs every control cycle to the SD card from a task on core 0 (D24), with a header that records how the log was made. The WiFi code was never called by the control loop and was not tested. A radio transmitting next to the receiver and the IMU adds load and noise without giving anything the SD log does not already have.

**Decision.** `src/Communication.*`, `src/Perception.*`, `src/CarState.h`, `lib/core/src/kinematics.h`, `test/test_core/`, `kTelemetryPort` and the Adafruit libraries are removed. The SD card is the only record of a run. `secrets.example.h` stays because `brownout_probe` still creates its own access point.

**Consequences.** No live view of the data during a run. Every result comes from a log that can be read again, which is what the analysis needs. If live data is wanted later (for example for shared autonomy), it is a new decision with its own tests.

**Evidence.** Pull request #83. `firmware/README.md` describes the tasks that remain.

## D31 · No ground-truth camera, results checked by independent methods instead (2026-12-20) · method

**Context.** The proposal planned an overhead reference camera to measure the car's real path and speed. It was never bought or set up, and calibrating it (lens, scale, sync with the log) would take weeks the plan does not have after the controller moved behind the poster. Each quantity the thesis reports can already be measured by at least two methods that do not share a sensor.

**Decision.** The camera is dropped. Each result is checked against a second, independent method:
- distance from the encoder against tape marks on the floor
- yaw rate from the gyroscope against counted turns (3 × 360 deg each way)
- turning radius from R = v/ω against the radius predicted by the steering sweep and the 30 cm wheelbase

Uncertainty follows the GUM (Type A and Type B).

**Consequences.** There is no direct measure of the path or of side slip, which is stated as a limitation. The agreement between methods (for example R = 0.85 to 0.88 m measured against 0.83 m predicted) becomes the validation evidence. Issue #12 is closed as not planned.

**Evidence.** Replan of 20 Dec. Cross-check data in `data/raw/2026-12-16_room/encoder/`, `data/raw/2026-12-17_gyro/`, logs 0074 and 0075 of `data/raw/2026-12-18_room_14bit/` and `data/steering/angles_14bit.csv`.

## D32 · No ethics application, only the researcher operates the car (2026-10-21) · process

**Context.** CCCU requires ethical approval before any research that involves human participants, sentient animals or data not in the public domain. The supervisor confirmed on 21 Oct 2026 that without any of these no application is needed, and that ethical issues are discussed in the corresponding section of the dissertation. The project records only data from the car. Published photos are cropped, show no people and carry no metadata.

**Decision.** No ethics application is made. Only the researcher drives or operates the car in any test, including the controller trials. Safety for the researcher and bystanders is handled by the test procedures (D26, D29) and discussed in the ethics and safety section of the dissertation.

**Consequences.** If anyone else drives the car or gives feedback on it (for example a shared-autonomy user trial), they become human participants and approval is needed before that test. Any test in a public place needs a written risk check first.

**Evidence.** Email from the supervisor, 21 Oct 2026 (kept privately). CCCU Ethics and Governance Review Application Form for taught programmes, section "Important information for applicants".
