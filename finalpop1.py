###cpu simulator
#!/usr/bin/env python3
import sys

MEM_SIZE = 4096

def sign16(x: int) -> int:
    x &= 0xFFFF
    return x if x < 0x8000 else x - 0x10000

def read_word_le(mem: bytearray, addr: int) -> int:
    if addr < 0 or addr + 4 > len(mem) or addr % 4 != 0:
        raise ValueError(f"Bad word read addr: {addr}")
    b0, b1, b2, b3 = mem[addr:addr+4]
    return b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)

def write_word_le(mem: bytearray, addr: int, val: int) -> None:
    if addr < 0 or addr + 4 > len(mem) or addr % 4 != 0:
        raise ValueError(f"Bad word write addr: {addr}")
    val &= 0xFFFFFFFF
    mem[addr]   = (val >> 0) & 0xFF
    mem[addr+1] = (val >> 8) & 0xFF
    mem[addr+2] = (val >> 16) & 0xFF
    mem[addr+3] = (val >> 24) & 0xFF

def load_hex_into_mem(mem: bytearray, hex_path: str, base_addr: int = 0) -> int:
    pc = base_addr
    count = 0
    with open(hex_path, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            instr = int(line, 16)
            write_word_le(mem, pc, instr)
            pc += 4
            count += 1
    return count

def decode_fields(instr: int):
    opcode = (instr >> 26) & 0x3F
    rs     = (instr >> 21) & 0x1F
    rt     = (instr >> 16) & 0x1F
    rd     = (instr >> 11) & 0x1F
    shamt  = (instr >> 6)  & 0x1F
    funct  = instr & 0x3F
    imm    = instr & 0xFFFF
    return opcode, rs, rt, rd, shamt, funct, imm

def run(hex_path: str, trace_path: str, max_steps: int = 10000):
    mem = bytearray(MEM_SIZE)
    regs = [0] * 32
    PC = 0

    instr_count = load_hex_into_mem(mem, hex_path, 0)
    program_end = instr_count * 4

    with open(trace_path, "w") as tr:
        step = 0
        while step < max_steps:
            if PC < 0 or PC >= program_end:
                tr.write(f"HALT: PC={PC} out of program range\n")
                break

            instr = read_word_le(mem, PC)
            opcode, rs, rt, rd, shamt, funct, imm16 = decode_fields(instr)
            imm = sign16(imm16)

            old_PC = PC
            old_regs = regs.copy()

            # default PC advance
            PC = PC + 4

            # Execute
            if opcode == 0x00:  # R-type
                if funct == 0x20:  # ADD
                    regs[rd] = (regs[rs] + regs[rt]) & 0xFFFFFFFF
                    mnem = f"ADD r{rd}, r{rs}, r{rt}"
                elif funct == 0x22:  # SUB
                    regs[rd] = (regs[rs] - regs[rt]) & 0xFFFFFFFF
                    mnem = f"SUB r{rd}, r{rs}, r{rt}"
                else:
                    raise ValueError(f"Unsupported funct: {funct:#x} at PC={old_PC}")
            elif opcode == 0x08:  # ADDI
                regs[rt] = (regs[rs] + imm) & 0xFFFFFFFF
                mnem = f"ADDI r{rt}, r{rs}, {imm}"
            elif opcode == 0x23:  # LW
                addr = (regs[rs] + imm) & 0xFFFFFFFF
                regs[rt] = read_word_le(mem, addr)
                mnem = f"LW r{rt}, {imm}(r{rs})"
            elif opcode == 0x2B:  # SW
                addr = (regs[rs] + imm) & 0xFFFFFFFF
                write_word_le(mem, addr, regs[rt])
                mnem = f"SW r{rt}, {imm}(r{rs})"
            elif opcode == 0x04:  # BEQ
                mnem = f"BEQ r{rs}, r{rt}, {imm}"
                if regs[rs] == regs[rt]:
                    PC = PC + (imm * 4)
            else:
                raise ValueError(f"Unsupported opcode: {opcode:#x} at PC={old_PC}")

            # Enforce $zero
            regs[0] = 0

            # Trace (minimal but useful)
            tr.write(f"STEP {step}  PC {old_PC:04d}  INSTR {instr:08X}  {mnem}\n")
            for r in range(32):
                if regs[r] != old_regs[r]:
                    tr.write(f"  REG r{r}: {old_regs[r]:08X} -> {regs[r]:08X}\n")
            tr.write(f"  PC: {old_PC:04d} -> {PC:04d}\n\n")

            step += 1

        # Helpful “result check” for the sample programs (store at 0($zero))
        result = read_word_le(mem, 0)
        tr.write(f"MEM[0..3] as word (LE) = {result} (0x{result:08X})\n")

def main():
    if len(sys.argv) != 3:
        print("Usage: cpu_sim.py program.hex trace.txt")
        sys.exit(1)
    run(sys.argv[1], sys.argv[2])

if __name__ == "__main__":
    main()
