"""Simulated peripherals for the kcs driver tests (used by rvemu.py).  Memory map:
  0x10000000  16550 UART (loopback mode supported; THR goes to the console otherwise)
  0x10060000  GPIO: +0 input levels, +4 output latch, +8 direction (1 = output);  wired-AND bus with pull-ups
              pin 0 SCL, 1 SDA (I2C EEPROM 0x50) | 2 SCK, 3 MOSI, 4 MISO, 5 CS flash, 6 CS MCP2515 | 7 UART TX (from the MCU), 8 UART RX (to the MCU)
  0x10061000  OpenCores I2C controller (4-byte register stride) with its own EEPROM 0x50
  0x10062000  sim control: +0 SPI mode of the slaves, +4 UART peer bit period (steps), +8 send a byte to the MCU (value), +0xC bytes decoded from pin 7, +0x10 pop one
"""
SCL, SDA, SCK, MOSI, MISO, CSF, CSC, UTX, URX = 0, 1, 2, 3, 4, 5, 6, 7, 8
GPIO, OCI2C, SIM, UART = 0x10060000, 0x10061000, 0x10062000, 0x10000000

class Eeprom:
    def __init__(s, addr7=0x50):
        s.addr7 = addr7; s.mem = bytearray((i * 7 + 3) & 255 for i in range(256)); s.ptr = 0; s.expect_ptr = False; s.rw = 0
    def start(s): pass
    def select(s, b):
        if (b >> 1) != s.addr7: return False
        s.rw = b & 1; s.expect_ptr = (s.rw == 0); return True
    def write(s, b):
        if s.expect_ptr: s.ptr = b; s.expect_ptr = False
        else: s.mem[s.ptr] = b; s.ptr = (s.ptr & ~7) | ((s.ptr + 1) & 7)       # 8-byte page wrap
        return True
    def read(s): v = s.mem[s.ptr]; s.ptr = (s.ptr + 1) & 255; return v
    def stop(s): pass

class I2CPins:
    """Edge-level I2C slave on SCL/SDA wrapping a byte-level device."""
    def __init__(s, dev): s.dev = dev; s.low = 0; s.phase = 'idle'; s.nb = 0; s.sh = 0; s.ack = False; s.out = 0; s.is_read = False; s.stretch_next = 0
    def tick(s, steps): pass
    def update(s, old, lv, steps):
        scl, sda = (lv >> SCL) & 1, (lv >> SDA) & 1; oscl, osda = (old >> SCL) & 1, (old >> SDA) & 1
        if scl and oscl and sda != osda:
            if osda and not sda: s.phase = 'addr'; s.nb = 0; s.sh = 0; s.low &= ~(1 << SDA); s.dev.start()
            elif sda and not osda: s.phase = 'idle'; s.low &= ~(1 << SDA); s.dev.stop()
            return
        if scl and not oscl:                                    # rising edge: sample
            if s.phase in ('addr', 'wdata'):
                s.sh = ((s.sh << 1) | sda) & 255; s.nb += 1
                if s.nb == 8:
                    if s.phase == 'addr': s.ack = s.dev.select(s.sh); s.is_read = bool(s.sh & 1) and s.ack
                    else: s.ack = s.dev.write(s.sh)
                    s.phase = 'ack_pending'
            elif s.phase == 'ack_in':
                s.master_ack = (sda == 0)
        elif not scl and oscl:                                  # falling edge: drive
            if s.phase == 'ack_pending':
                if s.ack: s.low |= (1 << SDA)
                s.phase = 'ack_out'
            elif s.phase == 'ack_out':
                s.low &= ~(1 << SDA)
                if not s.ack: s.phase = 'idle'
                elif s.is_read: s.out = s.dev.read(); s.nb = 0; s.phase = 'rdata'; s.drive_bit()
                else: s.phase = 'wdata'; s.nb = 0; s.sh = 0
            elif s.phase == 'rdata':
                s.nb += 1
                if s.nb < 8: s.drive_bit()
                else: s.low &= ~(1 << SDA); s.phase = 'ack_in'
            elif s.phase == 'ack_in':
                s.low &= ~(1 << SDA)
                if s.master_ack: s.out = s.dev.read(); s.nb = 0; s.phase = 'rdata'; s.drive_bit()
                else: s.phase = 'idle'
    def drive_bit(s):
        if (s.out >> (7 - s.nb)) & 1: s.low &= ~(1 << SDA)
        else: s.low |= (1 << SDA)

class SpiFlash:
    """25-series NOR flash: JEDEC id EF 40 15, 64 KiB, 256-byte pages, 4 KiB sectors"""
    def __init__(s): s.mem = bytearray(b'\xff' * 65536); s.wel = 0; s.cmd = None; s.args = []
    def select(s): s.cmd = None; s.args = []
    def addr(s): return ((s.args[0] << 16) | (s.args[1] << 8) | s.args[2]) if len(s.args) >= 3 else 0
    def rx(s, b):
        if s.cmd is None: s.cmd = b; return
        s.args.append(b)
        if s.cmd == 0x02 and len(s.args) > 3 and s.wel:
            a = s.addr(); i = len(s.args) - 4; p = (a & ~255) | ((a + i) & 255); s.mem[p & 0xFFFF] &= b
    def tx(s):
        c = s.cmd; k = len(s.args)
        if c == 0x9F: return (0xEF, 0x40, 0x15)[k] if k < 3 else 0xFF
        if c == 0x05: return s.wel << 1
        if c == 0x03: return 0xFF if k < 3 else s.mem[(s.addr() + k - 3) & 0xFFFF]
        return 0xFF
    def deselect(s):
        c = s.cmd
        if c == 0x06: s.wel = 1
        elif c == 0x04: s.wel = 0
        elif c == 0x02 and len(s.args) > 3: s.wel = 0
        elif c == 0x20 and len(s.args) == 3 and s.wel: a = s.addr() & 0xF000; s.mem[a:a + 4096] = b'\xff' * 4096; s.wel = 0
        elif c == 0xC7 and s.wel: s.mem = bytearray(b'\xff' * 65536); s.wel = 0
        s.cmd = None; s.args = []

class Mcp2515:
    """MCP2515 SPI CAN controller (register file, loopback mode, TXB0 -> RXB0)"""
    def __init__(s): s.reset_chip(); s.cmd = None; s.args = []
    def reset_chip(s): s.r = bytearray(128); s.r[0x0E] = 0x80; s.r[0x0F] = 0x87
    def select(s): s.cmd = None; s.args = []; s.ptr = 0
    def wr(s, a, v):
        a &= 127; s.r[a] = v & 255
        if a == 0x0F: s.r[0x0E] = (v & 0xE0) | (s.r[0x0E] & 0x1F)
    def rx(s, b):
        if s.cmd is None:
            s.cmd = b
            if b == 0xC0: s.reset_chip()
            c = b
            if (c & 0xF8) == 0x40: s.ptr = 0x31 + 0x10 * ((c >> 1) & 3) + (5 if (c & 1) else 0)
            if (c & 0xF8) == 0x90: s.ptr = 0x61 + 0x10 * ((c >> 2) & 1) + (5 if (c & 2) else 0)
            return
        c = s.cmd; s.args.append(b); k = len(s.args)
        if c == 0x03:
            if k == 1: s.ptr = b
            else: s.ptr += 1
        elif c == 0x02:
            if k == 1: s.ptr = b
            else: s.wr(s.ptr, b); s.ptr += 1
        elif c == 0x05 and k == 3: s.wr(s.args[0], (s.r[s.args[0]] & ~s.args[1]) | (s.args[2] & s.args[1]))
        elif (c & 0xF8) == 0x40: s.wr(s.ptr, b); s.ptr += 1
        elif (c & 0xF8) == 0x90: s.ptr += 1
    def tx(s):
        c = s.cmd; k = len(s.args)
        if c == 0x03: return s.r[s.ptr & 127] if k >= 1 else 0
        if (c & 0xF8) == 0x90: return s.r[s.ptr & 127]
        if c == 0xA0: return (s.r[0x2C] & 3) | ((s.r[0x2C] & 4) << 1)
        if c == 0xB0: return 0x40 if s.r[0x2C] & 1 else 0
        return 0
    def deselect(s):
        c = s.cmd
        if c is not None and (c & 0xF8) == 0x80 and (c & 1):                        # RTS TXB0
            if (s.r[0x0E] >> 5) == 2:                                                 # loopback
                s.r[0x61:0x61 + 13] = s.r[0x31:0x31 + 13]; s.r[0x2C] |= 5; s.r[0x30] &= ~8
        if c is not None and (c & 0xF8) == 0x90 and s.args: s.r[0x2C] &= ~(1 << ((c >> 2) & 1))
        s.cmd = None; s.args = []

class SpiPins:
    def __init__(s, sim, cs, dev): s.sim = sim; s.cs = cs; s.dev = dev; s.low = 0; s.active = False; s.nb = 0; s.sh = 0; s.out = 0xFF
    def tick(s, steps): pass
    def present(s, i):
        if (s.out >> (7 - i)) & 1: s.low &= ~(1 << MISO)
        else: s.low |= (1 << MISO)
    def update(s, old, lv, steps):
        cs, ocs = (lv >> s.cs) & 1, (old >> s.cs) & 1
        mode = s.sim.spi_mode; cpol, cpha = mode >> 1, mode & 1
        if ocs and not cs:
            s.active = True; s.nb = 0; s.sh = 0; s.out = 0xFF; s.dev.select()
            if cpha == 0: s.present(0)
            return
        if cs and not ocs:
            if s.active: s.dev.deselect(); s.active = False; s.low &= ~(1 << MISO)
            return
        if not s.active: return
        sck, osck = (lv >> SCK) & 1, (old >> SCK) & 1
        if sck == osck: return
        leading = (sck != cpol)
        if (leading and cpha == 0) or ((not leading) and cpha == 1):                  # sample MOSI
            s.sh = ((s.sh << 1) | ((lv >> MOSI) & 1)) & 255; s.nb += 1
            if s.nb == 8: s.dev.rx(s.sh); s.out = s.dev.tx(); s.nb = 0; s.sh = 0
        else: s.present(s.nb)                                                           # shift MISO

class UartPeer:
    """pin 7: decodes bytes sent by the MCU (autobaud on the first start bit); pin 8: sends bytes to the MCU"""
    def __init__(s, sim): s.sim = sim; s.low = 0; s.edges = [(0, 1)]; s.rxq = []; s.decoded = []; s.consumed = 0; s.sched = []
    def update(s, old, lv, steps):
        if ((lv >> UTX) & 1) != ((old >> UTX) & 1): s.edges.append((steps, (lv >> UTX) & 1))
    def tick(s, steps):
        # drive pin 8 from the schedule of (start_step, bit_period, byte)
        lowv = 0
        for (t0, per, byte) in s.sched:
            if t0 <= steps < t0 + 10 * per:
                k = (steps - t0) // per
                bitv = 0 if k == 0 else (1 if k == 9 else (byte >> (k - 1)) & 1)
                if bitv == 0: lowv = 1
        s.low = (1 << URX) if lowv else 0
    def send(s, steps, byte): s.sched.append((steps + 3 * s.sim.uart_period, s.sim.uart_period, byte))
    def decode(s):
        """bytes the MCU sent on pin 7. The first frame must be 0x00: its low pulse (start + 8 zero bits) is 9 bit times and sets the baud rate."""
        e = s.edges; out = []
        if len(e) < 3 or e[1][1] != 0: return out
        per = (e[2][0] - e[1][0]) / 9.0
        i = 1
        while i < len(e):
            t0, lvl = e[i]
            if lvl != 0: i += 1; continue
            bits = []
            for k in range(1, 9):
                ts = t0 + (k + 0.5) * per; lv = 1
                for (t, l) in e:
                    if t <= ts: lv = l
                bits.append(lv)
            out.append(sum(b << k for k, b in enumerate(bits)))
            tend = t0 + 9.5 * per                                   # inside the stop bit
            while i < len(e) and e[i][0] < tend: i += 1
        return out

class OcI2c:
    def __init__(s): s.dev = Eeprom(); s.reg = {0: 0, 4: 0, 8: 0, 0xC: 0, 0x10: 0}; s.rxack = 0; s.busy = 0; s.rx = 0; s.iflag = 0
    def read(s, off):
        if off == 0xC: return s.rx
        if off == 0x10: return (s.rxack << 7) | (s.busy << 6) | s.iflag
        return s.reg.get(off, 0)
    def write(s, off, v):
        if off == 0x10:
            if v & 1: s.iflag = 0
            if not (s.reg[8] & 0x80): return
            if v & 0x80: s.busy = 1; s.dev.start()
            if v & 0x10:
                b = s.reg[0xC]
                if s.first_after_start(v): ok = s.dev.select(b)
                else: ok = s.dev.write(b)
                s.rxack = 0 if ok else 1; s.iflag = 2 if False else 1
            if v & 0x20: s.rx = s.dev.read(); s.iflag = 1
            if v & 0x40: s.busy = 0; s.dev.stop(); s.iflag = 1
            s.sta = bool(v & 0x80)
        else: s.reg[off] = v & 255
    def first_after_start(s, v): return bool(v & 0x80)

class Sim:
    def __init__(s):
        s.spi_mode = 0; s.uart_period = 400
        s.flash = SpiFlash(); s.mcp = Mcp2515(); s.eeprom = Eeprom(); s.oc = OcI2c(); s.uart_peer = UartPeer(s)
        s.devs = [I2CPins(s.eeprom), s.uart_peer]
        s.fl = SpiPins(s, CSF, s.flash); s.mp = SpiPins(s, CSC, s.mcp)
        s.devs += [s.fl, s.mp]
        s.out = 0; s.dir = 0; s.lv = 0xFFFFFFFF
        s.uart = dict(ier=0, lcr=0, mcr=0, scr=0, dll=0, dlm=0, rx=[], fcr=0)
    def settle(s, steps):
        for d in s.devs: d.tick(steps)
        for _ in range(16):
            low = s.dir & ~s.out & 0xFFFFFFFF
            for d in s.devs: low |= d.low
            lv = ~low & 0xFFFFFFFF
            if lv == s.lv: break
            old = s.lv; s.lv = lv
            for d in s.devs: d.update(old, lv, steps)
