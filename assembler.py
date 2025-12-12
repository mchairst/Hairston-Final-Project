#!/usr/bin/env python3
import sys
import re

REGS = {
    "$zero": 0, "$0": 0,
    "$t0": 8, "$t1": 9, "$t2": 10,
}

OPCODES = {
    "ADDI": 0x08,
    "LW":   0x23,
    "SW":   0x2B,
    "BEQ":  0x04,
}
FUNCTS = {
    "ADD": 0x20,
    "SUB": 0x22,
}

def parse_reg(tok: str) -> int:
    tok = tok.strip()
    if tok not in REGS:
        raise ValueError(f"Unknown register: {tok}")
    return REGS[tok]

def encode_r(rs, rt, rd, shamt, funct) -> int:
    return (0 << 26) | (rs << 21) | (rt << 16) | (rd << 11) | (shamt << 6) | funct

def encode_i(op, rs, rt, imm) -> int:
    return (op << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)

def strip_comment(line: str) -> str:
    return line.split("#", 1)[0].strip()

def tokenize(line: str):
    # split on commas and whitespace
    parts = re.split(r"[,\s]+", line.strip())
    return [p for p in parts if p]

def parse_mem_operand(tok: str):
    # offset(rs) like 0($zero) or -4($t0)
    m = re.fullmatch(r"(-?\d+)\((\$[a-zA-Z0-9]+)\)", tok.replace(" ", ""))
    if not m:
        raise ValueError(f"Bad memory operand: {tok}")
    offset = int(m.group(1))
    rs = parse_reg(m.group(2))
    return offset, rs

def first_pass(lines):
    labels = {}
    pc = 0
    cleaned = []
    for raw in lines:
        line = strip_comment(raw)
        if not line:
            continue
        # handle label: at start
        while True:
            m = re.match(r"^([A-Za-z_]\w*):\s*(.*)$", line)
            if not m:
                break
            labels[m.group(1)] = pc
            line = m.group(2).strip()
            if not line:
                break
        if line:
            cleaned.append(line)
            pc += 4
    return cleaned, labels

def assemble(cleaned, labels):
    pc = 0
    out = []
    for line in cleaned:
        toks = tokenize(line)
        op = toks[0].upper()

        if op in FUNCTS:  # R-type: ADD rd, rs, rt / SUB rd, rs, rt
            # format: OP rd, rs, rt
            rd = parse_reg(toks[1])
            rs = parse_reg(toks[2])
            rt = parse_reg(toks[3])
            instr = encode_r(rs, rt, rd, 0, FUNCTS[op])

        elif op == "ADDI":
            # ADDI rt, rs, imm
            rt = parse_reg(toks[1])
            rs = parse_reg(toks[2])
            imm = int(toks[3])
            instr = encode_i(OPCODES[op], rs, rt, imm)

        elif op in ("LW", "SW"):
            # LW rt, offset(rs) / SW rt, offset(rs)
            rt = parse_reg(toks[1])
            offset, rs = parse_mem_operand(toks[2])
            instr = encode_i(OPCODES[op], rs, rt, offset)

        elif op == "BEQ":
            # BEQ rs, rt, offset_or_label
            rs = parse_reg(toks[1])
            rt = parse_reg(toks[2])
            target = toks[3]
            if re.fullmatch(r"-?\d+", target):
                imm = int(target)
            else:
                if target not in labels:
                    raise ValueError(f"Unknown label: {target}")
                # MIPS-style: offset = (target - (pc+4)) / 4
                imm = (labels[target] - (pc + 4)) // 4
            instr = encode_i(OPCODES[op], rs, rt, imm)

        else:
            raise ValueError(f"Unknown instruction: {op}")

        out.append(instr)
        pc += 4
    return out

def main():
    if len(sys.argv) != 3:
        print("Usage: assembler.py input.asm output.hex")
        sys.exit(1)

    asm_path, hex_path = sys.argv[1], sys.argv[2]
    with open(asm_path, "r") as f:
        lines = f.readlines()

    cleaned, labels = first_pass(lines)
    instrs = assemble(cleaned, labels)

    with open(hex_path, "w") as f:
        for ins in instrs:
            f.write(f"{ins:08X}\n")

    print(f"Wrote {len(instrs)} instructions to {hex_path}")

if __name__ == "__main__":
    main()
