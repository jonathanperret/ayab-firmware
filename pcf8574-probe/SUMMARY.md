# PCF8574 expander resets: findings and status

Last updated: 2026-11-28. The full record, run by run, is in [JOURNAL.md](JOURNAL.md); entry numbers below refer to it.

## The problem

On the AYAB interface board (two PCF8574 port expanders at 0x20 and 0x21, each feeding a ULN2803 driver and eight solenoid coils), the expander for solenoids 8-15 sometimes ends up with all eight outputs on. It happens on a knitting machine when the firmware writes to the expanders in the style of an MCP23008 (a register byte, then the data), and not when it writes single bytes. Both the expanders and the drivers on the affected boards are UMW parts.

## Where things stand

- **The trigger is established** and reproduces every time on two boards, with the machine's solenoids and with a set of seven on the bench (entries 127, 145, 167).
- **A firmware workaround exists:** writing single bytes never produces the trigger.
- **How the event reaches the expander:** most likely through its supply pins. A 100 nF capacitor directly across them stops every reset sequence tried, on the bench board (2026-11-27, entries 231, 232). Still to do: the machine's board, and a longer run.
- **The faster oscilloscope has arrived** and shows a real burst on the expander's supply at the time of the resets. Its dips stay well above the reset voltage listed in the datasheet, and its peaks exceed the part's absolute maximum supply voltage (see below).
- **Next steps are hardware and scope captures;** the diodes are still awaited.

## What is established

**The trigger.** The expander at 0x21 resets when four or more of its outputs that have coils attached are switched on in the same write, while the driver's clamp diodes are still carrying those coils' current from a switch-off shortly before.

| Sequence on 0x21 | Result | Entries |
|---|---|---|
| Four or more coils switched off and back on together within the window | resets every time | 134, 153, 167 |
| The same coils switched back on three at a time, 90 µs apart | never resets | 181, 186 |
| Switch-off only, or switch-on from rest, any number | never resets | 132, 134 |
| Outputs with no coil attached | do not count towards the four | 167 |
| Outputs held on throughout | make no difference | 139, 146 |

- **Why the MCP23008-style write does it:** its first byte is applied to the outputs as data, so the outputs go off and come back on about 90 µs later (entries 127, 132).
- **The reset happens at the clock edge that switches the outputs on.** The expander stops acknowledging in the middle of that bit and then behaves as after power-on: all outputs high, bus interface idle, normal operation afterwards (entries 164, 165).
- **The state of the bus lines does not matter.** Bit-banging the write, with the lines held in different states around the acknowledge bit, changes nothing (entry 164).
- **Only 0x21 resets, never 0x20,** even with the solenoid connectors swapped (entries 134, 142).
- **The window follows the clamp diodes' conduction.** The coils keep discharging through the diodes for about 1.4 ms after 0.1 ms on and 3.5 ms after 5 ms on; six coils reset up to about 0.8 ms and 2.2 ms respectively (entries 167, 179).
- **It does not take a large diode current.** Six coils reset with only a few milliamperes in each diode. Three coils reset only with a small current (about 7 to 16 mA each) and not with a large one (22 to 40 mA) (entries 188, 204; currents from the fitted model, not measured).
- **Borderline cases drift with use.** A sequence that sits on the threshold resets every time on a rested board and less often after a minute of continuous switching (entry 186). Comparisons of borderline cases need a fixed rest first.

**The coils.** 150 Ω each, about 53 mA at 9 V. A model fitted to the voltage captures gives a total inductance of about 225 mH (211 to 234), and needs a second element to fit: part of that inductance only comes in after about a millisecond, as expected of a coil on solid iron. How large the inductance is at the very start is not fixed by these captures (60 to 170 mH all fit); a direct current measurement is to decide (entry 204). Neighbouring coils are weakly coupled through the common armature.

## What the board layout shows

Read from the layout file; these are facts about the copper, and their link to the reset is inference (entries 182, 194, 195). The file read was revision F (branch `bom-update` of ayab-hardware); the boards are revision G (branch `interface-910-fix`). Compared on 2026-11-28: the two differ only by the controller (AREF no longer joined to 5 V) and along the lower edge; nothing around the expanders, their drivers or their capacitors changed, and the lengths below are the same in both.

| | Expander at 0x21 (resets) | Expander at 0x20 (never resets) |
|---|---|---|
| Path from its capacitor to its supply pin | 76 mm, passing over the driver | 39 mm, under the chip |
| Path from its capacitor to its ground pin | 10 mm | 8 mm |
| Its driver's ground return to the supply | about 200 mm, past the controller's ground point | about 150 mm, straight to the ground bus |
| Address pins | one at 5 V, two at ground | all three at ground |

![Copper routes from each expander to its capacitor](journal/layout-decoupling-paths.png)

## Not established

- **The way in.** Candidates: the supply across the expander collapsing for tens of nanoseconds; a jump of its ground against the controller's; a disturbance through the port pins, which connect straight to the driver's inputs. Simulations built on the layout's track lengths (entries 207, 208) show that switching the outputs on while the coils' current still flows must itself produce a pulse in the 9 V and ground tracks, as that current moves from the clamp diodes to the driver: about 30 A/µs, enough to move the expander's ground by a volt or two against the controller for some tens of nanoseconds. With that alone the 5 V across the expander stays within a few hundredths of a volt; if the clamp diodes' reverse recovery also ends abruptly, the model has it swinging by a volt or more. The model orders the cases by coil current and so cannot explain why three coils reset at small currents and not at large ones. These are models with an assumed reverse recovery for the clamp diodes, which no datasheet gives; they are not measurements. Set against the scope's readings afterwards (entry 234), the model matches the measured supply burst (size, about 50 MHz against 40) only with a reverse recovery of 30 to 40 ns, and then it needs the expander's ground to jump 9 to 10 V where 1 to 1.5 V was measured; with the ground jump right, its supply hardly moves. So it has the right resonance (the 76 mm track against the chip) but not the path by which that loop is excited: coupling between tracks and the expander's own switching current are not in it.
- **What exactly the driver does at that instant.** A current pulse through diodes that are still conducting fits most of the evidence, but not the finding that a small diode current is enough.
- **Why the UMW parts and reportedly not the TI ones.** No TI parts are available to compare. A lead (entry 233): UMW's datasheet recommends a 10 µF capacitor at the supply pin, where this board has 1 µF (C6) 76 mm of track away; TI's promises that a supply glitch down to 1.2 V for 1 µs does no harm, far worse than the burst measured here.
- **Whether the value or the place of the capacitor matters.** 100 nF at the pins cures it; 10 µF at the existing C6 position (1 µF today) is to be tried; the model of the supply loop says it should change nothing, so a cure there would refute the model.

Measurements so far cannot decide these. The oscilloscope used (20 MHz, 16 million samples per second) shows bursts of a few samples at the right instant, on the expander's supply pin, on its ground against the controller's, and on the driver's clamp rail, but they cannot be told apart from pickup in the probe leads (entries 169, 171, 183, 191).

## First results with the faster oscilloscope (2026-11-27)

The Rigol DHO814 (100 MHz, 1.25 GSa/s) is in use, driven over USB from the Raspberry Pi with `tools/dho.py`. Probe with its ground spring across wires soldered to pins 16 and 8 of the 0x21 expander, while the six-coil sequence resets it every time (entries 225 to 229).

- **The supply across the expander really moves.** A burst about 150 ns long, ringing at about 40 MHz, takes it from its resting 4.88 V down to about 3.5 V and up to 6.2 to 6.7 V.
- **It is not probe pickup.** With tip and spring on the same wire the probe shows at most 0.1 V.
- **Its dips stay above the reset voltage listed in the datasheet.** In about 500 consecutive trials that all reset, the supply did not cross 3.0 V; the UMW datasheet lists a power-on reset voltage of 1 V typical, 2.4 V at most. That row has no conditions: the datasheet says nothing about fast or short dips and does not promise that the chip keeps its state above 2.4 V, so the comparison holds for a slow supply only (journal note of 2026-11-28). A dip of a few nanoseconds would also escape this scope.
- **Its peaks exceed the part's absolute maximum.** The UMW datasheet gives 6 V as the absolute maximum supply voltage; the peaks of 6.2 to 6.7 V are above it for about 10 ns at a time, at every reset. With the capacitor below fitted the peak is 5.27 V.
- **The burst is at the reset.** It belongs to the switch-on, starts about 60 ns before the chip lets go of its outputs, and the switch-off 95 µs earlier leaves only a small mark (entry 228).
- **The expander's ground jumps against the rest of the board at the same instant:** 1 to 1.5 V in each direction against the I2C connector's ground, about three times what that probe's ground wire picks up by itself (entry 229). Seen from the chip, the bus lines move by that much.
- **A 100 nF ceramic capacitor soldered across pins 16 and 8 of the expander stops the resets** of the six-coil sequence: 0 in 7400 trials, against 100 in 100 before (entry 231; the 9 V supply confirmed on throughout by the user, who could hear the solenoids). The swing of the supply across the chip drops from 3.5-6.7 V to 4.5-5.3 V. The harder sequences and the whole threshold table then gave no reset either: 1700 trials, covering every case that used to reset (entry 232).
- **So the supply across the chip is the likely way in.** How it resets the chip is open: a fast dip to 3.5 V, which the datasheet does not rule out as a cause; the swing above the 6 V absolute maximum; or a dip narrower and deeper than this scope shows. Whether the ground jump is unchanged by the capacitor, which would clear it, is not measured yet.
- **Limit of these captures:** they were kept as screen pictures with the scope's own minimum and maximum readings; no sample data was downloaded, so they cannot be re-analysed. Samples are to be saved with every capture from now on. The scope will probably be on the network next time, not on the Pi's USB.

## Ideas raised and withdrawn

- "The port pin goes 0.6 V below ground after a switch-off": an uncompensated probe (entries 172, 173).
- "The reset needs the controller to hold a bus line low": ruled out by the bit-banged write (entry 164).
- "A probe on the clock line makes the board more prone to reset": it was the drift with use (entry 186).
- "The current pulse grows with the diode current and adds up across outputs": contradicted by the small-current finding (entry 188).

## Next steps

In order, each followed by a rerun of the threshold table, which takes about a minute:

1. (Done on 2026-11-27 with 100 nF: no reset since, entries 231, 232. Still to do: the machine's board, a longer run, and the ground jump captured with the capacitor on.) A ceramic capacitor directly between pins 16 and 8 of the 0x21 expander. Tests the supply-collapse idea; would also be a one-part fix. The simulations predict no effect unless the clamp diodes' reverse recovery ends abruptly (entries 207, 208, 211), so the outcome says which it is.
2. A wire from the driver's ground pin straight to the ground pad by the supply jack, twisted with one from its clamp pin to the 9 V pad. Tests the ground-return idea.
3. Schottky diodes across the coils. Tests whether the driver's own clamp diodes are the source.
4. Coil current measured with a current-sense amplifier in the coils' common supply wire: replaces the calculated currents with measured ones and settles the inductance. Hold five coils on throughout and pulse a sixth, so the amplifier works inside its specified range (entry 203).
5. (Partly done on 2026-11-27, entries 225 to 230; a port pin measured at the chip and the data pin remain.) With the faster oscilloscope and short probe grounds: the expander's supply pin, its ground against the controller's, and a port pin, in the microsecond around a reset.
6. Tell a real disturbance on the expander's supply pin from pickup in the probe leads. Three coils are switched off, then back on after a gap; the run repeats this for seven gaps from 0.2 to 3.2 ms while the scope watches the supply pin. With three coils the short gaps (large coil current) never reset and the middle gaps (small current) always do (entry 188). Pickup should shrink as the current shrinks; if the burst is instead largest at the gaps that reset, it is real and tied to the reset (entry 191).
7. Re-measure, after a fixed rest, the earlier observation that coils left off make a reset less likely.
8. Compare reset rates with the expander in its high-speed mode, where its bus input filters are at their fast setting (entry 210). Needs no parts; firmware and script are ready. More resets in that mode would implicate the bus inputs.
9. Characterise the driver's clamp diodes on the bench board: cut the 9 V track to its clamp pin (a single 1 mm track, entry 212), bridge the cut with about 1 Ω, and measure the diode current there while a coil discharges and is switched back on. Gives the reverse recovery that the simulations have to assume; the fast part needs the new scope.
10. Several coils on one driver output (entry 213): four coils on one output, or two each on two or three outputs. Tells whether the threshold of four counts outputs or coil current. Wiring only; within the driver's 500 mA per output.
11. Several driver outputs tied onto one coil, and all outputs tied onto all coils (entry 214): with the coil current fixed by the wiring, the pattern chooses how many outputs switch. With step 10 this separates the number of outputs from the current switched.
12. Provoke the reset directly, without coils (entry 219): from a controller pin through a capacitor, pull a port pin below ground or above 5 V, and, with the supply pin fed through a resistor, dip the supply for a chosen time. Gives the shortest dip and the smallest injected current that reset the chip, so each candidate way in can be tested alone. The supply pin of the 0x21 expander can be isolated with one cut of the top-side track that feeds it (entry 221).
13. Captures to find what excites the supply burst, with samples and the scope triggered from a controller pin (D12, now driven by the edgetest firmware). In order: with the capacitor still on, to see whether the remaining ripple is slow (the loop was struck once) or still at 40 to 55 MHz (the source itself oscillates); then without it: the resetting switch-on, the switch-on from rest, the same probe across C6's pads, and the coils unplugged. Details and what each candidate predicts are in the journal's notes of 2026-11-28.

Waiting on, ordered: Schottky diodes (1N5819). The ceramic capacitors have arrived; a 100 nF one is fitted on the bench board's 0x21 expander.

## State of the equipment

- The bench board's controller runs the edge-test sketch, not the AYAB firmware. The machine's controller was flashed back to the AYAB firmware by the user after the session of 2026-11-22 (entry 187).
- The yellow probe still overshoots by about 7 % after trimming; the blue one is good.

## Where things are

| | |
|---|---|
| [JOURNAL.md](JOURNAL.md), [journal/](journal/) | the record of every run, with pictures |
| [tools/](tools/) | scripts for the boards, the supply, the scope and the analysis |
| [edgetest/](edgetest/) and the other sketch folders | test firmware |
| [captures/](captures/) | raw scope captures and result tables |
| [datasheets/](datasheets/) | the UMW, TI and ST driver datasheets, the UMW and TI expander datasheets, the INA180 |
| [sim/](sim/) | the slow model of a coil and its driver channel, for ngspice (`coil_driver.cir`) and LTspice (`coil_driver.asc`); `tools/ltspice_run.py` runs an LTspice schematic in the background and reads the results back |
| `src/ayab/pcfprobe.cpp` in the firmware | the self-contained probe that runs from hardware-test mode (version 8) |
