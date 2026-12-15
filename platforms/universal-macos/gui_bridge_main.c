/* Modern counterpart to the older C dispatcher. Reuse its exact-URL GUI
   implementation; historical slices have no AppKit dependency. */
#include <stdio.h>
#include <string.h>

int mi_open_gui(const char *path);

int main(int argc, char **argv)
{
    static const char suffix[] = ".app/Contents/MacOS/MacInfo";
    if (argc == 2 && argv[1][0] == '/') {
        size_t n = strlen(argv[1]);
        if (n > sizeof suffix - 1 &&
            !strcmp(argv[1] + n - (sizeof suffix - 1), suffix)) {
            int result = mi_open_gui(argv[1]);
            if (result >= 0) return result;
        }
    }
    fputs("MacInfo: invalid GUI bridge invocation.\n", stderr);
    return 70;
}
