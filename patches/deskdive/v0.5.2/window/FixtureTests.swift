import AppKit
import CoreGraphics
import Foundation

// Headless unit tests for Fixture.swift — never launches an NSApplication or displays a window.
// Compile in a temp dir:
//   swiftc -parse-as-library -DFIXTURE_TESTING Fixture.swift FixtureTests.swift -o "$TMPDIR/fixture-tests"

private struct TestFailure: Error, CustomStringConvertible {
    let message: String
    var description: String { message }
}

private func expect(_ condition: Bool, _ message: String) throws {
    if !condition {
        throw TestFailure(message: message)
    }
}

private func makeBitmapContext(width: Int, height: Int) throws -> CGContext {
    let colorSpace = FixtureColors.sRGBSpace
    let bitmapInfo = CGImageAlphaInfo.premultipliedLast.rawValue
    guard let context = CGContext(
        data: nil,
        width: width,
        height: height,
        bitsPerComponent: 8,
        bytesPerRow: width * 4,
        space: colorSpace,
        bitmapInfo: bitmapInfo
    ) else {
        throw TestFailure(message: "Failed to allocate sRGB CGContext \(width)x\(height)")
    }
    return context
}

private func pixelRGBA(in context: CGContext, x: Int, yFromTop: Int) throws -> (UInt8, UInt8, UInt8, UInt8) {
    guard let data = context.data else {
        throw TestFailure(message: "CGContext has no backing buffer")
    }
    let width = context.width
    let height = context.height
    try expect(x >= 0 && x < width && yFromTop >= 0 && yFromTop < height, "Pixel out of bounds")
    let offset = (yFromTop * context.bytesPerRow) + (x * 4)
    let ptr = data.bindMemory(to: UInt8.self, capacity: context.bytesPerRow * height)
    return (ptr[offset], ptr[offset + 1], ptr[offset + 2], ptr[offset + 3])
}

private func testArgumentParsing() throws {
    try expect(FixtureMode.parse(arguments: ["fixture", "clean"]) == .clean, "clean parses")
    try expect(FixtureMode.parse(arguments: ["fixture", "sibling"]) == .sibling, "sibling parses")
    try expect(FixtureMode.parse(arguments: ["fixture", "child"]) == .child, "child parses")
    try expect(FixtureMode.parse(arguments: ["fixture", "overlap"]) == .overlap, "overlap parses")
    try expect(FixtureMode.parse(arguments: ["fixture", "foreign"]) == .foreign, "foreign parses")

    try expect(FixtureMode.parse(arguments: ["fixture"]) == nil, "missing arg rejected")
    try expect(FixtureMode.parse(arguments: ["fixture", "clean", "extra"]) == nil, "extra arg rejected")
    try expect(FixtureMode.parse(arguments: ["fixture", "unknown"]) == nil, "unknown mode rejected")
    try expect(FixtureMode.parse(arguments: ["fixture", "CLEAN"]) == nil, "case-sensitive mode")
    try expect(FixtureMode.parse(arguments: ["fixture", ""]) == nil, "empty arg rejected")

    for mode in FixtureMode.allCases {
        if mode == .foreign {
            try expect(!mode.activatesApplication, "foreign must not activate")
            try expect(!mode.installsLocalKeyMonitor, "foreign must not install key monitor")
        } else {
            try expect(mode.activatesApplication, "\(mode) activates")
            try expect(mode.installsLocalKeyMonitor, "\(mode) installs key monitor")
        }
    }
}

private func testLayoutGeometry() throws {
    let screen = CGRect(x: 0, y: 0, width: 1710, height: 1073)
    guard let main = FixtureLayout.centeredIntegralRect(size: FixtureConstants.mainSize, in: screen) else {
        throw TestFailure(message: "main rect should fit")
    }
    try expect(main.size == CGSize(width: 480, height: 320), "main size is 480x320 points")
    try expect(main.origin.x == floor(main.origin.x), "main x integral")
    try expect(main.origin.y == floor(main.origin.y), "main y integral")
    try expect(screen.contains(main), "main fully visible")
    try expect(main == CGRect(x: 615, y: 376, width: 480, height: 320), "main centered deterministically")

    let fractional = CGRect(x: 0.5, y: 34.3, width: 1709.0, height: 1038.4)
    guard let fMain = FixtureLayout.centeredIntegralRect(size: FixtureConstants.mainSize, in: fractional) else {
        throw TestFailure(message: "fractional main rect should fit")
    }
    try expect(fMain.origin.x == floor(fMain.origin.x) && fMain.origin.y == floor(fMain.origin.y), "fractional integral")
    try expect(fractional.contains(fMain), "fractional screen contains main")

    try expect(
        FixtureLayout.centeredIntegralRect(size: FixtureConstants.mainSize, in: CGRect(x: 0, y: 0, width: 300, height: 200)) == nil,
        "too-small screen returns nil"
    )

    guard let sibling = FixtureLayout.siblingRect(mainFrame: main, in: screen) else {
        throw TestFailure(message: "sibling rect should fit")
    }
    try expect(sibling.origin.x == floor(sibling.origin.x) && sibling.origin.y == floor(sibling.origin.y), "sibling integral")
    try expect(screen.contains(sibling), "sibling fully visible")
    try expect(!sibling.intersects(main), "sibling is non-overlapping")

    // Narrow right edge forces sibling onto left side.
    let tightScreen = CGRect(x: 0, y: 0, width: 800, height: 600)
    let rightMain = CGRect(x: 300, y: 140, width: 480, height: 320)
    guard let leftSibling = FixtureLayout.siblingRect(mainFrame: rightMain, in: tightScreen) else {
        throw TestFailure(message: "left sibling should fit")
    }
    try expect(tightScreen.contains(leftSibling), "left sibling visible")
    try expect(!leftSibling.intersects(rightMain), "left sibling non-overlapping")

    guard let overlap = FixtureLayout.overlappingRect(mainFrame: main, in: screen) else {
        throw TestFailure(message: "overlap rect should fit")
    }
    try expect(overlap.origin.x == floor(overlap.origin.x) && overlap.origin.y == floor(overlap.origin.y), "overlap integral")
    try expect(main.contains(overlap), "overlap centered inside main")

    guard let foreign = FixtureLayout.centeredIntegralRect(size: FixtureConstants.markerSize, in: screen) else {
        throw TestFailure(message: "foreign rect should fit")
    }
    try expect(foreign == overlap, "foreign aligns over main center")
}

private func testQuadrantAndMarkerPixels() throws {
    for scale in [1, 2] {
        let width = 480 * scale
        let height = 320 * scale
        let ctx = try makeBitmapContext(width: width, height: height)
        ctx.scaleBy(x: CGFloat(scale), y: CGFloat(scale))
        FixtureDrawing.drawQuadrants(in: ctx, bounds: CGRect(x: 0, y: 0, width: 480, height: 320))

        // Sample interior and exact boundary pixels of every quadrant.
        let halfX = width / 2
        let halfY = height / 2
        let samples: [(Int, Int, (UInt8, UInt8, UInt8, UInt8), String)] = [
            // Top-left red
            (0, 0, (255, 0, 0, 255), "TL corner red"),
            (halfX - 1, halfY - 1, (255, 0, 0, 255), "TL inner edge red"),
            // Top-right green
            (halfX, 0, (0, 255, 0, 255), "TR inner top green"),
            (width - 1, halfY - 1, (0, 255, 0, 255), "TR right edge green"),
            // Bottom-left blue
            (0, halfY, (0, 0, 255, 255), "BL top edge blue"),
            (halfX - 1, height - 1, (0, 0, 255, 255), "BL bottom edge blue"),
            // Bottom-right white
            (halfX, halfY, (255, 255, 255, 255), "BR inner edge white"),
            (width - 1, height - 1, (255, 255, 255, 255), "BR corner white"),
        ]
        for (x, y, expected, label) in samples {
            let actual = try pixelRGBA(in: ctx, x: x, yFromTop: y)
            try expect(actual == expected, "scale \(scale)x \(label): got \(actual), expected \(expected)")
        }
    }

    let markers: [(CGColor, (UInt8, UInt8, UInt8, UInt8), String)] = [
        (FixtureColors.siblingMagenta, (255, 0, 255, 255), "magenta"),
        (FixtureColors.childYellow, (255, 255, 0, 255), "yellow"),
        (FixtureColors.foreignCyan, (0, 255, 255, 255), "cyan"),
    ]
    for (color, expected, label) in markers {
        let ctx = try makeBitmapContext(width: 16, height: 16)
        FixtureDrawing.drawSolid(in: ctx, bounds: CGRect(x: 0, y: 0, width: 16, height: 16), color: color)
        let actual = try pixelRGBA(in: ctx, x: 8, yFromTop: 8)
        try expect(actual == expected, "marker \(label): got \(actual), expected \(expected)")
    }
}

private func testEscapeTracker() throws {
    let esc = FixtureConstants.escapeKeyCode
    let other: UInt16 = 0 // 'a'

    // Exact 350 ms boundary triggers termination.
    var tracker = EscapeTracker()
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 1_000_000_000), "first esc")
    try expect(tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 1_350_000_000), "second esc at 350ms")
    try expect(tracker.lastEscapeUptimeNs == nil, "cleared after match")

    // 350 ms + 1 ns does not trigger, updates baseline.
    tracker = EscapeTracker()
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 1_000_000_000), "first esc")
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 1_350_000_001), "too late")
    try expect(tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 1_600_000_000), "third esc pairs with second")

    // Repeats are ignored both as first press and as second press.
    tracker = EscapeTracker()
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: true, nowNs: 100), "repeat first ignored")
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 200), "real first after repeat")
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: true, nowNs: 300), "repeat second ignored")
    try expect(tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 300_000_200), "real second after ignored repeat")

    // Intervening non-Escape key resets sequence.
    tracker = EscapeTracker()
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 100), "first esc")
    try expect(!tracker.recordKeyDown(keyCode: other, isRepeat: false, nowNs: 50_000_100), "other resets")
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 100_000_100), "esc after other does not fire")

    // Non-monotonic clock falls back safely.
    tracker = EscapeTracker()
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 500_000_000), "first esc")
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 400_000_000), "clock rollback ignored")

    // Explicit reset clears pending press.
    tracker = EscapeTracker()
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 100), "first esc")
    tracker.reset()
    try expect(!tracker.recordKeyDown(keyCode: esc, isRepeat: false, nowNs: 200), "reset cleared state")
}

private func testPingAndReadyProtocol() throws {
    try expect(FixtureProtocol.formatReadyLine(windowID: 0) == nil, "zero window ID rejected")
    try expect(FixtureProtocol.formatReadyLine(windowID: 4242) == "4242\n", "decimal ID + newline")

    let healthy = PingSnapshot(
        monitorInstalled: true,
        isMainKey: true,
        isAppActive: true,
        isWindowVisible: true,
        isNotMinimized: true,
        hasNoAttachedSheet: true,
        originalWindowID: 123,
        currentWindowID: 123
    )
    try expect(healthy.isHealthy && healthy.responseLine == "K\n", "healthy responds K\\n")

    let failingCases: [(PingSnapshot, String)] = [
        (PingSnapshot(monitorInstalled: false, isMainKey: true, isAppActive: true, isWindowVisible: true, isNotMinimized: true, hasNoAttachedSheet: true, originalWindowID: 123, currentWindowID: 123), "missing monitor"),
        (PingSnapshot(monitorInstalled: true, isMainKey: false, isAppActive: true, isWindowVisible: true, isNotMinimized: true, hasNoAttachedSheet: true, originalWindowID: 123, currentWindowID: 123), "not key"),
        (PingSnapshot(monitorInstalled: true, isMainKey: true, isAppActive: false, isWindowVisible: true, isNotMinimized: true, hasNoAttachedSheet: true, originalWindowID: 123, currentWindowID: 123), "not active"),
        (PingSnapshot(monitorInstalled: true, isMainKey: true, isAppActive: true, isWindowVisible: false, isNotMinimized: true, hasNoAttachedSheet: true, originalWindowID: 123, currentWindowID: 123), "hidden"),
        (PingSnapshot(monitorInstalled: true, isMainKey: true, isAppActive: true, isWindowVisible: true, isNotMinimized: false, hasNoAttachedSheet: true, originalWindowID: 123, currentWindowID: 123), "minimized"),
        (PingSnapshot(monitorInstalled: true, isMainKey: true, isAppActive: true, isWindowVisible: true, isNotMinimized: true, hasNoAttachedSheet: false, originalWindowID: 123, currentWindowID: 123), "sheet attached"),
        (PingSnapshot(monitorInstalled: true, isMainKey: true, isAppActive: true, isWindowVisible: true, isNotMinimized: true, hasNoAttachedSheet: true, originalWindowID: 0, currentWindowID: 0), "zero ID"),
        (PingSnapshot(monitorInstalled: true, isMainKey: true, isAppActive: true, isWindowVisible: true, isNotMinimized: true, hasNoAttachedSheet: true, originalWindowID: 123, currentWindowID: 456), "ID changed"),
    ]
    for (snap, label) in failingCases {
        try expect(!snap.isHealthy && snap.responseLine == "X\n", "\(label) responds X\\n")
    }

    let bytes: [UInt8] = [0x0A, 0x50, 0x70, 0x50, 0x20, 0x50] // \n, P, p, P, space, P
    let count = bytes.withUnsafeBufferPointer { FixtureProtocol.countPingBytes(in: $0) }
    try expect(count == 3, "counts only exact ASCII 'P' bytes")
}

@MainActor
private func testWindowSubclasses() throws {
    let rect = CGRect(x: 0, y: 0, width: 100, height: 100)
    let main = KeyBorderlessWindow(contentRect: rect, styleMask: [.borderless], backing: .buffered, defer: false)
    try expect(main.canBecomeKey && main.canBecomeMain, "main borderless window can become key and main")

    let panel = NonKeySolidPanel(contentRect: rect, styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
    try expect(!panel.canBecomeKey && !panel.canBecomeMain, "non-key panel cannot become key or main")
}

@main
struct FixtureTestsMain {
    @MainActor
    static func main() {
        do {
            try testArgumentParsing()
            try testLayoutGeometry()
            try testQuadrantAndMarkerPixels()
            try testEscapeTracker()
            try testPingAndReadyProtocol()
            try testWindowSubclasses()
            print("FixtureTests: 6/6 passed")
        } catch {
            fputs("FixtureTests FAILED: \(error)\n", stderr)
            Foundation.exit(1)
        }
    }
}
