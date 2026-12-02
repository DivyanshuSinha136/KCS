; C += A*B (256x256 doubles) x30. Register-blocked: a 2x16 tile of C lives in 8 ymm accumulators across
; the whole k loop (8 FMAs per 4 B loads + 2 broadcasts), C is touched once per tile.
%include "common.inc"
global _start
N equ 256
section .bss
alignb 64
MA: resq N*N
MB: resq N*N
MC: resq N*N
section .text
_start:
    ; init A[i][j] = (i+j)%5, B[i][j] = (i*j)%3
    lea  r12, [MA]
    lea  r13, [MB]
    xor  r8d, r8d                    ; i
.ii:
    xor  r9d, r9d                    ; j
.jj:
    lea  eax, [r8 + r9]
    xor  edx, edx
    mov  ecx, 5
    div  ecx
    vcvtsi2sd xmm0, xmm0, edx
    mov  eax, r8d
    imul eax, r9d
    xor  edx, edx
    mov  ecx, 3
    div  ecx
    vcvtsi2sd xmm1, xmm1, edx
    mov  eax, r8d
    shl  eax, 8
    add  eax, r9d
    vmovsd [r12 + rax*8], xmm0
    vmovsd [r13 + rax*8], xmm1
    inc  r9d
    cmp  r9d, N
    jb   .jj
    inc  r8d
    cmp  r8d, N
    jb   .ii

    lea  r14, [MC]
    mov  r15d, 30                    ; repetitions
.rep:
    xor  r8d, r8d                    ; i (step 2)
.i2:
    xor  r9d, r9d                    ; j (step 16)
.j16:
    vxorpd ymm0, ymm0, ymm0
    vxorpd ymm1, ymm1, ymm1
    vxorpd ymm2, ymm2, ymm2
    vxorpd ymm3, ymm3, ymm3
    vxorpd ymm4, ymm4, ymm4
    vxorpd ymm5, ymm5, ymm5
    vxorpd ymm6, ymm6, ymm6
    vxorpd ymm7, ymm7, ymm7
    mov  eax, r8d
    shl  eax, 8
    lea  rsi, [r12 + rax*8]          ; &A[i][0]
    lea  rdi, [r13 + r9*8]           ; &B[0][j]
    mov  ecx, N                      ; k
.k:
    vbroadcastsd ymm8, [rsi]         ; A[i][k]
    vbroadcastsd ymm9, [rsi + N*8]   ; A[i+1][k]
    vmovupd ymm10, [rdi]
    vmovupd ymm11, [rdi + 32]
    vmovupd ymm12, [rdi + 64]
    vmovupd ymm13, [rdi + 96]
    vfmadd231pd ymm0, ymm8, ymm10
    vfmadd231pd ymm1, ymm8, ymm11
    vfmadd231pd ymm2, ymm8, ymm12
    vfmadd231pd ymm3, ymm8, ymm13
    vfmadd231pd ymm4, ymm9, ymm10
    vfmadd231pd ymm5, ymm9, ymm11
    vfmadd231pd ymm6, ymm9, ymm12
    vfmadd231pd ymm7, ymm9, ymm13
    add  rsi, 8
    add  rdi, N*8
    dec  ecx
    jnz  .k
    mov  eax, r8d
    shl  eax, 8
    add  eax, r9d
    lea  rdx, [r14 + rax*8]          ; &C[i][j]
    vaddpd ymm0, ymm0, [rdx]
    vaddpd ymm1, ymm1, [rdx + 32]
    vaddpd ymm2, ymm2, [rdx + 64]
    vaddpd ymm3, ymm3, [rdx + 96]
    vaddpd ymm4, ymm4, [rdx + N*8]
    vaddpd ymm5, ymm5, [rdx + N*8 + 32]
    vaddpd ymm6, ymm6, [rdx + N*8 + 64]
    vaddpd ymm7, ymm7, [rdx + N*8 + 96]
    vmovupd [rdx], ymm0
    vmovupd [rdx + 32], ymm1
    vmovupd [rdx + 64], ymm2
    vmovupd [rdx + 96], ymm3
    vmovupd [rdx + N*8], ymm4
    vmovupd [rdx + N*8 + 32], ymm5
    vmovupd [rdx + N*8 + 64], ymm6
    vmovupd [rdx + N*8 + 96], ymm7
    add  r9d, 16
    cmp  r9d, N
    jb   .j16
    add  r8d, 2
    cmp  r8d, N
    jb   .i2
    dec  r15d
    jnz  .rep
    vzeroupper
    vxorpd xmm0, xmm0, xmm0
    xor  ecx, ecx
.sum:
    vaddsd xmm0, xmm0, [r14 + rcx*8]
    inc  ecx
    cmp  ecx, N*N
    jb   .sum
    vcvttsd2si rdi, xmm0
    call print_u64
    jmp  exit0
