"""Windows integration tests. Pass the path to a release bba.app.main executable."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zipfile


def check(root, name, length, expected, signatures=()):
    cartridge = root / name
    output = cartridge.with_suffix(".out")
    with cartridge.open("wb") as f:
        f.write(bytes.fromhex("feffffea"))  # ARM branch to self
        f.truncate(length)
        for offset, signature in signatures:
            f.seek(offset)
            f.write(signature)
    result = subprocess.run([str(Path(sys.argv[1]).resolve()), "--headless", str(cartridge), "1",
                             "--save-out", str(output)], capture_output=True,
                            check=True, timeout=20)
    if expected is None:
        assert not output.exists() and b"Unsupported" in result.stderr, name
    else:
        assert output.stat().st_size == expected, name


def pack_bits_u16(bits):
    return b"".join(struct.pack("<H", b & 1) for b in bits)


def eeprom_write_bits(addr_bits, block, payload):
    bits = [1, 0]
    for i in range(addr_bits - 1, -1, -1):
        bits.append((block >> i) & 1)
    for byte in payload:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    bits.append(0)
    return bits


def eeprom_read_req_bits(addr_bits, block):
    bits = [1, 1]
    for i in range(addr_bits - 1, -1, -1):
        bits.append((block >> i) & 1)
    bits.append(0)
    return bits


def eeprom_expected_read_bits(payload):
    bits = [0, 0, 0, 0]
    for byte in payload:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    return bits


def build_eeprom_writer_rom(addr_bits, block, payload):
    stream = eeprom_write_bits(addr_bits, block, payload)
    count = len(stream)
    pool = [0x040000D4, 0x08000100, 0x02000000, 0x80000000 | count, 0x0DFFFF00]
    code_words = 15
    pool_base = code_words * 4

    def ldr_lit(rn, idx, pc):
        off = (pool_base + idx * 4) - (pc + 8)
        assert 0 <= off < 0x1000
        return 0xE59F0000 | (rn << 12) | off

    insns = [
        ldr_lit(0, 0, 0x00),       # r0 = DMA3 base
        ldr_lit(1, 1, 0x04),       # r1 = ROM bitstream
        ldr_lit(2, 2, 0x08),       # r2 = EWRAM staging buffer
        ldr_lit(3, 3, 0x0C),       # r3 = DMA3CNT (enable | count)
        0xE5801000,                # str r1, [r0, #0]
        0xE5802004,                # str r2, [r0, #4]
        0xE5803008,                # str r3, [r0, #8]  (ROM -> EWRAM)
        ldr_lit(4, 4, 0x1C),       # r4 = 0x0DFFFF00 (EEPROM)
        0xE5802000,                # str r2, [r0, #0]
        0xE5804004,                # str r4, [r0, #4]
        0xE5803008,                # str r3, [r0, #8]  (EWRAM -> EEPROM)
        0xE1D450B0,                # ldrh r5, [r4, #0] (poll ready)
        0xE3150001,                # tst r5, #1
        0x0AFFFFFC,                # beq -16
        0xEAFFFFFE,                # b .
    ]
    assert len(insns) == code_words
    rom = bytearray(0x400)
    rom[0:len(insns) * 4] = b"".join(struct.pack("<I", w) for w in insns)
    rom[pool_base:pool_base + len(pool) * 4] = b"".join(struct.pack("<I", w) for w in pool)
    rom[0xC0:0xCB] = b"EEPROM_V124"
    raw = pack_bits_u16(stream)
    rom[0x100:0x100 + len(raw)] = raw
    return bytes(rom)


def build_eeprom_verifier_rom(addr_bits, read_block, expected, confirm_block, confirm):
    req = eeprom_read_req_bits(addr_bits, read_block)
    exp = eeprom_expected_read_bits(expected)
    cfm = eeprom_write_bits(addr_bits, confirm_block, confirm)
    pool = [
        0x040000D4, 0x08000100, 0x0DFFFF00, 0x80000000 | len(req),
        0x02000000, 0x80000044, 0x08000200, 0x08000300, 0x80000000 | len(cfm),
    ]
    code_words = 29
    pool_base = code_words * 4

    def ldr_lit(rn, idx, pc):
        off = (pool_base + idx * 4) - (pc + 8)
        assert 0 <= off < 0x1000
        return 0xE59F0000 | (rn << 12) | off

    insns = [
        ldr_lit(0, 0, 0x00),       # 0x00 r0 = DMA3 base
        ldr_lit(1, 1, 0x04),       # 0x04 r1 = read request
        ldr_lit(2, 2, 0x08),       # 0x08 r2 = 0x0DFFFF00
        ldr_lit(3, 3, 0x0C),       # 0x0C r3 = enable | len(req)
        0xE5801000,                # 0x10 DMA3SAD = req
        0xE5802004,                # 0x14 DMA3DAD = EEPROM
        0xE5803008,                # 0x18 DMA3CNT
        ldr_lit(4, 4, 0x1C),       # 0x1C r4 = EWRAM dst
        ldr_lit(3, 5, 0x20),       # 0x20 r3 = enable | 68
        0xE5802000,                # 0x24 DMA3SAD = EEPROM
        0xE5804004,                # 0x28 DMA3DAD = EWRAM
        0xE5803008,                # 0x2C DMA3CNT (read 68 bits)
        ldr_lit(5, 6, 0x30),       # 0x30 r5 = expected 68 halfwords
        0xE3A06044,                # 0x34 mov r6, #68
        0xE0D470B2,                # 0x38 ldrh r7, [r4], #2
        0xE0D580B2,                # 0x3C ldrh r8, [r5], #2
        0xE1570008,                # 0x40 cmp r7, r8
        0x1A000009,                # 0x44 bne 0x70 (mismatch -> halt)
        0xE2566001,                # 0x48 subs r6, r6, #1
        0x1AFFFFF9,                # 0x4C bne 0x38
        ldr_lit(1, 7, 0x50),       # 0x50 r1 = confirm write stream
        ldr_lit(3, 8, 0x54),       # 0x54 r3 = enable | len(cfm)
        0xE5801000,                # 0x58 DMA3SAD = confirm
        0xE5802004,                # 0x5C DMA3DAD = EEPROM
        0xE5803008,                # 0x60 DMA3CNT (write confirm block)
        0xE1D270B0,                # 0x64 ldrh r7, [r2, #0]
        0xE3170001,                # 0x68 tst r7, #1
        0x0AFFFFFC,                # 0x6C beq 0x64
        0xEAFFFFFE,                # 0x70 b .
    ]
    assert len(insns) == code_words
    rom = bytearray(0x500)
    rom[0:len(insns) * 4] = b"".join(struct.pack("<I", w) for w in insns)
    rom[pool_base:pool_base + len(pool) * 4] = b"".join(struct.pack("<I", w) for w in pool)
    rom[0xC0:0xCB] = b"EEPROM_V124"
    req_raw = pack_bits_u16(req)
    exp_raw = pack_bits_u16(exp)
    cfm_raw = pack_bits_u16(cfm)
    rom[0x100:0x100 + len(req_raw)] = req_raw
    rom[0x200:0x200 + len(exp_raw)] = exp_raw
    rom[0x300:0x300 + len(cfm_raw)] = cfm_raw
    return bytes(rom)


def check_eeprom_roundtrip(root, label, addr_bits, expected_size, block, payload, confirm_block):
    exe = str(Path(sys.argv[1]).resolve())
    writer = root / f"{label}_write.gba"
    verifier = root / f"{label}_verify.gba"
    sav1 = root / f"{label}.sav"
    sav2 = root / f"{label}_verified.sav"
    confirm = b"PASSED!!"
    writer.write_bytes(build_eeprom_writer_rom(addr_bits, block, payload))
    verifier.write_bytes(build_eeprom_verifier_rom(addr_bits, block, payload, confirm_block, confirm))

    subprocess.run([exe, "--headless", str(writer), "1", "--save-out", str(sav1)],
                   capture_output=True, check=True, timeout=20)
    data1 = sav1.read_bytes()
    assert len(data1) == expected_size, (label, len(data1))
    assert data1[block * 8:block * 8 + 8] == payload, label
    assert data1[:block * 8] == b"\xff" * (block * 8), label
    assert data1[block * 8 + 8:] == b"\xff" * (expected_size - block * 8 - 8), label

    subprocess.run([exe, "--headless", str(verifier), "1",
                    "--save-in", str(sav1), "--save-out", str(sav2)],
                   capture_output=True, check=True, timeout=20)
    data2 = sav2.read_bytes()
    assert len(data2) == expected_size, (label, len(data2))
    assert data2[block * 8:block * 8 + 8] == payload, label
    assert data2[confirm_block * 8:confirm_block * 8 + 8] == confirm, f"{label} read-back failed"


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    mb = 1024 * 1024
    check(folder, "small.gba", 191, None)
    check(folder, "bad.sav", mb, None)
    check(folder, "too big.gba", 32 * mb + 1, None)
    check(folder, "tiny.gba", 192, 32768)
    check(folder, "padded.gba", mb + 17, 8192, [(mb + 9, b"EEPROM_V")])
    check(folder, "split.gba", 2 * mb, 65536, [(mb - 3, b"FLASH_V")])
    check(folder, "split512.gba", 2 * mb, 65536, [(mb - 4, b"FLASH512_V")])
    check(folder, "unicode-λ.gba", 32 * mb, 131072, [
        (222, b"EEPROM_V"), (mb, b"FLASH_V"), (31 * mb - 1, b"FLASH1M_V")])
    check_eeprom_roundtrip(folder, "eeprom512", 6, 512, 3, bytes.fromhex("0123456789abcdef"), 4)
    check_eeprom_roundtrip(folder, "eeprom8k", 14, 8192, 677, bytes.fromhex("fedcba9876543210"), 678)

    # ZIP integration tests: dynamic DEFLATE + Stored ZIP archives containing GBA & EEPROM ROMs.
    exe = str(Path(sys.argv[1]).resolve())
    for mode_name, comp in [("zip_deflate", zipfile.ZIP_DEFLATED), ("zip_stored", zipfile.ZIP_STORED)]:
        rom_data = build_eeprom_writer_rom(6, 5, bytes.fromhex("a1b2c3d4e5f60718"))
        # Add varied padding to force dynamic Huffman trees in ZIP_DEFLATED.
        rom_data = rom_data + bytes((i * 73 + (i >> 3)) & 0xFF for i in range(4096))
        zpath = folder / f"{mode_name}.zip"
        with zipfile.ZipFile(zpath, "w", compression=comp) as zf:
            zf.writestr("readme.txt", "ignored non-rom file")
            zf.writestr("nested/game.gba", rom_data)
        zout = folder / f"{mode_name}.sav"
        subprocess.run([exe, "--headless", str(zpath), "1", "--save-out", str(zout)],
                       capture_output=True, check=True, timeout=20)
        zbytes = zout.read_bytes()
        assert len(zbytes) == 512 and zbytes[40:48] == bytes.fromhex("a1b2c3d4e5f60718"), mode_name

    # Two-process TCP loopback Link Cable tests: GB/GBC serial + GBA 16-bit Multi-Player!
    def build_gb_link_rom(is_master: bool, send_byte: int) -> bytes:
        rom = bytearray(65536)
        rom[0x100:0x103] = bytes([0xC3, 0x50, 0x01]) # jp 0x0150
        rom[0x143] = 0x80 # CGB
        rom[0x147] = 0x03 # MBC1+RAM+BATTERY
        rom[0x148] = 0x01 # 64 KiB
        rom[0x149] = 0x02 # 8 KiB SRAM
        chk = 0
        for i in range(0x134, 0x14D):
            chk = (chk - rom[i] - 1) & 0xFF
        rom[0x14D] = chk
        code = bytearray([0x3E, 0x0A, 0xEA, 0x00, 0x00]) # ld a, 0x0A; ld (0x0000), a
        if is_master:
            # Wait 10 VBlanks for client TCP handshake & SC=0x80 arm.
            code += bytes([
                0x06, 0x0A,             # ld b, 10
                0xF0, 0x44, 0xFE, 0x90, 0x20, 0xFA, # wait LY == 144
                0xF0, 0x44, 0xFE, 0x90, 0x28, 0xFA, # wait LY != 144
                0x05, 0x20, 0xF1,       # dec b; jr nz, -15
            ])
        code += bytes([
            0x3E, 0x00, 0xE0, 0x0F,                 # ldh (IF), 0
            0x3E, send_byte & 0xFF, 0xE0, 0x01,     # ldh (SB), send_byte
            0x3E, 0x81 if is_master else 0x80, 0xE0, 0x02, # ldh (SC), 0x81/0x80
            0xF0, 0x02, 0xCB, 0x7F, 0x20, 0xFA,     # poll SC bit 7
            0xF0, 0x01, 0xEA, 0x00, 0xA0,           # ld (0xA000), SB
            0xF0, 0x0F, 0xEA, 0x01, 0xA0,           # ld (0xA001), IF
            0x18, 0xFE,                             # jr $
        ])
        rom[0x150:0x150 + len(code)] = code
        return bytes(rom)

    def build_gba_link_rom(is_master: bool, send_word: int) -> bytes:
        # ARM7TDMI GBA Multi-Player 16-bit link test; stores SIOMULTI0, SIOMULTI1, IF, SIOCNT into SRAM (0x0E000000).
        rom = bytearray(0x400)
        pb = 0x100
        pool = [0x04000000, 0x0E000000, send_word & 0xFFFF, 0x6000, 0x6080]
        lit = lambda rn, idx, pc: 0xE59F0000 | (rn << 12) | ((pb + idx * 4) - (pc + 8))
        insns = []
        pc = lambda: len(insns) * 4
        insns.append(lit(0, 0, pc()))           # r0 = 0x04000000 (IO)
        insns.append(lit(1, 1, pc()))           # r1 = 0x0E000000 (SRAM)
        insns.append(0xE3A02000)                # r2 = 0
        insns.append(0xE1C02DB4)                # strh r2, [r0, #0x134] (RCNT = 0)
        insns.append(lit(2, 2, pc()))           # r2 = send_word
        insns.append(0xE1C02CB0 + 0xA)          # strh r2, [r0, #0x12A] (SIOMLT_SEND)
        insns.append(lit(2, 3, pc()))           # r2 = 0x6000 (Multi + IRQ)
        insns.append(0xE1C02C88 + 0x30)         # -> fix encoding via helper below!
        # Let's use explicit verified ARM strh/ldrh/strb encodings with base r4 = 0x04000120:
        insns = []
        pool = [0x04000120, 0x04000006, 0x04000202, 0x0E000000, send_word & 0xFFFF, 0x6000, 0x6080]
        insns.append(lit(4, 0, pc()))           # r4 = 0x04000120 (SIO base)
        insns.append(lit(5, 1, pc()))           # r5 = 0x04000006 (VCOUNT)
        insns.append(lit(6, 2, pc()))           # r6 = 0x04000202 (IF)
        insns.append(lit(7, 3, pc()))           # r7 = 0x0E000000 (SRAM)
        insns.append(0xE3A02000)                # mov r2, #0
        insns.append(0xE1C421B4)                # strh r2, [r4, #0x14] (RCNT=0)
        insns.append(0xE3A02080)                # mov r2, #0x80
        insns.append(0xE1C620B0)                # strh r2, [r6] (ack Serial IF)
        insns.append(lit(2, 4, pc()))           # r2 = send_word
        insns.append(0xE1C420BA)                # strh r2, [r4, #0x0A] (SIOMLT_SEND)
        insns.append(lit(2, 5, pc()))           # r2 = 0x6000
        insns.append(0xE1C420B8)                # strh r2, [r4, #0x08] (SIOCNT = 0x6000)
        if is_master:
            insns.append(0xE3A0300A)            # mov r3, #10 (wait 10 VBlanks)
            w1 = len(insns)
            insns.append(0xE1D520B0)            # ldrh r2, [r5] (VCOUNT)
            insns.append(0xE35200A0)            # cmp r2, #160
            insns.append(0x1A000000 | ((w1 - len(insns) - 2) & 0xFFFFFF)) # bne w1
            w2 = len(insns)
            insns.append(0xE1D520B0)            # ldrh r2, [r5]
            insns.append(0xE35200A0)            # cmp r2, #160
            insns.append(0x0A000000 | ((w2 - len(insns) - 2) & 0xFFFFFF)) # beq w2
            insns.append(0xE2533001)            # subs r3, r3, #1
            insns.append(0x1A000000 | ((w1 - len(insns) - 2) & 0xFFFFFF)) # bne w1
            insns.append(lit(2, 6, pc()))       # r2 = 0x6080 (Start!)
            insns.append(0xE1C420B8)            # strh r2, [r4, #0x08]
        # Wait for Serial IRQ flag (IF bit 7 = 0x80) on BOTH master and slave!
        wp = len(insns)
        insns.append(0xE1D620B0)                # ldrh r2, [r6] (IF)
        insns.append(0xE3120080)                # tst r2, #0x80
        insns.append(0x0A000000 | ((wp - len(insns) - 2) & 0xFFFFFF)) # beq wp
        # Store SIOMULTI0 (bytes 0..1), SIOMULTI1 (bytes 2..3), SIOCNT (bytes 4..5) into SRAM!
        insns.append(0xE1D420B0)                # ldrh r2, [r4, #0] (SIOMULTI0)
        insns.append(0xE5C72000)                # strb r2, [r7, #0]
        insns.append(0xE1A02422)                # mov r2, r2, lsr #8
        insns.append(0xE5C72001)                # strb r2, [r7, #1]
        insns.append(0xE1D420B2)                # ldrh r2, [r4, #2] (SIOMULTI1)
        insns.append(0xE5C72002)                # strb r2, [r7, #2]
        insns.append(0xE1A02422)                # mov r2, r2, lsr #8
        insns.append(0xE5C72003)                # strb r2, [r7, #3]
        insns.append(0xE1D420B8)                # ldrh r2, [r4, #8] (SIOCNT)
        insns.append(0xE5C72004)                # strb r2, [r7, #4]
        insns.append(0xEAFFFFFE)                # b .
        for idx, w in enumerate(insns):
            struct.pack_into("<I", rom, idx * 4, w)
        for idx, w in enumerate(pool):
            struct.pack_into("<I", rom, pb + idx * 4, w)
        return bytes(rom)

    import time as _time
    # 13. Two-process GB/GBC TCP loopback link cable test
    gb_h_rom = folder / "gb_host.gbc"; gb_c_rom = folder / "gb_client.gbc"
    gb_h_sav = folder / "gb_host.sav"; gb_c_sav = folder / "gb_client.sav"
    gb_h_rom.write_bytes(build_gb_link_rom(True, 0xA5))
    gb_c_rom.write_bytes(build_gb_link_rom(False, 0x5A))
    ph = subprocess.Popen([exe, "--headless", str(gb_h_rom), "45", "--link-host", "42952", "--save-out", str(gb_h_sav)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    _time.sleep(0.08)
    pc_p = subprocess.Popen([exe, "--headless", str(gb_c_rom), "45", "--link-connect", "42952", "--save-out", str(gb_c_sav)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert ph.wait(timeout=20) == 0 and pc_p.wait(timeout=20) == 0
    hs = gb_h_sav.read_bytes(); cs = gb_c_sav.read_bytes()
    assert hs[0] == 0x5A and (hs[1] & 8) != 0, f"GB link host failed: {hs[:4]!r}"
    assert cs[0] == 0xA5 and (cs[1] & 8) != 0, f"GB link client failed: {cs[:4]!r}"

    # 14. Two-process GBA 16-bit Multi-Player TCP loopback link cable test
    gba_h_rom = folder / "gba_host.gba"; gba_c_rom = folder / "gba_client.gba"
    gba_h_sav = folder / "gba_host.sav"; gba_c_sav = folder / "gba_client.sav"
    gba_h_rom.write_bytes(build_gba_link_rom(True, 0x1234))
    gba_c_rom.write_bytes(build_gba_link_rom(False, 0xBEEF))
    ph = subprocess.Popen([exe, "--headless", str(gba_h_rom), "45", "--link-host", "42953", "--save-out", str(gba_h_sav)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    _time.sleep(0.08)
    pc_p = subprocess.Popen([exe, "--headless", str(gba_c_rom), "45", "--link-connect", "42953", "--save-out", str(gba_c_sav)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert ph.wait(timeout=20) == 0 and pc_p.wait(timeout=20) == 0
    hs = gba_h_sav.read_bytes(); cs = gba_c_sav.read_bytes()
    h0, h1 = struct.unpack_from("<HH", hs, 0)
    c0, c1 = struct.unpack_from("<HH", cs, 0)
    assert h0 == 0x1234 and h1 == 0xBEEF, f"GBA link host failed: {hex(h0)} {hex(h1)}"
    assert c0 == 0x1234 and c1 == 0xBEEF and (cs[4] & 0x3C) == 0x1C, f"GBA link client failed: {hex(c0)} {hex(c1)} sc={hex(cs[4])}"

    # 15. Headless GBA CodeBreaker + Raw ROM patch .cht integration test
    gba_c_rom = folder / "cheat_gba.gba"
    gba_c_cht = folder / "cheat_gba.cht"
    gba_c_sav = folder / "cheat_gba.sav"
    rom = bytearray(0x400)
    # Loop: read u16 at EWRAM 0x02000100 (written by CodeBreaker) and u16 at ROM 0x08000200 (patched by Raw ROM cheat),
    # store both into SRAM 0x0E000000..0x0E000003!
    pb = 0x100
    lit = lambda rn, idx, pc: 0xE59F0000 | (rn << 12) | ((pb + idx * 4) - (pc + 8))
    insns = []; pc = lambda: len(insns) * 4
    pool = [0x02000100, 0x08000200, 0x0E000000]
    insns.append(lit(0, 0, pc()))
    insns.append(lit(1, 1, pc()))
    insns.append(lit(2, 2, pc()))
    loop_i = len(insns)
    insns.append(0xE1D030B0) # ldrh r3, [r0]
    insns.append(0xE5C23000) # strb r3, [r2, #0]
    insns.append(0xE1A03423) # mov r3, r3, lsr #8
    insns.append(0xE5C23001) # strb r3, [r2, #1]
    insns.append(0xE1D130B0) # ldrh r3, [r1]
    insns.append(0xE5C23002) # strb r3, [r2, #2]
    insns.append(0xE1A03423) # mov r3, r3, lsr #8
    insns.append(0xE5C23003) # strb r3, [r2, #3]
    insns.append(0xEA000000 | ((loop_i - len(insns) - 2) & 0xFFFFFF))
    for i, w in enumerate(insns): struct.pack_into("<I", rom, i * 4, w)
    for i, w in enumerate(pool): struct.pack_into("<I", rom, pb + i * 4, w)
    struct.pack_into("<H", rom, 0x200, 0x1111)
    gba_c_rom.write_bytes(rom)
    gba_c_cht.write_text("# Bloody Boy Cheats v1\nmaster=1\n\n[CB HP]\nenabled=1\ntype=auto\n82000100 03E7\n\n[ROM Patch]\nenabled=1\ntype=raw\n08000200:BEEF\n")
    subprocess.run([exe, "--headless", str(gba_c_rom), "3", "--cheats", str(gba_c_cht), "--save-out", str(gba_c_sav)],
                   capture_output=True, check=True, timeout=20)
    gsav = gba_c_sav.read_bytes()
    assert struct.unpack_from("<HH", gsav, 0) == (0x03E7, 0xBEEF), gsav[:8].hex()

    # 16. Headless GBC Game Genie + GameShark .cht integration test
    gb_c_rom = folder / "cheat_gb.gbc"
    gb_c_cht = folder / "cheat_gb.cht"
    gb_c_sav = folder / "cheat_gb.sav"
    grom = bytearray(65536)
    grom[0x100:0x103] = bytes([0xC3, 0x50, 0x01])
    grom[0x143] = 0x80; grom[0x147] = 0x03; grom[0x148] = 0x01; grom[0x149] = 0x02
    chk = 0
    for i in range(0x134, 0x14D): chk = (chk - grom[i] - 1) & 0xFF
    grom[0x14D] = chk
    grom[0x0300] = 0x11 # Game Genie will patch 0x0300 -> 0x77
    # Code: enable SRAM; loop: copy (0x0300)->(0xA000) and (0xC100)->(0xA001)
    gcode = bytes([
        0x3E, 0x0A, 0xEA, 0x00, 0x00,
        0xFA, 0x00, 0x03, 0xEA, 0x00, 0xA0, # ld a,(0x0300); ld (0xA000),a
        0xFA, 0x00, 0xC1, 0xEA, 0x01, 0xA0, # ld a,(0xC100); ld (0xA001),a
        0x18, 0xF2,                         # jr -14
    ])
    grom[0x150:0x150 + len(gcode)] = gcode
    gb_c_rom.write_bytes(grom)
    gb_c_cht.write_text("# Bloody Boy Cheats v1\nmaster=1\n\n[GG]\nenabled=1\ntype=auto\n773-00F\n\n[GS]\nenabled=1\ntype=auto\n019900C1\n")
    subprocess.run([exe, "--headless", str(gb_c_rom), "3", "--cheats", str(gb_c_cht), "--save-out", str(gb_c_sav)],
                   capture_output=True, check=True, timeout=20)
    cbsav = gb_c_sav.read_bytes()
    assert cbsav[0] == 0x77 and cbsav[1] == 0x99, cbsav[:4].hex()

    # 17. Sidecar IPS soft patching + PNG screenshot output verified with zlib/CRC32
    import zlib
    ips_rom = folder / "softpatch.gba"
    ips_pat = folder / "softpatch.ips"
    ips_sav = folder / "softpatch.sav"
    ips_png = folder / "softpatch.png"
    ips_rom.write_bytes(rom)  # rom reads halfword at 0x200 (0x1111) into SRAM[2..3]
    ips_bytes = b"PATCH" + bytes([0x00, 0x02, 0x00, 0x00, 0x02, 0x34, 0x12]) + b"EOF"
    ips_pat.write_bytes(ips_bytes)
    subprocess.run([exe, "--headless", str(ips_rom), "2", "--save-out", str(ips_sav), "--png", str(ips_png)],
                   capture_output=True, check=True, timeout=20)
    psav = ips_sav.read_bytes()
    assert struct.unpack_from("<H", psav, 2)[0] == 0x1234, psav[:8].hex()
    png_data = ips_png.read_bytes()
    assert png_data[:8] == b"\x89PNG\r\n\x1a\n"
    # Walk PNG chunks, verify every chunk CRC-32, and decompress IDAT via zlib
    pos = 8
    idat = bytearray()
    w = h = 0
    while pos < len(png_data):
        clen = struct.unpack_from(">I", png_data, pos)[0]
        ctype = png_data[pos + 4:pos + 8]
        cdata = png_data[pos + 8:pos + 8 + clen]
        ccrc = struct.unpack_from(">I", png_data, pos + 8 + clen)[0]
        assert (zlib.crc32(ctype + cdata) & 0xFFFFFFFF) == ccrc, f"Bad CRC in {ctype}"
        if ctype == b"IHDR":
            w, h = struct.unpack_from(">II", cdata, 0)
        elif ctype == b"IDAT":
            idat.extend(cdata)
        pos += 12 + clen
    raw_px = zlib.decompress(bytes(idat))
    assert (w, h) == (240, 160) and len(raw_px) == 160 * (1 + 240 * 3)

    # 18. Explicit --patch BPS soft patching
    def enc_vli(v: int) -> bytes:
        out = bytearray()
        while True:
            x = v & 0x7F
            v >>= 7
            if v == 0:
                out.append(0x80 | x)
                return bytes(out)
            out.append(x)
            v -= 1
    bps_rom = folder / "bps_base.gba"
    bps_pat = folder / "override.bps"
    bps_sav = folder / "bps_out.sav"
    bps_rom.write_bytes(rom)
    target = bytearray(rom)
    struct.pack_into("<H", target, 0x200, 0xCAFE)
    bps = bytearray(b"BPS1")
    bps += enc_vli(len(rom)) + enc_vli(len(target)) + enc_vli(0)
    bps += enc_vli(((0x200 - 1) << 2) | 0)  # SourceRead 0x200
    bps += enc_vli(((2 - 1) << 2) | 1) + bytes([0xFE, 0xCA])  # TargetRead 2
    bps += enc_vli((((len(rom) - 0x202) - 1) << 2) | 0)  # SourceRead rest
    bps += struct.pack("<II", zlib.crc32(rom) & 0xFFFFFFFF, zlib.crc32(target) & 0xFFFFFFFF)
    bps += struct.pack("<I", zlib.crc32(bps) & 0xFFFFFFFF)
    bps_pat.write_bytes(bytes(bps))
    subprocess.run([exe, "--headless", str(bps_rom), "2", "--patch", str(bps_pat), "--save-out", str(bps_sav)],
                   capture_output=True, check=True, timeout=20)
    bsav = bps_sav.read_bytes()
    assert struct.unpack_from("<H", bsav, 2)[0] == 0xCAFE, bsav[:8].hex()

    # 19. Pure-Blood .7z archive extraction (REAL Python lzma1-compressed ROM + EncodedHeader!)
    import lzma
    def sz_u64(v: int) -> bytes:
        if v < 0x80: return bytes([v])
        mask = 0x80
        n = 1
        while v >= (1 << (7 * n + 8 - n)) and n < 8:
            mask |= 0x80 >> n
            n += 1
        out = bytearray([mask | (v >> (8 * n))])
        for i in range(n):
            out.append((v >> (8 * i)) & 0xFF)
        return bytes(out)

    # Compress the GBA ROM using standard LZMA1 (lc=3, lp=0, pb=2 -> prop byte 0x5D)
    raw_lzma = lzma.compress(bytes(rom), format=lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA1, "lc": 3, "lp": 0, "pb": 2, "dict_size": 65536}])
    fname_u16 = "archived.gba".encode("utf-16-le") + b"\x00\x00"
    plain_hdr = bytearray([
        0x01,  # kHeader
        0x04,  # kMainStreamsInfo
        0x06, 0x00, 0x01, 0x09,  # kPackInfo: packPos=0, numPack=1, kSize
    ])
    plain_hdr += sz_u64(len(raw_lzma)) + bytes([0x00])
    # kUnPackInfo: 1 folder, 1 LZMA1 coder (id=03 01 01, props=5 bytes: 0x5D + dict_size LE)
    plain_hdr += bytes([0x07, 0x0B, 0x01, 0x00, 0x01, 0x23, 0x03, 0x01, 0x01, 0x05, 0x5D]) + struct.pack("<I", 65536)
    plain_hdr += bytes([0x0C]) + sz_u64(len(rom)) + bytes([0x00, 0x00])
    plain_hdr += bytes([0x05, 0x01, 0x11]) + sz_u64(1 + len(fname_u16)) + bytes([0x00]) + fname_u16 + bytes([0x00, 0x00])

    # Compress the header itself as kEncodedHeader (0x17) just like real 7-Zip!
    hdr_lzma = lzma.compress(bytes(plain_hdr), format=lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA1, "lc": 3, "lp": 0, "pb": 2, "dict_size": 65536}])
    enc_hdr = bytearray([0x17, 0x06]) + sz_u64(len(raw_lzma)) + bytes([0x01, 0x09]) + sz_u64(len(hdr_lzma)) + bytes([0x00])
    enc_hdr += bytes([0x07, 0x0B, 0x01, 0x00, 0x01, 0x23, 0x03, 0x01, 0x01, 0x05, 0x5D]) + struct.pack("<I", 65536)
    enc_hdr += bytes([0x0C]) + sz_u64(len(plain_hdr)) + bytes([0x00, 0x00])

    pack_blob = raw_lzma + hdr_lzma
    start_hdr = struct.pack("<QQI", len(pack_blob), len(enc_hdr), zlib.crc32(enc_hdr) & 0xFFFFFFFF)
    arc_7z = b"\x37\x7A\xBC\xAF\x27\x1C\x00\x04" + struct.pack("<I", zlib.crc32(start_hdr) & 0xFFFFFFFF) + start_hdr + pack_blob + enc_hdr
    sz_path = folder / "lzma_rom.7z"
    sz_sav = folder / "lzma_rom.sav"
    sz_path.write_bytes(arc_7z)
    subprocess.run([exe, "--headless", str(sz_path), "2", "--save-out", str(sz_sav)],
                   capture_output=True, check=True, timeout=20)
    sz_s = sz_sav.read_bytes()
    assert struct.unpack_from("<H", sz_s, 2)[0] == 0x1111, sz_s[:8].hex()

    # 20. Real GBA BIOS --bios CLI test (executes from 0x00000000 -> ROM -> hardware SWI 0x08 -> writes SRAM[0]=0x77)
    bios_rom = folder / "bios_test.gba"
    bios_bin = folder / "test_gba_bios.bin"
    bios_sav = folder / "bios_test.sav"
    brom = bytearray(0x200)
    # 0x08000000: b +0 (EA000000 -> 0x08000008); nop; mov r1,#0x0E000000; swi #1; strb r0,[r1]; b $
    for idx, w in enumerate([0xEA000000, 0xE1A00000, 0xE3A0140E, 0xEF000001, 0xE5C10000, 0xEAFFFFFE]):
        struct.pack_into("<I", brom, idx * 4, w)
    bios_rom.write_bytes(brom)
    bbin = bytearray(16384)
    struct.pack_into("<I", bbin, 0x00, 0xEA00000E)  # b 0x40
    struct.pack_into("<I", bbin, 0x08, 0xE3A00077)  # SWI vector: mov r0, #0x77
    struct.pack_into("<I", bbin, 0x0C, 0xE1B0F00E)  # movs pc, lr
    struct.pack_into("<I", bbin, 0x40, 0xE3A02408)  # Reset: mov r2, #0x08000000
    struct.pack_into("<I", bbin, 0x44, 0xE12FFF12)  # bx r2
    bios_bin.write_bytes(bbin)
    subprocess.run([exe, "--headless", str(bios_rom), "2", "--bios", str(bios_bin), "--save-out", str(bios_sav)],
                   capture_output=True, check=True, timeout=20)
    assert bios_sav.read_bytes()[0] == 0x77, bios_sav.read_bytes()[:4].hex()

    print("All twenty loader, EEPROM, ZIP, 7z/LZMA, BIOS, TCP link, cheat, soft-patch and PNG integration cases passed.")
