int main(void)
{
    volatile unsigned long value = 0x504546UL;
    return value == 0x504546UL ? 0 : 1;
}
