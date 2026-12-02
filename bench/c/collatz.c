#include <stdio.h>
volatile long LIM = 3000000;
int main(void) {
    long total = 0, lim = LIM;
    for (long s = 1; s < lim; s++) {
        long n = s;
        while (n != 1) { if ((n & 1) == 0) n >>= 1; else n = 3 * n + 1; total++; }
    }
    printf("%ld\n", total); return 0;
}
