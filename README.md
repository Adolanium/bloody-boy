<p align="center">
  <img src="assets/icon.png" width="144" alt="Bloody Boy’s red droplet with an ivory D-pad">
</p>

<h1 align="center">Bloody Boy</h1>

<p align="center">
  <strong>Game Boy &nbsp;·&nbsp; Game Boy Color &nbsp;·&nbsp; Game Boy Advance</strong><br>
  A native Windows emulator written in Blood.
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
  <a href="#controls">Controls</a> &nbsp;·&nbsp;
  <a href="#compatibility">Compatibility</a> &nbsp;·&nbsp;
  <a href="LICENSE">MIT license</a>
</p>

---

Open a cartridge, pick up your save, and hold <kbd>Space</kbd> to fly through slow stretches. Release it to return to your selected speed. Bloody Boy mutes fast-forward by default, and you can change that in **Settings → Mute mode**.

## Quick start

If you already have **Bloody Boy.exe**, double-click it and choose a ROM. You can also drop a cartridge onto the window or press <kbd>Ctrl</kbd> + <kbd>O</kbd> to switch games.

<details>
<summary><strong>See the Windows start screen</strong></summary>

<p align="center">
  <img src="assets/welcome.png" width="680" alt="Bloody Boy start screen showing the cartridge picker button and drag-and-drop shortcut">
</p>

Cancel the initial file picker to see this screen. Press Enter to open it again.

</details>

### Build on Windows

Install the Blood toolchain with Clang 16 or newer, then run these commands in PowerShell. The Windows build script embeds the icon in the executable.

```powershell
git clone https://github.com/Adolanium/bloody-boy.git
Set-Location bloody-boy
.\tools\build-windows.ps1
& ".\build\Bloody Boy.exe"
```

To launch a game directly, pass the ROM path as the first argument.

```powershell
& ".\build\Bloody Boy.exe" "C:\Games\My Game.gba"
```

**Saves** load automatically from a matching `.sav` beside the ROM. Bloody Boy checks for changes about once a second and writes pending saves when you switch games or exit. Keep the folder writable and give each cartridge a distinct base name so two games never share a save by accident.

## Controls

| Action | Keyboard |
|:--|:--|
| D-pad | Arrow keys |
| A / B | <kbd>Z</kbd> / <kbd>X</kbd> |
| L / R | <kbd>A</kbd> / <kbd>S</kbd> |
| Start / Select | <kbd>Enter</kbd> / <kbd>Backspace</kbd> |
| Hold for unlimited speed | <kbd>Space</kbd> |
| Cycle 1×, 2×, 4×, 8× and unlimited | <kbd>Tab</kbd> |
| Pause or resume | <kbd>P</kbd> |
| Reset | <kbd>F5</kbd> |
| Raise or lower volume by 10% | <kbd>+</kbd> / <kbd>−</kbd> |
| Cycle automatic, always or never mute | <kbd>M</kbd> |
| Toggle fullscreen | <kbd>F11</kbd> or <kbd>Alt</kbd> + <kbd>Enter</kbd> |
| Leave fullscreen | <kbd>Esc</kbd> |
| Switch between integer scaling and aspect fit | <kbd>I</kbd> |
| Open another cartridge | <kbd>Ctrl</kbd> + <kbd>O</kbd> |
| Show keyboard controls | <kbd>F1</kbd> |

Volume starts at **20%** each launch. A stereo limiter controls peaks before the app volume setting. The title bar shows the active system, frame rate, speed and audio status.

## Compatibility

Bloody Boy reads the cartridge header to select the system. Use uncompressed ROM images.

Raw `.bin` images also work with a recognized cartridge header. GB and GBC modes support ROM-only cartridges, MBC1, MBC2, MBC3 RAM and MBC5. Super Game Boy enhancements, real-time clocks, specialty controllers, link cables and compressed archives are unsupported. GBA EEPROM support is incomplete.


## Under the hood

The [emulation core](core/) is an independent implementation. The ARM7TDMI and SM83 interpreters share audio and save infrastructure. The [Windows frontend](gui/) uses Win32, GDI and waveOut. The [headless runner](app/) supports scripted input, snapshots and audio capture.

<details>
<summary><strong>Run tests and capture a frame</strong></summary>

```powershell
blood test bba.core --dev
blood test bba.gui --dev
blood build bba.app.main --release -o build/bba_rel.exe
.\build\bba_rel.exe --headless "C:\Games\My Game.gba" 600 --ppm frame.ppm
```

Use `--key 300 8 6` to press Start for six frames beginning at frame 300. Add `--wav audio.wav` to capture raw samples, `--wav-from 100` to skip the first 100 frames, or `--playback` to include filtering and limiting before volume adjustment. Audio capture keeps the entire clip in memory.

</details>
