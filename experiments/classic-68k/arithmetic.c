#include <stdint.h>

typedef struct {
    uint16_t blocks;
    uint32_t block_size;
} Allocation;

static volatile Allocation volume = {65535, 131072};
static volatile uint64_t divisor = 1000000000;
static uint32_t initialized = 0x11223344;
static uint32_t zeroed;

int main(void)
{
    volatile uint32_t *data = &initialized;
    volatile uint32_t *bss = &zeroed;
    if (*data != 0x11223344 || *bss != 0)
        return 1;
    uint64_t bytes = (uint64_t)volume.blocks * volume.block_size;
    if (bytes != 8589803520ULL)
        return 2;
    return bytes / divisor == 8 && bytes % divisor == 589803520ULL ? 0 : 3;
}
