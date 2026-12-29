import AppKit
import CryptoKit
import ScreenCaptureKit

enum Refusal: String, Error {
    case usage, permission, unsupported, policy, identity, handshake, focus, excluded, selection
    case geometry, stale, capture, pattern, hud, stopped, timeout, scenario
}

func require(_ condition: Bool, _ reason: Refusal) throws {
    if !condition { throw reason }
}

struct Binding: Equatable {
    let pid: Int32
    let birth: UInt64
    let id: CGWindowID
    let display: CGDirectDisplayID
    let frame: CGRect
    let content: CGRect
    let scale: CGFloat
    let width: Int
    let height: Int

    func validate() throws {
        try require(pid > 0 && birth > 0 && id != 0 && display != 0, .identity)
        try require(scale == 2 && frame.size == CGSize(width:480,height:320) &&
                    content.size == frame.size && frame == frame.integral &&
                    width == 960 && height == 640, .geometry)
    }
}

func unique<T>(_ matches: [T]) throws -> T {
    guard matches.count == 1, let value = matches.first else { throw Refusal.selection }
    return value
}

func allowed(_ name: String) throws {
    guard !name.utf8.contains(0) else { throw Refusal.identity }
    let decision = name.withCString { ns_policy($0) }
    try require(decision == 1, decision == 2 ? .excluded : .policy)
}

func handshake(_ line: String) throws -> UInt32 {
    guard let id = UInt32(line), id != 0, String(id) == line else { throw Refusal.handshake }
    return id
}

// A late or stale result is dropped here before pattern validation or delivery.
@MainActor func guardedFrame<T>(_ snapshot: () async throws -> Binding,
                                _ acquire: (Binding) async throws -> T,
                                _ deliver: (T) throws -> Void,
                                deadline: ContinuousClock.Instant) async throws {
    let before = try await snapshot()
    try before.validate()
    try require(.now < deadline, .timeout)
    let frame = try await acquire(before)
    let after = try await snapshot()
    try require(before == after, .stale)
    try require(.now < deadline, .timeout)
    try deliver(frame)
}

@MainActor final class Fixture {
    let child = Process()
    let input = Pipe()
    let output = Pipe()
    let url: URL
    let pin: Pin
    var id: UInt32 = 0
    var birth: UInt64 = 0
    var pid: Int32 { child.processIdentifier }

    init(_ pin: Pin) {
        self.pin = pin
        url = Bundle.main.executableURL!.deletingLastPathComponent()
            .appendingPathComponent(pin.name + ".app/Contents/MacOS/" + pin.name)
    }

    func readLineBounded() throws -> String {
        let fd = output.fileHandleForReading.fileDescriptor
        var poller = pollfd(fd:fd,events:Int16(POLLIN),revents:0)
        var bytes = [UInt8]()
        let deadline = ContinuousClock.now.advanced(by:.seconds(4))
        while bytes.count <= 10 && .now < deadline {
            var byte: UInt8 = 0
            try require(poll(&poller,1,4000) == 1 && read(fd,&byte,1) == 1, .stopped)
            if byte == 10 { return String(decoding: bytes, as: UTF8.self) }
            bytes.append(byte)
        }
        throw Refusal.handshake
    }

    func verifyFile() throws {
        try require(url.resolvingSymlinksInPath().path == url.path, .identity)
        let digest = SHA256.hash(data:try Data(contentsOf:url)).map{String(format:"%02x",$0)}.joined()
        try require(digest == pin.digest, .identity)
    }

    func verifyProcess() throws -> UInt64 {
        try verifyFile()
        try require(child.isRunning, .stopped)
        let stamp = verified_birth(pid,url.path,pin.requirement)
        guard let app = NSRunningApplication(processIdentifier: pid) else { throw Refusal.identity }
        try require(app.bundleIdentifier == pin.bundle && stamp != 0 &&
                    (birth == 0 || birth == stamp), .identity)
        return stamp
    }

    func launch(_ mode: String) throws {
        try verifyFile()
        child.executableURL = url
        child.arguments = [mode]
        child.standardInput = input
        child.standardOutput = output
        child.standardError = FileHandle.nullDevice
        try child.run()
        id = try handshake(readLineBounded())
        birth = try verifyProcess()
    }

    func ping() throws {
        _ = try verifyProcess()
        try input.fileHandleForWriting.write(contentsOf:Data([80]))
        try require(try readLineBounded() == "K", .stopped)
    }

    func close() {
        try? input.fileHandleForWriting.close()
        if child.isRunning { child.terminate() }
    }
}

@MainActor final class Session {
    let target = Fixture(targetPin)
    let foreign = Fixture(foreignPin)
    var hud: NSPanel?
    var first: Binding?
    var filter: SCContentFilter?
    var scenario = "clean"
    var requested = 0
    var accepted = 0
    let deadline = ContinuousClock.now.advanced(by:.seconds(20))

    func close() {
        hud?.orderOut(nil)
        target.close()
        foreign.close()
    }

    func checkFocus() throws {
        guard let app = NSWorkspace.shared.frontmostApplication, let name = app.bundleIdentifier else { throw Refusal.focus }
        if name.withCString({ns_policy($0)}) == 2 { throw Refusal.excluded }
        try require(app.processIdentifier == target.pid && !app.isHidden && app.isActive, .focus)
        try allowed(name)
    }

    func snapshot() async throws -> Binding {
        try require(CGPreflightScreenCaptureAccess(), .permission)
        try checkFocus()
        try target.ping()
        let content = try await SCShareableContent.excludingDesktopWindows(true,onScreenWindowsOnly:true)
        try checkFocus()
        try target.ping()
        let display = try unique(content.displays)
        let screen = try unique(NSScreen.screens)
        let window = try unique(content.windows.filter { $0.windowID == target.id })
        guard let owner = window.owningApplication else { throw Refusal.identity }
        try allowed(owner.bundleIdentifier)
        try require(window.isOnScreen && window.isActive && window.windowLayer == 0 &&
                    owner.processID == target.pid, .selection)
        try require(display.displayID == CGMainDisplayID() && CGDisplayIsBuiltin(display.displayID) != 0 &&
                    display.frame == screen.frame && display.frame.contains(window.frame) &&
                    screen.backingScaleFactor == 2 && display.frame.origin == .zero, .geometry)
        if ["sibling","overlap","child","foreign"].contains(scenario) {
            let other = scenario == "foreign" ? foreign : target
            _ = try other.verifyProcess()
            let markers = content.windows.filter {
                $0.owningApplication?.processID == other.pid && $0.windowID != target.id &&
                $0.isOnScreen && $0.frame.size == CGSize(width:160,height:160)
            }
            try require(markers.count == 1 && markers[0].frame.intersects(window.frame) == (scenario != "sibling"),.scenario)
        }
        let f = SCContentFilter(desktopIndependentWindow: window)
        try require(f.style == .window, .selection)
        let scale = CGFloat(f.pointPixelScale)
        try require(scale == 2 && f.contentRect.size == CGSize(width:480,height:320), .geometry)
        let binding = Binding(pid:target.pid,birth:target.birth,id:target.id,display:display.displayID,
                              frame:window.frame,content:f.contentRect,scale:scale,
                              width:Int(f.contentRect.width * scale),height:Int(f.contentRect.height * scale))
        try binding.validate()
        if let first { try require(first == binding,.stale) } else { first = binding }
        filter = f
        return binding
    }

    func capture(_ b: Binding) async throws -> CGImage {
        guard let filter else { throw Refusal.selection }
        self.filter = nil
        let config = SCStreamConfiguration()
        config.width=b.width
        config.height=b.height
        config.showsCursor=false
        config.showMouseClicks=false
        config.includeChildWindows=false
        config.ignoreShadowsSingleWindow=true
        config.capturesAudio=false
        config.captureMicrophone=false
        config.shouldBeOpaque=false
        try checkFocus()
        try target.ping()
        try require(CGPreflightScreenCaptureAccess(),.permission)
        requested += 1
        let image = try await SCScreenshotManager.captureImage(contentFilter:filter,configuration:config)
        try require(image.width == b.width && image.height == b.height,.geometry)
        return image
    }

    func verify(_ image: CGImage) throws {
        var rgba = [UInt8](repeating:0,count:960*640*4)
        try rgba.withUnsafeMutableBytes { data in
            guard let ctx = CGContext(data:data.baseAddress,width:960,height:640,bitsPerComponent:8,
                bytesPerRow:960*4,space:CGColorSpace(name:CGColorSpace.sRGB)!,
                bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue)
            else { throw Refusal.geometry }
            let bounds = CGRect(x:0,y:0,width:960,height:640)
            ctx.setFillColor(gray:0,alpha:1)
            ctx.fill(bounds)
            ctx.draw(image,in:bounds)
            ctx.flush()
            try require(ns_pattern(data.bindMemory(to:UInt8.self).baseAddress,data.count) == 1,.pattern)
        }
        accepted += 1
    }

    func observe() async throws {
        try await guardedFrame(snapshot,capture,verify,deadline:deadline)
        filter = nil
    }

    func showHUD() throws {
        guard let b=first, let screen=NSScreen.screens.first else {throw Refusal.geometry}
        let rect = CGRect(x:b.frame.minX,y:screen.frame.maxY-b.frame.maxY,width:b.frame.width,height:b.frame.height)
        let box = CGRect(x:rect.minX+30,y:rect.midY-23,width:420,height:46)
        try require(rect.contains(box) && screen.visibleFrame.contains(rect),.geometry)
        let panel=NSPanel(contentRect:box,styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
        panel.isOpaque=true
        panel.ignoresMouseEvents=true
        panel.level = .floating
        panel.backgroundColor = .black
        panel.hasShadow=false
        let label=NSTextField(labelWithString:"NorthStar Guide  •  Press Esc twice to stop")
        label.font = .boldSystemFont(ofSize:16)
        label.textColor = .white
        label.sizeToFit()
        label.setFrameOrigin(NSPoint(x:18,y:12))
        panel.contentView!.addSubview(label)
        hud=panel
        panel.orderFrontRegardless()
    }
}
