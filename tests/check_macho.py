# Structural validation of kcs's Mach-O output with LIEF (macOS is not available to run it on).
import sys, lief
kind, path = sys.argv[1], sys.argv[2]
b = lief.parse(path)
assert b is not None, "LIEF could not parse " + path
segs = {s.name: s for s in b.segments}
for need in ("__TEXT", "__DATA", "__LINKEDIT"):
    assert need in segs, "missing " + need
    s = segs[need]; assert s.file_offset % 4096 == 0 and s.virtual_address % 4096 == 0, need + " not page aligned"
if kind == "static":
    assert str(b.header.file_type).endswith("EXECUTE") and "__PAGEZERO" in segs
    assert not b.libraries and b.entrypoint == 0x100000800 and b.has_thread_command
elif kind == "dynamic":
    assert [l.name for l in b.libraries] == ["/usr/lib/libSystem.B.dylib"]
    assert [x.symbol.name for x in b.dyld_info.bindings] == ["_puts"]
    assert b.has_main_command and b.entrypoint > 0x100000800
elif kind == "dylib":
    assert str(b.header.file_type).endswith("DYLIB")
    ex = sorted(e.symbol.name for e in b.dyld_info.exports)
    assert ex == sorted(["_add","_many","_bump","_slen_plus","_sumv","_counter","_message","_table"]), ex
    assert sorted(x.symbol.name for x in b.dyld_info.bindings) == ["_puts", "_strlen"]
    assert b.dyld_info.rebase[1] > 0
print("ok")
