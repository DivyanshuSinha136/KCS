; total Collatz steps for 1..2,999,999. After 3n+1 the result is even, so every run of halvings is
; done at once with bsf + shr (same step count as the plain algorithm, far fewer branches).
%include "common.inc"
global _start
section .text
_start:
    xor  r8d, r8d            ; total steps
    mov  r9d, 1              ; start value s
.next_s:
    mov  rax, r9             ; n
.strip:
    bsf  rcx, rax            ; trailing zeros of n (n != 0)
    shr  rax, cl
    add  r8, rcx
    cmp  rax, 1
    je   .done_s
    lea  rax, [rax + rax*2 + 1]
    inc  r8
    jmp  .strip
.done_s:
    inc  r9
    cmp  r9, 3000000
    jb   .next_s
    mov  rdi, r8
    call print_u64
    jmp  exit0
