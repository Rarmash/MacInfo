/* Built-in macOS JXA bridge for AppKit. No System Events, AX, signals or shell. */
ObjC.import('AppKit');

function stringValue(value) {
    var unwrapped = ObjC.unwrap(value);
    return typeof unwrapped === 'string' ? unwrapped : '';
}

function pathFor(url) {
    return url.isNil() ? '' : stringValue(url.URLByStandardizingPath.path);
}

function appInfo(app, identifier) {
    if (stringValue(app.bundleIdentifier) !== identifier) return null;
    var start = app.launchDate;
    var bundle = pathFor(app.bundleURL);
    var exec = pathFor(app.executableURL);
    return {
        pid: Number(app.processIdentifier),
        started: start.isNil() ? null : Number(start.timeIntervalSince1970),
        bundle: bundle,
        executable: exec,
        identifier: identifier,
        cpu: Number(app.executableArchitecture)
    };
}

function run(argv) {
    var command = argv[0];
    var identifier = argv[1];
    if (identifier !== 'org.macinfo.MacInfo') throw Error('Unsupported bundle identifier.');
    if (command !== 'list' && command !== 'quit') throw Error('Unsupported command.');
    var apps = $.NSWorkspace.sharedWorkspace.runningApplications;
    var records = [];
    var expected = command === 'quit' ? JSON.parse(argv[2]) : null;
    for (var i = 0; i < Number(apps.count); i++) {
        var app = apps.objectAtIndex(i);
        var row = appInfo(app, identifier);
        if (!row) continue;
        if (command === 'list') {
            records.push(row);
        } else if (row.pid === expected.pid && row.started !== null && row.started === expected.started &&
                   row.bundle === expected.bundle && row.executable === expected.executable &&
                   row.identifier === expected.identifier && row.cpu === expected.cpu) {
            // Operate on this exact NSRunningApplication object, not on a BSD PID.
            // Never call forceTerminate or quit by bundle-wide Apple Event.
            return JSON.stringify({requested: Boolean(app.terminate)});
        }
    }
    return JSON.stringify(command === 'list' ? records : {requested: false});
}
