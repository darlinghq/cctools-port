#!/usr/bin/env python3
"""Regression test: a chained bind keeps its addend at the limits of the inline and import table fields.

The inline addend of a plain bind is 19 bits signed for DYLD_CHAINED_PTR_ARM64E and 8 bits unsigned for
DYLD_CHAINED_PTR_64. Anything else goes in the import table, whose addend is 32 bits signed
(DYLD_CHAINED_IMPORT_ADDEND) or 64 bits (DYLD_CHAINED_IMPORT_ADDEND64).

Usage: LD64=/path/to/ld python3 -I run.py [clang]
Host only: needs a clang with the Apple Darwin targets; no SDK, no guest. Without LD64 it prints SKIP and exits 0.
Exit 1 on any mismatch.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile

ARCHS = {"arm64e": (1, -0x40000, 0x3FFFF), "arm64": (2, 0, 255), "x86_64": (2, 0, 255)}  # pointer format, inline range

# One dylib is linked per group, because the import format is chosen per image.
GROUPS = {
    "boundaries": [0, 16, 255, 256, 0x3FFFF, 0x40000, 0x50000, 0x7FFFF, 0x80000, 0x80001,
                   -8, -0x40000, -0x40001],
    "int32-limits": [0x7FFFFFFF, -0x80000000],
    "above-int32": [0x80000000],
    "uint32-max": [0xFFFFFFFF],
    "below-int32": [-0x80000001],
    "above-uint32": [0x100000000],
}


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0:
        sys.exit("FAIL: %s\n%s" % (" ".join(cmd), r.stdout))


def assemble(clang, arch, text, out):
    open(out + ".s", "w").write("\t.section __DATA,__data\n\t.p2align 3\n" + text)
    run([clang, "--target=%s-apple-macos13" % arch, "-c", out + ".s", "-o", out])
    if arch == "arm64e":
        # The in-tree ld64 predates the cpusubtype capability byte that newer clang writes.
        data = bytearray(open(out, "rb").read())
        struct.pack_into("<I", data, 8, 0x2)
        open(out, "wb").write(data)


def link(ld64, arch, out, objs):
    run([ld64, "-arch", arch, "-fixup_chains", "-platform_version", "macos", "13.0", "13.0", "-dylib",
         "-install_name", "/usr/lib/" + os.path.basename(out), "-o", out] + objs)


def decode(path, pointer_format):
    """Return (import format, {symbol: (inline addend, import table addend)}) for every bind of a dylib."""
    d = open(path, "rb").read()
    segs, symtab, cf = [], None, None
    off = 32
    for _ in range(struct.unpack_from("<I", d, 16)[0]):
        cmd, size = struct.unpack_from("<II", d, off)
        if cmd == 0x19:
            segs.append(struct.unpack_from("<QQQ", d, off + 24))  # vmaddr, vmsize, fileoff
        elif cmd == 0x2:
            symtab = struct.unpack_from("<III", d, off + 8)
        elif cmd == 0x80000034:
            cf = struct.unpack_from("<I", d, off + 8)[0]
        off += size

    _v, starts_off, imports_off, _so, count, fmt, _sf = struct.unpack_from("<IIIIIII", d, cf)
    entry, unpack = {1: (4, None), 2: (8, "<4xi"), 3: (16, "<8xq")}[fmt]
    addends = [struct.unpack_from(unpack, d, cf + imports_off + entry * i)[0] if unpack else 0 for i in range(count)]

    binds = {}
    starts = cf + starts_off
    for i in range(struct.unpack_from("<I", d, starts)[0]):
        so = struct.unpack_from("<I", d, starts + 4 + 4 * i)[0]
        if so == 0:
            continue
        _size, page_size, ptr_format, seg_off, _mvp, page_count = struct.unpack_from("<IHHQIH", d, starts + so)
        if ptr_format != pointer_format and (ptr_format, pointer_format) not in ((12, 1), (6, 2)):
            sys.exit("FAIL: pointer format %d, expected %d" % (ptr_format, pointer_format))
        for p in range(page_count):
            page_start = struct.unpack_from("<H", d, starts + so + 22 + 2 * p)[0]
            if page_start == 0xFFFF:
                continue
            vm = segs[0][0] + seg_off + p * page_size + page_start
            while True:
                fileoff = next(fo + vm - va for va, vs, fo in segs if va <= vm < va + vs)
                v = struct.unpack_from("<Q", d, fileoff)[0]
                if ptr_format in (1, 12):  # arm64e: ordinal 16, zero 16, addend 19, next 11, bind, auth
                    bind, step = (v >> 62) & 1, ((v >> 51) & 0x7FF) * 8
                    ordinal, inline = v & (0xFFFFFF if ptr_format == 12 else 0xFFFF), (v >> 32) & 0x7FFFF
                    inline -= (inline & 0x40000) << 1
                else:  # ptr64: ordinal 24, addend 8, reserved 19, next 12, bind
                    bind, step = v >> 63, ((v >> 51) & 0xFFF) * 4
                    ordinal, inline = v & 0xFFFFFF, (v >> 24) & 0xFF
                if bind:
                    binds[vm] = (inline, addends[ordinal])
                if step == 0:
                    break
                vm += step

    symoff, nsyms, stroff = symtab
    symbols = {}
    for i in range(nsyms):
        strx, value = struct.unpack_from("<I4xQ", d, symoff + 16 * i)
        name = d[stroff + strx:d.index(b"\0", stroff + strx)].decode()
        if value in binds:
            symbols[name] = binds[value]
    return fmt, symbols


def check(ld64, clang, arch, group, addends, tmp):
    pointer_format, low, high = ARCHS[arch]
    j = lambda n: os.path.join(tmp, "%s-%s-%s" % (arch, group, n))
    assemble(clang, arch, "\t.globl _ext\n_ext:\n\t.quad 0\n", j("stub.o"))
    link(ld64, arch, j("libstub.dylib"), [j("stub.o")])
    # Each addend is used on an imported symbol and on a weak definition of this image, which take different paths.
    text = "\t.globl _weak\n\t.weak_definition _weak\n_weak:\n\t.quad 0\n"
    want = {}
    for i, addend in enumerate(addends):
        for kind, target in (("import", "_ext"), ("weak", "_weak")):
            name = "_%s_%d" % (kind, i)
            text += "\t.globl %s\n%s:\n\t.quad %s + (%d)\n" % (name, name, target, addend)
            want[name] = (addend, 0) if low <= addend <= high else (0, addend)
    assemble(clang, arch, text, j("t.o"))
    link(ld64, arch, j("t.dylib"), [j("t.o"), j("libstub.dylib")])
    fmt, got = decode(j("t.dylib"), pointer_format)
    imported = [table for _inline, table in want.values()]
    want_fmt = 3 if any(not -0x80000000 <= a <= 0x7FFFFFFF for a in imported) else 2 if any(imported) else 1
    bad = 0
    if fmt != want_fmt:
        bad += 1
        print("  %s %s: imports_format %d, expected %d" % (arch, group, fmt, want_fmt))
    for name in sorted(want):
        if got.get(name) != want[name]:
            bad += 1
            print("  %s %s addend %#x: got (inline, import) %s, expected %s"
                  % (arch, name.split("_")[1], addends[int(name.split("_")[2])], got.get(name), want[name]))
    print("%s %s: %d binds, %d mismatches" % (arch, group, len(want), bad))
    return bad


def main():
    ld64 = os.environ.get("LD64")
    if not ld64:
        print("SKIP: LD64 not set")
        return
    clang = sys.argv[1] if len(sys.argv) > 1 else shutil.which("clang")
    if not clang:
        sys.exit("FAIL: no clang")
    with tempfile.TemporaryDirectory() as tmp:
        bad = sum(check(ld64, clang, arch, group, addends, tmp)
                  for arch in ARCHS for group, addends in GROUPS.items())
    if bad:
        sys.exit(1)
    print("PASS")


main()
