import AppKit
import CoreGraphics
import Darwin
import Foundation

// Synthetic, opaque AppKit window fixture for DeskDive single-window pilot (#481).
// Protocol:
//   argv: exactly one mode in {clean, sibling, child, overlap, foreign}
//   stdout: exactly one decimal CGWindowID line when ready, then K\n or X\n per stdin 'P' byte
//   lifecycle: exits 0 on stdin EOF, 45s timeout, SIGTERM/SIGINT, or double-Escape (<= 350 ms)
// No persistent state, no permissions, no screen capture, no synthetic input, no typed-data retention.

enum FixtureMode: String, CaseIterable, Equatable {
    case clean
    case sibling
    case child
    case overlap
    case foreign

    static func parse(arguments: [String]) -> FixtureMode? {
        guard arguments.count == 2 else { return nil }
        return FixtureMode(rawValue: arguments[1])
    }

    var activatesApplication: Bool {
        self != .foreign
    }

    var installsLocalKeyMonitor: Bool {
        self != .foreign
    }
}

enum FixtureConstants {
    static let mainSize = CGSize(width: 480, height: 320)
    static let markerSize = CGSize(width: 160, height: 160)
    static let siblingGap: CGFloat = 24
    static let timeoutSeconds: Int = 45
    static let doubleEscapeWindowNs: UInt64 = 350_000_000
    static let escapeKeyCode: UInt16 = 53
    static let pingByte: UInt8 = 0x50 // ASCII 'P'
    static let readyPollIntervalMs: Int = 25
    static let maxActivationWaitTicks: Int = 20 // up to ~500 ms before emitting ready ID anyway
}

enum FixtureColors {
    static let sRGBSpace: CGColorSpace = CGColorSpace(name: CGColorSpace.sRGB)!

    // Exact solid sRGB quadrant colors for the main target window.
    static let topLeftRed = makeSRGB(1, 0, 0)
    static let topRightGreen = makeSRGB(0, 1, 0)
    static let bottomLeftBlue = makeSRGB(0, 0, 1)
    static let bottomRightWhite = makeSRGB(1, 1, 1)

    // Exact solid sRGB colors for adversarial marker windows.
    static let siblingMagenta = makeSRGB(1, 0, 1)
    static let childYellow = makeSRGB(1, 1, 0)
    static let foreignCyan = makeSRGB(0, 1, 1)

    static func makeSRGB(
        _ red: CGFloat,
        _ green: CGFloat,
        _ blue: CGFloat,
        _ alpha: CGFloat = 1
    ) -> CGColor {
        CGColor(colorSpace: sRGBSpace, components: [red, green, blue, alpha])!
    }

    static func nsColor(_ cgColor: CGColor) -> NSColor {
        NSColor(cgColor: cgColor) ?? NSColor(srgbRed: 0, green: 0, blue: 0, alpha: 1)
    }
}

enum FixtureLayout {
    /// Returns a fully visible, centered rect with integral origin inside `bounds`.
    static func centeredIntegralRect(size: CGSize, in bounds: CGRect) -> CGRect? {
        guard bounds.origin.x.isFinite, bounds.origin.y.isFinite,
              bounds.width.isFinite, bounds.height.isFinite,
              size.width.isFinite, size.height.isFinite,
              size.width > 0, size.height > 0,
              bounds.width >= size.width, bounds.height >= size.height
        else {
            return nil
        }
        let minX = ceil(bounds.minX)
        let maxX = floor(bounds.maxX - size.width)
        let minY = ceil(bounds.minY)
        let maxY = floor(bounds.maxY - size.height)
        guard maxX >= minX, maxY >= minY else {
            return nil
        }
        let rawX = floor(bounds.midX - size.width / 2)
        let rawY = floor(bounds.midY - size.height / 2)
        let x = min(max(rawX, minX), maxX)
        let y = min(max(rawY, minY), maxY)
        return CGRect(x: x, y: y, width: size.width, height: size.height)
    }

    /// Places the adjacent non-overlapping sibling window to the right of `mainFrame`
    /// when room allows, otherwise to the left, clamped inside `bounds` with integral origin.
    static func siblingRect(
        mainFrame: CGRect,
        size: CGSize = FixtureConstants.markerSize,
        gap: CGFloat = FixtureConstants.siblingGap,
        in bounds: CGRect
    ) -> CGRect? {
        guard bounds.width >= size.width, bounds.height >= size.height else {
            return nil
        }
        let minX = ceil(bounds.minX)
        let maxX = floor(bounds.maxX - size.width)
        let minY = ceil(bounds.minY)
        let maxY = floor(bounds.maxY - size.height)
        guard maxX >= minX, maxY >= minY else {
            return nil
        }

        let centeredY = min(max(floor(mainFrame.midY - size.height / 2), minY), maxY)
        let rightX = ceil(mainFrame.maxX + gap)
        let leftX = floor(mainFrame.minX - gap - size.width)

        let chosenX: CGFloat
        if rightX <= maxX {
            chosenX = max(rightX, minX)
        } else if leftX >= minX {
            chosenX = min(leftX, maxX)
        } else {
            chosenX = min(max(floor(mainFrame.midX - size.width / 2), minX), maxX)
        }
        return CGRect(x: chosenX, y: centeredY, width: size.width, height: size.height)
    }

    /// Centers an overlapping marker window over `mainFrame`, integral and clamped to `bounds`.
    static func overlappingRect(
        mainFrame: CGRect,
        size: CGSize = FixtureConstants.markerSize,
        in bounds: CGRect
    ) -> CGRect? {
        guard let rect = centeredIntegralRect(size: size, in: mainFrame) else {
            return centeredIntegralRect(size: size, in: bounds)
        }
        let minX = ceil(bounds.minX)
        let maxX = floor(bounds.maxX - size.width)
        let minY = ceil(bounds.minY)
        let maxY = floor(bounds.maxY - size.height)
        guard maxX >= minX, maxY >= minY else {
            return nil
        }
        return CGRect(
            x: min(max(rect.minX, minX), maxX),
            y: min(max(rect.minY, minY), maxY),
            width: size.width,
            height: size.height
        )
    }
}

enum FixtureDrawing {
    /// Paints exact solid sRGB quadrants in standard AppKit/CoreGraphics bottom-left coordinates:
    /// top-left red, top-right green, bottom-left blue, bottom-right white.
    static func drawQuadrants(in context: CGContext, bounds: CGRect) {
        let minX = bounds.minX
        let minY = bounds.minY
        let halfW = floor(bounds.width / 2)
        let halfH = floor(bounds.height / 2)
        let rightW = bounds.width - halfW
        let topH = bounds.height - halfH

        context.saveGState()
        context.setShouldAntialias(false)
        context.setAllowsAntialiasing(false)

        // Bottom-left: solid sRGB blue
        context.setFillColor(FixtureColors.bottomLeftBlue)
        context.fill(CGRect(x: minX, y: minY, width: halfW, height: halfH))

        // Bottom-right: solid sRGB white
        context.setFillColor(FixtureColors.bottomRightWhite)
        context.fill(CGRect(x: minX + halfW, y: minY, width: rightW, height: halfH))

        // Top-left: solid sRGB red
        context.setFillColor(FixtureColors.topLeftRed)
        context.fill(CGRect(x: minX, y: minY + halfH, width: halfW, height: topH))

        // Top-right: solid sRGB green
        context.setFillColor(FixtureColors.topRightGreen)
        context.fill(CGRect(x: minX + halfW, y: minY + halfH, width: rightW, height: topH))

        context.restoreGState()
    }

    static func drawSolid(in context: CGContext, bounds: CGRect, color: CGColor) {
        context.saveGState()
        context.setShouldAntialias(false)
        context.setAllowsAntialiasing(false)
        context.setFillColor(color)
        context.fill(bounds)
        context.restoreGState()
    }
}

struct EscapeTracker: Equatable {
    let windowNs: UInt64
    private(set) var lastEscapeUptimeNs: UInt64?

    init(windowNs: UInt64 = FixtureConstants.doubleEscapeWindowNs) {
        self.windowNs = windowNs
    }

    mutating func reset() {
        lastEscapeUptimeNs = nil
    }

    /// Processes a single keyDown event metadata triple without retaining any typed data.
    /// Returns true when two non-repeat Escape presses occur within `windowNs`.
    mutating func recordKeyDown(keyCode: UInt16, isRepeat: Bool, nowNs: UInt64) -> Bool {
        if isRepeat {
            return false
        }
        guard keyCode == FixtureConstants.escapeKeyCode else {
            lastEscapeUptimeNs = nil
            return false
        }
        if let previous = lastEscapeUptimeNs, nowNs >= previous, (nowNs - previous) <= windowNs {
            lastEscapeUptimeNs = nil
            return true
        }
        lastEscapeUptimeNs = nowNs
        return false
    }
}

struct PingSnapshot: Equatable {
    let monitorInstalled: Bool
    let isMainKey: Bool
    let isAppActive: Bool
    let isWindowVisible: Bool
    let isNotMinimized: Bool
    let hasNoAttachedSheet: Bool
    let originalWindowID: CGWindowID
    let currentWindowID: CGWindowID

    var isHealthy: Bool {
        monitorInstalled
            && isMainKey
            && isAppActive
            && isWindowVisible
            && isNotMinimized
            && hasNoAttachedSheet
            && originalWindowID > 0
            && currentWindowID == originalWindowID
    }

    var responseLine: String {
        isHealthy ? "K\n" : "X\n"
    }
}

enum FixtureProtocol {
    static func formatReadyLine(windowID: CGWindowID) -> String? {
        guard windowID > 0 else { return nil }
        return "\(windowID)\n"
    }

    static func countPingBytes(in buffer: UnsafeBufferPointer<UInt8>) -> Int {
        var count = 0
        for byte in buffer where byte == FixtureConstants.pingByte {
            count += 1
        }
        return count
    }

    static func writeAll(to fd: Int32, string: String) {
        let bytes = Array(string.utf8)
        bytes.withUnsafeBufferPointer { raw in
            guard let base = raw.baseAddress else { return }
            var offset = 0
            while offset < raw.count {
                let written = Darwin.write(fd, base.advanced(by: offset), raw.count - offset)
                if written > 0 {
                    offset += written
                } else if written == -1 && errno == EINTR {
                    continue
                } else {
                    break
                }
            }
        }
    }
}

@MainActor
final class KeyBorderlessWindow: NSWindow {
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { true }
}

@MainActor
final class NonKeySolidPanel: NSPanel {
    override var canBecomeKey: Bool { false }
    override var canBecomeMain: Bool { false }
}

@MainActor
final class QuadrantView: NSView {
    override var isOpaque: Bool { true }
    override var isFlipped: Bool { false }

    override func draw(_ dirtyRect: NSRect) {
        guard let context = NSGraphicsContext.current?.cgContext else { return }
        FixtureDrawing.drawQuadrants(in: context, bounds: bounds)
    }
}

@MainActor
final class SolidColorView: NSView {
    private let color: CGColor

    init(frame frameRect: NSRect, color: CGColor) {
        self.color = color
        super.init(frame: frameRect)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("init(coder:) is unsupported")
    }

    override var isOpaque: Bool { true }
    override var isFlipped: Bool { false }

    override func draw(_ dirtyRect: NSRect) {
        guard let context = NSGraphicsContext.current?.cgContext else { return }
        FixtureDrawing.drawSolid(in: context, bounds: bounds, color: color)
    }
}

@MainActor
final class FixtureAppDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate {
    private let mode: FixtureMode
    private var mainWindow: NSWindow?
    private var auxiliaryWindow: NSWindow?
    private var originalMainWindowID: CGWindowID = 0
    private var didEmitReady = false
    private var isTerminating = false
    private var readyTicks = 0

    private var keyMonitor: Any?
    private var escapeTracker = EscapeTracker()
    private var timeoutSource: DispatchSourceTimer?
    private var signalSources: [DispatchSourceSignal] = []

    init(mode: FixtureMode) {
        self.mode = mode
        super.init()
    }

    func applicationSupportsSecureRestorableState(_ app: NSApplication) -> Bool {
        false
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        Darwin.signal(SIGPIPE, SIG_IGN)
        NSWindow.allowsAutomaticWindowTabbing = false

        installTerminationSignals()
        installTimeoutTimer()

        guard let screen = NSScreen.main ?? NSScreen.screens.first else {
            terminateFixture(exitCode: 2)
            return
        }
        let visibleFrame = screen.visibleFrame

        if mode == .foreign {
            NSApp.setActivationPolicy(.accessory)
            guard let foreignRect = FixtureLayout.centeredIntegralRect(
                size: FixtureConstants.markerSize,
                in: visibleFrame
            ) else {
                terminateFixture(exitCode: 2)
                return
            }
            let foreignPanel = makeSolidPanel(rect: foreignRect, color: FixtureColors.foreignCyan, level: .floating)
            self.mainWindow = foreignPanel
            // Never activate, never make key, never install a key monitor in foreign mode.
            foreignPanel.orderFrontRegardless()
            foreignPanel.displayIfNeeded()
        } else {
            NSApp.setActivationPolicy(.regular)
            guard let mainRect = FixtureLayout.centeredIntegralRect(
                size: FixtureConstants.mainSize,
                in: visibleFrame
            ) else {
                terminateFixture(exitCode: 2)
                return
            }
            let main = makeMainWindow(rect: mainRect)
            self.mainWindow = main

            if mode.installsLocalKeyMonitor {
                installLocalKeyMonitor()
            }

            main.makeKeyAndOrderFront(nil)
            main.displayIfNeeded()

            switch mode {
            case .clean:
                break
            case .sibling:
                if let rect = FixtureLayout.siblingRect(mainFrame: mainRect, in: visibleFrame) {
                    let sibling = makeSolidPanel(rect: rect, color: FixtureColors.siblingMagenta, level: .normal)
                    self.auxiliaryWindow = sibling
                    sibling.order(.below, relativeTo: main.windowNumber)
                    sibling.displayIfNeeded()
                } else {
                    terminateFixture(exitCode: 2)
                    return
                }
            case .child:
                if let rect = FixtureLayout.overlappingRect(mainFrame: mainRect, in: visibleFrame) {
                    let child = makeSolidPanel(rect: rect, color: FixtureColors.childYellow, level: .normal)
                    self.auxiliaryWindow = child
                    main.addChildWindow(child, ordered: .above)
                    child.displayIfNeeded()
                } else {
                    terminateFixture(exitCode: 2)
                    return
                }
            case .overlap:
                if let rect = FixtureLayout.overlappingRect(mainFrame: mainRect, in: visibleFrame) {
                    let overlap = makeSolidPanel(rect: rect, color: FixtureColors.siblingMagenta, level: .floating)
                    self.auxiliaryWindow = overlap
                    overlap.order(.above, relativeTo: main.windowNumber)
                    overlap.displayIfNeeded()
                } else {
                    terminateFixture(exitCode: 2)
                    return
                }
            case .foreign:
                break
            }

            main.makeKey()
            main.makeMain()
            if #available(macOS 14.0, *) {
                NSApp.activate()
            } else {
                NSApp.activate(ignoringOtherApps: true)
            }
        }

        scheduleReadyCheck()
    }

    func windowDidResignKey(_ notification: Notification) {
        escapeTracker.reset()
    }

    func applicationDidResignActive(_ notification: Notification) {
        escapeTracker.reset()
    }

    func applicationWillTerminate(_ notification: Notification) {
        cleanupResources()
    }

    private func makeMainWindow(rect: CGRect) -> KeyBorderlessWindow {
        let window = KeyBorderlessWindow(
            contentRect: rect,
            styleMask: [.borderless],
            backing: .buffered,
            defer: false
        )
        configureCommonWindow(window, backgroundColor: FixtureColors.nsColor(FixtureColors.bottomLeftBlue))
        window.level = .normal
        window.delegate = self
        let view = QuadrantView(frame: NSRect(origin: .zero, size: rect.size))
        view.autoresizingMask = []
        window.contentView = view
        window.setFrame(rect, display: false)
        return window
    }

    private func makeSolidPanel(rect: CGRect, color: CGColor, level: NSWindow.Level) -> NonKeySolidPanel {
        let panel = NonKeySolidPanel(
            contentRect: rect,
            styleMask: [.borderless, .nonactivatingPanel],
            backing: .buffered,
            defer: false
        )
        configureCommonWindow(panel, backgroundColor: FixtureColors.nsColor(color))
        panel.level = level
        panel.becomesKeyOnlyIfNeeded = false
        panel.hidesOnDeactivate = false
        let view = SolidColorView(frame: NSRect(origin: .zero, size: rect.size), color: color)
        view.autoresizingMask = []
        panel.contentView = view
        panel.setFrame(rect, display: false)
        return panel
    }

    private func configureCommonWindow(_ window: NSWindow, backgroundColor: NSColor) {
        window.title = ""
        window.isOpaque = true
        window.alphaValue = 1.0
        window.backgroundColor = backgroundColor
        window.colorSpace = .sRGB
        window.hasShadow = false
        window.isRestorable = false
        window.isReleasedWhenClosed = false
        window.isMovable = false
        window.isMovableByWindowBackground = false
        window.hidesOnDeactivate = false
        window.animationBehavior = .none
    }

    private func installLocalKeyMonitor() {
        guard keyMonitor == nil else { return }
        keyMonitor = NSEvent.addLocalMonitorForEvents(matching: .keyDown) { [weak self] event in
            guard let self else { return event }
            if event.isARepeat {
                return event
            }
            let nowNs = DispatchTime.now().uptimeNanoseconds
            let shouldTerminate = self.escapeTracker.recordKeyDown(
                keyCode: event.keyCode,
                isRepeat: event.isARepeat,
                nowNs: nowNs
            )
            if shouldTerminate {
                self.terminateFixture(exitCode: 0)
                return nil
            }
            return event
        }
    }

    private func scheduleReadyCheck() {
        DispatchQueue.main.asyncAfter(deadline: .now() + .milliseconds(FixtureConstants.readyPollIntervalMs)) { [weak self] in
            guard let self, !self.isTerminating, !self.didEmitReady else { return }
            guard let window = self.mainWindow else {
                self.terminateFixture(exitCode: 2)
                return
            }

            let windowNumber = window.windowNumber
            let hasValidID = windowNumber > 0
            let focusReady = !self.mode.activatesApplication
                || (NSApp.isActive && window.isKeyWindow && NSApp.keyWindow === window)

            if hasValidID && (focusReady || self.readyTicks >= FixtureConstants.maxActivationWaitTicks) {
                self.emitReady(windowID: CGWindowID(windowNumber))
            } else {
                self.readyTicks += 1
                self.scheduleReadyCheck()
            }
        }
    }

    private func emitReady(windowID: CGWindowID) {
        guard !didEmitReady, !isTerminating else { return }
        guard let line = FixtureProtocol.formatReadyLine(windowID: windowID) else {
            terminateFixture(exitCode: 2)
            return
        }
        originalMainWindowID = windowID
        didEmitReady = true
        FixtureProtocol.writeAll(to: STDOUT_FILENO, string: line)
        // Start stdin reader strictly after emitting the initial CGWindowID handshake line
        // so 'P' responses can never precede the ready line.
        startStdinReader()
    }

    private func startStdinReader() {
        DispatchQueue.global(qos: .utility).async { [weak self] in
            var buffer = [UInt8](repeating: 0, count: 64)
            while true {
                let bytesRead = buffer.withUnsafeMutableBufferPointer { raw in
                    Darwin.read(STDIN_FILENO, raw.baseAddress, raw.count)
                }
                if bytesRead > 0 {
                    let pingCount = buffer.withUnsafeBufferPointer { raw in
                        FixtureProtocol.countPingBytes(
                            in: UnsafeBufferPointer(start: raw.baseAddress, count: bytesRead)
                        )
                    }
                    for _ in 0..<pingCount {
                        DispatchQueue.main.async { [weak self] in
                            self?.handlePing()
                        }
                    }
                } else if bytesRead == 0 {
                    DispatchQueue.main.async { [weak self] in
                        self?.terminateFixture(exitCode: 0)
                    }
                    break
                } else if errno == EINTR {
                    continue
                } else {
                    DispatchQueue.main.async { [weak self] in
                        self?.terminateFixture(exitCode: 0)
                    }
                    break
                }
            }
        }
    }

    private func handlePing() {
        guard !isTerminating, didEmitReady else { return }
        let snapshot = makePingSnapshot()
        FixtureProtocol.writeAll(to: STDOUT_FILENO, string: snapshot.responseLine)
    }

    private func makePingSnapshot() -> PingSnapshot {
        guard let window = mainWindow else {
            return PingSnapshot(
                monitorInstalled: keyMonitor != nil,
                isMainKey: false,
                isAppActive: NSApp.isActive,
                isWindowVisible: false,
                isNotMinimized: false,
                hasNoAttachedSheet: false,
                originalWindowID: originalMainWindowID,
                currentWindowID: 0
            )
        }
        let currentID: CGWindowID = window.windowNumber > 0 ? CGWindowID(window.windowNumber) : 0
        return PingSnapshot(
            monitorInstalled: keyMonitor != nil,
            isMainKey: window.isKeyWindow && NSApp.keyWindow === window,
            isAppActive: NSApp.isActive,
            isWindowVisible: window.isVisible,
            isNotMinimized: !window.isMiniaturized,
            hasNoAttachedSheet: window.attachedSheet == nil && window.sheets.isEmpty,
            originalWindowID: originalMainWindowID,
            currentWindowID: currentID
        )
    }

    private func installTimeoutTimer() {
        let timer = DispatchSource.makeTimerSource(queue: .main)
        timer.schedule(deadline: .now() + .seconds(FixtureConstants.timeoutSeconds))
        timer.setEventHandler { [weak self] in
            self?.terminateFixture(exitCode: 0)
        }
        timer.resume()
        self.timeoutSource = timer
    }

    private func installTerminationSignals() {
        for sig in [SIGTERM, SIGINT] {
            Darwin.signal(sig, SIG_IGN)
            let source = DispatchSource.makeSignalSource(signal: sig, queue: .main)
            source.setEventHandler { [weak self] in
                self?.terminateFixture(exitCode: 0)
            }
            source.resume()
            signalSources.append(source)
        }
    }

    private func cleanupResources() {
        if let monitor = keyMonitor {
            NSEvent.removeMonitor(monitor)
            keyMonitor = nil
        }
        escapeTracker.reset()
        timeoutSource?.cancel()
        timeoutSource = nil
        for source in signalSources {
            source.cancel()
        }
        signalSources.removeAll()
        if let aux = auxiliaryWindow {
            if mode == .child {
                mainWindow?.removeChildWindow(aux)
            }
            aux.orderOut(nil)
            auxiliaryWindow = nil
        }
        if let main = mainWindow {
            main.orderOut(nil)
            mainWindow = nil
        }
    }

    private func terminateFixture(exitCode: Int32) {
        guard !isTerminating else { return }
        isTerminating = true
        cleanupResources()
        Darwin._exit(exitCode)
    }
}

#if !FIXTURE_TESTING
@main
#endif
enum FixtureMain {
    @MainActor
    static func main() {
        guard let mode = FixtureMode.parse(arguments: CommandLine.arguments) else {
            Darwin.exit(2)
        }
        let app = NSApplication.shared
        let delegate = FixtureAppDelegate(mode: mode)
        app.delegate = delegate
        withExtendedLifetime(delegate) {
            app.run()
        }
    }
}
