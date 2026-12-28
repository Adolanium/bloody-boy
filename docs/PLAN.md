# Bloody Boy development checklist

Bloody Boy runs Game Boy, Game Boy Color and Game Boy Advance cartridges on Windows.
See the [README](../README.md) for setup and controls.

## Game Boy Advance core

### CPU (ARM7TDMI)
- [x] ARM instruction set: data processing, shifts, flags, PSR transfers, multiply/long multiply, swap,
      halfword/signed transfers, single and block transfers, branches, BX, SWI.
- [x] Thumb instruction set: all 19 formats.
- [x] Mode banking (FIQ/IRQ/SVC/ABT/UND/USR/SYS), exception entry and return.
- [x] HLE BIOS: IRQ wrapper convention, SWI set (IntrWait/VBlankIntrWait, Div, Sqrt, ArcTan/ArcTan2, CpuSet/CpuFastSet,
      BitUnPack, decompression, affine helpers, MidiKey2Freq, SoundBias, RegisterRamReset, SoftReset).
- [x] Cycle accuracy refinements (WAITCNT waitstates, multiply cycle counts, Game Pak prefetch buffer).

### Memory and bus
- [x] 16-bit bus map: BIOS, EWRAM, IWRAM, I/O, palette, VRAM mirroring, OAM, ROM mirrors, cartridge save space.
- [x] I/O register read/write paths for video, sound, DMA, timers, IRQ, keys, waitstate.
- [x] Open-bus emulation, BIOS read protection, and WAITCNT waitstate timing.
- [x] Save hardware: SRAM, FLASH 64K (`FLASH_V`/`FLASH512_V`) / 128K (`FLASH1M_V`) with command state machine and bank switching.
- [x] EEPROM serial protocol (4Kbit/512B and 64Kbit/8KB via DMA3 on Wait State 2).
- [x] RTC / GPIO and cartridge sensors (Seiko S-3511A RTC, ADXL202E tilt, WarioWare gyro/rumble, Boktai solar sensor).

### Video
- [x] Timing: 228 scanlines x 1232 cycles, VBlank/HBlank/VCount flags and IRQs, DMA triggers.
- [x] Text BG modes (tile/map, 4/8bpp, flips, scroll, mosaic, sizes).
- [x] Affine BG modes, reference points.
- [x] Bitmap modes 3/4/5.
- [x] OBJ renderer: normal/affine/double-size, flips, 4/8bpp, priorities, mosaic, semi-transparent, OBJ window.
- [x] Windowing, blending (alpha, brighten, darken), forced blank.
- [x] Palette/VRAM/OAM 8-bit access rules, visible-line HBlank DMA, and green swap (`GREENSWAP`).
- [x] Correct 1D/2D OBJ tile addressing, wrapped sprite Y and BG0/OBJ blend IDs.

### Audio
- [x] PSG channels: 2 square, wave, noise; envelope, sweep, length, frame sequencer.
- [x] Direct Sound A/B FIFOs clocked by Timer 0/1, DMA refill, mixing and master volume.
- [x] Correct PSG sequencer timing and independent FIFO gains. Prime waveOut with three buffers on start and recovery.
- [x] Audio sync and buffering in the frontend (PI-controlled dynamic audio rate control with linear resampling).

### Timing, DMA, IRQ, input
- [x] Four timers with prescalers, cascade, reload, overflow IRQs.
- [x] Four DMA channels: immediate/VBlank/HBlank/sound FIFO timing, repeat, address control, IRQs.
- [x] VBlank/HBlank/VCount/timer/keypad IRQ sources, IME/IE/IF wiring, Halt/IntrWait wake.
- [x] Key input register (active-low KEYINPUT), keypad IRQ.
- [x] Serial / link cable multiplayer (GBA Multi-Player 16-bit and Normal 8/32-bit over non-blocking WinSock2 TCP).

### Cartridge / persistence
- [x] ROM loading, power-of-two mirror masking, header save-type signature detection.
- [x] Save image load/erase/dirty tracking API for the frontend.
- [x] Read-only cartridge mapping with bounded save detection and safe handling of odd file sizes.

## Windows frontend

- [x] Win32 window, message loop, keyboard input mapping (Z=A, X=B, Backspace=Select, Enter=Start,
      arrows=D-pad, S=R, A=L).
- [x] Short-lived picker process to release Explorer extensions when the dialog closes.
- [x] Native GB/GBC/GBA picker, start screen, drag and drop, command-line cartridge path and Unicode save paths.
- [x] DIB/GDI presentation (`StretchDIBits`) with integer scaling (toggle with I), resizing, fullscreen
      (F11 / Alt+Enter / Esc to leave).
- [x] winmm waveOut audio output (32768 Hz stereo s16, 4 x 1024-frame ring buffers, 32768 Hz APU feed).
- [x] Frame pacing at 59.7275 Hz, FPS and emulation-speed % readout in the title bar.
- [x] Pause/resume (P), reset (F5), open ROM (Ctrl+O), mute cycle (M: auto/on/off).
- [x] Fast-forward: Tab cycles 1x/2x/4x/8x/unlimited; hold Space for unlimited; automatic mute during
      fast-forward (auto mode) with opt-out (Mute off).
- [x] Persistent saves: `.sav` next to the ROM auto-loaded on open, written back when dirty (checked about once per second)
      and on exit.
- [x] Dynamic audio rate control / underrun tuning (±0.5% PI-steered linear resampler over waveOut fill level).
- [x] Native File, Emulation, View, Settings and Help menus with keyboard shortcuts, checked choices and app volume in 10% steps.
- [x] Native tabbed Windows preferences dialog (F2), persistent playback settings, remappable buttons and shortcuts, hold/toggle fast-forward and separate speed targets.
- [x] Optional dark title bar, menus, start screen and settings. Separate Emulation menu targets for base and fast-forward speed.
- [x] Gamepad support (XInput + winmm fallback), 9-slot checksummed save states (F6/F7/F8), and `.zip` cartridge extraction (DEFLATE/Stored).
- [x] Cheat engine and native Cheats dialog (F3) with `.cht` persistence: Game Genie & GameShark (GB/GBC), GameShark v1/v2, Action Replay v3/v4, CodeBreaker, and raw `ADDR:VAL` patches (GBA).
- [x] Instant rewind (XOR+RLE delta ring buffer, 60 s history), automatic/manual IPS/IPS32/BPS/UPS soft patching, pure-Blood PNG screenshots (F12), single-frame advance (`.`), Recent ROMs menu & welcome screen list, LCD color correction, interframe blending, 3x LCD pixel grid, selectable DMG palettes (including CGB auto-color), remappable Gamepad tab with deadzone & autofire, and native LAN Link Cable dialog.
- [x] Optional real BIOS / Boot ROM loading (GBA 16 KiB, DMG 256 B, CGB 2304 B), Super Game Boy palettes/attributes/256x224 borders, niche GB mappers & peripherals (MBC1M, MMM01, HuC3 RTC, TAMA5, Pocket Camera, virtual Game Boy Printer), GBA Wireless Adapter (RFU), and pure-Blood `.7z` (Copy/LZMA1/LZMA2/BCJ) extraction.
- [x] Power-user & developer tools (`Tools` menu): live in-app RAM / Cheat Search (F4) with Poke & one-click Cheat export, streaming `.wav` audio & `.avi` (BGR24 + PCM) video capture, and native Debugger & Inspectors (ARM/Thumb/SM83 disassembler, PC breakpoints, Memory Hex editor, PPU/OAM inspector).

## Game Boy and Game Boy Color

- [x] SM83 instruction decoder, interrupts, timers, joypad, color speed switch and banked RAM.
- [x] DMG/CGB background, window, sprite priorities, palettes, OAM and VRAM DMA.
- [x] Basic PSG mapping and cartridge RAM for ROM-only, MBC1, MBC2, MBC3 (RAM + persistent RTC), MBC5 (rumble), MBC7 (tilt + 93LC56 EEPROM) and HuC1.
- [x] Exact LCD Mode 3 timing, STAT IRQ blocking, falling-edge DIV/TAC timer and TIMA reload delay.
- [x] Serial link cable multiplayer (GB/GBC `SB`/`SC` master & slave over loopback/LAN TCP).
