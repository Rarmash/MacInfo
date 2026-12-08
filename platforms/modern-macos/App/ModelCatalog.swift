// Source references and coverage are recorded in docs/specification/model-families.md.
enum ModelFamilies {
    private static let identifiers: [String: (family: String, introduction: String?)] = [
        "Mac17,6": ("MacBook Pro", "16-inch, 2026"),
        "Mac17,8": ("MacBook Pro", "16-inch, 2026"),
        "Mac17,7": ("MacBook Pro", "14-inch, 2026"),
        "Mac17,9": ("MacBook Pro", "14-inch, 2026"),
        "Mac18,5": ("Mac mini", nil),
        "Mac17,16": ("Mac mini", nil),
        "Mac16,10": ("Mac mini", "2024"),
        "Mac16,11": ("Mac mini", "2024"),
        "Mac14,3": ("Mac mini", "2023"),
        "Mac14,12": ("Mac mini", "2023"),
        "Mac16,9": ("Mac Studio", "2025"),
        "Mac15,14": ("Mac Studio", "2025"),
        "Mac14,13": ("Mac Studio", "2023")
    ]

    static func identity(for identifier: String?) -> ModelIdentity {
        let family = family(for: identifier)
        let symbol = switch family {
        case "MacBook", "MacBook Pro", "MacBook Air": "laptopcomputer"
        case "Mac mini": "macmini"
        case "Mac Studio": "macstudio"
        case "Mac Pro": "macpro.gen3"
        case "iMac", "iMac Pro": "desktopcomputer"
        case "Xserve": "server.rack"
        default: "desktopcomputer"
        }
        let subtitle = identifier.flatMap { identifiers[$0]?.introduction }
        return ModelIdentity(title: family ?? identifier ?? "Mac", subtitle: subtitle, symbol: symbol)
    }

    static func family(for identifier: String?) -> String? {
        guard let identifier else { return nil }
        if let record = identifiers[identifier] { return record.family }
        let prefixes = ["MacBookPro": "MacBook Pro", "MacBookAir": "MacBook Air", "MacBook": "MacBook",
                        "Macmini": "Mac mini", "MacPro": "Mac Pro", "iMacPro": "iMac Pro", "iMac": "iMac",
                        "VirtualMac": "Virtual Mac", "Xserve": "Xserve"]
        return prefixes.first { prefix, _ in
            identifier.hasPrefix(prefix) && identifier.dropFirst(prefix.count).first?.isNumber == true
        }?.value
    }
}
