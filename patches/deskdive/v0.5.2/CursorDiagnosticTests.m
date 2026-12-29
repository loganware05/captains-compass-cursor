// Compile against guide.patch followed by diagnostics.patch.
// Metadata-only tests. The diagnostic never authorizes a cursor window.
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#import "pilot.h"
#include <assert.h>

int main(void) {
    @autoreleasepool {
        assert(ns_prepare());
        assert(ns_cursor_inventory(0, 0) == -1);
        assert(ns_cursor_inventory(1, 1) == -1);
        NSMutableDictionary *fake = [@{
            @"kCGWindowLayer": @(CGWindowLevelForKey(kCGCursorWindowLevelKey)),
            @"kCGWindowOwnerPID": @(getpid()),
            @"kCGWindowNumber": @1
        } mutableCopy];
        assert(ns_cursor_id((__bridge CFDictionaryRef)fake) == 0);
        [fake removeObjectForKey:@"kCGWindowOwnerPID"];
        assert(ns_cursor_id((__bridge CFDictionaryRef)fake) == 0);
        NSArray *windows = CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly, 0));
        CGRect r = CGDisplayBounds(CGMainDisplayID());
        PilotProof pair = {.display=CGMainDisplayID(), .width=2*r.size.width, .height=2*r.size.height};
        for (NSDictionary *w in windows) {
            if (ns_surface((__bridge CFDictionaryRef)w, &pair))
                assert(ns_cursor_id((__bridge CFDictionaryRef)w) == 0);
        }
        assert(pair.menu && pair.background && pair.pid && pair.start);
        assert(!pilotWindows(nil, pair, @[]));
        fake[@"kCGWindowOwnerPID"] = @(pair.pid);
        // A forged dictionary with these fields illustrates why the ID
        // returned by this helper alone is insufficient to approve a frame.
        assert(ns_cursor_id((__bridge CFDictionaryRef)fake) == 1);
        PilotProof empty = {.display=pair.display, .width=pair.width, .height=pair.height};
        assert(!ns_surface((__bridge CFDictionaryRef)fake, &empty));
        fake[@"kCGWindowLayer"] = @(CGWindowLevelForKey(kCGNormalWindowLevelKey));
        assert(ns_cursor_id((__bridge CFDictionaryRef)fake) == 0);
        puts("Cursor metadata and refusal tests passed.");
    }
}
