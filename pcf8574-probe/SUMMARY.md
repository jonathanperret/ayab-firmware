# PCF8574 expander resets: findings and status

Last updated: 2026-11-30. The full record is in [JOURNAL.md](JOURNAL.md); entry numbers below refer to it.

## The problem

On the AYAB interface board (two PCF8574 port expanders at 0x20 and 0x21, each feeding a ULN2803 driver and eight solenoid coils), the expander for solenoids 8-15 sometimes ends up with all eight outputs on. It happens when the firmware writes to the expanders in the style of an MCP23008 (a register byte, then the data), and not when it writes single bytes. The expanders and drivers on the affected boards are UMW parts.

## Where things stand

- **The trigger is known** and reproduces every time on two boards (entries 127, 145, 167).
- **Firmware workaround:** writing single bytes never triggers it.
- **Hardware fix, on the bench board so far:** a 100 nF ceramic capacitor directly across the supply pins of the 0x21 expander. No reset in 9100 trials covering every sequence that used to reset (entries 231, 232).
- **Not yet known:** how the supply disturbance resets the chip, and what excites it.

## What is established

**The trigger.** The expander at 0x21 resets when four or more of its outputs with coils attached are switched on in the same write, while the driver's clamp diodes still carry those coils' current from a switch-off shortly before. The MCP23008-style write does exactly this: its first byte is applied to the outputs as data, so they go off and come back on about 90 µs later (entries 127, 132).

| Sequence on 0x21 | Result | Entries |
|---|---|---|
| Four or more coils switched off and back on together within the window | resets every time | 134, 153, 167 |
| The same coils switched back on three at a time, 90 µs apart | never resets | 181, 186 |
| Switch-off only, or switch-on from rest, any number | never resets | 132, 134 |
| Outputs with no coil attached | do not count towards the four | 167 |
| Outputs held on throughout | make no difference | 139, 146 |

- **The reset happens at the clock edge that switches the outputs on.** The chip then behaves as after power-on (entries 164, 165). The state of the bus lines does not matter (entry 164).
- **Only 0x21 resets, never 0x20,** even with the solenoid connectors swapped (entries 134, 142).
- **The window is the clamp diodes' conduction time:** six coils reset up to 0.8 ms after a 0.1 ms pulse and up to 2.2 ms after a 5 ms one (entries 167, 179).
- **A small diode current is enough.** Three coils reset only at about 7 to 16 mA each, not at 22 to 40 mA (entries 188, 204; currents from the fitted model, not measured).
- **Borderline cases drift with use,** so comparing them needs a fixed rest first (entry 186).

**The supply across the expander** (100 MHz scope, probe with ground spring on pins 16 and 8; entries 225 to 232):

| | Without the capacitor | With 100 nF across the pins |
|---|---|---|
| Supply swing at the switch-on (rest 4.88 V) | 3.5 V to 6.2-6.7 V, about 150 ns at 40 MHz | 4.5 V to 5.3 V |
| Resets, six-coil sequence | 100 in 100 | 0 in 7400 |

- On 2026-11-27 a control with tip and spring on one wire showed at most 0.1 V, and the burst started about 60 ns before the chip released its outputs (entries 226, 228); see the caution below.
- **With the capacitor on (2026-11-30, samples, trigger fixed to the event):** the only thing on the supply at the switch-on is the supply loop ringing by itself at 2.3 MHz, 60 mV at first, and only when the coils' current is flowing; nothing from rest. So what strikes the loop needs the coils' current.
- **Confirmed on 2026-11-30 with a checked ground and a twisted pair:** without the capacitor the supply across U3 swings from 3.5 to 6.7 V at the switch-on that resets (a cycle or two, roughly 30 to 50 MHz, some 40 ns after the first movement), and only 0.3 to 0.4 V either way at the switch-on from rest; the capacitor reduces the first to about 0.7 V peak to peak and leaves the second as it is. A probe whose ground spring does not make contact reads 2 to 3 V of ringing at every switch-on with nothing across it, which explained the day's confusing readings.
- **Solenoid wires doubled (2026-12-01):** no change to the swing across U3, the resets (still every time) or the radiated ringing's 28 MHz, so the wires to the coils are not what sets it.
- **A 16 mm wire from C6's 5 V pad to U3 pin 16 (2026-12-01), capacitor off, track left in place: resets stop (0 of 100, from 100 of 100), and the swing at the switch-on falls from 2.6 V to 0.47 V peak to peak.** The 76 mm 5 V route to U3 is what lets the switch-on shake its supply.
- **The swing's size does not decide which trial resets (2026-11-30, scope recording of consecutive trials):** on the edge, trials that reset and trials that do not have the same peak (6.00 V) and dip (3.8 V). At first they alternate, reset then not: the outcome depends on the trial before. Something left by a reset, lasting at least 40 ms, matters.
- Its dips stay above the datasheet's power-on reset voltage (2.4 V at most), which is given for a slow supply only. Its peaks exceed the 6 V absolute maximum.
- The expander's ground jumps 1 to 1.5 V against the I2C connector's ground at the same instant (entry 229). Not yet measured with the capacitor on.
- These captures are screen pictures only; samples are saved from now on.

**The layout** (revision G, entries 182, 194, 195). The expander that resets has the longer path to its capacitor; that this is the cause is inference.

| | 0x21 (resets) | 0x20 (never resets) |
|---|---|---|
| Capacitor to supply pin | 76 mm, passing over the driver | 39 mm, under the chip |
| Capacitor to ground pin | 10 mm | 8 mm |
| Driver's ground return | about 200 mm | about 150 mm |

![Copper routes from each expander to its capacitor](journal/layout-decoupling-paths.png)

**The coils.** 150 Ω, about 53 mA at 9 V, about 225 mH in total; the inductance at the very start is not fixed by the captures (60 to 170 mH all fit, entry 204).

## Open questions

- **How the burst resets the chip:** a fast dip to 3.5 V, the swing above 6 V, or a dip narrower and deeper than the scope shows.
- **What excites the burst.** The simulations (entries 207, 208, 234) have the right resonance (the 76 mm track against the chip) but not the right excitation: to match the supply burst they need a ground jump of 9 to 10 V where 1 to 1.5 V was measured. They also cannot explain why a small diode current is enough.
- **Why UMW parts and reportedly not TI ones.** No TI parts to compare. UMW's datasheet asks for 10 µF at the supply pin; the board has 1 µF (C6) 76 mm away (entry 233).
- **Whether the capacitor's value or its place matters:** 10 µF at C6 is to be tried; the model says it should change nothing.

## Next steps

Each is followed by a rerun of the threshold table (about a minute). Numbers are kept from earlier versions of this file.

1. Capacitor across pins 16 and 8 of the 0x21 expander: **done** on the bench board. Remaining: the machine's board, a longer run, the ground jump with the capacitor on.
2. Driver ground wired straight to the supply jack, twisted with a wire from its clamp pin to 9 V.
3. Schottky diodes (1N5819, in hand) across the coils, with the 100 nF capacitor taken off: do the resets stop?
4. Coil current measured with a current-sense amplifier (entry 203).
5. Fast-scope captures around a reset: **partly done**; a port pin at the chip and the data pin remain.
6. Three coils at seven gaps, scope on the supply pin: is the burst largest at the gaps that reset? (entries 188, 191)
7. Re-measure, after a fixed rest, whether coils left off make a reset less likely.
8. Reset rates in the expander's high-speed mode (entry 210); firmware and script ready.
9. Clamp diodes' reverse recovery measured through a 1 Ω shunt in the clamp track (entry 212).
10. Several coils on one driver output (entry 213).
11. Several driver outputs on one coil (entry 214).
12. Provoke the reset without coils, by injecting into a port pin or dipping the supply (entries 219, 221).
13. Captures to find what excites the burst, triggered from D12: first with the capacitor on, then without (journal notes of 2026-11-28).

## State of the equipment

- Bench board: 100 nF fitted on the 0x21 expander; its controller runs the edge-test sketch. The machine's controller runs the AYAB firmware (entry 187).
- Scope (Rigol DHO814): on the network over Wi-Fi, driven with `tools/dho.py`.

## Where things are

| | |
|---|---|
| [JOURNAL.md](JOURNAL.md), [journal/](journal/) | the record of every run, with pictures |
| [tools/](tools/) | scripts for the boards, the supply, the scope and the analysis |
| [edgetest/](edgetest/) and the other sketch folders | test firmware |
| [captures/](captures/) | raw scope captures and result tables |
| [datasheets/](datasheets/) | expander, driver and INA180 datasheets |
| [sim/](sim/) | coil and driver models for ngspice and LTspice |
| `src/ayab/pcfprobe.cpp` in the firmware | the probe that runs from hardware-test mode (version 8) |
