# RADIAN

> *Computed, not recorded.*

**RADIAN is a polyphonic physical-modeling synthesizer in structural VHDL. It solves a lossy 2D wave equation on an FPGA mesh of Q1.23 arithmetic cells, and an amplitude-dependent "chaos injection" term stiffens the mesh under load so that hard strikes bend upward in pitch and bloom into inharmonic partials.** You play it over MIDI or 1V/oct CV, shape it with recallable presets and a six-knob front panel, and it streams stereo audio out over I2S.

[![GHDL CI](https://github.com/KrasForge/Courant/actions/workflows/ghdl-ci.yml/badge.svg)](https://github.com/KrasForge/Courant/actions/workflows/ghdl-ci.yml)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Status](https://img.shields.io/badge/status-simulation--verified%2C%20pre--hardware-orange)](#limits--non-goals)

[See It](#see-it) · [Quick Start](#quick-start) · [Architecture](#architecture) · [Verification](#capabilities--verification) · [Benchmarks](#benchmarks) · [Limits](#limits--non-goals) · [Docs](docs/README.md)

<sub>RADIAN was developed as **Courant** (after the Courant number that governs its stability), which is why the repository and some file paths still use that name.</sub>

---

## See It

<p align="center">
  <img src="docs/media/images/case_hero.png" alt="RADIAN desktop instrument: six knobs, push encoder, MIDI DIN and five patch jacks on a red front panel in a black case" width="820">
</p>

```text
$ make -C sim
Building: adc_mcp3208_tb
...
Running: boundary_tb
../src/tb/boundary_tb.vhd:154:5:@3625ns:(report note): boundary_tb: all checks passed (fixed + free, 60 steps, 0 mismatches)
...
Running: cdc_word_tb
../src/tb/cdc_word_tb.vhd:145:5:@6655ns:(report note): cdc_word_tb: all checks passed (16 words each way, no loss or corruption across async clocks)
...
Running: latency_tb
../src/tb/latency_tb.vhd:179:5:@595ns:(report note): latency_tb [A] compute latency (mesh_resonator OS=4): 27 system cycles = 270 ns at 100 MHz (1% of the 2083-cycle sample budget)
../src/tb/latency_tb.vhd:221:5:@806490ns:(report note): latency_tb [B] end-to-end latency (top_resonator over I2S): 2 audio frames from input strike to first output response (I2S in 1 frame + compute + I2S out 1 frame + CDC; no block buffering)
../src/tb/latency_tb.vhd:233:5:@806490ns:(report note): latency_tb: all checks passed (compute latency 27 cycles sub-sample; end-to-end 2 frames, no buffering)
...
Running: mesh_impulse_tb
../src/tb/mesh_impulse_tb.vhd:157:5:@7705ns:(report note): mesh_impulse_tb: all checks passed (128 steps, bit-exact vs reference, L/R symmetric)
...
Running: mesh_resonator_tb
../src/tb/mesh_resonator_tb.vhd:128:5:@71705ns:(report note): mesh_resonator_tb: all checks passed (OS=4, 256 frames, decimated output bit-exact)
...
```

*`make -C sim` builds and runs every self-checking testbench in [`src/tb/`](src/tb/) under GHDL; the excerpt above is unedited output from that run, trimmed to a few representative lines. CI runs the same command on every push.*

### Listen

These clips come **out of the RTL**. A cycle-accurate Verilator build of `synth_top` (4 voices, 8×8 mesh, 4× oversampling, time-multiplexed) receives each score as bit-level serial MIDI at 31250 baud. Note mapping, voice allocation, the polyphonic meshes, mixer, DC blocker, clock-domain crossing and I2S serialiser all run in it, and its 24-bit I2S output is captured. Each clip gets one constant gain to peak at −1 dBFS, with no EQ, compression, reverb or editing. **They are not hardware recordings**: the FPGA has not been brought up yet. Click a ▶ link or a spectrogram and the clip plays in your browser.

| Clip | What you hear | Listen |
| :--- | :--- | :--- |
| **Gong Chorale** | A-minor chord progression on the gong preset. 3–4 voices ring into each other | [▶ `rtl_gong_chorale.mp3`](https://cdn.jsdelivr.net/gh/KrasForge/Courant@a1daff8e3a3599e712c28fc31fcfe1d983a12df5/docs/media/audio/rtl_gong_chorale.mp3) · 13 s |
| **Chaos Swell** | One held gong chord while CHAOS is turned up live over the control bus and back down | [▶ `rtl_chaos_swell.mp3`](https://cdn.jsdelivr.net/gh/KrasForge/Courant@a1daff8e3a3599e712c28fc31fcfe1d983a12df5/docs/media/audio/rtl_chaos_swell.mp3) · 12 s |
| **Plate Arpeggio** | Rolling pentatonic arpeggios on the plate preset with overlapping held notes, 112 BPM | [▶ `rtl_plate_arpeggio.mp3`](https://cdn.jsdelivr.net/gh/KrasForge/Courant@a1daff8e3a3599e712c28fc31fcfe1d983a12df5/docs/media/audio/rtl_plate_arpeggio.mp3) · 11 s |
| **Mallet Groove** | Marimba-like line on the damped drum preset over a held bass, 120 BPM | [▶ `rtl_mallet_groove.mp3`](https://cdn.jsdelivr.net/gh/KrasForge/Courant@a1daff8e3a3599e712c28fc31fcfe1d983a12df5/docs/media/audio/rtl_mallet_groove.mp3) · 10 s |
| **Berlin Voltage** | Dry EBM / industrial pulse, 132 BPM | [▶ `rtl_berlin_voltage.mp3`](https://cdn.jsdelivr.net/gh/KrasForge/Courant@f79031551d7316b354aa7c6243a771c9426d3952/docs/media/audio/rtl_berlin_voltage.mp3) · 10 s |
| **Oxide Dub** | Free-boundary metallic dub with long tails, 96 BPM | [▶ `rtl_oxide_dub.mp3`](https://cdn.jsdelivr.net/gh/KrasForge/Courant@f79031551d7316b354aa7c6243a771c9426d3952/docs/media/audio/rtl_oxide_dub.mp3) · 10 s |
| **Kreuz Rhythm** | Metallic polyrhythm with a tense finish, 150 BPM | [▶ `rtl_kreuz_rhythm.mp3`](https://cdn.jsdelivr.net/gh/KrasForge/Courant@f79031551d7316b354aa7c6243a771c9426d3952/docs/media/audio/rtl_kreuz_rhythm.mp3) · 10 s |

[![Gong Chorale spectrogram](docs/media/images/spectrogram_rtl_gong_chorale.png)](https://cdn.jsdelivr.net/gh/KrasForge/Courant@a1daff8e3a3599e712c28fc31fcfe1d983a12df5/docs/media/audio/rtl_gong_chorale.mp3)
[![Chaos Swell spectrogram: the band smears while CHAOS is up, then turns clean again](docs/media/images/spectrogram_rtl_chaos_swell.png)](https://cdn.jsdelivr.net/gh/KrasForge/Courant@a1daff8e3a3599e712c28fc31fcfe1d983a12df5/docs/media/audio/rtl_chaos_swell.mp3)
[![Plate Arpeggio spectrogram](docs/media/images/spectrogram_rtl_plate_arpeggio.png)](https://cdn.jsdelivr.net/gh/KrasForge/Courant@a1daff8e3a3599e712c28fc31fcfe1d983a12df5/docs/media/audio/rtl_plate_arpeggio.mp3)
[![Mallet Groove spectrogram](docs/media/images/spectrogram_rtl_mallet_groove.png)](https://cdn.jsdelivr.net/gh/KrasForge/Courant@a1daff8e3a3599e712c28fc31fcfe1d983a12df5/docs/media/audio/rtl_mallet_groove.mp3)

<sub>Rendered from the repaired RTL of 2026-09-16, the build behind [`docs/sound_engine_repair.md`](docs/sound_engine_repair.md). It predates the FX chain (drive, delay, chorus, reverb), the physical mallet and plate stiffness, so these clips are the dry resonator. Scores are in [`docs/media/scores/`](docs/media/scores/) ([`make_scores.py`](docs/media/scripts/rtl/make_scores.py) writes the first four). Rebuild the renderer from the current RTL with [`build_renderer.sh`](docs/media/scripts/rtl/build_renderer.sh); the whole 100 MHz system clock is simulated, so expect several minutes of CPU per second of audio. Each clip also has an `.mp4` (spectrogram with a moving playhead) in [`docs/media/audio/`](docs/media/audio/).</sub>

<details>
<summary>Chaos off vs. chaos on, and the mesh in motion</summary>

The same centre strike on the same 32×32 gong mesh in the float reference model ([`model/NLMesh2D.m`](model/NLMesh2D.m), the same update as the RTL), first linear ($\alpha = 0$), then with chaos injection ($\alpha = 0.42$). The linear mesh rings as a clean stack of fixed modes; with the amplitude-dependent term, energy smears across the band right after the hit and the partials bend as the mesh relaxes.

[![A/B spectrogram: identical strike, linear vs chaos injection](docs/media/images/spectrogram_chaos_ab.png)](https://cdn.jsdelivr.net/gh/KrasForge/Courant@main/docs/media/audio/chaos_ab.mp3)

The flat ceiling near 5 kHz is not a filter. It is the highest mode a 2D mesh can carry, $f_{\max} = \tfrac{f_s}{\pi}\arcsin(\gamma\sqrt{2}) \approx 4.9$ kHz for this gong's $\gamma^2 = 0.05$. A finer mesh for the same pitch raises $\gamma$ and lifts it.

Below, the same hard strike on both meshes, slowed about 800×. On the left the wavefront spreads at one speed. On the right the loud centre stiffens, runs ahead and breaks into fine ripples: those ripples are the inharmonic partials you hear.

<p align="center">
  <img src="docs/media/images/mesh_strike.gif" alt="Animated 32x32 FDTD mesh after a strike: linear vs chaos injection" width="720">
</p>

</details>

<details>
<summary>The hardware: two routed boards and the desktop case (renders)</summary>

The engine targets a two-board desktop/Eurorack instrument. A 160×100 mm, six-layer **Artix-7 mainboard** (XC7A50T, flash, clocks, PCM5102A DAC, MCP3208 CV/pot ADC, opto-isolated MIDI) carries a **panel/interface board** 19.99 mm above it on two 20-pin Samtec mezzanines. The panel has six knobs (TENSION · DECAY · CHAOS large, DRIVE · DELAY · REVERB small), a push encoder, the MODE switch, four LEDs and five patch jacks. **Neither board has been fabricated.** See [`hardware/CURRENT_DESIGN.md`](hardware/CURRENT_DESIGN.md) for what is and is not validated.

<p align="center">
  <img src="docs/media/images/stack_hero.png" alt="RADIAN board stack: the six-knob panel/interface board mated 20 mm above the Artix-7 mainboard" width="760"><br>
  <sub>The panel/interface board mated 19.99 mm above the Artix-7 mainboard.</sub>
</p>

<p align="center">
  <img src="docs/media/images/case_xray.png" alt="See-through render of the RADIAN case showing both boards, knobs and jacks inside" width="760"><br>
  <sub>See-through view of the desktop case with both boards and actual-part 3D models, rendered from the STEP assembly described in <a href="hardware/CURRENT_DESIGN.md"><code>hardware/CURRENT_DESIGN.md</code></a> (the STEP files are not committed). The case has not been built.</sub>
</p>

| Mainboard (top) | Panel / interface board (front) |
| :--- | :--- |
| ![Mainboard top view rendered from the native KiCad board](docs/media/images/mainboard_top.png) | ![Panel board front view rendered from the native KiCad board](docs/media/images/panel_top.png) |
| ![Mainboard 3D view](docs/media/images/mainboard_3d.png) | ![Panel board 3D view](docs/media/images/panel_3d.png) |

<p align="center">
  <img src="docs/media/images/stack_side.png" alt="Side view: Samtec terminal strips on the mainboard reaching into the panel sockets" width="640"><br>
  <sub>Side view: the mainboard's Samtec IPT1 posts reach into the panel's IPS1 sockets; the FPGA shows through the panel window.</sub>
</p>

**Open the 3D model:** [`courant_stack.stl`](docs/media/3d/courant_stack.stl) opens in GitHub's built-in 3D viewer. The coloured glTF files ([stack](docs/media/3d/courant_stack.glb), [mainboard](docs/media/3d/courant_mainboard.glb), [panel](docs/media/3d/courant_panel.glb)) open in any glTF viewer, Blender, or https://gltf-viewer.donmccurdy.com.

<sub>Every outline, drill, pad, track and component position is read from the native KiCad 10 boards. Component bodies are simplified parametric stand-ins sized from package datasheets and the knobs are illustrative, so treat these as layout previews, not mechanical CAD. Regenerate everything with [`docs/media/scripts/make_media.sh`](docs/media/scripts/make_media.sh).</sub>

</details>

<details>
<summary>Contents</summary>

- [Why This Exists](#why-this-exists)
- [Quick Start](#quick-start)
- [Architecture](#architecture)
- [Capabilities & Verification](#capabilities--verification)
- [Benchmarks](#benchmarks)
- [Limits & Non-Goals](#limits--non-goals)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Roadmap](#roadmap)
- [Documentation, References & License](#documentation-references--license)

</details>

---

## Why This Exists

Physical-modeling synthesis on a CPU walks the grid node by node, so cost grows with mesh size, latency is set by the host's audio buffer, and per-node non-linearity is usually the first thing cut to save cycles. A 2D mesh is embarrassingly parallel: every node runs the same small update each time step, reading only its four neighbours. RADIAN puts that update into FPGA fabric, evaluates the non-linear term on every node every step, and advances the mesh exactly once per audio sample with no block buffering. The trade is real: an FPGA costs re-synthesis time, a finite DSP budget per voice, and hardware you probably do not already own.

| Approach | Core mechanism | Strength | Where RADIAN differs |
| :--- | :--- | :--- | :--- |
| **Sample playback** | Recorded audio, pitch-shifted and layered | Realistic for the exact thing that was recorded | The sound is *computed* from a wave equation, so strike force, tension and damping change the physics rather than picking a different sample |
| **CPU physical-modeling plugin** | Sequential finite-difference or modal model in a DAW block | Flexible, fast to iterate, runs on hardware you own | Concurrent nodes or a dedicated time-multiplexed PE per voice; sub-sample deterministic latency instead of a 0.7–6 ms buffer; the non-linearity is never dropped |
| **RADIAN** | FDTD mesh in Q1.23 fixed point, one step per sample, amplitude-dependent Courant term with a CFL-safe clamp | Deterministic, parallel, bit-exact to an independent reference model | Needs an FPGA plus a codec; each voice costs ~18 DSP; changes take minutes of synthesis, not seconds |

---

## Quick Start

### Prerequisites

| Tool | Version | Needed for |
| :--- | :--- | :--- |
| [GHDL](https://github.com/ghdl/ghdl) | 4.x or newer (VHDL-2008; CI uses Ubuntu's `ghdl` package) | Running the testbench suite. **This is the only hard requirement.** |
| GNU Octave or MATLAB | any recent | Reference model, physics studies, regenerating golden traces |
| Python 3 | 3.10+ | Stiffness and mallet golden-trace generators, score generation |
| Verilator | 5.x | Cycle-accurate RTL audio renderer |
| Yosys (+ GHDL synthesis plugin) | Yosys 0.68 / GHDL 6.0 used for the published numbers | Open-source resource estimates |
| AMD Vivado | — | Place-and-route and timing sign-off for the Arty A7 |
| KiCad | 10 | Opening the mainboard and panel boards |

### Install / Run

```bash
git clone https://github.com/KrasForge/Courant.git && cd Courant
sudo apt-get install -y ghdl          # or your platform's GHDL package
make -C sim                           # analyse, elaborate and run every testbench
```

### Primary Interfaces

Run a single testbench, with a waveform:

```bash
ghdl -a --std=08 src/rtl/fdtd_pkg.vhd src/rtl/node_element.vhd src/tb/node_element_tb.vhd
ghdl -r --std=08 node_element_tb --wave=sim/node.ghw
```

Render audio, estimate resources, or build for the board:

```bash
octave-cli --eval "demo_render"                    # float-model polyphonic demo audio (run in model/)
docs/media/scripts/rtl/build_renderer.sh build     # cycle-accurate RTL audio renderer (Verilator)
docs/media/scripts/make_media.sh                   # regenerate README audio, spectrograms, renders, 3D models
cd syn/yosys && ./report_util.sh                   # DSP / LUT / FF estimate (open-source)
vivado -mode batch -source syn/vivado/build_synth.tcl  # Arty A7 place & route; fails on negative slack
```

When it runs on a board, the instrument is played over **5-pin MIDI** (31250 baud; note → calibrated mesh pitch, velocity → strike amplitude), **CV** (1V/oct pitch, gate, mod), and the **front panel** (PLAY/EDIT modes, six soft-takeover knobs, encoder preset navigation and edit pages).

<details>
<summary>Make variables, synthesis generics and build targets</summary>

| Option / Target | Default | Description |
| :--- | :--- | :--- |
| `make -C sim` | — | Imports all of `src/rtl` and `src/tb`, then builds and runs every `*_tb` in turn; stops at the first failure |
| `make -C sim WAVE=1` | `0` | Dump a `.ghw` waveform per testbench (large: the FX delay/reverb RAMs are dumped too) |
| `make -C sim clean` | — | Remove the GHDL work library and waveforms |
| `NVOICES` | `4` (board) | Number of independent polyphonic meshes in `poly_voices` / `synth_top` |
| `NX`, `NY` | `8`, `8` | Mesh dimensions per voice |
| `OS` | `4` | Mesh oversampling factor (anti-aliasing quality vs. cycle budget); see [`docs/oversampling.md`](docs/oversampling.md) |
| `TIME_MUX` | `true` (board) | `true`: one shared PE per voice (`grid_mesh_tdm`); `false`: one PE per node (`grid_mesh`) |
| `syn/vivado/build_synth.tcl` | — | Non-project flow for `arty_synth` (Arty A7 + Pmod I2S2), timing gate on |
| `syn/vivado/build_arty.tcl` | — | Non-project flow for the bare `top_resonator` |
| `syn/yosys/report_util.sh` | — | Open-source utilisation report |

</details>

---

## Architecture

```mermaid
flowchart LR
    MIDI["MIDI in<br/>(31250 baud)"] --> NM["Note mapping<br/>calibrated pitch, velocity→strike"]
    CV["CV in<br/>1V/oct, gate, mod"] --> NM
    PANEL["Panel knobs + encoder"] --> PB
    PB["Preset bank<br/>TENSION · DECAY · CHAOS · STIFFNESS · HARDNESS …"] --> CB["Control bus<br/>precomputes a0, sigk1"]
    NM --> VA["Voice allocator"]
    CB --> PV
    VA --> PV["Poly voices<br/>N × FDTD mesh (spatial or TDM)<br/>+ physical mallet"]
    PV --> MIX["Mix + DC block"] --> FX["FX chain<br/>drive · tone · chorus · delay · FDN reverb"]
    FX --> CDC["cdc_word<br/>sys_clk → bclk"] --> I2S["I2S TX"] --> DAC["DAC / codec"]
    I2S -. "LRCLK → sample_strobe<br/>one mesh step per sample" .-> PV
```

* **Node update (the PE):** every node solves the discretised lossy wave equation
  $u_{i,j}^{n+1} = a_0\big[2u_{i,j}^{n} - \mathrm{sigk1}\,u_{i,j}^{n-1} + \gamma_{i,j}^2\,\nabla^2 u_{i,j}^{n}\big]$
  with $a_0 = 1/(1+\sigma k)$ and $\mathrm{sigk1} = 1-\sigma k$ precomputed on the control bus, so no node ever divides. [`node_element.vhd`](src/rtl/node_element.vhd) is a 4-stage pipeline mapped to DSP slices; edges are fixed (Dirichlet) or free (Neumann).
* **Chaos injection with a CFL guarantee:** the local Courant term is $\gamma_{i,j}^2 = \mathrm{clamp}(\gamma_0^2 + \alpha u_{i,j}^2,\ 0,\ \gamma_{\max}^2)$ with $\gamma_{\max}^2 = 0.451 < \tfrac12$. The explicit scheme diverges exponentially above $\tfrac12$, and $\alpha u^2$ pushes towards that limit exactly when the strike is loudest; the clamp turns potential blow-up into a bounded, chaotic but convergent regime. Output saturation alone would not: the internal state would pin to the rails and buzz at Nyquist.
* **Q1.23 saturating arithmetic:** 24-bit two's-complement state, Q2.46 products rescaled with round-to-nearest, a 48-bit guard accumulator, and saturation on every store, so overflow is a soft clip, never a wrap-around spike. All helpers live in [`fdtd_pkg.vhd`](src/rtl/fdtd_pkg.vhd).
* **Spatial vs. time-multiplexed mesh:** the same `mesh` wrapper selects, at synthesis time, either one PE per node ([`grid_mesh.vhd`](src/rtl/grid_mesh.vhd), O(N²) DSP, lowest latency) or one shared PE swept across the grid ([`grid_mesh_tdm.vhd`](src/rtl/grid_mesh_tdm.vhd), ~18 DSP per voice *independent of grid size*). At 100 MHz / 48 kHz there are ~2083 system clocks per sample, enough to sweep an 8×8 grid at 4× oversampling with stiffness on. Time-multiplexing is the only way polyphony fits an Artix-7.
* **Two clock domains, two crossings:** the FPGA is I2S master ([`i2s_clkgen.vhd`](src/rtl/i2s_clkgen.vhd)); [`sample_strobe.vhd`](src/rtl/sample_strobe.vhd) brings LRCLK into `sys_clk` as the per-frame pulse that advances the mesh. The only data crossings are a two-flop synchroniser on serial MIDI and an MCP handshake ([`cdc_word.vhd`](src/rtl/cdc_word.vhd)) for the stereo output word.

Deep-dive design notes: [`docs/`](docs/README.md) — start with [`derivation.md`](docs/derivation.md), [`cfl_derivation.md`](docs/cfl_derivation.md), [`fixed_point_analysis.md`](docs/fixed_point_analysis.md) and [`synth_top.md`](docs/synth_top.md).

---

## Capabilities & Verification

Everything below is verified **in simulation**. Nothing is claimed to work on hardware until it has been brought up.

* **Bit-exact numerics:** the non-linear mesh, impulse response, boundaries, pickups, plate stiffness and physical mallet replay golden traces from independent models ([`nl_reference.m`](model/nl_reference.m), [`stiffness_reference.py`](model/stiffness_reference.py), [`mallet_reference.py`](model/mallet_reference.py)) step for step with zero mismatches.
* **Stability:** the CFL clamp keeps hard, high-CHAOS strikes bounded and decaying; the von Neumann proof and margin are in [`docs/cfl_derivation.md`](docs/cfl_derivation.md).
* **Playable top end to end:** MIDI or CV → note mapping → preset merge → 4 polyphonic time-multiplexed meshes → FX → CDC → I2S, exercised as a whole in `synth_top_tb`, `poly_tb` and `preset_top_tb`.
* **Latency:** a strike reaches the mesh output in 27 system clocks (270 ns), and the full path through I2S in, compute, CDC and I2S out takes 2 audio frames with no block buffer (`latency_tb`).
* **Clock-domain safety:** words cross asynchronous `sys_clk`/`bclk` with no loss or corruption (`cdc_word_tb`), backed by matching `set_clock_groups` / `set_bus_skew` constraints ([`docs/timing_closure.md`](docs/timing_closure.md)).
* **Musical calibration:** discrete-mesh pitch table tracks MIDI notes (`pitch_calibration_tb`), and the 2026-09-16 repair's listening acceptance is recorded in [`docs/sound_engine_repair.md`](docs/sound_engine_repair.md).
* **Board-side peripherals:** MCP3208 SPI scanning for pots and CV (`adc_mcp3208_tb`) and the PLAY/EDIT panel controller (`panel_ctrl_tb`).

<details>
<summary>Full verification matrix: the 31 testbenches CI runs on every push</summary>

| Capability / Module | Verified By | Notes |
| :--- | :--- | :--- |
| Q1.23 helpers (saturate, rounding multiply, clamp) | `fdtd_pkg_tb` | Corner cases at the rails |
| Single node PE | `node_element_tb` | Golden trace `node_element_trace.txt` |
| Non-linear mesh | `nl_mesh_tb` | Bit-exact vs. `nl_reference.m` |
| Mesh impulse response | `mesh_impulse_tb` | Bit-exact golden trace |
| Fixed / free boundaries | `boundary_tb` | Bit-exact, 60 steps, both boundary types |
| Stereo pickups | `pickup_tb` | Bit-exact golden trace |
| Plate stiffness (13-point biharmonic) | `stiffness_tb` | Bit-exact vs. `stiffness_reference.py`; pins 322 clocks per stiff 8×8 step |
| Physical mallet / HARDNESS | `mallet_tb` | Bit-exact vs. `mallet_reference.py` |
| Spatial mesh | `grid_mesh_tb` | 8×8 impulse smoke test: propagation to pickups, return to rest |
| Time-multiplexed mesh | `tdm_tb` | Bit-exact with the spatial mesh every step, non-linearity on |
| Runtime mesh reconfiguration | `runtime_mesh_tb` | |
| Oversampled resonator | `mesh_resonator_tb` | Golden trace `os_trace.txt` |
| Resonator top + I2S | `top_resonator_tb` | Golden trace `top_impulse_trace.txt` |
| Latency | `latency_tb` | Compute latency sub-sample; end-to-end ≤ 8 frames asserted |
| I2S transceiver / master clocks / strobe | `i2s_transceiver_tb`, `i2s_clkgen_tb`, `sample_strobe_tb` | |
| Clock-domain crossing | `cdc_word_tb` | 16 words each way across async clocks |
| Control bus | `control_bus_tb` | Bus-driven coefficients bit-exact |
| MIDI front-end | `midi_frontend_tb` | Serial MIDI parse, note/velocity mapping |
| CV front-end | `cv_frontend_tb` | 1V/oct pitch, gate strike, mod |
| Pitch calibration | `pitch_calibration_tb` | |
| Musical controls | `musical_controls_tb`, `musical_refine_tb` | Differential acceptance: one control changed per pair of DUTs |
| Presets | `preset_bank_tb`, `preset_top_tb` | Latching into newly struck voices |
| Polyphony | `poly_tb` | Allocation, stealing, mixing |
| FX chain | `fx_chain_tb` | Drive, tone, chorus, delay, FDN reverb, master bus |
| Front panel | `panel_ctrl_tb` | PLAY/EDIT, soft takeover |
| Panel / CV ADC | `adc_mcp3208_tb` | 16 conversions, 2 full sweeps |
| Full playable synth | `synth_top_tb` | MIDI → audio out over I2S |

</details>

---

## Benchmarks

Measured on the RTL in simulation (`make -C sim`, reports from `latency_tb` and `stiffness_tb`) and with the open-source GHDL → Yosys `synth_xilinx -family xc7` flow (`syn/yosys/report_util.sh`). **No number here is from hardware or Vivado.**

| Workload / Metric | Baseline | RADIAN | Notes |
| :--- | :--- | :--- | :--- |
| Compute latency, strike → output sample | CPU plugin: host buffer, ~0.7–6 ms | **27 clocks = 270 ns** (1.3% of a sample period) | `latency_tb` [A], `mesh_resonator` |
| End-to-end latency over I2S | Block-buffered design: ≥ 32 frames | **2 frames ≈ 42 µs** at 48 kHz | `latency_tb` [B], `top_resonator`; asserted ≤ 8 frames |
| Clocks per audio frame, 8×8 TDM, OS=4, STIFFNESS>0 | Budget: 2083 (100 MHz / 48 kHz) | **1288** (62%) | `stiffness_tb` measures 322 clocks per mesh step |
| Clocks per audio frame, spatial mesh, OS=4 | Budget: 2083 | **~28** (1.3%) | Independent of grid size |
| DSP per voice | Fully spatial 8×8: 1152 | **18** (time-multiplexed) | Independent of grid size |
| Full 4-voice `synth_top` + FX on XC7A50T | Device: 120 DSP | **116 DSP (96.7%)**, 28 RAMB36 + 6 RAMB18 | Yosys LUT count (132k) is a known over-estimate for TDM memories |

<details>
<summary>Voice count vs. part (historical Arty A7 table, pre-FX)</summary>

| Voices | DSP48 | LUT (yosys) | Fits |
| :--- | :--- | :--- | :--- |
| 1 | ~24 | ~8.6k | A7-35T |
| 2 | ~38 | ~15.6k | A7-35T |
| 4 | ~74 | ~30.4k | A7-35T (90 DSP) |
| 8 | ~146 | ~61.6k | A7-100T (240 DSP) |

</details>

Full methodology and raw numbers: [`docs/resource_budget.md`](docs/resource_budget.md), [`docs/timing_budget.md`](docs/timing_budget.md).

---

## Limits & Non-Goals

* **Not yet hardware:** the RTL, reference model and playable top are verified in simulation only. The Arty A7 + Pmod I2S2 bring-up has not happened, and the two custom boards are fully routed and pass KiCad DRC (0 violations, 0 unconnected) but have never been fabricated.
* **Vivado sign-off is outstanding:** all resource numbers are from the open-source flow. With 116 of 120 DSPs used on the XC7A50T, the margin is small, and LUT fit and timing closure still need a Vivado place-and-route.
* **Mesh size is bounded by the cycle budget:** a time-multiplexed voice sweeps its grid serially inside ~2083 clocks per sample. Larger grids, higher `OS`, or nonzero stiffness all spend that budget; check [`docs/timing_budget.md`](docs/timing_budget.md) before raising them. Fully spatial meshes hit the O(N²) DSP ceiling at 2×2 on an A7-35T.
* **Aliasing is reduced, not eliminated:** the squaring non-linearity creates harmonics above Nyquist. Oversampling (`OS`) is the mitigation and a quality/area knob, not a guarantee.
* **Mesh bandwidth ceiling:** a 2D mesh cannot carry modes above $f_{\max} = \tfrac{f_s}{\pi}\arcsin(\gamma\sqrt{2})$; low-$\gamma$ presets top out around 5 kHz by physics, not by filtering.
* **Non-goal: "zero latency", "zero aliasing" or "single-cycle".** The per-node update is a multi-stage pipeline; latency is sub-sample and deterministic, not zero. Those phrases are marketing and this project avoids them.
* **Non-goal: sample-accurate imitation of a specific instrument.** RADIAN models struck surfaces with recallable parameters; it is not a sampler.

<details>
<summary>Detailed hardware and integration caveats</summary>

- The demo clips predate the FX chain, the physical mallet and plate stiffness; they are the dry resonator.
- The measured 5 V draw on a real board is unknown (estimated ~0.30 A); it decides whether a Eurorack +5 V rail can power it.
- Eurorack use needs an adapter cable (fuse + reverse-polarity diode) for power and a resistor per CV channel for ±5 V input; modular-level audio output would need new circuitry (the board is 4.5 dB below it).
- The board's CV divider gives 819.2 codes per volt, so `cv_frontend` must be instantiated with `CV_SCALE = 960`, `CV_SHIFT = 16` for 1V/oct tracking.
- Three `power_pin_not_driven` ERC findings on the panel board are accepted by design; see `hardware/panel/INTEGRATION.md`.
- The 3D renders use parametric stand-in bodies; the actual-part STEP assembly is not committed.
- Intentional deviations from the reference model are logged in [`docs/deviations.md`](docs/deviations.md).

</details>

---

## Testing

```bash
make -C sim               # all 31 self-checking testbenches (GHDL, VHDL-2008)
make -C sim WAVE=1        # same, with a .ghw waveform per testbench
```

[GHDL CI](.github/workflows/ghdl-ci.yml) installs GHDL on `ubuntu-latest` and runs `make -C sim` on every push and pull request. Each testbench ends in `severity failure` assertions, so any mismatch, timeout or out-of-budget measurement fails the build; the numerical testbenches compare against committed golden traces bit for bit.

---

## Project Structure

```text
Courant/
├── src/
│   ├── rtl/                    # Q1.23 package, node PE, spatial + TDM meshes, physical mallet,
│   │                           # I2S, CDC, MIDI/CV front-ends, voices, presets, panel, FX, synth_top
│   └── tb/                     # 31 testbenches + golden traces (*_trace.txt)
├── model/                      # MATLAB/Octave reference model, physics studies, Python trace generators
├── sim/                        # GHDL Makefile (`make -C sim` runs the whole suite)
├── syn/
│   ├── yosys/                  # open-source resource estimate
│   └── vivado/                 # Arty A7 + Pmod I2S2 constraints, board wrapper, P&R flows
├── hardware/
│   ├── courant/                # KiCad 10 mainboard (Artix-7)
│   ├── panel/                  # KiCad 10 panel/interface board
│   └── stack/                  # shared mezzanine stack contract
├── RADIAN_PCBs_and_case/       # board + case exports and CAD validation reports
├── RADIAN_actual_parts_CAD/    # actual-part assembly and collision validation reports
├── docs/                       # derivations, per-feature notes, budgets, deviations log
│   └── media/                  # demo audio, spectrograms, renders, 3D models + regeneration scripts
└── MILESTONES.md
```

---

## Roadmap

* [x] **M0–M3: Numerics, PE, mesh and I/O** — reference model, CFL and fixed-point studies, node PE, spatial and time-multiplexed meshes, I2S and CDC, all bit-exact in simulation.
* [x] **Playable instrument in RTL** — MIDI, CV, polyphony, presets, front panel, physical mallet, plate stiffness and FX chain.
* [x] **Custom boards routed** — six-layer XC7A50T mainboard and four-layer panel board, 0 DRC errors.
* [ ] **Vivado sign-off for the XC7A50T build** — confirm LUT fit and timing closure for the four-voice `synth_top` at 97% DSP.
* [ ] **Arty A7 + Pmod I2S2 bring-up** — first sound from real silicon; see [`docs/codec_bringup.md`](docs/codec_bringup.md).
* [ ] **Fabricate and bring up the custom boards** — rails, JTAG, configuration, audio; measure the real 5 V draw.
* [ ] **Eurorack variant** (optional) — power adapter, bipolar CV scaling, modular-level output stage.

Detailed checklist: [`MILESTONES.md`](MILESTONES.md).

---

## Documentation, References & License

* **Docs:** [`docs/README.md`](docs/README.md) indexes every design note; [`hardware/CURRENT_DESIGN.md`](hardware/CURRENT_DESIGN.md) covers the boards.
* **References / lineage:** the finite-difference time-domain method for the 2D wave equation and its Courant–Friedrichs–Lewy stability condition; tension-modulated non-linear plates and gongs; and the digital waveguide / FDTD mesh line of physical-modeling synthesis. Derivations specific to this design are in [`docs/derivation.md`](docs/derivation.md) and [`docs/cfl_derivation.md`](docs/cfl_derivation.md).
* **License:** Licensed under the [MIT License](LICENSE).
