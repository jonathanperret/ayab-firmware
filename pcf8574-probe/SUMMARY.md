# PCF8574 expander resets: findings and status

Last updated: 2026-12-03. The full record is in [JOURNAL.md](JOURNAL.md); entry numbers below refer to it, dates to its later, unnumbered entries.

## The problem

On the AYAB interface board (two PCF8574 port expanders at 0x20 and 0x21, each feeding a ULN2803 driver and eight solenoid coils), the expander for solenoids 8-15 (U3, 0x21) sometimes ends up with all eight outputs on. It happens when the firmware writes to the expanders in the style of an MCP23008 (a register byte, then the data), and not when it writes single bytes. The expanders and drivers on the affected boards are UMW parts.

## Where things stand

- **Cause found:** U3's 5 V reaches it from its capacitor C6 by a 76 mm detour. A short path between C6 and pin 16 stops the resets on the bench board (2026-12-01).
- **Firmware workaround:** writing single bytes never triggers it.
- **Repair for existing boards:** a 10 µF 0805 capacitor from U3 pin 16 to the through via just to its right (U3's ground, at U5 pin 9). No resets on the bench board in any test (2026-12-01).
- **Layout fix (rev G, ayab-hardware branch interface-910-fix, PR #78):** C6 moved to just below U3 pin 16. U2's 5 V via moved beside C5 as well. Gerbers and pick-and-place regenerated (2026-12-02). Not yet built.

## What is established

**The trigger.** U3 resets when four or more of its outputs with coils attached are switched on in the same write, while the driver's clamp diodes still carry those coils' current from a switch-off shortly before. The MCP23008-style write does exactly this: its first byte is applied to the outputs as data, so they go off and come back on about 90 µs later (entries 127, 132).

| Sequence on 0x21 | Result | Entries |
|---|---|---|
| Four or more coils switched off and back on together within the window | resets every time | 134, 153, 167 |
| The same coils switched back on three at a time, 90 µs apart | never resets | 181, 186 |
| Switch-off only, or switch-on from rest, any number | never resets | 132, 134 |
| Outputs with no coil attached | do not count towards the four | 167 |
| Outputs held on throughout | make no difference | 139, 146 |

- The reset happens at the clock edge that switches the outputs on; the chip then behaves as after power-on (entries 164, 165).
- Only 0x21 resets, never 0x20, even with the solenoid connectors swapped (entries 134, 142).
- The window is the clamp diodes' conduction time: up to 0.8 ms after a 0.1 ms pulse, 2.2 ms after a 5 ms one (entries 167, 179).

**The supply across U3 at the switch-on** (DHO814, twisted pair on pins 16 and 8, ground checked):

| Bench board | Swing across U3 | Resets |
|---|---|---|
| as built (C6 1 µF, 76 mm away) | 3.5 V to 6.7 V, a cycle or two at 30 to 50 MHz | every time |
| 100 nF across pins 16 and 8 | about 0.7 V peak to peak | 0 in 9100 (entries 231, 232) |
| 16 mm wire from C6's 5 V pad to pin 16, nothing else added | 0.47 V peak to peak | 0 in 47,100 over 30 minutes; 0 of 300 at every gap tried (2026-12-01) |
| 10 µF from pin 16 to the via at U5 pin 9 (the layout fix's loop) | not measured | 0 in every test: automatic loop, six coils, mode-10 gaps (2026-12-01) |

- The wire adds no capacitor: C6 is unchanged, only its path to pin 16 is shorter. So the capacitor's place matters, not its value.
- Doubling the solenoid wires, rearranging the bench, coiling the 9 V wires or powering the controller from a mains adapter changed neither the resets nor the swing (2026-12-01).
- Without a fix, the swing's peaks exceed the 6 V absolute maximum; its dips stay above the 2.4 V power-on reset level. On the edge of resetting, the outcome depends on the trial before, not on the swing's size (2026-11-30).

**The layout.** Supply loop of each expander (capacitor to pin 16, plus pin 8 to the capacitor), along the copper (2026-12-02):

| | U3 (C6) | U2 (C5) |
|---|---|---|
| rev G as built | 75.0 + 9.3 = 84.4 mm | 40.0 + 6.9 = 46.9 mm |
| rev G with the fix | 2.4 + 26.8 = 29.2 mm | 26.7 + 5.6 = 32.3 mm |
| bench wire (stopped the resets) | about 16 + 10 = 26 mm | |

U3's ground was already a dead-end branch from the via at U5 pin 9 before the change, so moving C6 there does not tie U3 any closer to U5's ground current.

## Open questions

- **How the swing resets the chip:** the overshoot above 6 V, the fast dip, or something left by a previous reset (the trial-to-trial dependence).
- **Why UMW parts and reportedly not TI ones.** No TI parts to compare. UMW's datasheet asks for 10 µF at the supply pin (entry 233).
- **The I2C margin:** U3's ground jumped 1 to 1.5 V against the controller's ground at the switch-on (entry 229). That still shifts the bus levels U3 sees after the fix. Not measured since.

## Next steps

1. Finish the 30-minute run on the rework: it stopped after 4,000 trials (0 resets) when the controller's USB port vanished (2026-12-01).
2. The rework on the machine's board, with the AYAB firmware knitting.
3. The ground jump between the via at U5 pin 9 and the controller's ground, with the rework on.
4. Boards built from the new layout: the same tests.

## State of the equipment

- Bench board: 10 µF rework fitted on U3; direct wire, probe stubs and the 100 nF across the pins removed; C6 1 µF in its original place. Its controller runs the edge-test sketch; its USB port was gone at the end of 2026-12-01.
- Machine's controller: AYAB firmware (entry 187).
- Scope (Rigol DHO814, 100 MHz): on the network over Wi-Fi, driven with `tools/dho.py`.

## Where things are

| | |
|---|---|
| [JOURNAL.md](JOURNAL.md), [journal/](journal/) | the record of every run, with pictures |
| [tools/](tools/) | scripts for the boards, the supply, the scope, the layout pictures and the analysis |
| [layout/](layout/) | the C6 change as a diff against the rev G layout |
| [edgetest/](edgetest/) and the other sketch folders | test firmware |
| [captures/](captures/) | result tables and capture summaries; the raw samples (.npz, .csv) stay on the bench Mac, outside git |
| [datasheets/](datasheets/) | expander, driver and INA180 datasheets; the Rigol manuals stay on the bench Mac, outside git |
| [sim/](sim/) | coil and driver models for ngspice and LTspice |
| `src/ayab/pcfprobe.cpp` in the firmware | the probe that runs from hardware-test mode (version 8) |
