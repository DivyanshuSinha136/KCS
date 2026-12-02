#include <stdio.h>
static double gx[1024], gy[1024];
volatile long REPS = 500000;
static void axpy(long n, double a) { for (long i = 0; i < n; i++) gy[i] = gx[i] * a + gy[i]; }
int main(void) {
    for (long i = 0; i < 1024; i++) { gx[i] = (double)(i % 7); gy[i] = 0.0; }
    long reps = REPS;
    for (long r = 0; r < reps; r++) axpy(1024, 3.0);
    double s = 0.0; for (long i = 0; i < 1024; i++) s += gy[i];
    printf("%ld\n", (long)s); return 0;
}
