.global _start
.section .text
_start:
MOV x0, #10008
MOV x1, x0
MOV x2, #4
SUB x3, x1, x2
MOV x4, #10
STR x4, [x3]
B LABEL_4
LABEL_4:
MOV x5, #1234
MOV x6, x5
MOV x7, x6
MOV x0, #1
MOV x1, x7
BL print_int
MOV x1, x0
MOV x2, #4
SUB x8, x1, x2
LDR x9, [x8]
LDR x10, [x9]
BR x10

print_int:
    MOV x2, x1
    MOV x3, #10
    ADR x4, int_buf+20
    MOV x5, #0
print_loop:
    UDIV x6, x2, x3
    MUL x7, x6, x3
    SUB x8, x2, x7
    ADD x8, x8, #'0'
    SUB x4, x4, #1
    STRB w8, [x4]
    MOV x2, x6
    ADD x5, x5, #1
    CBNZ x6, print_loop
    MOV x0, #1
    MOV x1, x4
    MOV x2, x5
    MOV x8, #64
    SVC #0
    RET

.section .bss
int_buf: .skip 20
