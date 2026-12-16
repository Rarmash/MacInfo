/* Built-in macOS JXA bridge for AppKit. No System Events, AX, signals or shell. */
ObjC.import('AppKit');

function stringValue(value) {
    var unwrapped = ObjC.unwrap(value);
    return typeof unwrapped === 'string' ? unwrapped : '';
}

function pathFor(url) {
    return url.isNil() ? '' : stringValue(url.URLByStandardizingPath.path);
}

function cpuValue(app) {
    var raw;
    try {
        raw = app.executableArchitecture;
    } catch (error) {
        return {cpu: 0, bridge: 'unavailable'};
    }
    function valid(value) {
        return typeof value === 'number' && isFinite(value) &&
               Math.floor(value) === value && value > 0 && value <= 2147483647;
    }
    if (typeof raw === 'number') {
        return {cpu: valid(raw) ? raw : 0, bridge: valid(raw) ? 'number' : 'number-unknown'};
    }
    if (raw === null || raw === undefined) return {cpu: 0, bridge: 'missing'};
    if (typeof raw === 'object' || typeof raw === 'function') {
        try {
            var value = ObjC.unwrap(raw);
            if (valid(value)) return {cpu: value, bridge: 'boxed-number'};
            if (typeof value === 'number') return {cpu: 0, bridge: 'boxed-unknown'};
        } catch (error) { /* Fall back to the NSNumber accessor. */ }
        try {
            var v = raw.intValue;
            if (valid(v)) return {cpu: v, bridge: 'boxed-int'};
        } catch (error) { /* Unavailable, never coerce null/text to a CPU type. */ }
    }
    return {cpu: 0, bridge: 'unrecognized'};
}

function appInfo(app, identifier) {
    if (stringValue(app.bundleIdentifier) !== identifier) return null;
    var start = app.launchDate;
    var bundle = pathFor(app.bundleURL);
    var exec = pathFor(app.executableURL);
    var arch = cpuValue(app);
    return {
        pid: Number(app.processIdentifier),
        started: start.isNil() ? null : Number(start.timeIntervalSince1970),
        bundle: bundle,
        executable: exec,
        identifier: identifier,
        cpu: arch.cpu,
        cpu_bridge: arch.bridge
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
                   row.identifier === expected.identifier) {
            // Operate on this exact NSRunningApplication object, not on a BSD PID.
            // Never call forceTerminate or quit by bundle-wide Apple Event.
            return JSON.stringify({requested: Boolean(app.terminate)});
        }
    }
    return JSON.stringify(command === 'list' ? records : {requested: false});
}
