# Licensing and distribution

The [MIT license](../LICENSE) covers Bloody Boy’s own code. Keep the copyright and permission notice with copies or substantial portions of the software. The project license does not grant rights to third-party software, trademarks, cartridges, firmware, or other media.

## What ships

| Component | Distribution terms |
| --- | --- |
| Emulator and Windows frontend | Project MIT notice. The core implements hardware behavior, including high-level firmware services in [bios.blood](../core/bios.blood). |
| Blood standard library and generated runtime | [Anomaly MIT notice](../notices/LICENSE), [upstream third-party notices](../notices/THIRD-PARTY-NOTICES.md) and [Unicode License V3](../notices/UNICODE-LICENSE.txt). The upstream inventory covers the wider toolchain, including packages outside this app. |
| Microsoft C runtime | The build statically links release libraries. Microsoft's terms govern these components. The project MIT grant does not relicense them. |
| Windows APIs | The executable calls Windows system libraries. Do not copy Windows DLLs into the distribution. |
| Visual identity | The app embeds a project-specific droplet icon. The banner, handheld illustrations and welcome screen are documentation assets. Use platform names only to identify compatible hardware. |

The [Windows build](../tools/build-windows.ps1) embeds the project license and the three upstream notice files as UTF-8 text in executable resource `RT_RCDATA` (type 10, ID 101). A Windows resource viewer can open this entry. Include the same notices with standalone builds made through other build systems. Keep the files in source distributions.

### Build inputs

The three files in [notices](../notices/) match the Windows distribution of [Blood v0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25). Refresh them when changing toolchain versions or linking additional packages. Review the exact release toolchain and retain its license records.

The Microsoft libraries are `libcmt.lib`, `libvcruntime.lib` and `libucrt.lib`. Use a properly licensed build environment. Review the applicable Visual Studio and Windows SDK terms for the release channel, including any pass-through or end-user conditions. See [Microsoft's CRT library guide](https://learn.microsoft.com/en-us/cpp/c-runtime-library/crt-library-features) and [Visual Studio redistribution list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution). A list of redistributable DLLs alone does not establish rights for every static library.

Python, Pillow, optional Capstone, PowerShell, LLVM and the comparison executable are development tools. They are not included as software packages in the Windows distribution. If distributing a development environment, review each tool's license separately. The comparison script launches a separately supplied program. Its license does not grant permission to incorporate its source into this project.

## Release boundaries

- Distribute the executable or a source archive with the corresponding notices. Exclude local cartridges, firmware, saves, recordings, reference binaries, build caches and development captures.
- Use original or expressly licensed promotional material. Do not imply endorsement by a platform owner.
- Keep provenance records for source contributions, artwork and any future third-party components. Obtain permission for material outside the existing grants.
- Review any proposed access-control bypass, decryption feature or content download service separately before inclusion.
