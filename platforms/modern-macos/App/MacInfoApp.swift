import AppKit
import SwiftUI
import OSLog
import QuartzCore

@main
enum MacInfoEntryPoint {
    @MainActor
    static func main() {
        if #available(macOS 13, *) {
            MacInfoApp.main()
        } else {
            LegacyMacInfoApp.main()
        }
    }
}

@available(macOS 13, *)
struct MacInfoApp: App {
    @StateObject private var inspector = Inspector(provider: SystemProvider())

    var body: some Scene {
        Window("MacInfo", id: "macinfo") { InspectorWindowContent(inspector: inspector) }
            .defaultSize(width: 780, height: 640)
            .commands { InspectorCommands(inspector: inspector) }
    }
}

private struct LegacyMacInfoApp: App {
    @StateObject private var inspector = Inspector(provider: SystemProvider())

    var body: some Scene {
        WindowGroup("MacInfo") {
            InspectorWindowContent(inspector: inspector)
                .frame(idealWidth: 780, idealHeight: 640)
        }
        .commands { InspectorCommands(inspector: inspector) }
    }
}

private struct InspectorWindowContent: View {
    let inspector: Inspector

    var body: some View {
        InspectorView(inspector: inspector)
            .frame(minWidth: 530, minHeight: 360)
            .onAppear { inspector.loadIfNeeded() }
    }
}

private struct InspectorCommands: Commands {
    @ObservedObject var inspector: Inspector

    var body: some Commands {
        SidebarCommands()
        CommandGroup(replacing: .appInfo) {
            Button("About MacInfo", action: showAbout)
        }
        CommandMenu("System Information") {
            Button("Refresh") { inspector.refresh() }
                .keyboardShortcut("r")
                .disabled(inspector.refreshing)
            Button("Copy System Summary") { inspector.copySummary() }
                .keyboardShortcut("c", modifiers: [.command, .shift])
                .disabled(inspector.snapshot == nil)
            Button("Copy Diagnostic Summary") { inspector.copySummary(diagnostic: true) }
                .disabled(inspector.snapshot == nil)
        }
    }

    private func showAbout() {
        let credits = NSMutableAttributedString(string: "Local hardware and system information\nMIT License · Copyright © 2026 Rarmash\n\n")
        let repository = "MacInfo on GitHub"
        credits.append(NSAttributedString(string: repository, attributes: [
            .link: URL(string: "https://github.com/Rarmash/MacInfo") as Any
        ]))
        NSApp.orderFrontStandardAboutPanel(options: [.credits: credits])
    }
}

@MainActor
final class Inspector: ObservableObject {
    private static let log = Logger(subsystem: "org.macinfo.MacInfo", category: "Snapshot")
    private let provider: any SnapshotProvider
    @Published private(set) var snapshot: Snapshot?
    @Published private(set) var refreshing = false

    init(provider: any SnapshotProvider) { self.provider = provider }

    func loadIfNeeded() {
        if snapshot == nil { refresh() }
    }

    func refresh() {
        guard !refreshing else { return }
        refreshing = true
        let provider = provider
        Task {
            let start = CACurrentMediaTime()
            let result = await Task.detached(priority: .userInitiated) { await provider.collect() }.value
            snapshot = result
            let elapsed = Int((CACurrentMediaTime() - start) * 1_000)
            Self.log.info("Snapshot collected in \(elapsed, privacy: .public) ms")
            for groups in result.sections.values {
                for field in groups.flatMap({ $0.fields + $0.diagnostics }) {
                    if case .failed(let reason) = field.reading {
                        Self.log.error("Reading \(field.id, privacy: .public) failed: \(reason, privacy: .private)")
                    }
                }
            }
            refreshing = false
        }
    }

    func copySummary(diagnostic: Bool = false) {
        if let snapshot { copy(snapshot.report(diagnostic: diagnostic)) }
    }
}

private func copy(_ text: String) {
    NSPasteboard.general.clearContents()
    NSPasteboard.general.setString(text, forType: .string)
}

struct InspectorView: View {
    @ObservedObject var inspector: Inspector
    @State private var selection: InspectorCategory? = .overview

    var body: some View {
        navigation.onReceive(inspector.$snapshot) { snapshot in
            if let selection, snapshot?.categories.contains(selection) == false { self.selection = .overview }
        }
    }

    @ViewBuilder
    private var navigation: some View {
        if #available(macOS 13, *) {
            splitNavigation
        } else {
            legacyNavigation
        }
    }

    @available(macOS 13, *)
    private var splitNavigation: some View {
        NavigationSplitView {
            sidebar.navigationSplitViewColumnWidth(min: 155, ideal: 190)
        } detail: {
            detail
        }
    }

    private var legacyNavigation: some View {
        NavigationView {
            sidebar.frame(minWidth: 155, idealWidth: 190)
            detail
        }
    }

    private var sidebar: some View {
        List(inspector.snapshot?.categories ?? InspectorCategory.allCases.filter { $0 != .power }, selection: $selection) { category in
            inspectorLabel(category.rawValue, symbol: category.symbol).tag(category)
        }
        .listStyle(.sidebar)
    }

    private var detail: some View {
        let category = selection ?? .overview
        return detailContent(category)
            .navigationTitle(category.rawValue)
            .toolbar {
                Button { inspector.refresh() } label: { inspectorLabel("Refresh", symbol: "arrow.clockwise") }
                    .disabled(inspector.refreshing)
                    .help("Refresh system information")
                Button { inspector.copySummary() } label: { inspectorLabel("Copy System Summary", symbol: "doc.on.doc") }
                    .disabled(inspector.snapshot == nil)
                    .help("Copy system summary")
            }
    }

    @ViewBuilder
    private func detailContent(_ category: InspectorCategory) -> some View {
        if let snapshot = inspector.snapshot {
            if #available(macOS 13, *) {
                Form { sections(snapshot, category: category) }.formStyle(.grouped)
            } else {
                List { sections(snapshot, category: category) }.listStyle(.inset)
            }
        } else {
            ProgressView("Reading system information…")
                .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
    }

    @ViewBuilder
    private func sections(_ snapshot: Snapshot, category: InspectorCategory) -> some View {
        if category == .overview {
            modelHeader(snapshot.model).listRowBackground(Color.clear)
        }
        ForEach(snapshot.sections[category] ?? []) { group in
            let fields = group.fields.filter {
                $0.isVisible && !(category == .overview && ["Model", "Startup storage capacity"].contains($0.id))
            }
            if !fields.isEmpty || group.capacity != nil {
                Section {
                    if let capacity = group.capacity { storageMeter(capacity) }
                    ForEach(fields) { field in readingRow(field, category: category) }
                } header: {
                    Text(group.title).fixedSize(horizontal: false, vertical: true)
                }
            } else if group.fields.isEmpty {
                Text(group.title).font(.headline).accessibilityAddTraits(.isHeader)
            }
        }
    }

    @ViewBuilder
    private func inspectorLabel(_ title: String, symbol: String) -> some View {
        if let name = SymbolFallback.resolve(symbol, isAvailable: isSymbolAvailable) {
            Label(title, systemImage: name)
        } else {
            Text(title)
        }
    }

    private func isSymbolAvailable(_ symbol: String) -> Bool {
        NSImage(systemSymbolName: symbol, accessibilityDescription: nil) != nil
    }

    private func modelHeader(_ model: ModelIdentity) -> some View {
        HStack(spacing: 20) {
            if let name = SymbolFallback.resolve(model.symbol, fallback: "desktopcomputer", isAvailable: isSymbolAvailable) {
                secondaryStyle(modelSymbol(name))
                    .accessibilityHidden(true)
            }
            VStack(alignment: .leading, spacing: 4) {
                Text(model.title)
                    .font(.largeTitle.bold())
                    .fixedSize(horizontal: false, vertical: true)
                if let subtitle = model.subtitle {
                    secondaryStyle(Text(subtitle))
                }
            }
        }
        .padding(.horizontal, 12)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(.isHeader)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.vertical, 13)
    }

    private func storageMeter(_ capacity: Capacity) -> some View {
        ProgressView(value: capacity.usedFraction) {
            Text("Storage in use")
        }
        .accessibilityValue(Text(Format.percent(capacity.usedFraction)))
    }

    private func readingRow(_ field: Field, category: InspectorCategory) -> some View {
        readingContent(field)
            .contextMenu {
                if case .value(let value) = field.reading {
                    Button("Copy Value") { copy(value) }
                }
            }
            .accessibilityAction(named: Text("Copy Value")) {
                if case .value(let value) = field.reading { copy(value) }
            }
            .help(category == .graphics && field.id == "Recommended allocation budget"
                  ? "Metal’s estimated allocation budget for this GPU." : "")
    }

    @ViewBuilder
    private func readingContent(_ field: Field) -> some View {
        if #available(macOS 13, *) {
            labeledReading(field)
        } else {
            legacyReading(field)
        }
    }

    @available(macOS 13, *)
    private func labeledReading(_ field: Field) -> some View {
        LabeledContent {
            readingValue(field)
        } label: {
            readingLabel(field)
        }
    }

    private func legacyReading(_ field: Field) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 12) {
            readingLabel(field)
            Spacer(minLength: 0)
            secondaryStyle(readingValue(field))
        }
    }

    private func readingLabel(_ field: Field) -> some View {
        Text(field.id).fixedSize(horizontal: false, vertical: true)
    }

    private func readingValue(_ field: Field) -> some View {
        readingText(field.reading.displayText)
            .fixedSize(horizontal: false, vertical: true)
            .multilineTextAlignment(.trailing)
            .layoutPriority(1)
    }

    @ViewBuilder
    private func readingText(_ value: String) -> some View {
        if #available(macOS 12, *) {
            Text(value).textSelection(.enabled)
        } else {
            Text(value)
        }
    }

    @ViewBuilder
    private func modelSymbol(_ symbol: String) -> some View {
        if #available(macOS 12, *) {
            Image(systemName: symbol).symbolRenderingMode(.hierarchical).font(.system(size: 44))
        } else {
            Image(systemName: symbol).font(.system(size: 44))
        }
    }

    @ViewBuilder
    private func secondaryStyle<Content: View>(_ content: Content) -> some View {
        if #available(macOS 12, *) {
            content.foregroundStyle(.secondary)
        } else {
            content.foregroundColor(.secondary)
        }
    }
}

enum SymbolFallback {
    static func resolve(_ preferred: String, fallback: String? = nil, isAvailable: (String) -> Bool) -> String? {
        if isAvailable(preferred) { return preferred }
        guard let fallback, isAvailable(fallback) else { return nil }
        return fallback
    }
}
