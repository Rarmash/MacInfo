import AppKit
import SwiftUI
import OSLog
import QuartzCore

@main
struct MacInfoApp: App {
    @State private var inspector = Inspector(provider: SystemProvider())

    var body: some Scene {
        Window("MacInfo", id: "macinfo") {
            InspectorView(inspector: inspector)
                .frame(minWidth: 530, minHeight: 360)
                .task { inspector.loadIfNeeded() }
        }
        .defaultSize(width: 780, height: 640)
        .commands {
            SidebarCommands()
            CommandGroup(replacing: .appInfo) {
                Button("About MacInfo", action: showAbout)
            }
            CommandMenu("System Information") {
                Button("Refresh", systemImage: "arrow.clockwise") { inspector.refresh() }
                    .keyboardShortcut("r")
                    .disabled(inspector.refreshing)
                Button("Copy System Summary", systemImage: "doc.on.doc") { inspector.copySummary() }
                    .keyboardShortcut("c", modifiers: [.command, .shift])
                    .disabled(inspector.snapshot == nil)
                Button("Copy Diagnostic Summary") { inspector.copySummary(diagnostic: true) }
                    .disabled(inspector.snapshot == nil)
            }
        }
    }

    private func showAbout() {
        let credits = NSMutableAttributedString(string: "Local hardware and system information\n\n")
        let repository = "MacInfo on GitHub"
        credits.append(NSAttributedString(string: repository, attributes: [
            .link: URL(string: "https://github.com/Rarmash/MacInfo") as Any
        ]))
        NSApp.orderFrontStandardAboutPanel(options: [.credits: credits])
    }

}

@MainActor
@Observable
final class Inspector {
    private static let log = Logger(subsystem: "org.macinfo.MacInfo", category: "Snapshot")
    private let provider: any SnapshotProvider
    private(set) var snapshot: Snapshot?
    private(set) var refreshing = false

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
    let inspector: Inspector
    @State private var selection: InspectorCategory? = .overview

    var body: some View {
        NavigationSplitView {
            List(inspector.snapshot?.categories ?? InspectorCategory.allCases.filter { $0 != .power }, selection: $selection) { category in
                Label(category.rawValue, systemImage: category.symbol).tag(category)
            }
            .listStyle(.sidebar)
            .navigationSplitViewColumnWidth(min: 155, ideal: 190)
        } detail: {
            let category = selection ?? .overview
            Group {
                if let snapshot = inspector.snapshot {
                    Form {
                        if category == .overview {
                            modelHeader(snapshot.model)
                                .listRowBackground(Color.clear)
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
                                    Text(group.title)
                                        .fixedSize(horizontal: false, vertical: true)
                                }
                            } else if group.fields.isEmpty {
                                Text(group.title)
                                    .font(.headline)
                                    .accessibilityAddTraits(.isHeader)
                            }
                        }
                    }
                    .formStyle(.grouped)
                } else {
                    ProgressView("Reading system information…")
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                }
            }
            .navigationTitle(category.rawValue)
            .toolbar {
                Button("Refresh", systemImage: "arrow.clockwise") { inspector.refresh() }
                    .disabled(inspector.refreshing)
                    .help("Refresh system information")
                Button("Copy System Summary", systemImage: "doc.on.doc") { inspector.copySummary() }
                    .disabled(inspector.snapshot == nil)
                    .help("Copy system summary")
            }
        }
        .onChange(of: inspector.snapshot?.categories) { _, categories in
            if let selection, categories?.contains(selection) == false { self.selection = .overview }
        }
    }

    private func modelHeader(_ model: ModelIdentity) -> some View {
        HStack(spacing: 20) {
            Image(systemName: model.symbol)
                .font(.system(size: 44))
                .symbolRenderingMode(.hierarchical)
                .foregroundStyle(.secondary)
                .accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 4) {
                Text(model.title)
                    .font(.largeTitle.bold())
                    .fixedSize(horizontal: false, vertical: true)
                if let subtitle = model.subtitle {
                    Text(subtitle).foregroundStyle(.secondary)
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
        .accessibilityValue(Text(capacity.usedFraction.formatted(.percent.precision(.fractionLength(0)))))
    }

    private func readingRow(_ field: Field, category: InspectorCategory) -> some View {
        LabeledContent {
            Text(field.reading.displayText)
                .textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)
                .multilineTextAlignment(.trailing)
                .layoutPriority(1)
        } label: {
            Text(field.id).fixedSize(horizontal: false, vertical: true)
        }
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
}
