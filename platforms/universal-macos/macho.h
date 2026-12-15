#ifndef MACINFO_UNIVERSAL_MACHO_H
#define MACINFO_UNIVERSAL_MACHO_H
#include "selector.h"
#include <stdio.h>
/* Validate the selected executable slice's bounded on-disk structure.
   This is not a loader, signature verifier or sandbox. */
int mi_macho_executable(FILE *fp, enum mi_cpu cpu, struct mi_version os);
#endif
