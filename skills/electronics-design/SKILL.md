---
name: electronics-design
description: "Use when designing electronics, PCBs, embedded firmware, FPGA, power electronics, RF, or sensors with the KiCad MCP. Covers requirements, IC selection, schematic and layout review, ERC/DRC, BOM, firmware architecture, and test plans."
---

## KiCad MCP flow (electronics agent)
1. Create the project under `<worktree>/hardware/<name>/` and call the server's `set_project` tool with that directory first (the server holds one active project; call it again after pauses).
2. Schematic: add symbols with real footprints, name nets, run ERC, fix every error.
3. Layout: outline and connectors from the interface table first, then placement, planes, routing, DRC, fix every error.
4. Export: BOM (verified part numbers only), Gerber/drill/position files, schematic PDF. Quote the ERC/DRC counts from real runs; never write "DRC clean" without a run.
5. If `kicad-cli` or the server is missing, say so and deliver design documents and BOM only.

## Requirements capture

Before any design work, establish:
- Supply voltage(s) and current budget (mA per rail)
- Interface protocols required (I²C, SPI, UART, CAN, USB, Ethernet, RF band)
- Operating temperature range and environment (humidity, vibration, ingress protection)
- Target process: FDM prototype / PCB one-off / small batch / production
- Regulatory constraints (CE, FCC, IEC 62368 safety class)
- Firmware language and RTOS preference

## IC selection checklist

For every active component:
- [ ] Datasheet section read for key specs (Vcc range, Icc, communication interface timing, Abs Max ratings)
- [ ] Availability: LCSC/Digi-Key stock and lead time
- [ ] Comparable alternatives noted for supply-chain resilience
- [ ] Footprint verified against PCB library

## Schematic review checklist

- [ ] All power pins decoupled: 100 nF ceramic + 10 µF bulk within 0.5 mm
- [ ] Pull-ups on open-drain lines sized for speed vs. drive strength
- [ ] Reset/enable pins not floating
- [ ] Crystal load capacitors calculated: `CL = 2 × (Cext - Cstray)`, Cstray ≈ 3–5 pF
- [ ] USB D+/D− differential pair length-matched, 90 Ω differential impedance
- [ ] TVS on external connectors and long wires
- [ ] Programming/debug header present (SWD/JTAG/UART boot)
- [ ] Test points on critical nets

## Power budget arithmetic

```
Total ICC = Σ (device Icc × duty cycle) + leakage
Battery capacity (mAh) / Total ICC (mA) = runtime (h)
Thermal: P_diss = Vdrop × I; Tj = Ta + P_diss × Rθja; must be < 0.8 × Tj_max
```

## Firmware architecture template

```
main()
  ├── HAL_Init() — clocks, peripherals
  ├── RTOS_Init() — heap, scheduler
  ├── Task: comms_task — handles all protocol I/O
  ├── Task: control_task — state machine, sensor fusion
  ├── Task: logging_task — UART/USB CDC debug
  └── ISR: peripheral_IRQHandler — minimal work, posts to queue
```

- Never block in ISR. Use queues or semaphores.
- Stack depth: measure with `uxTaskGetStackHighWaterMark()`.
- Watchdog enabled from day one.

## Test plan template

| Test | Setup | Expected | Pass criterion |
|---|---|---|---|
| Power-on | Apply Vcc at 3.3 V | LED blink at 1 Hz | Oscilloscope confirms 1 Hz ± 5% |
| I²C comms | Write 0xAA to register 0x10, read back | 0xAA | Logic analyser confirms ACK and data |
| Thermal | 70 °C ambient, full load | Tj < 110 °C | IR camera or thermocouple |
| Watchdog | Stall control_task | Reset within 500 ms | Logic analyser on NRST pin |

## Derating rules (always apply)
- Capacitor voltage: working voltage ≤ 50% rated (ceramic X5R/X7R) due to DC bias derating
- Resistor power: use ≤ 50% rated
- MOSFET Vds: use ≤ 80% rated
- Temperature: component junction ≤ 80% rated Tj_max
