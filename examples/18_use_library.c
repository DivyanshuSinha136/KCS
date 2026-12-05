/* 18_use_library.c — calls the KingCobra library from C.
 *   kcs 18_shared_library.kc -shared -o libmylib.so
 *   gcc 18_use_library.c -o use -ldl && ./use ./libmylib.so
 */
#include <stdio.h>
#include <dlfcn.h>
int main(int argc, char **argv) {
    void *h = dlopen(argc > 1 ? argv[1] : "./libmylib.so", RTLD_NOW);
    if (!h) { fprintf(stderr, "%s\n", dlerror()); return 1; }
    long (*add)(long, long) = dlsym(h, "add");
    long (*bump)(void)      = dlsym(h, "bump");
    long (*sum_to)(long)    = dlsym(h, "sum_to");
    long (*dot)(long*, long*, long) = dlsym(h, "dot");
    const char **msg = dlsym(h, "message");
    long a[3] = {1, 2, 3}, b[3] = {4, 5, 6};
    printf("add(2,3)    = %ld\n", add(2, 3));
    long b1 = bump(); long b2 = bump();
    printf("bump, bump  = %ld, %ld\n", b1, b2);
    printf("sum_to(100) = %ld\n", sum_to(100));
    printf("dot         = %ld\n", dot(a, b, 3));
    printf("message     = %s\n", *msg);
    return 0;
}
