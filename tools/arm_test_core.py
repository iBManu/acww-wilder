"""Map the real linked ITCM image when a heap test calls core helpers."""
def load_core(u,root,region):
    u.mem_map(0x01ff8000,0x8000)
    if region=='eu':
        u.mem_write(0x01ff8000,(root/'build/extracted/arm9/itcm.bin').read_bytes())
    else:
        u.mem_write(0x01ffdb00,(root/'build/us1-port-compile/core.bin').read_bytes())
