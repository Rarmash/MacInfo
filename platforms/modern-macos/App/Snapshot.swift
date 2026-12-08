import Foundation

enum Reading: Equatable, Sendable {
    case value(String)
    case unavailable
    case notApplicable
    case failed(String)

    var text: String {
        switch self {
        case .value(let value): value
        case .unavailable: "Unavailable"
        case .notApplicable: "Not applicable"
        case .failed(let reason): "Error — " + reason
        }
    }

    var displayText: String {
        if case .failed = self { return "Couldn’t read this value" }
        return text
    }

    init(_ value: String?) {
        self = value.flatMap { $0.isEmpty ? nil : $0 }.map(Self.value) ?? .unavailable
    }
}

struct Field: Identifiable, Sendable {
    let id: String
    let reading: Reading
    let optional: Bool

    init(_ label: String, _ reading: Reading, optional: Bool = false) {
        id = label
        self.reading = reading
        self.optional = optional
    }

    init(_ label: String, _ value: String?, optional: Bool = false) {
        self.init(label, Reading(value), optional: optional)
    }

    var isVisible: Bool {
        switch reading {
        case .notApplicable: false
        case .unavailable: !optional
        case .value, .failed: true
        }
    }
}

struct Capacity: Equatable, Sendable {
    let total: Int64
    let available: Int64

    init?(total: Int64?, available: Int64?) {
        guard let total, let available, total > 0, (0...total).contains(available) else { return nil }
        self.total = total
        self.available = available
    }

    var usedFraction: Double { Double(total - available) / Double(total) }
}

struct HardwareGroup: Identifiable, Sendable {
    let id: String
    let title: String
    let fields: [Field]
    var capacity: Capacity? = nil
    var diagnostics: [Field] = []
}

struct ModelIdentity: Sendable {
    let title: String
    let subtitle: String?
    let symbol: String
}

enum InspectorCategory: String, CaseIterable, Identifiable, Sendable {
    case overview = "Overview", processor = "Processor", memory = "Memory"
    case graphics = "Graphics", storage = "Storage", displays = "Displays"
    case power = "Power"

    var id: Self { self }

    var symbol: String {
        switch self {
        case .overview: "desktopcomputer"
        case .processor: "cpu"
        case .memory: "memorychip"
        case .graphics: "square.3.layers.3d"
        case .storage: "internaldrive"
        case .displays: "display"
        case .power: "battery.100"
        }
    }
}

struct Snapshot: Sendable {
    let sections: [InspectorCategory: [HardwareGroup]]
    var model = ModelFamilies.identity(for: nil)

    var showsPower: Bool { !(sections[.power] ?? []).isEmpty }

    var categories: [InspectorCategory] {
        InspectorCategory.allCases.filter { $0 != .power || showsPower }
    }

    var report: String { report(diagnostic: false) }

    func report(diagnostic: Bool) -> String {
        let categories = diagnostic ? InspectorCategory.allCases : self.categories
        let header = diagnostic ? "MacInfo Diagnostic Summary" : "MacInfo System Summary"
        let content = categories.map { category in
            let groups = (sections[category] ?? []).compactMap { group -> String? in
                let fields = diagnostic ? group.fields + group.diagnostics : group.fields.filter(\.isVisible)
                guard !fields.isEmpty else { return nil }
                let lines = fields.map { "\($0.id): \(diagnostic ? $0.reading.text : $0.reading.displayText)" }
                return ([group.title] + lines).joined(separator: "\n")
            }
            return ([category.rawValue] + groups).joined(separator: "\n")
        }
        let release = Bundle.main.infoDictionary
        let version = release?["CFBundleShortVersionString"] as? String ?? "Unavailable"
        let build = release?["CFBundleVersion"] as? String ?? "Unavailable"
        return (["\(header) — \(version) (\(build))"] + content).joined(separator: "\n\n")
    }

}

protocol SnapshotProvider: Sendable {
    func collect() async -> Snapshot
}

enum Format {
    static func memory(_ bytes: UInt64) -> String {
        if #available(macOS 12, *) { return bytes.formatted(.byteCount(style: .memory)) }
        return LegacyFormat.bytes(Int64(clamping: bytes), style: .memory)
    }

    static func storage(_ bytes: Int64) -> String {
        if #available(macOS 12, *) { return bytes.formatted(.byteCount(style: .file)) }
        return LegacyFormat.bytes(bytes, style: .file)
    }

    static func decimal(_ value: Double) -> String {
        if #available(macOS 12, *) { return value.formatted() }
        return LegacyFormat.number(value, style: .decimal, fractionDigits: 3)
    }

    static func clock(_ gigahertz: Double) -> String {
        if #available(macOS 12, *) {
            return gigahertz.formatted(.number.precision(.fractionLength(0...3)))
        }
        return LegacyFormat.number(gigahertz, style: .decimal, fractionDigits: 3)
    }

    static func percent(_ fraction: Double) -> String {
        if #available(macOS 12, *) { return fraction.formatted(.percent.precision(.fractionLength(0))) }
        return LegacyFormat.number(fraction, style: .percent, fractionDigits: 0)
    }

    static func uptime(_ seconds: TimeInterval) -> String {
        let formatter = DateComponentsFormatter()
        formatter.allowedUnits = [.day, .hour, .minute, .second]
        formatter.unitsStyle = .abbreviated
        return formatter.string(from: seconds) ?? "Unavailable"
    }
}

enum LegacyFormat {
    static func bytes(_ value: Int64, style: ByteCountFormatter.CountStyle) -> String {
        ByteCountFormatter.string(fromByteCount: value, countStyle: style)
    }

    static func number(_ value: Double, style: NumberFormatter.Style, fractionDigits: Int,
                       locale: Locale = .current) -> String {
        let formatter = NumberFormatter()
        formatter.locale = locale
        formatter.numberStyle = style
        formatter.minimumFractionDigits = 0
        formatter.maximumFractionDigits = fractionDigits
        return formatter.string(from: NSNumber(value: value)) ?? "Unavailable"
    }
}
