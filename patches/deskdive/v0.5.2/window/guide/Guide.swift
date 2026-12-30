import AppKit
import CoreMedia
import CryptoKit
import ScreenCaptureKit

enum Block: String, Error {
  case identity, policy, permission, selection, focus, stale, geometry, capture, hud, timeout,
    stopped, stop_probe
}

struct Target: Equatable {
  let pid: Int32
  let birth: UInt64
  let id: CGWindowID
  let frame: CGRect
  let scale: CGFloat
  let display: CGDirectDisplayID
}

struct Exercise {
  static func fresh(_ time: CMTime, from start: CMTime, to end: CMTime) -> Bool {
    time.isNumeric && start <= time && time <= end && (end - start).seconds <= 1
  }
  var tested = false
  var started = false
  var lastEscape: TimeInterval?
  mutating func escape(_ time: TimeInterval) -> Bool {
    guard let previous = lastEscape, time > previous, time - previous <= 0.35 else {
      lastEscape = time
      return false
    }
    lastEscape = nil
    if tested { return true }
    tested = true
    return false
  }
  mutating func start() {
    if tested { started = true }
  }
}

@MainActor final class Guide: NSObject {
  let parent = Int32(ProcessInfo.processInfo.environment["NS_GUIDE_PARENT"] ?? "") ?? 0
  var localMonitor: Any?
  var changed = false
  var selected = false
  let panel = NSPanel(
    contentRect: NSRect(x: 0, y: 0, width: 430, height: 155),
    styleMask: [.titled, .nonactivatingPanel], backing: .buffered, defer: false)
  let label = NSTextField(wrappingLabelWithString: "")
  let advance = NSButton()
  var monitor: Any?
  var target: Target?
  var exercise = Exercise()
  var requested = 0, accepted = 0
  var previous: SHA256.Digest?
  var confirming = false
  var ready = false

  func finish(_ error: Block?) -> Never {
    if let monitor { NSEvent.removeMonitor(monitor) }
    if let localMonitor { NSEvent.removeMonitor(localMonitor) }
    panel.orderOut(nil)
    let data: [String: Any] = [
      "source": "window", "reason": error?.rawValue ?? "ok",
      "requested": requested, "accepted": accepted, "confirmed": error == nil,
    ]
    FileHandle.standardOutput.write(try! JSONSerialization.data(withJSONObject: data))
    exit(error == nil ? 0 : 4)
  }
  @objc func stop() { finish(.stopped) }
  @objc func nextStep() {
    guard ready && exercise.tested else { return }
    if exercise.started {
      guard advance.isEnabled, accepted >= 2, changed, selected else { return }
      confirming = true
    } else {
      exercise.start()
      advance.title = "Confirm completion"
      advance.isEnabled = false
      label.stringValue = "Checking the empty document. Wait for the next step."
    }
  }
  func show() throws {
    panel.title = "NorthStar Guide · TextEdit · Untitled"
    panel.level = .floating
    panel.hidesOnDeactivate = false
    panel.isFloatingPanel = true
    label.frame = NSRect(x: 16, y: 65, width: 395, height: 78)
    label.font = .systemFont(ofSize: 15)
    label.stringValue =
      "Focus the new empty plain-text TextEdit document. Press Escape twice to test Stop before Start."
    advance.frame = NSRect(x: 12, y: 15, width: 235, height: 36)
    advance.title = "Start with this document"
    advance.isEnabled = false
    advance.target = self
    advance.action = #selector(nextStep)
    let stop = NSButton(title: "Stop", target: self, action: #selector(stop))
    stop.frame = NSRect(x: 275, y: 15, width: 135, height: 36)
    for control in [label, advance, stop] as [NSView] { panel.contentView?.addSubview(control) }
    advance.setAccessibilityHelp(
      "Control Option Command G to start or confirm. Double Escape to stop.")
    stop.setAccessibilityHelp("Stop this Guide without closing TextEdit.")
    if let screen = NSScreen.main {
      panel.setFrameTopLeftPoint(
        NSPoint(x: screen.visibleFrame.minX + 10, y: screen.visibleFrame.maxY - 10))
    }
    localMonitor = NSEvent.addLocalMonitorForEvents(matching: .keyDown) { [weak self] event in
      if event.keyCode == 53 && !event.isARepeat { self?.stop() }
      return event
    }
    panel.orderFrontRegardless()
    monitor = NSEvent.addGlobalMonitorForEvents(matching: .keyDown) { [weak self] event in
      guard let self, !event.isARepeat,
        event.keyCode == 53
          || (event.keyCode == 5
            && event.modifierFlags.intersection(.deviceIndependentFlagsMask) == [
              .control, .option, .command,
            ])
      else { return }
      guard self.ready, let target = self.target else { return }
      guard let active = try? self.identity(), active == (target.pid, target.birth) else {
        self.finish(.focus)
      }
      if event.keyCode == 5 {
        if self.advance.isEnabled { self.nextStep() }
        return
      }
      if self.exercise.escape(event.timestamp) { self.finish(.stopped) }
      if self.exercise.tested && !self.exercise.started {
        self.label.stringValue =
          "Stop tested. Start only for this new, empty plain-text document. Double Escape stops Guide."
        self.advance.isEnabled = true
      }
    }
    guard monitor != nil, localMonitor != nil else { throw Block.stop_probe }
  }

  func identity() throws -> (Int32, UInt64) {
    guard parent > 1, kill(parent, 0) == 0 else { throw Block.stopped }
    guard CGPreflightScreenCaptureAccess(), AXIsProcessTrusted() else { throw Block.permission }
    guard panel.isVisible, panel.occlusionState.contains(.visible) else { throw Block.hud }
    guard let app = NSWorkspace.shared.frontmostApplication, app.isActive, !app.isHidden,
      app.bundleIdentifier == "com.apple.TextEdit", ns_textedit() == 1,
      NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.TextEdit").count
        == 1
    else { throw Block.focus }
    let pid = app.processIdentifier
    let birth = verified_birth(
      pid, "/System/Applications/TextEdit.app/Contents/MacOS/TextEdit",
      #"anchor apple and identifier "com.apple.TextEdit""#)
    guard birth > 0 else { throw Block.identity }
    return (pid, birth)
  }

  // Query document metadata only. Never request AXValue or selected text.
  func document(_ pid: Int32) throws {
    let app = AXUIElementCreateApplication(pid)
    AXUIElementSetMessagingTimeout(app, 0.25)
    var windows: CFTypeRef?
    guard AXUIElementCopyAttributeValue(app, kAXWindowsAttribute as CFString, &windows) == .success,
      let list = windows as? [AXUIElement], list.count == 1
    else { throw Block.selection }
    var children: CFTypeRef?
    guard
      AXUIElementCopyAttributeValue(list[0], kAXChildrenAttribute as CFString, &children)
        == .success,
      let elements = children as? [AXUIElement]
    else { throw Block.selection }
    for child in elements {
      var role: CFTypeRef?
      guard AXUIElementCopyAttributeValue(child, kAXRoleAttribute as CFString, &role) == .success,
        let name = role as? String, name != kAXSheetRole, name != kAXWindowRole
      else { throw Block.selection }
    }
    var url: CFTypeRef?
    guard AXUIElementCopyAttributeValue(list[0], kAXDocumentAttribute as CFString, &url) == .noValue
    else { throw Block.selection }
    var focused: CFTypeRef?
    guard
      AXUIElementCopyAttributeValue(app, kAXFocusedUIElementAttribute as CFString, &focused)
        == .success,
      let focused, CFGetTypeID(focused) == AXUIElementGetTypeID()
    else { throw Block.selection }
    let editor = focused as! AXUIElement
    var role: CFTypeRef?
    var count: CFTypeRef?
    guard AXUIElementCopyAttributeValue(editor, kAXRoleAttribute as CFString, &role) == .success,
      role as? String == kAXTextAreaRole,
      AXUIElementCopyAttributeValue(editor, kAXNumberOfCharactersAttribute as CFString, &count)
        == .success,
      let length = count as? Int, (0...9).contains(length), accepted > 0 || length == 0
    else { throw Block.selection }
    var range: CFTypeRef?
    var selection = CFRange()
    guard
      AXUIElementCopyAttributeValue(editor, kAXSelectedTextRangeAttribute as CFString, &range)
        == .success,
      let range, CFGetTypeID(range) == AXValueGetTypeID(),
      AXValueGetValue(range as! AXValue, .cfRange, &selection)
    else { throw Block.selection }
    selected = length == 9 && selection.location == 0 && selection.length == 9
  }

  func snapshot() async throws -> (Target, SCContentFilter) {
    let (pid, birth) = try identity()
    let content = try await SCShareableContent.excludingDesktopWindows(
      true, onScreenWindowsOnly: false)
    let windows = content.windows.filter { $0.owningApplication?.processID == pid }
    guard windows.count == 1, let w = windows.first, w.windowID != 0, w.windowLayer == 0,
      w.owningApplication?.bundleIdentifier == "com.apple.TextEdit", w.isActive, w.isOnScreen,
      w.title == "Untitled" || (accepted > 0 && w.title == "Untitled — Edited")
    else { throw Block.selection }
    for other in content.windows where other.isOnScreen && other.frame.intersects(w.frame) {
      guard let owner = other.owningApplication else { throw Block.selection }
      guard owner.bundleIdentifier.withCString({ ns_policy($0) }) != 2 else { throw Block.policy }
    }
    let filter = SCContentFilter(desktopIndependentWindow: w)
    let scale = CGFloat(filter.pointPixelScale)
    guard filter.style == .window, filter.contentRect.size == w.frame.size,
      content.displays.count == 1, NSScreen.screens.count == 1,
      content.displays[0].displayID == CGMainDisplayID(),
      content.displays[0].frame == NSScreen.screens[0].frame,
      NSScreen.screens[0].backingScaleFactor == scale, content.displays[0].frame.contains(w.frame),
      [1, 2].contains(scale), w.frame == w.frame.integral, w.frame.width >= 200,
      w.frame.height >= 100,
      w.frame.width * scale <= 4096, w.frame.height * scale <= 4096
    else { throw Block.geometry }
    let current = Target(
      pid: pid, birth: birth, id: w.windowID, frame: w.frame, scale: scale,
      display: content.displays[0].displayID)
    if let target, target != current { throw Block.stale }
    try document(pid)
    guard try identity() == (pid, birth) else { throw Block.stale }
    return (current, filter)
  }

  func sample(_ binding: Target, _ filter: SCContentFilter) async throws {
    let config = SCStreamConfiguration()
    config.width = Int(binding.frame.width * binding.scale)
    config.height = Int(binding.frame.height * binding.scale)
    config.showsCursor = false
    config.showMouseClicks = false
    config.includeChildWindows = false
    config.ignoreShadowsSingleWindow = true
    config.capturesAudio = false
    config.captureMicrophone = false
    guard requested < 120, exercise.started && exercise.tested else { throw Block.policy }
    requested += 1
    config.pixelFormat = kCVPixelFormatType_32BGRA
    let digest = try await Self.activity(filter, config)
    let (after, _) = try await snapshot()
    guard binding == after else { throw Block.stale }
    if accepted == 0 {
      label.stringValue =
        "Type NORTHSTAR, select it and confirm when done. Double Escape stops Guide."
    }
    if let previous, previous != digest {
      changed = true
      label.stringValue =
        "Window changed. Type NORTHSTAR, select it and confirm when done. Double Escape stops Guide."
    }
    previous = digest
    accepted += 1
    advance.isEnabled = accepted >= 2 && changed && selected
  }

  static func activity(_ filter: SCContentFilter, _ config: SCStreamConfiguration) async throws
    -> SHA256.Digest
  {
    let width = config.width
    let height = config.height
    let clock = CMClockGetHostTimeClock()
    let start = CMClockGetTime(clock)
    return try await withCheckedThrowingContinuation { continuation in
      SCScreenshotManager.captureSampleBuffer(contentFilter: filter, configuration: config) {
        frame, error in
        guard let frame, error == nil, frame.isValid, frame.dataReadiness == .ready,
          Exercise.fresh(frame.presentationTimeStamp, from: start, to: CMClockGetTime(clock)),
          let info = CMSampleBufferGetSampleAttachmentsArray(frame, createIfNecessary: false)
            as? [[SCStreamFrameInfo: Any]],
          info.count == 1, info[0][.status] as? Int == SCFrameStatus.complete.rawValue,
          let pixels = frame.imageBuffer, CVPixelBufferGetWidth(pixels) == width,
          CVPixelBufferGetHeight(pixels) == height,
          CVPixelBufferGetPixelFormatType(pixels) == kCVPixelFormatType_32BGRA,
          CVPixelBufferLockBaseAddress(pixels, .readOnly) == kCVReturnSuccess
        else {
          continuation.resume(throwing: Block.stale)
          return
        }
        defer { CVPixelBufferUnlockBaseAddress(pixels, .readOnly) }
        guard let bytes = CVPixelBufferGetBaseAddress(pixels) else {
          continuation.resume(throwing: Block.capture)
          return
        }
        let digest = SHA256.hash(
          data: Data(
            bytesNoCopy: bytes, count: CVPixelBufferGetBytesPerRow(pixels) * height,
            deallocator: .none))
        continuation.resume(returning: digest)
      }
    }
  }

  func run() async throws {
    guard NSUserName() == "nswindowtest", getuid() == geteuid(), getgid() == getegid(),
      getppid() == 1, parent > 1, ns_textedit() == 1
    else {
      throw Block.policy
    }
    guard CGPreflightScreenCaptureAccess(), AXIsProcessTrusted() else { throw Block.permission }
    try show()
    while true {
      try await Task.sleep(for: .milliseconds(500))
      if !ready && NSWorkspace.shared.frontmostApplication?.bundleIdentifier != "com.apple.TextEdit"
      {
        continue
      }
      let started = exercise.started
      let (binding, filter) = try await snapshot()
      target = binding
      ready = true
      if confirming {
        guard selected && changed else { throw Block.stale }
        finish(nil)
      }
      if started { try await sample(binding, filter) }
    }
  }
}

#if !GUIDE_TEST
  @main struct Main {
    @MainActor static func main() {
      guard Array(CommandLine.arguments.dropFirst()) == ["guide", "--json"] else { exit(2) }
      let app = NSApplication.shared
      app.setActivationPolicy(.accessory)
      let guide = Guide()
      DispatchQueue.main.asyncAfter(deadline: .now() + 59) { guide.finish(.timeout) }
      let parent = guide.parent
      DispatchQueue.global().async {
        for _ in 0..<240 {
          usleep(250000)
          if parent <= 1 || kill(parent, 0) != 0 {
            DispatchQueue.main.async { guide.finish(.stopped) }
            usleep(250000)
            exit(4)
          }
        }
        exit(4)
      }
      Task { @MainActor in
        do { try await guide.run() } catch let failure as Block { guide.finish(failure) } catch {
          guide.finish(.capture)
        }
      }
      app.run()
    }
  }
#endif
