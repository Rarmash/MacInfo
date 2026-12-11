#if !defined(MI_CHEETAH)
#include <stdint.h>
#endif

#if defined(__SIZEOF_INT128__) && !defined(MI_PROBE_64BIT_ARITHMETIC)
typedef unsigned __int128 Wide;
#else
typedef uint64_t Wide;
#endif

struct Operands {
    Wide dividend;
    Wide divisor;
};

static volatile struct Operands input = { UINT64_C(0x100000005), 7 };

static __attribute__((noinline)) struct Operands divide(struct Operands values) {
    struct Operands result = { values.dividend / values.divisor, values.dividend % values.divisor };
    return result;
}

int main(void) {
    struct Operands quotient = divide(input);
    volatile double value = 4294967301.0;
    Wide integer = (Wide)value;
    return quotient.dividend != integer / 7 || quotient.divisor != integer % 7 ||
           integer != UINT64_C(0x100000005) || (double)integer != value;
}
