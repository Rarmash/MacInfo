#import "Inspector.h"

@interface MIInspector ()
@property(nonatomic, strong) id<MIProvider> provider;
@property(nonatomic, strong) NSWindow *window;
@property(nonatomic, strong) NSTableView *sidebar;
@property(nonatomic, strong) NSTableView *details;
@property(nonatomic, copy) NSDictionary *snapshot;
@property(nonatomic, copy) NSArray<NSString *> *categories;
@property(nonatomic, copy) NSArray<MIReading *> *visible;
@end

@implementation MIInspector
- (instancetype)initWithProvider:(id<MIProvider>)provider {
    if ((self = [super init])) _provider = provider;
    return self;
}

- (NSMenuItem *)item:(NSString *)title action:(SEL)action key:(NSString *)key {
    NSMenuItem *item = [[NSMenuItem alloc] initWithTitle:title action:action keyEquivalent:key];
    item.target = self;
    return item;
}

- (void)installMenus {
    NSMenu *bar = [NSMenu new];
    NSMenuItem *app = [NSMenuItem new];
    [bar addItem:app];
    app.submenu = [[NSMenu alloc] initWithTitle:@"MacInfo"];
    [app.submenu addItem:[self item:@"About MacInfo" action:@selector(showAbout:) key:@""]];
    [app.submenu addItem:NSMenuItem.separatorItem];
    NSMenuItem *quit = [self item:@"Quit MacInfo" action:@selector(terminate:) key:@"q"];
    quit.target = NSApp;
    [app.submenu addItem:quit];
    NSMenuItem *edit = [NSMenuItem new];
    [bar addItem:edit];
    edit.submenu = [[NSMenu alloc] initWithTitle:@"Edit"];
    [edit.submenu addItem:[self item:@"Copy Value" action:@selector(copyValue:) key:@"c"]];
    NSMenuItem *summary = [self item:@"Copy System Summary" action:@selector(copySummary:) key:@"c"];
    summary.keyEquivalentModifierMask = NSEventModifierFlagCommand | NSEventModifierFlagShift;
    [edit.submenu addItem:summary];
    [edit.submenu addItem:[self item:@"Copy Diagnostic Summary" action:@selector(copyDiagnostic:) key:@""]];
    NSMenuItem *view = [NSMenuItem new];
    [bar addItem:view];
    view.submenu = [[NSMenu alloc] initWithTitle:@"View"];
    [view.submenu addItem:[self item:@"Refresh" action:@selector(refresh:) key:@"r"]];
    NSApp.mainMenu = bar;
}

- (NSScrollView *)scrollFor:(NSTableView *)table {
    NSScrollView *scroll = [[NSScrollView alloc] initWithFrame:table.frame];
    scroll.hasVerticalScroller = YES;
    scroll.autohidesScrollers = YES;
    scroll.documentView = table;
    table.delegate = self;
    table.dataSource = self;
    table.columnAutoresizingStyle = NSTableViewLastColumnOnlyAutoresizingStyle;
    return scroll;
}

- (NSTableColumn *)addColumn:(NSString *)identifier title:(NSString *)title width:(CGFloat)width to:(NSTableView *)table {
    NSTableColumn *column = [[NSTableColumn alloc] initWithIdentifier:identifier];
    column.title = title;
    column.width = width;
    column.minWidth = 100;
    [table addTableColumn:column];
    return column;
}

- (void)applicationDidFinishLaunching:(NSNotification *)notification {
    [self installMenus];
    self.window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 850, 580)
        styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable
        backing:NSBackingStoreBuffered defer:NO];
    self.window.minSize = NSMakeSize(560, 370);
    self.window.title = @"MacInfo";
    self.sidebar = [[NSTableView alloc] initWithFrame:NSMakeRect(0, 0, 175, 580)];
    self.sidebar.headerView = nil;
#if __MAC_OS_X_VERSION_MAX_ALLOWED >= 110000
    if (@available(macOS 11, *)) {
        self.sidebar.style = NSTableViewStyleSourceList;
    } else
#endif
    {
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
        self.sidebar.selectionHighlightStyle = NSTableViewSelectionHighlightStyleSourceList;
#pragma clang diagnostic pop
    }
    self.sidebar.rowHeight = 28;
    [self addColumn:@"category" title:@"Sections" width:175 to:self.sidebar];
    self.details = [[NSTableView alloc] initWithFrame:NSMakeRect(0, 0, 674, 580)];
    self.details.usesAlternatingRowBackgroundColors = YES;
    self.details.rowHeight = 26;
    [self addColumn:@"label" title:@"Characteristic" width:225 to:self.details];
    [self addColumn:@"value" title:@"Value" width:435 to:self.details];
    self.details.doubleAction = @selector(copyValue:);
    self.details.target = self;
    self.details.menu = [[NSMenu alloc] initWithTitle:@"Details"];
    [self.details.menu addItem:[self item:@"Copy Value" action:@selector(copyValue:) key:@""]];
    NSScrollView *sidebar = [self scrollFor:self.sidebar];
    NSScrollView *details = [self scrollFor:self.details];
    if (@available(macOS 10.13, *)) {
        NSSplitViewController *split = [NSSplitViewController new];
        split.splitView.vertical = YES;
        NSViewController *source = [NSViewController new];
        source.view = sidebar;
        NSSplitViewItem *sourceItem = [NSSplitViewItem sidebarWithViewController:source];
        sourceItem.minimumThickness = 145;
        sourceItem.maximumThickness = 245;
        [split addSplitViewItem:sourceItem];
        NSViewController *content = [NSViewController new];
        content.view = details;
        [split addSplitViewItem:[NSSplitViewItem splitViewItemWithViewController:content]];
        self.window.contentViewController = split;
    } else {
        NSRect bounds = self.window.contentView.bounds;
        NSSplitView *split = [[NSSplitView alloc] initWithFrame:bounds];
        split.vertical = YES;
        split.dividerStyle = NSSplitViewDividerStyleThin;
        split.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
        sidebar.frame = NSMakeRect(0, 0, 175, NSHeight(bounds));
        details.frame = NSMakeRect(175 + split.dividerThickness, 0,
            NSWidth(bounds) - 175 - split.dividerThickness, NSHeight(bounds));
        sidebar.autoresizingMask = NSViewHeightSizable;
        details.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
        [split addSubview:sidebar];
        [split addSubview:details];
        [self.window.contentView addSubview:split];
        [split adjustSubviews];
    }
    NSToolbar *toolbar = [[NSToolbar alloc] initWithIdentifier:@"MacInfoToolbar"];
    toolbar.delegate = self;
    toolbar.displayMode = NSToolbarDisplayModeIconAndLabel;
    self.window.toolbar = toolbar;
    [self refresh:nil];
    [self.window center];
    [self.window makeKeyAndOrderFront:nil];
    [self.window makeFirstResponder:self.sidebar];
    [NSApp activateIgnoringOtherApps:YES];
}

- (NSArray *)toolbarAllowedItemIdentifiers:(NSToolbar *)toolbar { return @[@"Refresh", @"Copy Summary", NSToolbarFlexibleSpaceItemIdentifier]; }
- (NSArray *)toolbarDefaultItemIdentifiers:(NSToolbar *)toolbar { return @[@"Refresh", NSToolbarFlexibleSpaceItemIdentifier, @"Copy Summary"]; }
- (NSToolbarItem *)toolbar:(NSToolbar *)toolbar itemForItemIdentifier:(NSToolbarItemIdentifier)identifier
    willBeInsertedIntoToolbar:(BOOL)inserted {
    NSToolbarItem *item = [[NSToolbarItem alloc] initWithItemIdentifier:identifier];
    item.label = identifier;
    item.target = self;
    BOOL refresh = [identifier isEqualToString:@"Refresh"];
    item.image = [NSImage imageNamed:refresh ? NSImageNameRefreshTemplate : NSImageNameMultipleDocuments];
    item.action = refresh ? @selector(refresh:) : @selector(copySummary:);
    return item;
}

- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)application { return YES; }

- (void)refresh:(id)sender {
    NSInteger previous = self.sidebar.selectedRow;
    NSString *section = previous >= 0 && (NSUInteger)previous < self.categories.count ? [self.categories objectAtIndex:previous] : nil;
    self.snapshot = [self.provider snapshot];
    self.categories = MICategories(self.snapshot);
    [self.sidebar reloadData];
    NSUInteger index = section ? [self.categories indexOfObject:section] : NSNotFound;
    [self.sidebar selectRowIndexes:[NSIndexSet indexSetWithIndex:index == NSNotFound ? 0 : index] byExtendingSelection:NO];
    [self renderDetails];
}

- (void)renderDetails {
    NSInteger row = self.sidebar.selectedRow;
    NSString *section = row >= 0 && (NSUInteger)row < self.categories.count ? [self.categories objectAtIndex:row] : @"Overview";
    NSMutableArray *visible = [NSMutableArray array];
    for (MIReading *reading in [self.snapshot objectForKey:section])
        if ([reading textForDiagnostics:NO]) [visible addObject:reading];
    self.visible = visible;
    self.window.title = [@"MacInfo — " stringByAppendingString:section];
    [self.details reloadData];
}

- (void)tableViewSelectionDidChange:(NSNotification *)notification {
    if (notification.object == self.sidebar) [self renderDetails];
}

- (NSInteger)numberOfRowsInTableView:(NSTableView *)tableView {
    return tableView == self.sidebar ? self.categories.count : self.visible.count;
}

- (NSView *)tableView:(NSTableView *)tableView viewForTableColumn:(NSTableColumn *)column row:(NSInteger)row {
    NSTextField *field = [tableView makeViewWithIdentifier:column.identifier owner:self];
    if (!field) {
        if (@available(macOS 10.12, *)) {
            field = [NSTextField labelWithString:@""];
        } else {
            field = [[NSTextField alloc] initWithFrame:NSZeroRect];
            field.editable = NO;
            field.selectable = NO;
            field.bordered = NO;
            field.drawsBackground = NO;
        }
        field.identifier = column.identifier;
        field.cell.lineBreakMode = NSLineBreakByTruncatingTail;
    }
    if (tableView == self.sidebar) {
        field.stringValue = [self.categories objectAtIndex:row];
    } else {
        MIReading *reading = [self.visible objectAtIndex:row];
        field.stringValue = [column.identifier isEqualToString:@"label"] ? reading.label : [reading textForDiagnostics:NO];
    }
    field.toolTip = field.stringValue;
    return field;
}

- (void)copyText:(NSString *)text {
    if (!text) return;
    [NSPasteboard.generalPasteboard clearContents];
    [NSPasteboard.generalPasteboard setString:text forType:NSPasteboardTypeString];
}

- (void)copyValue:(id)sender {
    NSInteger row = (sender == self.details || ([sender isKindOfClass:NSMenuItem.class] &&
        [(NSMenuItem *)sender menu] == self.details.menu)) ? self.details.clickedRow : self.details.selectedRow;
    if (row >= 0 && (NSUInteger)row < self.visible.count) {
        MIReading *reading = [self.visible objectAtIndex:row];
        if (reading.state == MIAvailable) [self copyText:reading.value];
    }
}

- (void)copySummary:(id)sender { [self copyText:MIReport(self.snapshot, NO, nil)]; }
- (void)copyDiagnostic:(id)sender {
    [self copyText:MIReport(self.snapshot, YES, [NSBundle.mainBundle.infoDictionary objectForKey:@"MacInfoBuildProfile"])];
}

- (void)showAbout:(id)sender {
    NSAttributedString *credits = [[NSAttributedString alloc] initWithString:
        @"Local hardware and system information\nMIT License · Copyright © 2026 Rarmash"];
    [NSApp orderFrontStandardAboutPanelWithOptions:@{@"Credits": credits}];
}
@end
