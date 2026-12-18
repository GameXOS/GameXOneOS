"""Export only checksum-validated ACPI tables from the isolated 1 GiB virt lab."""
import json
from pathlib import Path
import re
import socket
import tempfile


def check(condition):
    if not condition:
        raise ValueError("Unexpected virtual ACPI layout")


def number(data, start, width):
    check(start + width <= len(data))
    return int.from_bytes(data[start:start+width], "little")


def capture(read, address):
    root = read(address, 36)
    check(root[:8] == b"RSD PTR " and root[15] >= 2 and number(root, 20, 4) == 36)
    check(sum(root[:20]) % 256 == sum(root) % 256 == 0)
    result = {"RSDP": root}

    def table(ptr, sig):
        h = read(ptr, 36)
        size = number(h, 4, 4)
        check(h[:4] == sig and 36 <= size <= 2**20)
        data = read(ptr, size)
        check(len(data) == size and data[:36] == h and sum(data) % 256 == 0)
        key = sig.decode("ascii")
        check(key not in result)
        result[key] = data
        return data

    xsdt = table(number(root, 24, 8), b"XSDT")
    check((len(xsdt)-36) % 8 == 0 and len(xsdt) <= 36+512*8)
    for index in range(36, len(xsdt), 8):
        ptr = number(xsdt, index, 8)
        sig = read(ptr, 4)
        if sig in (b"FACP", b"APIC", b"GTDT"):
            table(ptr, sig)
    check({"FACP", "APIC", "GTDT"} <= result.keys())
    table(number(result["FACP"], 140, 8), b"DSDT")
    return result


def export():
    log = Path("out/serial.log").read_bytes()
    matches = re.findall(rb"QEMU RSDP ([0-9a-f]{16})", log)
    check(len(matches) == 1)
    with socket.socket(socket.AF_UNIX) as sock, tempfile.TemporaryDirectory() as tmp:
        sock.settimeout(10)
        sock.connect("lab.qmp")
        stream = sock.makefile("rwb", buffering=0)
        check("QMP" in json.loads(stream.readline()))

        def command(name, **args):
            sock.sendall(json.dumps({"execute": name, "arguments": args}).encode()+b"\n")
            while True:
                response = json.loads(stream.readline())
                if "event" not in response:
                    if "return" not in response:
                        raise RuntimeError(response.get("error"))
                    return

        command("qmp_capabilities")
        command("stop")

        def read(addr, size):
            check(0x40000000 <= addr and addr+size <= 0x80000000)
            path = Path(tmp) / "table.bin"
            command("pmemsave", val=addr, size=size, filename=str(path))
            data = path.read_bytes()
            path.unlink()
            check(len(data) == size)
            return data

        tables = capture(read, int(matches[0], 16))
        folder = Path("out/QEMU-only-ACPI")
        folder.mkdir(exist_ok=True)
        for name, data in tables.items():
            (folder / (name+".dat")).write_bytes(data)
            print("QEMU ACPI", name, len(data), "bytes, checksum OK")


if __name__ == "__main__":
    export()
