"""Windows integration tests. Pass the path to a release bba.app.main executable."""
from pathlib import Path
import subprocess
import sys
import tempfile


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


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    mb = 1024 * 1024
    check(folder, "small.gba", 191, None)
    check(folder, "bad.sav", mb, None)
    check(folder, "too big.gba", 32 * mb + 1, None)
    check(folder, "tiny.gba", 192, 32768)
    check(folder, "padded.gba", mb + 17, 8192, [(mb + 9, b"EEPROM_V")])
    check(folder, "split.gba", 2 * mb, 65536, [(mb - 3, b"FLASH_V")])
    check(folder, "unicode-λ.gba", 32 * mb, 131072, [
        (222, b"EEPROM_V"), (mb, b"FLASH_V"), (31 * mb - 1, b"FLASH1M_V")])
    print("All seven loader cases passed.")
