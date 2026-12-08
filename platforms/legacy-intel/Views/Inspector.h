#import <AppKit/AppKit.h>
#import "../Models/Snapshot.h"

#if defined(MI_LEOPARD)
@interface MIInspector : NSObject {
#else
@interface MIInspector : NSObject <NSApplicationDelegate, NSTableViewDataSource, NSTableViewDelegate, NSToolbarDelegate> {
#endif
    id<MIProvider> _provider;
    NSWindow *_window;
    NSTableView *_sidebar;
    NSTableView *_details;
    NSDictionary *_snapshot;
    NSArray *_categories;
    NSArray *_visible;
}
- (instancetype)initWithProvider:(id<MIProvider>)provider;
@end
