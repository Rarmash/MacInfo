#import <AppKit/AppKit.h>
#import <CoreFoundation/CoreFoundation.h>
int main(void) {
 @autoreleasepool {
  CFStringRef cf = CFStringCreateCopy(NULL, CFSTR("AppKit"));
#if __has_feature(objc_arc)
  NSString *value = CFBridgingRelease(cf);
#else
  NSString *value = [(NSString *)cf autorelease];
#endif
  if (@available(macOS 10.8, *)) [NSByteCountFormatter stringFromByteCount:1024 countStyle:NSByteCountFormatterCountStyleMemory];
  return ![NSView class] || ![value isEqualToString:@"AppKit"];
 }
}
