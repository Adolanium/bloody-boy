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

    print("All twelve loader, EEPROM and ZIP integration cases passed.")
