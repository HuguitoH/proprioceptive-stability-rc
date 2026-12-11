# RC passthrough

Reads the steering receiver signal on GPIO 7 and throttle on GPIO 15. The
steering servo is on GPIO 6 and the ESC signal is on GPIO 5. Connect receiver
ground, ESP32 ground, servo ground, and ESC ground together.

Each input is configured as `INPUT_PULLDOWN` and uses a `CHANGE` interrupt.
The ISR checks the pin level, records one `micros()` timestamp on a rising
edge, then stores the pulse width and its arrival time on a falling edge.
Falling edges before a rising edge are ignored, and only widths from 900 to
2100 us are accepted. The loop updates the outputs every 10 ms using
`writeMicroseconds()`. A stale steering channel returns to 1503 us center;
a stale throttle channel returns to 1500 us neutral.

Every 200 ms the serial monitor prints each channel's pulse width and period
between rising edges, in microseconds. Width variation shows command jitter;
period variation shows receiver frame timing jitter and can help reveal missed
frames. The ISR writes these fields and the loop copies them together inside
an ESP32 critical section, so it cannot observe a new width paired with an old
timestamp. Servo and ESC outputs are limited to the accepted 900-2100 us range.

Build and flash with:

```bash
pio run -d firmware/tools/rc_passthrough -t upload
pio device monitor -d firmware/tools/rc_passthrough
```
