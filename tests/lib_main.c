#include <stdio.h>
#include <stdint.h>
struct V { int64_t a, b; };
extern int64_t add(int64_t, int64_t), many(int64_t,int64_t,int64_t,int64_t,int64_t,int64_t,int64_t,int64_t,int64_t), bump(void), slen_plus(const char*), sumv(struct V*);
extern int64_t counter; extern const char *message; extern int64_t table[3];
int main(void){ struct V v={3,4};
 printf("%ld %ld %ld %ld %ld %ld %s %ld\n", add(5,6), many(1,2,3,4,5,6,7,8,9), bump(), slen_plus("abcd"), sumv(&v), counter, message, table[1]); return 0; }
