#import "Inspector.h"
#import "../Models/Ownership.h"

@interface MIInspector ()
@property(nonatomic, retain) id<MIProvider> provider;
@property(nonatomic, retain) NSWindow *window;
@property(nonatomic, retain) NSTableView *sidebar;
@property(nonatomic, retain) NSTableView *details;
@property(nonatomic, copy) NSDictionary *snapshot;
@property(nonatomic, copy) NSArray *categories;
@property(nonatomic, copy) NSArray *visible;
@end

@implementation MIInspector
#if defined(MI_TIGER)
MI_TIGER_ACCESSORS(id<MIProvider>, provider, setProvider, _provider, retain)
MI_TIGER_ACCESSORS(NSWindow *, window, setWindow, _window, retain)
MI_TIGER_ACCESSORS(NSTableView *, sidebar, setSidebar, _sidebar, retain)
MI_TIGER_ACCESSORS(NSTableView *, details, setDetails, _details, retain)
MI_TIGER_ACCESSORS(NSDictionary *, snapshot, setSnapshot, _snapshot, copy)
MI_TIGER_ACCESSORS(NSArray *, categories, setCategories, _categories, copy)
MI_TIGER_ACCESSORS(NSArray *, visible, setVisible, _visible, copy)
#else
@synthesize provider = _provider, window = _window, sidebar = _sidebar, details = _details;
@synthesize snapshot = _snapshot, categories = _categories, visible = _visible;
#endif

#if !__has_feature(objc_arc)
- (void)dealloc {
    [_window release];
    [_sidebar release];
    [_details release];
    [_snapshot release];
    [_categories release];
    [_visible release];
    [_provider release];
    [super dealloc];
}
#endif

- (instancetype)initWithProvider:(id<MIProvider>)provider {
    if ((self = [super init])) self.provider = provider;
    return self;
}

- (NSMenuItem *)item:(NSString *)title action:(SEL)action key:(NSString *)key {
    NSMenuItem *item = MIAutorelease([[NSMenuItem alloc] initWithTitle:title action:action keyEquivalent:key]);
    item.target = self;
    return item;
}

- (void)installMenus {
    NSMenu *bar = MIAutorelease([NSMenu new]);
    NSMenuItem *app = MIAutorelease([NSMenuItem new]);
    [bar addItem:app];
    app.submenu = MIAutorelease([[NSMenu alloc] initWithTitle:@"MacInfo"]);
    [app.submenu addItem:[self item:@"About MacInfo" action:@selector(showAbout:) key:@""]];
    [app.submenu addItem:NSMenuItem.separatorItem];
    NSMenuItem *quit = [self item:@"Quit MacInfo" action:@selector(terminate:) key:@"q"];
    quit.target = NSApp;
    [app.submenu addItem:quit];
    NSMenuItem *edit = MIAutorelease([NSMenuItem new]);
    [bar addItem:edit];
    edit.submenu = MIAutorelease([[NSMenu alloc] initWithTitle:@"Edit"]);
    [edit.submenu addItem:[self item:@"Copy Value" action:@selector(copyValue:) key:@"c"]];
    NSMenuItem *summary = [self item:@"Copy System Summary" action:@selector(copySummary:) key:@"c"];
    summary.keyEquivalentModifierMask = NSCommandKeyMask | NSShiftKeyMask;
    [edit.submenu addItem:summary];
    [edit.submenu addItem:[self item:@"Copy Diagnostic Summary" action:@selector(copyDiagnostic:) key:@""]];
    NSMenuItem *view = MIAutorelease([NSMenuItem new]);
    [bar addItem:view];
    view.submenu = MIAutorelease([[NSMenu alloc] initWithTitle:@"View"]);
    [view.submenu addItem:[self item:@"Refresh" action:@selector(refresh:) key:@"r"]];
    [NSApp setMainMenu:bar];
}

- (NSScrollView *)scrollFor:(NSTableView *)table {
    NSScrollView *scroll = MIAutorelease([[NSScrollView alloc] initWithFrame:table.frame]);
    scroll.hasVerticalScroller = YES;
#if !defined(MI_JAGUAR)
    scroll.autohidesScrollers = YES;
#endif
    scroll.documentView = table;
    table.delegate = self;
    table.dataSource = self;
#if !defined(MI_PRE_TIGER)
    table.columnAutoresizingStyle = NSTableViewLastColumnOnlyAutoresizingStyle;
#endif
    return scroll;
}

- (NSTableColumn *)addColumn:(NSString *)identifier title:(NSString *)title width:(CGFloat)width to:(NSTableView *)table {
    NSTableColumn *column = MIAutorelease([[NSTableColumn alloc] initWithIdentifier:identifier]);
    [[column headerCell] setStringValue:title];
    column.width = width;
    column.minWidth = 100;
    [table addTableColumn:column];
    return column;
}

- (void)applicationDidFinishLaunching:(NSNotification *)notification {
    [self installMenus];
#if defined(MI_LEOPARD)
    NSUInteger style = NSTitledWindowMask | NSClosableWindowMask | NSMiniaturizableWindowMask | NSResizableWindowMask;
#else
    NSUInteger style = NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable;
#endif
    self.window = MIAutorelease([[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 850, 580)
        styleMask:style
        backing:NSBackingStoreBuffered defer:NO]);
    self.window.releasedWhenClosed = NO;
    self.window.minSize = NSMakeSize(560, 370);
    self.window.title = @"MacInfo";
    self.sidebar = MIAutorelease([[NSTableView alloc] initWithFrame:NSMakeRect(0, 0, 175, 580)]);
    self.sidebar.headerView = nil;
#if !defined(MI_TIGER)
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
#endif
    self.sidebar.rowHeight = 28;
    [self addColumn:@"category" title:@"Sections" width:175 to:self.sidebar];
    self.details = MIAutorelease([[NSTableView alloc] initWithFrame:NSMakeRect(0, 0, 674, 580)]);
#if !defined(MI_JAGUAR)
    self.details.usesAlternatingRowBackgroundColors = YES;
#endif
    self.details.rowHeight = 26;
    [self addColumn:@"label" title:@"Characteristic" width:225 to:self.details];
    [self addColumn:@"value" title:@"Value" width:435 to:self.details];
    self.details.doubleAction = @selector(copyValue:);
    self.details.target = self;
    self.details.menu = MIAutorelease([[NSMenu alloc] initWithTitle:@"Details"]);
    [self.details.menu addItem:[self item:@"Copy Value" action:@selector(copyValue:) key:@""]];
    NSScrollView *sidebar = [self scrollFor:self.sidebar];
    NSScrollView *details = [self scrollFor:self.details];
#if !defined(__i386__) && !defined(MI_LEOPARD)
    if (@available(macOS 10.13, *)) {
        NSSplitViewController *split = MIAutorelease([NSSplitViewController new]);
        split.splitView.vertical = YES;
        NSViewController *source = MIAutorelease([NSViewController new]);
        source.view = sidebar;
        NSSplitViewItem *sourceItem = [NSSplitViewItem sidebarWithViewController:source];
        sourceItem.minimumThickness = 145;
        sourceItem.maximumThickness = 245;
        [split addSplitViewItem:sourceItem];
        NSViewController *content = MIAutorelease([NSViewController new]);
        content.view = details;
        [split addSplitViewItem:[NSSplitViewItem splitViewItemWithViewController:content]];
        self.window.contentViewController = split;
    } else
#endif
    {
        NSRect bounds = [[self.window contentView] bounds];
        NSSplitView *split = MIAutorelease([[NSSplitView alloc] initWithFrame:bounds]);
        split.vertical = YES;
#if !defined(MI_TIGER)
        split.dividerStyle = NSSplitViewDividerStyleThin;
#endif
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
    NSToolbar *toolbar = MIAutorelease([[NSToolbar alloc] initWithIdentifier:@"MacInfoToolbar"]);
    toolbar.delegate = self;
#if defined(MI_TIGER)
    toolbar.displayMode = NSToolbarDisplayModeLabelOnly;
#else
    toolbar.displayMode = NSToolbarDisplayModeIconAndLabel;
#endif
    self.window.toolbar = toolbar;
    [self refresh:nil];
    [self.window center];
    [self.window makeKeyAndOrderFront:nil];
    [self.window makeFirstResponder:self.sidebar];
    [NSApp activateIgnoringOtherApps:YES];
}

- (NSArray *)toolbarAllowedItemIdentifiers:(NSToolbar *)toolbar { return [NSArray arrayWithObjects:@"Refresh", @"Copy Summary", NSToolbarFlexibleSpaceItemIdentifier, nil]; }
- (NSArray *)toolbarDefaultItemIdentifiers:(NSToolbar *)toolbar { return [NSArray arrayWithObjects:@"Refresh", NSToolbarFlexibleSpaceItemIdentifier, @"Copy Summary", nil]; }
- (NSToolbarItem *)toolbar:(NSToolbar *)toolbar itemForItemIdentifier:(NSString *)identifier
    willBeInsertedIntoToolbar:(BOOL)inserted {
    NSToolbarItem *item = MIAutorelease([[NSToolbarItem alloc] initWithItemIdentifier:identifier]);
    item.label = identifier;
    item.target = self;
    BOOL refresh = [identifier isEqualToString:@"Refresh"];
#if !defined(MI_TIGER)
    item.image = [NSImage imageNamed:refresh ? NSImageNameRefreshTemplate : NSImageNameMultipleDocuments];
#endif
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
#if defined(MI_JAGUAR)
    [self.sidebar selectRow:index == NSNotFound ? 0 : index byExtendingSelection:NO];
#else
    [self.sidebar selectRowIndexes:[NSIndexSet indexSetWithIndex:index == NSNotFound ? 0 : index] byExtendingSelection:NO];
#endif
    [self renderDetails];
}

- (void)renderDetails {
    NSInteger row = self.sidebar.selectedRow;
    NSString *section = row >= 0 && (NSUInteger)row < self.categories.count ? [self.categories objectAtIndex:row] : @"Overview";
    NSMutableArray *visible = [NSMutableArray array];
    NSEnumerator *readings = [[self.snapshot objectForKey:section] objectEnumerator];
    MIReading *reading;
    while ((reading = [readings nextObject]))
        if ([reading textForDiagnostics:NO]) [visible addObject:reading];
    self.visible = visible;
    self.window.title = [MIUTF8("MacInfo \xE2\x80\x94 ") stringByAppendingString:section];
    [self.details reloadData];
}

- (void)tableViewSelectionDidChange:(NSNotification *)notification {
    if (notification.object == self.sidebar) [self renderDetails];
}

- (NSInteger)numberOfRowsInTableView:(NSTableView *)tableView {
    return tableView == self.sidebar ? self.categories.count : self.visible.count;
}

- (id)tableView:(NSTableView *)tableView objectValueForTableColumn:(NSTableColumn *)column row:(NSInteger)row {
    if (tableView == self.sidebar) return [self.categories objectAtIndex:row];
    MIReading *reading = [self.visible objectAtIndex:row];
    return [column.identifier isEqualToString:@"label"] ? reading.label : [reading textForDiagnostics:NO];
}

#if !defined(MI_LEOPARD)
- (BOOL)respondsToSelector:(SEL)selector {
    if (selector == @selector(tableView:viewForTableColumn:row:)) {
        if (@available(macOS 10.7, *)) return YES;
        return NO;
    }
    return [super respondsToSelector:selector];
}

- (NSView *)tableView:(NSTableView *)tableView viewForTableColumn:(NSTableColumn *)column row:(NSInteger)row {
    NSTextField *field = nil;
    if (@available(macOS 10.7, *)) field = [tableView makeViewWithIdentifier:column.identifier owner:self];
    else return nil;
    if (!field) {
        if (@available(macOS 10.12, *)) {
            field = [NSTextField labelWithString:@""];
        } else {
            field = MIAutorelease([[NSTextField alloc] initWithFrame:NSZeroRect]);
            field.editable = NO;
            field.selectable = NO;
            field.bordered = NO;
            field.drawsBackground = NO;
        }
        field.identifier = column.identifier;
        field.cell.lineBreakMode = NSLineBreakByTruncatingTail;
    }
    field.stringValue = [self tableView:tableView objectValueForTableColumn:column row:row];
    field.toolTip = field.stringValue;
    return field;
}

#endif

- (void)copyText:(NSString *)text {
    if (!text) return;
#if defined(MI_LEOPARD)
    NSPasteboard *pasteboard = [NSPasteboard generalPasteboard];
    [pasteboard declareTypes:[NSArray arrayWithObject:NSStringPboardType] owner:nil];
    [pasteboard setString:text forType:NSStringPboardType];
#else
    [NSPasteboard.generalPasteboard clearContents];
    [NSPasteboard.generalPasteboard setString:text forType:NSPasteboardTypeString];
#endif
}

- (void)copyValue:(id)sender {
    NSInteger row = (sender == self.details || ([sender isKindOfClass:[NSMenuItem class]] &&
        [(NSMenuItem *)sender menu] == self.details.menu)) ? self.details.clickedRow : self.details.selectedRow;
    if (row >= 0 && (NSUInteger)row < self.visible.count) {
        MIReading *reading = [self.visible objectAtIndex:row];
        if (reading.state == MIAvailable) [self copyText:reading.value];
    }
}

- (void)copySummary:(id)sender { [self copyText:MIReport(self.snapshot, NO, nil)]; }
- (void)copyDiagnostic:(id)sender {
    [self copyText:MIReport(self.snapshot, YES, [[[NSBundle mainBundle] infoDictionary] objectForKey:@"MacInfoBuildProfile"])];
}

- (void)showAbout:(id)sender {
    NSAttributedString *credits = MIAutorelease([[NSAttributedString alloc] initWithString:
        MIUTF8("Local hardware and system information\nMIT License \xC2\xB7 Copyright \xC2\xA9 2026 Rarmash")]);
    [NSApp orderFrontStandardAboutPanelWithOptions:[NSDictionary dictionaryWithObjectsAndKeys:credits, @"Credits", nil]];
}
@end
