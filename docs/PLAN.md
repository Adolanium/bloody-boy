# Bloody Boy — living checklist

Goal: a native, Windows-first Game Boy Advance emulator written in Blood, with a frontend that lets a
player open a ROM, play immediately, save, and fast-forward hard.

## Phase 1 — Reference analysis

- [x] Static reference facts recorded from the reference executable with REA (PE identity, imports, strings).
- [x] Public hardware documentation collected (GBATEK mirror for internal reference only).
- [ ] Deeper decompiler pass on the reference binary (optional; hardware docs are the primary reference).
- [x] Architecture note written from independent hardware knowledge (docs/architecture.md).

## Phase 2 — Core (GBA first)

### CPU (ARM7TDMI)
- [x] ARM instruction set: data processing, shifts, flags, PSR transfers, multiply/long multiply, swap,
      halfword/signed transfers, single and block transfers, branches, BX, SWI.
- [x] Thumb instruction set: all 19 formats.
- [x] Mode banking (FIQ/IRQ/SVC/ABT/UND/USR/SYS), exception entry and return.
- [x] HLE BIOS: IRQ wrapper convention, SWI set (IntrWait/VBlankIntrWait, Div, Sqrt, CpuSet/CpuFastSet,
      decompression, affine helpers, SoundBias, RegisterRamReset, SoftReset).
- [ ] Cycle accuracy refinements (instruction timing, multiply cycle counts, prefetch buffer).

### Memory and bus
- [x] 16-bit bus map: BIOS, EWRAM, IWRAM, I/O, palette, VRAM mirroring, OAM, ROM mirrors, cartridge save space.
- [x] I/O register read/write paths for video, sound, DMA, timers, IRQ, keys, waitstate.
- [ ] Open-bus emulation and waitstate timing.
- [x] Save hardware: SRAM, FLASH 64K/128K with command state machine and bank switching.
- [ ] EEPROM serial protocol.
- [ ] RTC / GPIO.

### Video
- [x] Timing: 228 scanlines x 1232 cycles, VBlank/HBlank/VCount flags and IRQs, DMA triggers.
- [x] Text BG modes (tile/map, 4/8bpp, flips, scroll, mosaic, sizes).
- [x] Affine BG modes, reference points.
- [x] Bitmap modes 3/4/5.
- [x] OBJ renderer: normal/affine/double-size, flips, 4/8bpp, priorities, mosaic, semi-transparent, OBJ window.
- [x] Windowing, blending (alpha, brighten, darken), forced blank.
- [ ] Palette/VRAM/OAM access timing restrictions; green swap.
- [x] Correct 1D/2D OBJ tile addressing, wrapped sprite Y and BG0/OBJ blend IDs.

### Audio
- [x] PSG channels: 2 square, wave, noise; envelope, sweep, length, frame sequencer.
- [x] Direct Sound A/B FIFOs clocked by Timer 0/1, DMA refill, mixing and master volume.
- [x] Correct PSG sequencer timing and independent FIFO gains. Prime waveOut with three buffers on start and recovery.
- [ ] Audio sync and buffering in the frontend (best-effort ring buffer; no dynamic rate control yet).

### Timing, DMA, IRQ, input
- [x] Four timers with prescalers, cascade, reload, overflow IRQs.
- [x] Four DMA channels: immediate/VBlank/HBlank/sound FIFO timing, repeat, address control, IRQs.
- [x] VBlank/HBlank/VCount/timer/keypad IRQ sources, IME/IE/IF wiring, Halt/IntrWait wake.
- [x] Key input register (active-low KEYINPUT), keypad IRQ.
- [ ] Serial / link cable (not required for single-player; stub).

### Cartridge / persistence
- [x] ROM loading, power-of-two mirror masking, header save-type signature detection.
- [x] Save image load/erase/dirty tracking API for the frontend.
- [ ] Write-back trigger policy and save file naming in the frontend.

## Phase 3 — Frontend (native Windows, `gui/` -> `Bloody Boy.exe`)

- [x] Win32 window, message loop, keyboard input mapping (Z=A, X=B, Backspace=Select, Enter=Start,
      arrows=D-pad, S=R, A=L).
- [x] Native GB/GBC/GBA picker, start screen, drag and drop, command-line cartridge path and Unicode save paths.
- [x] DIB/GDI presentation (`StretchDIBits`) with integer scaling (toggle with I), resizing, fullscreen
      (F11 / Alt+Enter / Esc to leave).
- [x] winmm waveOut audio output (32768 Hz stereo s16, 4 x 1024-frame ring buffers, 32768 Hz APU feed).
- [x] Frame pacing at 59.7275 Hz, FPS and emulation-speed % readout in the title bar.
- [x] Pause/resume (P), reset (F5), open ROM (Ctrl+O), mute cycle (M: auto/on/off).
- [x] Fast-forward: Tab cycles 1x/2x/4x/8x/unlimited; hold Space for unlimited; automatic mute during
      fast-forward (auto mode) with opt-out (Mute off).
- [x] Persistent saves: `.sav` next to the ROM auto-loaded on open, written back when dirty (1 s debounce)
      and on exit.
- [ ] Dynamic audio rate control / underrun tuning (currently best-effort buffering).
- [x] Native File, Emulation, View, Settings and Help menus with keyboard shortcuts, checked choices and app volume in 10% steps.
- [x] Native tabbed Windows preferences dialog (F2), persistent playback settings, remappable buttons and shortcuts, hold/toggle fast-forward and separate speed targets.
- [x] Optional dark title bar, menus, start screen and settings. Separate Emulation menu targets for base and fast-forward speed.
- [ ] Gamepad and save states (out of scope for now).

## Phase 4 — Game Boy / Game Boy Color

- [x] SM83 instruction decoder, interrupts, timers, joypad, color speed switch and banked RAM.
- [x] DMG/CGB background, window, sprite priorities, palettes, OAM and VRAM DMA.
- [x] Basic PSG mapping and cartridge RAM for ROM-only, MBC1, MBC2, MBC3 and MBC5.
- [ ] Exact LCD mode timing, timer edge cases, serial link, RTC persistence and specialty mappers.
