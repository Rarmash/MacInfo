#include <stdlib.h>

static volatile int initialized = 7;

static void start(void) __attribute__((constructor));
static void finish(void) __attribute__((destructor));

static void start(void) {
    initialized += 5;
}

static void finish(void) {
    if (initialized != 13) abort();
}

int main(int argc, char **argv) {
    if (argc < 1 || !argv[0] || initialized != 12) return 1;
    initialized++;
    return 0;
}
