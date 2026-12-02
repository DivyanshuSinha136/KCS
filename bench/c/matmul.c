#include <stdio.h>
static double MA[65536], MB[65536], MC[65536];
volatile long REPS = 30;
static void gemm(long n) {
    for (long i = 0; i < n; i++)
        for (long k = 0; k < n; k++) {
            double a = MA[i * n + k];
            for (long j = 0; j < n; j++) MC[i * n + j] = MC[i * n + j] + a * MB[k * n + j];
        }
}
int main(void) {
    for (long i = 0; i < 256; i++) for (long j = 0; j < 256; j++) {
        MA[i * 256 + j] = (double)((i + j) % 5); MB[i * 256 + j] = (double)((i * j) % 3); }
    long reps = REPS;
    for (long r = 0; r < reps; r++) gemm(256);
    double s = 0.0; for (long i = 0; i < 65536; i++) s += MC[i];
    printf("%ld\n", (long)s); return 0;
}
