"""Readable dump of a Ruida .rd file (names after meerk40t rdjob.py describe())."""
import sys

def un(b, m=0x88):
    u = ((b - 1) & 0xff) ^ m
    return (u & 0x7e) | ((u >> 7) & 1) | ((u & 1) << 7)

def u35(a):
    v = 0
    for x in a[:5]:
        v = (v << 7) | (x & 0x7f)
    return v

def i35(a):
    v = u35(a) & 0xffffffff
    return v - (1 << 32) if v & 0x80000000 else v

def u14(a):
    return ((a[0] & 0x7f) << 7) | (a[1] & 0x7f)

def i14(a):
    v = u14(a)
    return v - 0x4000 if v > 0x1fff else v

def pw(a):
    return round(u14(a) * 100 / 16383, 2)

def split(p):
    cmds, start = [], None
    for i, b in enumerate(p):
        if b >= 0x80:
            if start is not None:
                cmds.append((start, p[start:i]))
            start = i
    if start is not None:
        cmds.append((start, p[start:]))
    return cmds

CA01 = {0x00: 'End Layer', 0x01: 'Work Mode 1', 0x02: 'Work Mode 2', 0x03: 'Work Mode 3', 0x04: 'Work Mode 4',
        0x55: 'Work Mode 5', 0x05: 'Work Mode 6', 0x10: 'Layer Device 0', 0x11: 'Layer Device 1',
        0x12: 'Air Assist Off', 0x13: 'Air Assist On', 0x14: 'DbHead', 0x30: 'EnLaser2Offset 0', 0x31: 'EnLaser2Offset 1'}

class St:
    x = y = 0

def name(c, st):
    b0 = c[0]; b1 = c[1] if len(c) > 1 else None; b2 = c[2] if len(c) > 2 else None
    if b0 == 0x88: st.x, st.y = i35(c[1:6]), i35(c[6:11]); return f'Move Absolute ({st.x}, {st.y}) um'
    if b0 == 0xA8: st.x, st.y = i35(c[1:6]), i35(c[6:11]); return f'Cut Absolute ({st.x}, {st.y}) um'
    if b0 in (0x89, 0xA9):
        dx, dy = i14(c[1:3]), i14(c[3:5]); st.x += dx; st.y += dy
        return f"{'Cut' if b0 == 0xA9 else 'Move'} Relative ({dx:+}, {dy:+}) -> ({st.x}, {st.y})"
    if b0 in (0x8A, 0xAA):
        dx = i14(c[1:3]); st.x += dx
        return f"{'Cut' if b0 == 0xAA else 'Move'} Horizontal Relative ({dx:+}) -> ({st.x}, {st.y})"
    if b0 in (0x8B, 0xAB):
        dy = i14(c[1:3]); st.y += dy
        return f"{'Cut' if b0 == 0xAB else 'Move'} Vertical Relative ({dy:+}) -> ({st.x}, {st.y})"
    if b0 == 0x80: return f"Axis {'X' if b1 == 0 else 'Z'} Move {i35(c[2:7])}"
    if b0 == 0xA0: return f"Axis {'Y' if b1 == 0 else 'U'} Move {i35(c[2:7])}"
    if b0 in (0xC7, 0xC2, 0xC0, 0xC3): return f'Imd Power {dict([(0xC7,1),(0xC0,2),(0xC2,3),(0xC3,4)])[b0]} ({pw(c[1:3])}%)'
    if b0 in (0xC8, 0xC4, 0xC1, 0xC5): return f'End Power {dict([(0xC8,1),(0xC1,2),(0xC4,3),(0xC5,4)])[b0]} ({pw(c[1:3])}%)'
    if b0 == 0xC6:
        t = {0x01: 'Power 1 min', 0x02: 'Power 1 max', 0x05: 'Power 3 min', 0x06: 'Power 3 max', 0x07: 'Power 4 min',
             0x08: 'Power 4 max', 0x21: 'Power 2 min', 0x22: 'Power 2 max', 0x50: 'Through Power 1', 0x51: 'Through Power 2'}
        if b1 in t: return f'{t[b1]} = {pw(c[2:4])}%'
        tt = {0x10: 'Laser Interval', 0x11: 'Add Delay', 0x12: 'Laser On Delay', 0x13: 'Laser Off Delay', 0x15: 'Laser On2', 0x16: 'Laser Off2'}
        if b1 in tt: return f'{tt[b1]} {u35(c[2:7]) / 1000} ms'
        lt = {0x31: 'Power 1 Min', 0x32: 'Power 1 Max', 0x35: 'Power 3 Min', 0x36: 'Power 3 Max', 0x37: 'Power 4 Min',
              0x38: 'Power 4 Max', 0x41: 'Power 2 Min', 0x42: 'Power 2 Max'}
        if b1 in lt: return f'Layer {b2}, {lt[b1]} = {pw(c[3:5])}%'
        if b1 == 0x60: return f'Layer {c[3]}, Laser {b2}, Frequency {u35(c[4:9])} Hz'
    if b0 == 0xC9:
        if b1 == 0x02: return f'Speed Laser 1 {u35(c[2:7]) / 1000} mm/s'
        if b1 == 0x03: return f'Axis Speed {u35(c[2:7]) / 1000} mm/s'
        if b1 == 0x04: return f'Layer {b2}, Speed {u35(c[3:8]) / 1000} mm/s'
        if b1 == 0x05: return f'Force Eng Speed {u35(c[2:7]) / 1000} mm/s'
        if b1 == 0x06: return f'Axis Move Speed {u35(c[2:7]) / 1000} mm/s'
    if b0 == 0xCA:
        if b1 == 0x01: return CA01.get(b2, f'CA 01 flag 0x{b2:02x} (unknown)')
        if b1 == 0x02: return f'Layer Number {b2}'
        if b1 == 0x03: return f'EnLaserTube Start {b2}'
        if b1 == 0x04: return f'X Sign Map {b2}'
        if b1 == 0x05: return f'Layer Color 0x{u35(c[2:7]):06x}'
        if b1 == 0x06: return f'Layer {b2}, Color Part 0x{u35(c[3:8]):06x} (BGR)'
        if b1 == 0x10: return f'EnExIO Start {b2}'
        if b1 == 0x22: return f'Max Layer {b2}'
        if b1 == 0x30: return f'U File ID {u14(c[2:4])}'
        if b1 == 0x40: return f'ZU Map {b2}'
        if b1 == 0x41: return f'Layer {b2}, Work Mode {c[3] if len(c) > 3 else "?"}'
    if b0 == 0xD7: return 'End Of File'
    if b0 == 0xD8:
        return {0x00: 'Start Process', 0x01: 'Stop Process', 0x10: 'Ref Point Mode 2 (machine zero/absolute)',
                0x11: 'Ref Point Mode 1 (anchor)', 0x12: 'Ref Point Mode 0 (current position)'}.get(b1, f'D8 {b1:02x}')
    if b0 == 0xE5:
        if b1 == 0x05: return f'Set File Sum {u35(c[2:7])}'
        if b1 == 0x02: return 'Document Data End'
        if b1 == 0x00: return f'Document Page Number {b2}'
    if b0 == 0xE6 and b1 == 0x01: return 'Set Absolute'
    if b0 == 0xE7:
        xy = lambda o: f'({i35(c[o:o+5])}, {i35(c[o+5:o+10])})'
        r7 = lambda: ', '.join(str(i14(c[2+2*k:4+2*k])) for k in range(7))
        t = {0x03: 'Process TopLeft', 0x07: 'Process BottomRight', 0x13: 'Array Min Point', 0x17: 'Array Max Point',
             0x23: 'Array Add', 0x50: 'Document Min Point', 0x51: 'Document Max Point'}
        if b1 in t: return f'{t[b1]} {xy(2)}'
        lt = {0x52: 'Min Point', 0x53: 'Max Point', 0x61: 'MinPointEx', 0x62: 'MaxPointEx'}
        if b1 in lt: return f'Layer {b2}, {lt[b1]} {xy(3)}'
        if b1 == 0x00: return 'Block End'
        if b1 == 0x01: return f"Set Filename '{bytes(c[2:]).rstrip(bytes([0])).decode('ascii', 'replace')}'"
        if b1 == 0x04: return f'Process Repeat ({r7()})'
        if b1 == 0x05: return f'Array Direction ({b2})'
        if b1 == 0x06: return f'Feed Repeat ({u35(c[2:7])}, {u35(c[7:12])})'
        if b1 == 0x08: return f'Array Repeat ({r7()})'
        if b1 == 0x09: return f'Feed Length {u35(c[2:7])}'
        if b1 == 0x0A: return f'Feed Info {u35(c[2:7])}'
        if b1 == 0x0B: return f'Array En Mirror Cut {b2}'
        if b1 == 0x24: return f'Array Mirror {b2}'
        if b1 == 0x37: return f'Array Even Distance ({i35(c[2:7])}, {i35(c[7:12])})'
        if b1 == 0x38: return f'Set Feed Auto Pause {b2}'
        if b1 == 0x54: return f'Pen Offset axis {b2}: {i35(c[3:8])}'
        if b1 == 0x55: return f'Layer Offset axis {b2}: {i35(c[3:8])}'
        if b1 == 0x60: return f'Set Current Element Index ({b2})'
    if b0 == 0xDA and b1 == 0x01:
        mem = u14(c[2:4])
        nm = {0x0320: 'File Total Length'}.get(mem, '?')
        return f'Set Memory 0x{mem:04x} ({nm}) = {u35(c[4:9])}, {u35(c[9:14])}'
    if b0 == 0xEA: return f'Array Start ({b1})'
    if b0 == 0xEB: return 'Array End'
    if b0 == 0xF0: return 'Ref Point Set'
    if b0 == 0xF1:
        if b1 == 0x00: return f'Element Max Index ({b2})'
        if b1 == 0x01: return f'Element Name Max Index ({b2})'
        if b1 == 0x02: return f'Enable Block Cutting ({b2})'
        if b1 == 0x03: return f'Display Offset ({i35(c[2:7])}, {i35(c[7:12])})'
        if b1 == 0x04: return f'Feed Auto Calc ({b2})'
    if b0 == 0xF2:
        if b1 == 0x00: return f'Element Index ({b2})'
        if b1 == 0x01: return f'Element Name Index ({b2})'
        if b1 == 0x02: return f'Element Name {bytes(c[2:12])!r}'
        if b1 == 0x03: return f'Element Array Min Point ({i35(c[2:7])}, {i35(c[7:12])})'
        if b1 == 0x04: return f'Element Array Max Point ({i35(c[2:7])}, {i35(c[7:12])})'
        if b1 == 0x05: return f'Element Array ({", ".join(str(i14(c[2+2*k:4+2*k])) for k in range(7))})'
        if b1 == 0x06: return f'Element Array Add ({i35(c[2:7])}, {i35(c[7:12])})'
        if b1 == 0x07: return f'Element Array Mirror ({b2})'
    return 'UNKNOWN'

if __name__ == '__main__':
    raw = open(sys.argv[1], 'rb').read()
    plain = bytes(un(b) for b in raw)
    st = St()
    for off, c in split(plain):
        print(f'{off:06x}  {c.hex(" "):<44}  {name(c, st)}')
