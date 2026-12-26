<img src="assets/icon.png" width="88" alt="">

# Bloody Boy

A standalone, native Windows Game Boy, Game Boy Color and Game Boy Advance emulator written in Blood (core + Win32 frontend).
No existing emulator core is wrapped or embedded; the core is implemented from hardware documentation
(GBATEK and independent knowledge).

## Cartridges

Open a raw cartridge in the picker, drop one onto the window or pass its path on the command line.
Cancel the initial picker to see the start screen. Press Enter or Ctrl+O to reopen it.
The header selects the system.

| Files | Supported hardware |
|---|---|
| `.gba`, `.agb` | Game Boy Advance |
| `.gb`, `.gbc`, `.sgb` | Game Boy or Game Boy Color, including dual-mode cartridges |
| `.bin` | Raw cartridge with a recognized header |

GB and GBC support ROM-only cartridges, MBC1, MBC2, MBC3 RAM and MBC5.
Battery RAM uses a sibling `.sav`. Super Game Boy borders, specialty controllers,
real-time clocks, link cables and compressed archives are unsupported.
Use distinct filenames for cartridges that would otherwise share a save path.

## Layout

- `core/` (`bba.core`): GBA hardware core — ARM7TDMI interpreter (ARM + Thumb), HLE BIOS SWI set,
  memory map and cartridge saves (SRAM, Flash 64K/128K, EEPROM stub), DMA, timers, IRQ controller,
  PPU (text/affine/bitmap BG, OBJ, windows, blending), APU (PSG + Direct Sound FIFOs + mixer), and
  the cycle-driven scheduler. Memory lives in one VirtualAlloc arena reached through a copyable `Gba`
  handle.
- `core/gb_*.blood` implements the SM83, cartridge controllers, timers, interrupts, LCD and sound register mapping. It reuses the PSG, host audio and save storage.
- `app/` (`bba.app`): headless CLI / test driver (`bba_rel.exe`) with tracing, dumps, scripted keys,
  save in/out, PPM snapshots, audio statistics and optional PCM capture with `--wav output.wav`
  and `--wav-from N` to skip the first N video frames. Capture buffers the whole clip in memory.
- `gui/` (`bba.gui`): native Win32 frontend (`bba_gui.exe`) — raw Win32/winmm FFI, GDI `StretchDIBits`
  presentation, waveOut audio, keyboard input, file dialog, fast-forward, save write-back.
- `tools/`: benchmark ROM generator, benchmark harness, GUI/multi-snapshot test helpers.

## Build

Requires the Blood toolchain (Clang 16+ in `$BLOOD_CC`) on Windows.

```
cd blood-boy-advanced
blood build bba.app.main --release -o build/bba_rel.exe      # headless core CLI
./tools/build-windows.ps1                                     # Win32 frontend with icon
blood test bba.core --dev                                     # core unit tests
```

## Run

```
build\bba_gui.exe path\to\game.gba        # opens the GUI; no argument opens the file dialog
build\bba_rel.exe --headless path\to\game.gba 600 --ppm out.ppm --key 3000 8 6
```

Saves: `<rom>.sav` next to the ROM is loaded on open, written back ~1 s after the game dirties flash
and on exit.

### GUI controls

Use File to switch ROMs or exit, Emulation to pause, reset or select speed, and View to
change scaling or fullscreen. Settings offers volume and mute options. Volume starts at
20% each launch and affects only BBA. A stereo limiter caps peaks before the volume
control. Headless captures use raw APU output unless you add `--playback` to apply
the same filtering and limiting as the GUI, before the volume setting. Help lists keyboard controls. Press Esc to restore
the menu bar in fullscreen.

| Key | Action |
|---|---|
| Z / X | A / B |
| Backspace / Enter | Select / Start |
| Arrow keys | D-pad |
| S / A | R / L |
| Tab | Cycle fast-forward: 1x -> 2x -> 4x -> 8x -> unlimited |
| Space (hold) | Temporary unlimited fast-forward |
| P | Pause / resume |
| F5 | Reset console |
| + / - | Raise or lower volume by 10 percentage points (0�100%) |
| F1 | Show keyboard controls |
| M | Cycle mute mode: auto (mute only during fast-forward) / on / off |
| F11 or Alt+Enter | Toggle fullscreen (Esc leaves fullscreen) |
| I | Toggle integer scaling vs aspect-fit scaling |
| Ctrl+O | Open another ROM (native file dialog) |

The title bar shows live FPS, speed %, active speed, volume or mute status and pause state.
