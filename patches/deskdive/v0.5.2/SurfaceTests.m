// Run on the single-display pilot Mac. No pixels, titles or user input.
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#import "pilot.h"
#include <assert.h>

int main(void) {
    @autoreleasepool {
        assert(ns_prepare());
        CGRect r = CGDisplayBounds(CGMainDisplayID());
        PilotProof base = {.display=CGMainDisplayID(), .width=2*r.size.width, .height=2*r.size.height};
        PilotProof p = base;
        NSArray *windows = CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly, 0));
        NSMutableDictionary *sample = nil;
        for (NSDictionary *w in windows) {
            if (ns_surface((__bridge CFDictionaryRef)w, &p)) sample = w.mutableCopy;
        }
        assert(sample && p.menu && p.background && p.start && p.pid);
        assert(!ns_surface((__bridge CFDictionaryRef)sample, &p)); // duplicate
        PilotProof stale = base;
        stale.pid = p.pid;
        stale.start = p.start + 1;
        assert(!ns_surface((__bridge CFDictionaryRef)sample, &stale));
        PilotProof scaled = base;
        scaled.width /= 2;
        assert(!ns_surface((__bridge CFDictionaryRef)sample, &scaled));
        assert(!appleServer(getpid()));
        assert(!appleServer(-1));
        for (NSString *key in @[@"kCGWindowOwnerPID", @"kCGWindowNumber", @"kCGWindowBounds",
                                 @"kCGWindowIsOnscreen", @"kCGWindowLayer", @"kCGWindowAlpha"]) {
            NSMutableDictionary *bad = sample.mutableCopy;
            [bad removeObjectForKey:key];
            assert(!ns_surface((__bridge CFDictionaryRef)bad, &base));
        }
        sample[@"kCGWindowOwnerPID"] = @(getpid());
        assert(!ns_surface((__bridge CFDictionaryRef)sample, &base));
        assert(!pilotWindows(nil, p, @[]));
        assert(!pilotWindows(nil, p, nil));
        puts("Identity, stale process, scale, metadata and missing filter rejection passed.");
    }
}
