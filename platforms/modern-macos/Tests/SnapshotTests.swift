import AppKit
import Foundation
import Metal
import XCTest
@testable import MacInfo

final class SnapshotTests: XCTestCase {
    @MainActor
    func testAboutMenuOpensNativePanel() async throws {
        for _ in 0..<20 {
            if NSApp.mainMenu?.items.contains(where: {
                $0.submenu?.items.contains(where: { $0.title == "About MacInfo" }) == true
            }) == true { break }
            try await Task.sleep(nanoseconds: 50_000_000)
        }
        let aboutMenu = NSApp.mainMenu?.items.compactMap(\.submenu).first {
            $0.items.contains { $0.title == "About MacInfo" }
        }
        guard let menu = aboutMenu, let index = menu.items.firstIndex(where: { $0.title == "About MacInfo" }) else {
            throw XCTSkip("No MacInfo application menu in this hosted test session")
        }
        let before = Set(NSApp.windows.filter(\.isVisible).map(ObjectIdentifier.init))
        menu.performActionForItem(at: index)
        for _ in 0..<20 {
            if let panel = NSApp.windows.first(where: { $0.isVisible && !before.contains(ObjectIdentifier($0)) }) {
                defer { panel.close() }
                XCTAssertFalse(panel.isMiniaturized)
                return
            }
            try await Task.sleep(nanoseconds: 50_000_000)
        }
        XCTFail("The real MacInfo About menu did not show a new window")
    }

    func testReadingStates() {
        XCTAssertEqual(Reading(nil), .unavailable)
        XCTAssertEqual(Reading(""), .unavailable)
        XCTAssertEqual(Reading("0"), .value("0"))
        XCTAssertEqual(Set([Reading.unavailable.text, Reading.notApplicable.text, Reading.failed("EIO").text]).count, 3)
    }

    func testFormatting() {
        XCTAssertEqual(Format.memory(1_073_741_824), UInt64(1_073_741_824).formatted(.byteCount(style: .memory)))
        XCTAssertNotEqual(Format.uptime(90_061), Format.uptime(61))
        XCTAssertNotEqual(Format.uptime(0), "Unavailable")
    }

    func testBigSurFormattersPreserveMeaning() {
        let english = Locale(identifier: "en_US")
        let french = Locale(identifier: "fr_FR")
        XCTAssertEqual(LegacyFormat.number(0.874, style: .percent, fractionDigits: 0, locale: english), "87%")
        XCTAssertEqual(LegacyFormat.number(2.3754, style: .decimal, fractionDigits: 3, locale: french), "2,375")
        let bytes: Int64 = 1_073_741_824
        XCTAssertEqual(LegacyFormat.bytes(bytes, style: .memory),
                       ByteCountFormatter.string(fromByteCount: bytes, countStyle: .memory))
        XCTAssertEqual(LegacyFormat.bytes(bytes, style: .file),
                       ByteCountFormatter.string(fromByteCount: bytes, countStyle: .file))
    }

    func testSysctlFailure() {
        XCTAssertThrowsError(try readSysctl("macinfo.nonexistent.test.key")) { error in
            XCTAssertEqual(error as? SysctlError, .system(ENOENT))
        }
    }

    func testFormFactorsAndMultipleDevices() {
        let desktop = FixtureProvider(model: "Mac Studio", hasBattery: false).collect()
        let notebook = FixtureProvider(model: "MacBook Pro", hasBattery: true).collect()
        XCTAssertFalse(desktop.categories.contains(.power))
        XCTAssertTrue(notebook.categories.contains(.power))
        XCTAssertFalse(desktop.report.contains("Battery charge"))
        XCTAssertTrue(notebook.report.contains("Battery charge"))
        for category in [InspectorCategory.graphics, .displays, .storage] {
            XCTAssertEqual(desktop.sections[category]?.map(\.id), ["first", "second"])
            XCTAssertTrue(desktop.report.contains("Second \(category.rawValue)"))
        }
        XCTAssertTrue(desktop.report.contains("Mac Studio"))
        XCTAssertTrue(notebook.report.contains("MacBook Pro"))
    }

    func testPhysicalStorageClassification() {
        XCTAssertTrue(isPhysicalBlockMedia(blockDriverParent: true, deviceProtocol: "Apple Fabric"))
        XCTAssertFalse(isPhysicalBlockMedia(blockDriverParent: false, deviceProtocol: "Apple Fabric"))
        XCTAssertFalse(isPhysicalBlockMedia(blockDriverParent: true, deviceProtocol: "Virtual Interface"))
        XCTAssertFalse(isPhysicalBlockMedia(blockDriverParent: true, deviceProtocol: nil))
    }

    func testModelFamilies() {
        XCTAssertEqual(ModelFamilies.family(for: "Mac17,9"), "MacBook Pro")
        XCTAssertEqual(ModelFamilies.family(for: "Mac16,11"), "Mac mini")
        XCTAssertEqual(ModelFamilies.family(for: "Mac16,9"), "Mac Studio")
        XCTAssertEqual(ModelFamilies.family(for: "iMac20,1"), "iMac")
        XCTAssertNil(ModelFamilies.family(for: "Mac999,9"))
    }

    func testHardwareAndProcessArchitecture() {
        let native = ExecutionArchitecture(process: "ARM64", armAvailable: 1, translated: 0)
        XCTAssertEqual(native.hardware, "ARM64")
        XCTAssertEqual(native.translation, .value("No"))
        let rosetta = ExecutionArchitecture(process: "x86-64", armAvailable: nil, translated: 1)
        XCTAssertEqual(rosetta.hardware, "ARM64")
        XCTAssertEqual(rosetta.process, "x86-64")
        XCTAssertEqual(rosetta.translation, .value("Yes"))
        let intel = ExecutionArchitecture(process: "x86-64", armAvailable: nil, translated: nil)
        XCTAssertEqual(intel.hardware, "x86-64")
        XCTAssertEqual(intel.translation, .notApplicable)
    }

    func testGraphicsMemoryAcrossArchitectures() {
        XCTAssertEqual(GraphicsMemory(shared: true, appleSilicon: true).label, "Unified Memory")
        XCTAssertEqual(GraphicsMemory(shared: true, appleSilicon: false).label, "Shared system memory")
        XCTAssertEqual(GraphicsMemory(shared: false, appleSilicon: false).label, "Dedicated")
    }

    func testDisplayModeScaleAndVirtualName() {
        let retina = DisplayModeReading(logical: "1512 × 982", backing: "3024 × 1964", refreshRate: 0)
            .group(id: 1, index: 0, builtIn: true, main: true,
                   screen: ScreenDetails(name: "Built-in Retina Display", scale: 2, supportsEDR: true))
        let virtual = DisplayModeReading(logical: "1920 × 1080", backing: "1920 × 1080", refreshRate: 60)
            .group(id: 2, index: 1, builtIn: false, main: false,
                   screen: ScreenDetails(name: "Virtual Display", scale: 1, supportsEDR: false))
        XCTAssertEqual(retina.fields.first { $0.id == "Backing scale" }?.reading, .value("2×"))
        XCTAssertEqual(retina.fields.first { $0.id == "Reported mode refresh rate" }?.reading, .unavailable)
        XCTAssertEqual(virtual.title, "Virtual Display")
        XCTAssertEqual(virtual.fields.first?.reading, .value("External or virtual"))
        XCTAssertNotEqual(retina.id, virtual.id)
    }

    func testCapacityAndSharedAPFSSpace() throws {
        let capacity = try XCTUnwrap(Capacity(total: 100, available: 30))
        XCTAssertEqual(capacity.usedFraction, 0.7)
        XCTAssertNil(Capacity(total: 100, available: 101))
        XCTAssertNil(Capacity(total: 0, available: 0))
        XCTAssertEqual(Capacity(total: 100, available: 0)?.usedFraction, 1)
        XCTAssertTrue(StorageInventory.canMeterVolume("apfs", isStartup: true))
        XCTAssertFalse(StorageInventory.canMeterVolume("apfs", isStartup: false))
        XCTAssertTrue(StorageInventory.canMeterVolume("exfat", isStartup: false))
        XCTAssertFalse(StorageInventory.canMeterVolume(nil, isStartup: false))
        XCTAssertEqual(StorageInventory.location(true), "Internal")
        XCTAssertEqual(StorageInventory.location(false), "External")
        XCTAssertNil(StorageInventory.location(nil))
    }

    func testBatteryReadingsAndInventoryFailure() {
        XCTAssertNotNil(BatteryValues.charge(current: 0, maximum: 100))
        XCTAssertNil(BatteryValues.charge(current: 5, maximum: 0))
        XCTAssertNil(BatteryValues.healthCapacity(nominal: 500, design: nil))
        XCTAssertEqual(BatteryValues.remaining(minutes: -1, onBattery: true, charging: false), .unavailable)
        XCTAssertEqual(BatteryValues.remaining(minutes: 33, onBattery: false, charging: false), .notApplicable)
        let failed = Snapshot(sections: [.power: [group("Inventory", [Field("Detection", .failed("IOPS test failure"))])]])
        XCTAssertTrue(failed.categories.contains(.power))
        XCTAssertFalse(Snapshot(sections: [:]).categories.contains(.power))
        XCTAssertFalse(failed.report.contains("IOPS test failure"))
        XCTAssertTrue(failed.report(diagnostic: true).contains("IOPS test failure"))
    }

    func testVisibilityAndReportModes() {
        let fields = [Field("Dedicated VRAM", .notApplicable), Field("Optional detail", .unavailable, optional: true),
                      Field("Required detail", .unavailable), Field("Device status", .failed("EIO-123"))]
        let group = HardwareGroup(id: "gpu", title: "Test GPU", fields: fields, diagnostics: [Field("Registry ID", "123")])
        let snapshot = Snapshot(sections: [.graphics: [group]])
        XCTAssertEqual(fields.filter(\.isVisible).map(\.id), ["Required detail", "Device status"])
        XCTAssertTrue(snapshot.report.contains("Required detail: Unavailable"))
        XCTAssertTrue(snapshot.report.contains("Couldn’t read this value"))
        for hidden in ["Dedicated VRAM", "Optional detail", "EIO-123", "Registry ID"] {
            XCTAssertFalse(snapshot.report.contains(hidden))
            XCTAssertTrue(snapshot.report(diagnostic: true).contains(hidden))
        }
        let unknown = ModelFamilies.identity(for: "Mac999,9")
        XCTAssertEqual(unknown.title, "Mac999,9")
        XCTAssertNil(unknown.subtitle)
        XCTAssertEqual(ModelFamilies.identity(for: "Mac17,9").subtitle, "14-inch, 2026")
    }

    func testMetalFamiliesRespectRuntimeAvailability() {
        var queried: [MTLGPUFamily] = []
        let metal3 = GraphicsFamilies.metal3 { family in
            queried.append(family)
            return true
        }
        let metal4 = GraphicsFamilies.metal4 { family in
            queried.append(family)
            return false
        }

        var expected: [MTLGPUFamily] = []
        if #available(macOS 13, *) {
            expected.append(.metal3)
            XCTAssertEqual(metal3, .value("Yes"))
        } else {
            XCTAssertEqual(metal3, .unavailable)
        }
        if #available(macOS 26, *) {
            expected.append(.metal4)
            XCTAssertEqual(metal4, .value("No"))
        } else {
            XCTAssertEqual(metal4, .unavailable)
        }
        XCTAssertEqual(queried, expected)
    }

    func testMissingSymbolsFallBackOrKeepTextOnly() {
        let installed: Set<String> = ["desktopcomputer", "cpu"]
        XCTAssertEqual(SymbolFallback.resolve("cpu", fallback: "desktopcomputer", isAvailable: installed.contains), "cpu")
        XCTAssertEqual(SymbolFallback.resolve("macstudio", fallback: "desktopcomputer", isAvailable: installed.contains), "desktopcomputer")
        XCTAssertNil(SymbolFallback.resolve("new-symbol", fallback: "new-fallback", isAvailable: installed.contains))
        XCTAssertNil(SymbolFallback.resolve("new-symbol", isAvailable: installed.contains))
    }

    func testLiveSnapshot() async {
        let snapshot = await SystemProvider().collect()
        let fields = snapshot.sections[.overview]?.first?.fields ?? []
        XCTAssertEqual(fields.first { $0.id == "Memory" }?.reading,
                       .value(Format.memory(ProcessInfo.processInfo.physicalMemory)))
        XCTAssertFalse(snapshot.report.isEmpty)
        let processor = snapshot.sections[.processor]?.first?.fields ?? []
        #if arch(arm64)
        let expectedProcessArchitecture = "ARM64"
        #elseif arch(x86_64)
        let expectedProcessArchitecture = "x86-64"
        #endif
        XCTAssertEqual(processor.first { $0.id == "Process architecture" }?.reading,
                       .value(expectedProcessArchitecture))
        XCTAssertTrue(snapshot.report(diagnostic: true).contains("Process architecture: " + expectedProcessArchitecture))
    }
}

private struct FixtureProvider: SnapshotProvider {
    let model: String
    let hasBattery: Bool

    func collect() -> Snapshot {
        var sections: [InspectorCategory: [HardwareGroup]] = [
            .overview: [group("Machine", [Field("Family", model)])],
            .power: hasBattery ? [group("Battery", [Field("Battery charge", "75%")])] : []
        ]
        for category in [InspectorCategory.graphics, .displays, .storage] {
            sections[category] = [
                HardwareGroup(id: "first", title: "First \(category.rawValue)", fields: [Field("Value", .unavailable)]),
                HardwareGroup(id: "second", title: "Second \(category.rawValue)", fields: [Field("Value", .failed("Fixture"))])
            ]
        }
        return Snapshot(sections: sections)
    }
}
