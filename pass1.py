import sys

# OpCodes and Directives
START_OPCODE = "START"
END_OPCODE = "END"
BYTE_OPCODE = "BYTE"
WORD_OPCODE = "WORD"
RESB_OPCODE = "RESB"
RESW_OPCODE = "RESW"

INSTRUCTION_SET = {"LD": 3, "ST": 3, "ADD": 3, "SUB": 3, "MUL": 3, "DIV": 3}

# Error Flags
INVALID_OPCODE = "INVALID_OPCODE"
INVALID_OPERAND = "INVALID_OPERAND"
DUPLICATE_LABEL = "DUPLICATE_LABEL"
START_MISSING_OPERAND = "START_MISSING_OPERAND"

# Function to parse a line of source code based on columns
def parse_line(line):
    label = line[:10].strip()       # 1-10 for label
    opcode = line[11:20].strip()    # 12-20 for opcode
    operand = line[22:39].strip()   # 22-39 for operand
    comment = line[40:70].strip()   # 40-70 for comment
    return label, opcode, operand, comment

# Function to handle assembler directives
def handle_directive(opcode, operand):
    global LOCCTR
    if opcode == START_OPCODE:
        return
    elif opcode == WORD_OPCODE:
        LOCCTR += 3
    elif opcode == RESW_OPCODE:
        try:
            LOCCTR += 3 * int(operand)
        except ValueError:
            return INVALID_OPERAND
    elif opcode == RESB_OPCODE:
        try:
            LOCCTR += int(operand)
        except ValueError:
            return INVALID_OPERAND
    elif opcode == BYTE_OPCODE:
        if operand.startswith("C'") and operand.endswith("'"):
            LOCCTR += len(operand) - 3
        elif operand.startswith("X'") and operand.endswith("'"):
            LOCCTR += (len(operand) - 3) // 2
        else:
            return INVALID_OPERAND  # Invalid BYTE format

def pass1(source_file, intermediate_file):
    global LOCCTR
    LOCCTR = 0
    symbol_table = {}
    PRGNAME = ""
    PRGLTH = 0
    start_operand = None
    error_flag = False
    errors = []

    with open(source_file, 'r') as src, open(intermediate_file, 'w') as intmdte:
        for line in src:
            if line.startswith('.') or line.strip() == "":
                continue

            label, opcode, operand, _ = parse_line(line)

            # معالجة أوضاع العنونة
            is_indexed = False
            base_operand = operand
            if operand.endswith(',X'):
                is_indexed = True
                base_operand = operand[:-2]

            print(f"Processing: {label},{opcode},{operand} | LOCCTR before: {LOCCTR:X}")
            if is_indexed:
                print(f"Indexed addressing detected for operand: {operand}")

            # START directive
            if opcode == START_OPCODE:
                if not operand:
                    errors.append(START_MISSING_OPERAND)
                    error_flag = True
                LOCCTR = int(operand, 16) if operand else 0
                PRGNAME = label
                start_operand = operand
                intmdte.write(f"{label:<10}\t{opcode:<9}\t{operand:<18}\t{LOCCTR:X}\n")
                continue

            # معالجة label
            if label:
                if label in symbol_table:
                    errors.append(DUPLICATE_LABEL)
                    error_flag = True
                else:
                    symbol_table[label] = LOCCTR

            previous_LOCCTR = LOCCTR

            # تعليمات أو توجيهات
            if opcode in INSTRUCTION_SET:
                LOCCTR += INSTRUCTION_SET[opcode]
            elif opcode not in [START_OPCODE, END_OPCODE, BYTE_OPCODE, WORD_OPCODE, RESB_OPCODE, RESW_OPCODE]:
                errors.append(INVALID_OPCODE)
                error_flag = True
            else:
                directive_error = handle_directive(opcode, base_operand)
                if directive_error:
                    errors.append(directive_error)
                    error_flag = True

            # كتابة للسطر في ملف intermediate
            intmdte.write(f"{label:<10}\t{opcode:<9}\t{operand:<18}\t{previous_LOCCTR:X}\n")
            print(f"Updated LOCCTR: {previous_LOCCTR:X} -> {LOCCTR:X}")

        PRGLTH = LOCCTR

    if error_flag:
        print("\nErrors found during processing:")
        for error in errors:
            print(f"- {error}")
        sys.exit(1)

    print("\nSymbol Table (SYMTAB):")
    for symbol, address in symbol_table.items():
        print(f"{symbol}: {address:X}")

    print(f"\nProgram Name: {PRGNAME}")

    if start_operand:
        program_length = PRGLTH - int(start_operand, 16)
        print(f"Program Length: {program_length:X}")
        with open("program_length.txt", "w") as length_file:
            length_file.write(f"{program_length:X}")

    else:
        print(f"Program Length: {PRGLTH:X}")
    return symbol_table


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python pass1.py source_file.asm intermediate_file.mdt")
        sys.exit(1)

    symtab = pass1(sys.argv[1], sys.argv[2])

    # Save SYMTAB to file
    with open("symtab.txt", "w") as symfile:
        for symbol, address in symtab.items():
            symfile.write(f"{symbol}\t{address:X}\n")
