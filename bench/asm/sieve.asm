; sieve of Eratosthenes up to 50,000,000 (byte array, 4x unrolled inner loop), counting with sbb
%include "common.inc"
global _start
N equ 50000000
section .bss
comp: resb N + 8
section .text
_start:
    lea  rbx, [comp]
    mov  r8d, 2                       ; i
.outer:
    mov  rax, r8
    imul rax, r8                      ; i*i
    cmp  rax, N
    ja   .count
    cmp  byte [rbx + r8], 0
    jne  .inc
    mov  rdx, rax                     ; j = i*i
    lea  r10, [r8 + r8*2]             ; 3i
    lea  r11, [r8*4]                  ; 4i
    mov  r9d, N
    sub  r9, r10                      ; unrolled loop while j <= N - 3i
.mark4:
    cmp  rdx, r9
    ja   .tail
    mov  byte [rbx + rdx], 1
    lea  rcx, [rdx + r8]
    mov  byte [rbx + rcx], 1
    lea  rcx, [rdx + r8*2]
    mov  byte [rbx + rcx], 1
    lea  rcx, [rdx + r10]
    mov  byte [rbx + rcx], 1
    add  rdx, r11
    jmp  .mark4
.tail:
    cmp  rdx, N
    ja   .inc
    mov  byte [rbx + rdx], 1
    add  rdx, r8
    jmp  .tail
.inc:
    inc  r8
    jmp  .outer
.count:
    xor  edi, edi                     ; prime count
    mov  ecx, 2
    mov  rsi, N + 1
.cnt:
    cmp  byte [rbx + rcx], 1          ; CF = (comp[k] == 0)
    adc  rdi, 0
    inc  rcx
    cmp  rcx, rsi
    jb   .cnt
    call print_u64
    jmp  exit0
