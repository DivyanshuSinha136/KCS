; fib(40): the second recursive call is turned into a loop; n and the accumulator live in callee-saved regs
%include "common.inc"
global _start
section .text
fib:
    cmp  rdi, 2
    jb   .small
    push rbx
    push r12
    mov  r12, rdi            ; n
    xor  ebx, ebx            ; acc
.again:
    lea  rdi, [r12 - 1]
    call fib                 ; acc += fib(n-1)
    add  rbx, rax
    sub  r12, 2              ; n -= 2   (fib(n-2) handled by the loop)
    cmp  r12, 2
    jae  .again
    lea  rax, [rbx + r12]    ; n is 0 or 1 -> fib(n) == n
    pop  r12
    pop  rbx
    ret
.small:
    mov  rax, rdi
    ret
_start:
    mov  edi, 40
    call fib
    mov  rdi, rax
    call print_u64
    jmp  exit0
