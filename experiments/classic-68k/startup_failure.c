#include <Multiverse.h>

/* Force the linked relocator to reach its BSS allocation branch. This
   variable and the audible marker must never be reached by the Finder run. */
static volatile unsigned char reached_main[64];

int main(void)
{
    reached_main[0] = 1;
    SysBeep(30);
    return reached_main[0];
}
