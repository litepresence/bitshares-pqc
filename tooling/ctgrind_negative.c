#include <stdio.h>
#include <valgrind/memcheck.h>

/* Negative control for the valgrind/ctgrind setup: branches on an
 * uninitialised (tainted) secret byte. Memcheck must flag this. */
int main(void) {
    unsigned char secret = 0x5a;
    VALGRIND_MAKE_MEM_UNDEFINED(&secret, sizeof(secret));
    if (secret & 0x80) {
        printf("bit set\n");
    } else {
        printf("bit clear\n");
    }
    return 0;
}
