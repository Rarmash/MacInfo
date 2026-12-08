#import <AppKit/AppKit.h>
#import "../Models/Snapshot.h"

@interface MIInspector : NSObject <NSApplicationDelegate, NSTableViewDataSource, NSTableViewDelegate, NSToolbarDelegate>
- (instancetype)initWithProvider:(id<MIProvider>)provider;
@end
