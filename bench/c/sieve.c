#include <stdio.h>
static unsigned char comp[50000001];
volatile long NN = 50000000;
int main(void) {
    long n = NN;
    for (long i = 2; i * i <= n; i++)
        if (comp[i] == 0) for (long j = i * i; j <= n; j += i) comp[j] = 1;
    long count = 0;
    for (long k = 2; k <= n; k++) if (comp[k] == 0) count++;
    printf("%ld\n", count); return 0;
}
