<a name="top"></a>
<p align="center">
  <img src="assets/readme/banner.png" width="100%" alt="Bloody Boy">
</p>

<p align="center">
  <strong>Three generations of Game Boy on Windows, written in Blood.</strong><br>
  Drop in a cartridge, pick up your save, and hold <kbd>Space</kbd> to fast-forward.
</p>

<p align="center">
  <a href="#quick-start"><strong>Quick start</strong></a> &nbsp; • &nbsp;
  <a href="#settings"><strong>Settings</strong></a> &nbsp; • &nbsp;
  <a href="#controls"><strong>Controls</strong></a> &nbsp; • &nbsp;
  <a href="#cartridge-formats"><strong>Cartridge formats</strong></a> &nbsp; • &nbsp;
  <a href="#disclaimer"><strong>Disclaimer</strong></a>
</p>

<div align="center">
<table>
  <tr>
    <td align="center" width="260">
      <img src="assets/readme/gb.svg" width="112" alt=""><br>
      <strong>Game Boy</strong><br>
      <code>.gb</code> <code>.sgb</code>
    </td>
    <td align="center" width="260">
      <img src="assets/readme/gba.svg" width="112" alt=""><br>
      <strong>Game Boy Advance</strong><br>
      <code>.gba</code> <code>.agb</code>
    </td>
    <td align="center" width="260">
      <img src="assets/readme/gbc.svg" width="112" alt=""><br>
      <strong>Game Boy Color</strong><br>
      <code>.gbc</code> <code>.gb</code>
    </td>
  </tr>
</table>
</div>

<a name="quick-start"></a>
<h2 align="center">Quick start</h2>

<p align="center">
  Copy <strong>Bloody Boy.exe</strong> anywhere on Windows and choose an uncompressed ROM.<br>
  No installer, companion DLLs, Blood toolchain, or separate Visual C++ runtime required.<br>
  To switch games, drag a file onto the window or press <kbd>Ctrl</kbd> + <kbd>O</kbd>.
</p>

<details>
<summary><strong>Build from source on Windows</strong></summary>

For development, install the Blood toolchain, Clang 16 or newer with `llvm-objdump`, and the MSVC static runtime libraries. The build links the runtime into the executable and checks its imports. Run the following in PowerShell to build and launch the Windows app with its embedded icon.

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

</details>

<details>
<summary><strong>Preview the Windows start screen</strong></summary>

<p align="center">
  <img src="assets/welcome.png" width="620" alt="Bloody Boy start screen with the cartridge picker and drag-and-drop shortcut"><br>
  Cancel the initial file picker to see this screen. Press <kbd>Enter</kbd> to reopen it.
</p>

</details>

<details>
<summary><strong>Find your saves</strong></summary>

Bloody Boy loads the matching `.sav` beside each ROM. It checks for changes about once a second and writes pending saves when you switch games or exit. Keep the folder writable. Give each cartridge a distinct filename before the extension so two games never share a save.

</details>

<a name="settings"></a>
<h2 align="center">Settings</h2>

<p align="center">
  Press <kbd>F2</kbd> or open <strong>Settings → Preferences</strong>. Gameplay pauses while you edit.
</p>

<div align="center">

| Page | What you can change |
|:--|:--|
| **Playback** | Volume from 0–100%, mute policy, startup speed, fast-forward speed, hold or toggle, and display scaling |
| **Controls** | All ten handheld buttons, including the D-pad and shoulders |
| **Shortcuts** | Fast-forward, pause, reset, speed cycle, mute, fullscreen, scaling, and volume keys |

</div>

**Appearance** starts in light mode. Choose **Settings → Dark mode** or check **Use dark mode** in Playback and click **OK**. The start screen, title bar, menus and preferences use the selected theme. Windows manages the file picker and system message boxes.

**Emulation → Base play speed** sets the normal rate. **Emulation → Fast-forward speed (Space)** sets the target while fast-forward is active. For example, a 2× base and 4× fast-forward run at 4× while you hold Space. Identical targets give no speed change. Unlimited runs as fast as the machine allows.

**Want Space to toggle 4×?** Select **4×** under **Fast-forward (Space)**, check **Toggle instead of holding Space**, then click **OK**. To use another key, open **Shortcuts**, select **Fast-forward**, and press the new key. Occupied keys swap assignments.

Use <kbd>Ctrl</kbd> + <kbd>Tab</kbd> to switch pages, <kbd>Tab</kbd> to move between controls, <kbd>Space</kbd> to activate a focused button, and <kbd>Ctrl</kbd> + <kbd>Enter</kbd> to save. <kbd>Esc</kbd> cancels key capture or discards the draft. **Restore defaults** takes effect when you click **OK**.

Preferences live in `%LOCALAPPDATA%\BloodyBoy-v1.settings`. Changes to speed, volume, mute, and scaling made directly during play also persist. The fast-forward shortcut temporarily overrides your play speed.

<a name="controls"></a>
<h2 align="center">Default controls</h2>

<p align="center">
  <kbd>1×</kbd> &nbsp;→&nbsp; <kbd>2×</kbd> &nbsp;→&nbsp; <kbd>4×</kbd> &nbsp;→&nbsp; <kbd>8×</kbd> &nbsp;→&nbsp; <kbd>Unlimited</kbd><br><br>
  Tap <kbd>Tab</kbd> to cycle speeds. Hold <kbd>Space</kbd> for unlimited speed and release to return.
</p>

<div align="center">

| Cartridge | Keys | Window & audio | Keys |
|:--|:--:|:--|:--:|
| D-pad | <kbd>←</kbd> <kbd>↑</kbd> <kbd>↓</kbd> <kbd>→</kbd> | Fullscreen | <kbd>F11</kbd> or <kbd>Alt</kbd> + <kbd>Enter</kbd> |
| A / B | <kbd>Z</kbd> / <kbd>X</kbd> | Leave fullscreen | <kbd>Esc</kbd> |
| L / R | <kbd>A</kbd> / <kbd>S</kbd> | Integer scale / aspect fit | <kbd>I</kbd> |
| Start / Select | <kbd>Enter</kbd> / <kbd>Backspace</kbd> | Volume ±10% | <kbd>+</kbd> / <kbd>−</kbd> |
| Pause / resume | <kbd>P</kbd> | Cycle mute mode | <kbd>M</kbd> |
| Reset | <kbd>F5</kbd> | Edit controls | <kbd>F1</kbd> |

</div>

<p align="center">
  First-launch volume is <strong>20%</strong>. A stereo limiter controls peaks before volume adjustment.<br>
  <strong>Settings → Mute mode</strong> lets you mute during fast-forward only (default), always, or never.<br>
  The title bar shows the system, frame rate, speed, and audio status.
</p>

<a name="cartridge-formats"></a>
<h2 align="center">Cartridge formats</h2>

<p align="center">Bloody Boy identifies cartridges by their headers, including dual-mode <code>.gb</code> and raw <code>.bin</code> images.</p>

<p align="center">Use uncompressed images. Classic cartridge types include ROM-only, MBC1, MBC2, MBC3 RAM, and MBC5.<br>
GBA EEPROM support is incomplete. Keep backups of your saves.</p>

<h2 align="center">Under the hood</h2>

<div align="center">

| [Emulation core](core/) | [Windows frontend](gui/) | [Headless runner](app/) |
|:--:|:--:|:--:|
| ARM7TDMI and SM83 interpreters | Win32, GDI, and waveOut | Scripted input and frame capture |
| Shared audio and save handling | Scaling and live statistics | Raw and filtered audio capture |

</div>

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

<a name="disclaimer"></a>
<h2 align="center">Disclaimer</h2>

<p align="center">
  Bloody Boy is an independently developed emulator. It is not affiliated with, endorsed by, or sponsored by Nintendo.
  All trademarks belong to their respective owners. No copyrighted games or proprietary BIOS files are included.
  Users are responsible for ensuring they have the legal right to use their game files.
</p>

<p align="center">
  <a href="LICENSE">Project license</a> &nbsp; • &nbsp;
  <a href="docs/LICENSING.md">Third-party notices and distribution</a>
</p>

<p align="center">
  <a href="#top"><img src="assets/icon.png" width="42" alt="Back to top"></a><br>
  <strong>Bloody Boy</strong> &nbsp;·&nbsp; <a href="LICENSE">MIT license</a> &nbsp;·&nbsp; <a href="#top">Back to top ↑</a>
</p>
