#include "Finder.r"
#include "Processes.r"

/* Standard document and monochrome Finder icon; no Dialog/List resources. */
resource 'WIND' (128) {
    { 55, 22, 267, 469 }, noGrowDocProc, visible, goAway, 0,
    "MacInfo", noAutoCenter
};
resource 'MENU' (128) {
    128, textMenuProc, allEnabled, enabled, apple, {
        "About MacInfo", noIcon, noKey, noMark, plain;
        "-", noIcon, noKey, noMark, plain;
    }
};
resource 'MENU' (129) {
    129, textMenuProc, allEnabled, enabled, "File", {
        "Refresh", noIcon, "R", noMark, plain;
        "-", noIcon, noKey, noMark, plain;
        "Quit", noIcon, "Q", noMark, plain;
    }
};
resource 'MENU' (130) {
    130, textMenuProc, allEnabled, enabled, "Edit", {
        "Copy Value", noIcon, "C", noMark, plain;
        "-", noIcon, noKey, noMark, plain;
        "Copy System Summary", noIcon, noKey, noMark, plain;
        "Copy Diagnostic Summary", noIcon, noKey, noMark, plain;
    }
};
resource 'MENU' (131) {
    131, textMenuProc, allEnabled, enabled, "View", {
        "Overview", noIcon, noKey, noMark, plain;
        "Processor", noIcon, noKey, noMark, plain;
        "Memory", noIcon, noKey, noMark, plain;
        "Graphics", noIcon, noKey, noMark, plain;
        "Storage", noIcon, noKey, noMark, plain;
        "Displays", noIcon, noKey, noMark, plain;
        "Power", noIcon, noKey, noMark, plain;
    }
};
/* MultiFinder estimate only; original single Finder ignores the partition.
   Neither value is a measured minimum on a physical 128K Macintosh. */
resource 'SIZE' (-1) {
    reserved, ignoreSuspendResumeEvents, reserved, cannotBackground,
    needsActivateOnFGSwitch, backgroundAndForeground, dontGetFrontClicks,
    ignoreChildDiedEvents, is32BitCompatible, notHighLevelEventAware,
    onlyLocalHLEvents, notStationeryAware, dontUseTextEditServices,
    reserved, reserved, reserved, 64 * 1024, 48 * 1024
};
resource 'vers' (1) { 0x00, 0x62, release, 0x00, verUS, "0.6.2", "MacInfo 0.6.2 (22)" };
resource 'FREF' (128) { 'APPL', 0, "" };
resource 'BNDL' (128) { 'McIn', 0, { 'ICN#', { 0, 128 }; 'FREF', { 0, 128 } } };
data 'McIn' (0) { $"074D6163496E666F" };

data 'ICN#' (128) {
    $"000000000000000000FFFF0007FFFFE00FFFFFF01FFFFFF8"
    $"1FFFFFF81FFFFFF83FFFFFFC3FFFFFFC3F0000FC3EFFFF7C"
    $"3EFFFF7C3EFFFF7C3EFC3F7C3EFDBF7C3EFDBF7C3EFC3F7C"
    $"3EFFFF7C3EFFFF7C3EFFFF7C3F0000FC3FFE7FFC3FF00FFC"
    $"1FF00FF81FFFFFF81FFFFFF80FFFFFF007FFFFE000FFFF00"
    $"0000000000000000000000000000000000FFFF0007FFFFE0"
    $"0FFFFFF01FFFFFF81FFFFFF81FFFFFF83FFFFFFC3FFFFFFC"
    $"3FFFFFFC3FFFFFFC3FFFFFFC3FFFFFFC3FFFFFFC3FFFFFFC"
    $"3FFFFFFC3FFFFFFC3FFFFFFC3FFFFFFC3FFFFFFC3FFFFFFC"
    $"3FFFFFFC3FFFFFFC1FFFFFF81FFFFFF81FFFFFF80FFFFFF0"
    $"07FFFFE000FFFF000000000000000000"
};

