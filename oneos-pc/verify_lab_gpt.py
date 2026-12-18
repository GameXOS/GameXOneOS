"""Read the built QEMU disk. Corruptions are confined to an in-memory copy."""
import io
from pathlib import Path
import sys
from x610_preflight import layout

image = io.BytesIO(Path(sys.argv[1]).read_bytes())
_, names, _ = layout(image, 512)
if names != {"oneos-lab"}:
    raise SystemExit("Unexpected virtual partition names")
data = image.getbuffer()
for address in (512+16, 1024, len(data)-512+16, len(data)-1024, 2048*512+82):
    data[address] ^= 1
    try:
        layout(image, 512)
    except ValueError:
        pass
    else:
        raise SystemExit("Corrupt virtual GPT/ESP accepted")
    finally:
        data[address] ^= 1
print("Mirrored GPT, ESP header and five negative checks passed")
