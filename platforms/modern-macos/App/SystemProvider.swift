import CoreGraphics
import Darwin
import DiskArbitration
import Foundation
import IOKit
import IOKit.ps
import Metal

struct SystemProvider: SnapshotProvider {
    func collect() async -> Snapshot {
        let screens = await ScreenDetails.capture()
        let process = ProcessInfo.processInfo
        let model = sysctlString("hw.model")
        let arm = sysctlInteger("hw.optional.arm64")
        let translated = sysctlInteger("sysctl.proc_translated")
        let execution = ExecutionArchitecture(process: cpuArchitecture, armAvailable: arm, translated: translated)
        let architecture = execution.hardware
        let chip = sysctlString("machdep.cpu.brand_string")
        let gpu = MTLCopyAllDevices()
        let power = battery()
        let storage = storage()
        let identity = ModelFamilies.identity(for: model)
        let memory = [
            Field("Physical memory", Format.memory(process.physicalMemory)),
            Field("Memory architecture", architecture == "ARM64" ? "Unified Memory" : nil, optional: true),
            Field("Memory type", .unavailable, optional: true)
        ]
        let overview = [
            Field("Model", identity.title),
            Field("Chip", chip),
            Field("Memory", Format.memory(process.physicalMemory)),
            Field("Startup storage capacity", storage.bootFields.first { $0.id == "Total capacity" }?.reading ?? .unavailable),
            Field("Architecture", architecture),
            Field("Operating system", "macOS " + process.operatingSystemVersion.versionNumber),
            Field("Model identifier", model)
        ]
        let system = [
            Field("Computer name", Host.current().localizedName),
            Field("Build", sysctlString("kern.osversion")),
            Field("Uptime", Format.uptime(process.systemUptime))
        ]
        let capabilities = ["hw.optional.arm.FEAT_AES": "AES (ARM)", "hw.optional.arm.FEAT_SHA256": "SHA-256 (ARM)",
                            "hw.optional.avx1_0": "AVX", "hw.optional.avx2_0": "AVX2",
                            "hw.optional.sse2": "SSE2", "hw.optional.sse4_1": "SSE4.1", "hw.optional.sse4_2": "SSE4.2",
                            "hw.optional.aes": "AES-NI"]
        let features = execution.translation == .value("Yes") ? [] : capabilities.keys.sorted()
            .filter { sysctlInteger($0) == 1 }.compactMap { capabilities[$0] }
        let processor = [
            Field("Manufacturer", architecture == "ARM64" ? "Apple" : sysctlString("machdep.cpu.vendor")),
            Field("Chip", chip),
            Field("Hardware architecture", architecture),
            Field("Process architecture", cpuArchitecture),
            Field("Physical cores", sysctlInteger("hw.physicalcpu").map(String.init)),
            Field("Logical cores", sysctlInteger("hw.logicalcpu").map(String.init)),
            Field("Reported maximum CPU frequency", architecture == "ARM64" ? .unavailable : Reading(sysctlInteger("hw.cpufrequency").flatMap {
                $0 > 0 ? (Double($0) / 1_000_000_000).formatted(.number.precision(.fractionLength(0...3))) + " GHz" : nil
            }), optional: true),
            Field("CPU features", features.joined(separator: ", "), optional: true),
            Field("Hyper-Threading", architecture == "x86-64"
                ? Reading(sysctlInteger("machdep.cpu.thread_count").flatMap { threads in
                    sysctlInteger("machdep.cpu.core_count").map { threads > $0 ? "Enabled" : "Not active" }
                }) : .notApplicable, optional: true),
            Field("Running through Rosetta", execution.translation)
        ]
        let graphics = [group("Metal", [Field("Metal devices", String(gpu.count))])] + gpu.map { device in
            HardwareGroup(id: String(device.registryID), title: device.name, fields: [
                Field("Memory architecture", GraphicsMemory(shared: device.hasUnifiedMemory, appleSilicon: architecture == "ARM64").label),
                Field("Dedicated VRAM", device.hasUnifiedMemory ? .notApplicable : .unavailable, optional: true),
                Field("Recommended allocation budget", device.recommendedMaxWorkingSetSize > 0
                      ? Format.memory(device.recommendedMaxWorkingSetSize) : nil, optional: true),
                Field("Metal 3 family", GraphicsFamilies.metal3(device.supportsFamily), optional: true),
                Field("Metal 4 family", GraphicsFamilies.metal4(device.supportsFamily), optional: true),
                Field("Ray tracing", device.supportsRaytracing ? "Yes" : "No")
            ])
        }
        return Snapshot(sections: [
            .overview: [group("Hardware and software", overview),
                        HardwareGroup(id: "startup-storage", title: "Startup storage", fields: storage.bootFields, capacity: storage.bootCapacity),
                        group("System details", system)],
            .processor: [group("CPU", processor)] + coreTiers(),
            .memory: [group("Hardware", memory), group("Current usage", memoryUsage())],
            .graphics: graphics,
            .storage: storage.groups,
            .displays: displays(screens: screens),
            .power: power
        ], model: identity)
    }

    private func coreTiers() -> [HardwareGroup] {
        guard let tiers = sysctlInteger("hw.nperflevels"), tiers > 1, tiers <= 64 else { return [] }
        return (0..<tiers).map { tier in
            let prefix = "hw.perflevel\(tier)"
            return group(tier == 0 ? "Highest performance tier" : "Core tier \(tier + 1)", [
                Field("Physical cores", sysctlInteger(prefix + ".physicalcpu").map(String.init)),
                Field("Logical cores", sysctlInteger(prefix + ".logicalcpu").map(String.init))
            ])
        }
    }

    private var cpuArchitecture: String {
        #if arch(arm64)
        "ARM64"
        #elseif arch(x86_64)
        "x86-64"
        #endif
    }

    private func memoryUsage() -> [Field] {
        var statistics = vm_statistics64_data_t()
        var count = mach_msg_type_number_t(MemoryLayout<vm_statistics64_data_t>.size / MemoryLayout<integer_t>.size)
        let host = mach_host_self()
        defer { mach_port_deallocate(mach_task_self_, host) }
        let result = withUnsafeMutablePointer(to: &statistics) { pointer in
            pointer.withMemoryRebound(to: integer_t.self, capacity: Int(count)) {
                host_statistics64(host, HOST_VM_INFO64, $0, &count)
            }
        }
        guard result == KERN_SUCCESS else {
            return [Field("VM statistics", .failed("Mach status \(result)"))]
        }
        let page = UInt64(vm_kernel_page_size)
        return [
            Field("Wired memory", Format.memory(UInt64(statistics.wire_count) * page)),
            Field("Memory occupied by compression", Format.memory(UInt64(statistics.compressor_page_count) * page)),
            Field("Free memory pages", Format.memory(UInt64(statistics.free_count) * page)),
            swapUsage()
        ]
    }

    private func swapUsage() -> Field {
        let reading: Reading
        do {
            let bytes = try readSysctl("vm.swapusage")
            guard bytes.count == MemoryLayout<xsw_usage>.size else {
                return Field("Swap used", .failed("Unexpected vm.swapusage size"))
            }
            let usage = bytes.withUnsafeBytes { $0.loadUnaligned(as: xsw_usage.self) }
            reading = .value(Format.memory(usage.xsu_used))
        } catch SysctlError.system(ENOENT) {
            reading = .unavailable
        } catch {
            reading = .failed("vm.swapusage: \(error)")
        }
        return Field("Swap used", reading, optional: true)
    }

}

extension OperatingSystemVersion {
    fileprivate var versionNumber: String { "\(majorVersion).\(minorVersion).\(patchVersion)" }
}

func group(_ title: String, _ fields: [Field]) -> HardwareGroup {
    HardwareGroup(id: title, title: title, fields: fields)
}

enum SysctlError: Error, Equatable {
    case system(Int32)
    case invalidSize
}

func readSysctl(_ key: String) throws -> Data {
    var size = 0
    guard sysctlbyname(key, nil, &size, nil, 0) == 0 else { throw SysctlError.system(errno) }
    guard size > 0 else { throw SysctlError.invalidSize }
    var data = Data(count: size)
    try data.withUnsafeMutableBytes { buffer in
        guard sysctlbyname(key, buffer.baseAddress, &size, nil, 0) == 0 else { throw SysctlError.system(errno) }
    }
    return data.prefix(size)
}

private func sysctlString(_ key: String) -> String? {
    guard let bytes = try? readSysctl(key) else { return nil }
    return String(bytes: bytes.prefix { $0 != 0 }, encoding: .utf8)
}

private func sysctlInteger(_ key: String) -> Int64? {
    guard let bytes = try? readSysctl(key) else { return nil }
    switch bytes.count {
    case 4: return Int64(bytes.withUnsafeBytes { $0.loadUnaligned(as: Int32.self) })
    case 8: return bytes.withUnsafeBytes { $0.loadUnaligned(as: Int64.self) }
    default: return nil
    }
}


struct ExecutionArchitecture {
    let process: String
    let armAvailable: Int64?
    let translated: Int64?

    var hardware: String { armAvailable == 1 || translated == 1 ? "ARM64" : process }

    var translation: Reading {
        if translated == 1 { return .value("Yes") }
        if process == "ARM64" { return .value("No") }
        return hardware == "ARM64" ? .unavailable : .notApplicable
    }
}

struct GraphicsMemory {
    let shared: Bool
    let appleSilicon: Bool

    var label: String {
        if shared { return appleSilicon ? "Unified Memory" : "Shared system memory" }
        return "Dedicated"
    }
}

enum GraphicsFamilies {
    static func metal3(_ supports: (MTLGPUFamily) -> Bool) -> Reading {
        guard #available(macOS 13, *) else { return .unavailable }
        return Reading(supports(.metal3) ? "Yes" : "No")
    }

    static func metal4(_ supports: (MTLGPUFamily) -> Bool) -> Reading {
        guard #available(macOS 26, *) else { return .unavailable }
        return Reading(supports(.metal4) ? "Yes" : "No")
    }
}
