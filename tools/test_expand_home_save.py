"""Save expansion preserves original bytes and rejects unsupported footers."""
import struct
from expand_home_save import expand,OLD,NEW,COOKIE
raw=bytes(range(256))*(OLD//256)
assert expand(raw)==raw+b"\xff"*(NEW-OLD)
assert expand(expand(raw))==expand(raw)
footer=b"DeSmuME backup memory fixture"+struct.pack("<6I",OLD,OLD,5,3,OLD,0)+COOKIE
source=raw+footer
converted=expand(source)
assert converted[:OLD]==raw and converted[OLD:NEW]==b"\xff"*(NEW-OLD)
assert converted[NEW:-24-len(COOKIE)]==footer[:-24-len(COOKIE)]
assert struct.unpack_from("<6I",converted,len(converted)-len(COOKIE)-24)==(NEW,NEW,6,3,NEW,0)
assert expand(converted)==converted
for bad in (b"",b"junk",raw[:-1],raw+struct.pack("<6I",OLD,OLD,5,2,OLD,0)+COOKIE):
 try:expand(bad)
 except (ValueError,struct.error):pass
 else:raise AssertionError("Malformed save accepted")
print("PASS: raw and DeSmuME expansion, original bytes retained, idempotency and invalid-format refusal.")
