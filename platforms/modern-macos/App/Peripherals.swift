import AppKit
import CoreGraphics
import Darwin
import DiskArbitration
import Foundation
import IOKit
import IOKit.ps
import IOKit.pwr_mgt
import IOKit.storage

extension SystemProvider {
    func displays(screens: [CGDirectDisplayID: ScreenDetails]) -> [HardwareGroup] {
        var count: UInt32 = 0
        let query = CGGetOnlineDisplayList(0, nil, &count)
        guard query == .success else { return [displayError(query)] }
        guard count > 0 else { return [group("Displays", [Field("Online displays", "0")])] }
        var identifiers = [CGDirectDisplayID](repeating: 0, count: Int(count))
        let result = CGGetOnlineDisplayList(count, &identifiers, &count)
        guard result == .success else { return [displayError(result)] }
        return identifiers.prefix(Int(count)).enumerated().map { index, id in
            let mode = CGDisplayCopyDisplayMode(id)
            let builtIn = CGDisplayIsBuiltin(id) != 0
            return DisplayModeReading(
                logical: mode.map { "\($0.width) × \($0.height)" },
                backing: mode.map { "\($0.pixelWidth) × \($0.pixelHeight)" },
                refreshRate: mode?.refreshRate
            ).group(id: id, index: index, builtIn: builtIn, main: CGDisplayIsMain(id) != 0, screen: screens[id])
        }
    }

    private func displayError(_ result: CGError) -> HardwareGroup {
        group("Displays", [Field("Enumeration", .failed("Core Graphics status \(result.rawValue)"))])
    }

    func battery() -> [HardwareGroup] {
        guard let info = IOPSCopyPowerSourcesInfo()?.takeRetainedValue(),
              let sources = IOPSCopyPowerSourcesList(info)?.takeRetainedValue() as? [CFTypeRef] else {
            return [group("Power sources", [Field("Battery detection", .failed("IOPowerSources inventory unavailable"))])]
        }
        let source = IOPSGetProvidingPowerSourceType(info)?.takeUnretainedValue() as String?
        let descriptions = sources.compactMap {
            IOPSGetPowerSourceDescription(info, $0)?.takeUnretainedValue() as? [String: Any]
        }
        let batteries = descriptions.filter {
            $0[kIOPSTypeKey] as? String == kIOPSInternalBatteryType && $0[kIOPSIsPresentKey] as? Bool != false
        }
        let incomplete = descriptions.count != sources.count || descriptions.contains { $0[kIOPSTypeKey] == nil }
        let cycles = batteries.count == 1 ? batteryCycles() : (.unavailable, nil)
        var groups = batteries.enumerated().map { index, data in
            let maximum = data[kIOPSMaxCapacityKey] as? Int
            let current = data[kIOPSCurrentCapacityKey] as? Int
            let charging = data[kIOPSIsChargingKey] as? Bool
            let time = data[kIOPSTimeToEmptyKey] as? Int
            let onBattery = data[kIOPSPowerSourceStateKey] as? String == kIOPSBatteryPowerValue
            return HardwareGroup(id: "battery-\(index)", title: "Internal battery", fields: [
                Field("Charge", BatteryValues.charge(current: current, maximum: maximum)),
                Field("Charging", charging.map { $0 ? "Yes" : "No" }),
                Field("Power source", source),
                Field("Cycle count", cycles.0, optional: true),
                Field("Health", data[kIOPSBatteryHealthKey] as? String, optional: true),
                Field("Full charge capacity vs. design", BatteryValues.healthCapacity(
                    nominal: data[kIOPSNominalCapacityKey] as? Int,
                    design: data[kIOPSDesignCapacityKey] as? Int
                ), optional: true),
                Field("Estimated time remaining", BatteryValues.remaining(minutes: time, onBattery: onBattery, charging: charging), optional: true)
            ], diagnostics: cycles.1.map { [$0] } ?? [])
        }
        if incomplete {
            groups.append(group("Power sources", [Field("Battery detection", .failed("Incomplete IOPowerSources inventory"))]))
        }
        return groups
    }

    private func batteryCycles() -> (Reading, Field?) {
        var info: Unmanaged<CFArray>?
        let status = IOPMCopyBatteryInfo(mach_port_t(MACH_PORT_NULL), &info)
        if status == kIOReturnUnsupported {
            return (.unavailable, Field("Cycle count API", "IOPMCopyBatteryInfo: kIOReturnUnsupported (\(status))"))
        }
        guard status == kIOReturnSuccess else { return (.failed("IOPMCopyBatteryInfo status \(status)"), nil) }
        guard let batteries = info?.takeRetainedValue() as? [[String: Any]], batteries.count == 1,
              let count = batteries.first?[kIOBatteryCycleCountKey] as? Int, count >= 0 else { return (.unavailable, nil) }
        return (.value(String(count)), nil)
    }

    func storage() -> StorageInventory {
        let session = DASessionCreate(nil)
        let physical = physicalStorage(session)
        let keys: [URLResourceKey] = [.volumeIsLocalKey, .volumeNameKey, .volumeTotalCapacityKey, .volumeAvailableCapacityKey]
        var bootCapacity: Capacity?
        var bootFields = [Field("Available space", .unavailable)]
        guard let urls = FileManager.default.mountedVolumeURLs(includingResourceValuesForKeys: keys, options: []) else {
            return StorageInventory(groups: physical + [group("Mounted local volumes", [
                Field("Enumeration", .failed("Foundation volume inventory unavailable"))
            ])], bootCapacity: nil, bootFields: bootFields)
        }
        let volumes = urls.compactMap { url -> HardwareGroup? in
            do {
                let values = try url.resourceValues(forKeys: Set(keys))
                guard let local = values.volumeIsLocal else { return volumeError(url, .unavailable) }
                guard local else { return nil }
                let description = session.flatMap { DADiskCreateFromVolumePath(nil, $0, url as CFURL) }
                    .flatMap(DADiskCopyDescription) as? [String: Any]
                let fileSystem = description?[kDADiskDescriptionVolumeKindKey as String] as? String
                let total = values.volumeTotalCapacity.map(Int64.init).flatMap { $0 > 0 ? $0 : nil }
                let available = values.volumeAvailableCapacity.map(Int64.init).flatMap { $0 >= 0 ? $0 : nil }
                let capacity = Capacity(total: total, available: available)
                let isBoot = url.path == "/"
                let isAPFS = fileSystem?.lowercased() == "apfs"
                if isBoot {
                    bootCapacity = capacity
                    bootFields = [
                        Field("Total capacity", total.map(Format.storage)),
                        Field("Available space", available.map(Format.storage))
                    ]
                    if isAPFS { bootFields.append(Field("Allocation", "Shared APFS space")) }
                }
                var fields = [
                    Field("Mount point", url.path),
                    Field("File system", StorageInventory.fileSystemName(fileSystem)),
                    Field("Volume capacity", total.map(Format.storage)),
                    Field("Available on volume", available.map(Format.storage))
                ]
                if isAPFS { fields.append(Field("Allocation", "Shared APFS space")) }
                return HardwareGroup(id: url.path, title: values.volumeName ?? url.path, fields: fields,
                    capacity: StorageInventory.canMeterVolume(fileSystem, isStartup: isBoot) ? capacity : nil,
                    diagnostics: [Field("File system identifier", fileSystem)])
            } catch {
                if url.path == "/" { bootFields = [Field("Startup volume", .failed(error.localizedDescription))] }
                return volumeError(url, .failed(error.localizedDescription))
            }
        }
        return StorageInventory(groups: physical + [group("Mounted local volumes", [])] + volumes,
                                bootCapacity: bootCapacity, bootFields: bootFields)
    }

    private func volumeError(_ url: URL, _ reading: Reading) -> HardwareGroup {
        HardwareGroup(id: url.path, title: url.path, fields: [Field("Volume information", reading)])
    }

    private func physicalStorage(_ session: DASession?) -> [HardwareGroup] {
        let title = "Physical block devices"
        guard let session else { return [group(title, [Field("Disk Arbitration session", .failed("Session unavailable"))])] }
        var iterator: io_iterator_t = 0
        let mainPort: mach_port_t
        if #available(macOS 12, *) {
            mainPort = kIOMainPortDefault
        } else {
            mainPort = kIOMasterPortDefault
        }
        let status = IOServiceGetMatchingServices(mainPort, IOServiceMatching(kIOMediaClass), &iterator)
        guard status == KERN_SUCCESS else { return [group(title, [Field("Enumeration", .failed("IOKit status \(status)"))])] }
        defer { IOObjectRelease(iterator) }
        var devices: [HardwareGroup] = []
        while case let media = IOIteratorNext(iterator), media != 0 {
            defer { IOObjectRelease(media) }
            guard let disk = DADiskCreateFromIOMedia(nil, session, media),
                  let description = DADiskCopyDescription(disk) as? [String: Any],
                  description[kDADiskDescriptionMediaWholeKey as String] as? Bool == true,
                  let bsd = DADiskGetBSDName(disk) else { continue }
            var parent: io_registry_entry_t = 0
            guard IORegistryEntryGetParentEntry(media, kIOServicePlane, &parent) == KERN_SUCCESS else { continue }
            defer { IOObjectRelease(parent) }
            let deviceProtocol = description[kDADiskDescriptionDeviceProtocolKey as String] as? String
            guard isPhysicalBlockMedia(
                blockDriverParent: IOObjectConformsTo(parent, kIOBlockStorageDriverClass) != 0,
                deviceProtocol: deviceProtocol
            ) else { continue }
            let characteristics = IORegistryEntrySearchCFProperty(
                parent, kIOServicePlane, kIOPropertyDeviceCharacteristicsKey as CFString, nil,
                IOOptionBits(kIORegistryIterateRecursively | kIORegistryIterateParents)
            ) as? [String: Any]
            let medium = characteristics?[kIOPropertyMediumTypeKey] as? String
            let identifier = String(cString: bsd)
            let size = description[kDADiskDescriptionMediaSizeKey as String] as? Int64
            devices.append(HardwareGroup(id: identifier, title: description[kDADiskDescriptionDeviceModelKey as String] as? String ?? identifier, fields: [
                Field("BSD device", identifier),
                Field("Medium", medium),
                Field("Interface", deviceProtocol),
                Field("Location", StorageInventory.location(description[kDADiskDescriptionDeviceInternalKey as String] as? Bool)),
                Field("Device capacity", size.flatMap { $0 > 0 ? Format.storage($0) : nil })
            ]))
        }
        return [group(title, devices.isEmpty ? [Field("Recognized devices", .unavailable)] : [])]
            + devices.sorted { $0.id.localizedStandardCompare($1.id) == .orderedAscending }
    }
}

// APFS whole media can inherit the underlying drive's characteristics. Disk images can have a block driver.
func isPhysicalBlockMedia(blockDriverParent: Bool, deviceProtocol: String?) -> Bool {
    guard blockDriverParent, let deviceProtocol, !deviceProtocol.isEmpty else { return false }
    return deviceProtocol != kIOPropertyPhysicalInterconnectTypeVirtual
}


struct DisplayModeReading {
    let logical: String?
    let backing: String?
    let refreshRate: Double?

    func group(id: CGDirectDisplayID, index: Int, builtIn: Bool, main: Bool, screen: ScreenDetails?) -> HardwareGroup {
        HardwareGroup(id: String(id), title: screen?.name ?? (builtIn ? "Built-in display" : "Display \(index + 1)"), fields: [
            Field("Connection", builtIn ? "Built-in" : "External or virtual"),
            Field("Logical mode resolution", logical),
            Field("Backing resolution", backing),
            Field("Backing scale", screen.map { Format.decimal($0.scale) + "×" }, optional: true),
            Field("Reported mode refresh rate", refreshRate.flatMap { $0 > 0 ? Format.decimal($0) + " Hz" : nil }),
            Field("Main display", main ? "Yes" : "No"),
            Field("Extended dynamic range (EDR)", screen.map { $0.supportsEDR ? "Supported" : "Not supported" }, optional: true)
        ], diagnostics: [Field("Core Graphics display ID", String(id))])
    }
}

struct ScreenDetails: Sendable {
    let name: String
    let scale: Double
    let supportsEDR: Bool

    @MainActor
    static func capture() -> [CGDirectDisplayID: ScreenDetails] {
        var result: [CGDirectDisplayID: ScreenDetails] = [:]
        for screen in NSScreen.screens {
            guard let identifier = screen.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber else { continue }
            result[identifier.uint32Value] = ScreenDetails(name: screen.localizedName, scale: screen.backingScaleFactor,
                supportsEDR: screen.maximumPotentialExtendedDynamicRangeColorComponentValue > 1)
        }
        return result
    }
}

struct StorageInventory {
    let groups: [HardwareGroup]
    let bootCapacity: Capacity?
    let bootFields: [Field]

    static func fileSystemName(_ identifier: String?) -> String? {
        switch identifier?.lowercased() {
        case "apfs": "APFS"
        case "hfs": "Mac OS Extended (HFS+)"
        case "msdos": "MS-DOS (FAT)"
        case "exfat": "exFAT"
        case "ntfs": "NTFS"
        default: identifier
        }
    }

    static func location(_ internalDevice: Bool?) -> String? {
        internalDevice.map { $0 ? "Internal" : "External" }
    }

    static func canMeterVolume(_ identifier: String?, isStartup: Bool) -> Bool {
        guard let identifier = identifier?.lowercased() else { return false }
        if identifier == "apfs" { return isStartup }
        return ["hfs", "msdos", "exfat", "ntfs"].contains(identifier)
    }
}

enum BatteryValues {
    static func charge(current: Int?, maximum: Int?) -> String? {
        guard let current, let maximum, maximum > 0, (0...maximum).contains(current) else { return nil }
        return percent(current, of: maximum)
    }

    static func healthCapacity(nominal: Int?, design: Int?) -> String? {
        guard let nominal, let design, nominal > 0, design > 0 else { return nil }
        return percent(nominal, of: design)
    }

    static func remaining(minutes: Int?, onBattery: Bool, charging: Bool?) -> Reading {
        guard onBattery, charging == false else { return .notApplicable }
        guard let minutes, minutes >= 0 else { return .unavailable }
        return .value(Format.uptime(Double(minutes) * 60))
    }

    private static func percent(_ value: Int, of total: Int) -> String {
        Format.percent(Double(value) / Double(total))
    }
}
