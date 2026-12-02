; y = 3*x + y over 1024 doubles x 500,000: AVX2 + FMA, 4 ymm (16 doubles) per iteration, everything in L1
%include "common.inc"
global _start
section .bss
alignb 32
gx: resq 1024
gy: resq 1024
section .rodata
align 8
three: dq 3.0
section .text
_start:
    ; init x[i] = i % 7, y[i] = 0
    lea  rsi, [gx]
    xor  ecx, ecx
    mov  r8d, 7
.init:
    mov  eax, ecx
    xor  edx, edx
    div  r8d
    vcvtsi2sd xmm0, xmm0, edx
    vmovsd [rsi + rcx*8], xmm0
    inc  ecx
    cmp  ecx, 1024
    jb   .init
    vbroadcastsd ymm0, [three]
    mov  r9d, 500000
    lea  rsi, [gx]
    lea  rdi, [gy]
.rep:
    xor  eax, eax
.blk:
    vmovupd ymm1, [rdi + rax*8]
    vmovupd ymm2, [rdi + rax*8 + 32]
    vmovupd ymm3, [rdi + rax*8 + 64]
    vmovupd ymm4, [rdi + rax*8 + 96]
    vfmadd231pd ymm1, ymm0, [rsi + rax*8]
    vfmadd231pd ymm2, ymm0, [rsi + rax*8 + 32]
    vfmadd231pd ymm3, ymm0, [rsi + rax*8 + 64]
    vfmadd231pd ymm4, ymm0, [rsi + rax*8 + 96]
    vmovupd [rdi + rax*8], ymm1
    vmovupd [rdi + rax*8 + 32], ymm2
    vmovupd [rdi + rax*8 + 64], ymm3
    vmovupd [rdi + rax*8 + 96], ymm4
    add  eax, 16
    cmp  eax, 1024
    jb   .blk
    dec  r9d
    jnz  .rep
    vzeroupper
    vxorpd xmm0, xmm0, xmm0
    xor  ecx, ecx
.sum:
    vaddsd xmm0, xmm0, [rdi + rcx*8]
    inc  ecx
    cmp  ecx, 1024
    jb   .sum
    vcvttsd2si rdi, xmm0
    call print_u64
    jmp  exit0
