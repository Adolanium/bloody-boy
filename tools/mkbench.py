import struct, sys
# Build a tiny GBA SRAM-save benchmark ROM: every VBlank it runs a busy loop of
# BUSY_ITERS iterations and writes a 32-bit frame counter to SRAM offset 0.
if len(sys.argv) < 3:
    sys.exit('Usage: mkbench.py iterations output-path [disassemble]')
BUSY = int(sys.argv[1])
OUT = sys.argv[2]
ROM_SIZE = 0x10000
rom = bytearray(b'\x00' * ROM_SIZE)
BASE = 0x08000000

# 0:  ldr   r0, =0x04000006
# 1:  ldr   r1, =0x0E000000
# 2:  mov   r2, #0
# 3:  wait160: ldrh r3, [r0]
# 4:  cmp   r3, #160
# 5:  bne   wait160
# 6:  wait0:  ldrh r3, [r0]
# 7:  cmp   r3, #0
# 8:  bne   wait0
# 9:  ldr   r4, =BUSY
# 10: busy:  subs r4, r4, #1
# 11: bne   busy
# 12: add   r2, r2, #1
# 13: strb  r2, [r1]
# 14: mov   r3, r2, lsr #8
# 15: strb  r3, [r1, #1]
# 16: mov   r3, r2, lsr #16
# 17: strb  r3, [r1, #2]
# 18: mov   r3, r2, lsr #24
# 19: strb  r3, [r1, #3]
# 20: b     wait160
insns = [
    0xE59F0000,  # 0 ldr r0, [pc, #imm]
    0xE59F1000,  # 1 ldr r1, [pc, #imm]
    0xE3A02000,  # 2 mov r2, #0
    0xE1D030B0,  # 3 ldrh r3, [r0]
    0xE35300A0,  # 4 cmp r3, #160
    0x1A000000,  # 5 bne wait160
    0xE1D030B0,  # 6 ldrh r3, [r0]
    0xE3530000,  # 7 cmp r3, #0
    0x1A000000,  # 8 bne wait0
    0xE59F4000,  # 9 ldr r4, [pc, #imm]
    0xE2544001,  # 10 subs r4, r4, #1
    0x1A000000,  # 11 bne busy
    0xE2822001,  # 12 add r2, r2, #1
    0xE5C12000,  # 13 strb r2, [r1]
    0xE1A03422,  # 14 mov r3, r2, lsr #8
    0xE5C13001,  # 15 strb r3, [r1, #1]
    0xE1A03822,  # 16 mov r3, r2, lsr #16
    0xE5C13002,  # 17 strb r3, [r1, #2]
    0xE1A03C22,  # 18 mov r3, r2, lsr #24
    0xE5C13003,  # 19 strb r3, [r1, #3]
    0xEA000000,  # 20 b wait160
]

pool_off = len(insns) * 4
pool_abs = BASE + pool_off

def patch_ldr(idx, lit_off, rd):
    pc = BASE + idx * 4 + 8
    off = (pool_abs + lit_off) - pc
    assert 0 <= off < 4096
    insns[idx] = 0xE59F0000 | (rd << 12) | off

patch_ldr(0, 0, 0)
patch_ldr(1, 4, 1)
patch_ldr(9, 8, 4)

def patch_b(idx, target_idx):
    pc = BASE + idx * 4 + 8
    tgt = BASE + target_idx * 4
    off = (tgt - pc) >> 2
    insns[idx] = (insns[idx] & 0xFF000000) | (off & 0xFFFFFF)

patch_b(5, 3)
patch_b(8, 6)
patch_b(11, 10)
patch_b(20, 3)

words = insns + [0x04000006, 0x0E000000, BUSY]
for i, w in enumerate(words):
    struct.pack_into('<I', rom, i * 4, w)

rom[0xA0:0xAA] = b'SRAM_V113\x00'
rom[0xB0:0xB2] = b'AB'
chk = 0
for i in range(0xA0, 0xBD):
    chk = (chk - rom[i]) & 0xFF
rom[0xBD] = (chk - 0x19) & 0xFF
open(OUT, 'wb').write(rom)
print('wrote', OUT, 'busy', BUSY)
if len(sys.argv) > 3:
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    for ins in md.disasm(bytes(rom[0:pool_off]), BASE):
        print('%08X: %08X  %s %s' % (ins.address, struct.unpack_from('<I', rom, ins.address - BASE)[0], ins.mnemonic, ins.op_str))
