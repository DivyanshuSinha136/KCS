; common.inc -- freestanding Linux x86-64 helpers (no libc): print_u64, exit
bits 64
default rel

section .bss
numbuf: resb 32

section .text
; print_u64: rdi = value, prints decimal + '\n' to stdout. clobbers rax rcx rdx rsi rdi r8
print_u64:
    lea  rsi, [numbuf + 31]
    mov  byte [rsi], 10
    mov  rax, rdi
    mov  r8, 10
.digit:
    xor  edx, edx
    div  r8
    add  dl, '0'
    dec  rsi
    mov  [rsi], dl
    test rax, rax
    jnz  .digit
    lea  rdx, [numbuf + 32]
    sub  rdx, rsi            ; length
    mov  edi, 1
    mov  eax, 1              ; write
    syscall
    ret

exit0:
    xor  edi, edi
    mov  eax, 231            ; exit_group
    syscall
