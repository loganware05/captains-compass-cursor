import AppKit
import CoreMedia
import CryptoKit
import ScreenCaptureKit

enum Block: String, Error {
  case post_multiple_layer_zero, post_multiple_surfaces, post_window_lost
  case ax_bounds_unreadable, ax_bounds_mismatch, ax_owner_unreadable, ax_owner_mismatch,
    frame_stop_timeout, frame_stop_error, frame_unchanged
  case frame_error, frame_invalid, frame_unready, frame_time_invalid, frame_before_request,
    frame_future, frame_timeout, frame_attachments, frame_status, frame_incomplete, frame_image,
    frame_dimensions, frame_format, frame_lock, frame_layout, frame_address, frame_start,
    frame_stop, binding_changed, binding_identity, confirmation_changed
  case identity, policy, permission, selection, focus, stale, geometry, capture, hud, timeout,
    stopped, stop_probe
  case window_missing, window_multiple, window_hidden_extra, window_auxiliary, window_owner,
    window_inactive, window_title, overlap_owner, ax_windows, ax_binding, ax_children, ax_sheet,
    ax_document_saved, ax_document_unknown, ax_focus, ax_role, ax_length, ax_not_empty, ax_range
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
  // Hidden surfaces are never eligible. The AX check separately requires one
  // document, including minimized windows, and an exact match to the focused editor.
  static func visibleIndex(_ visible: [Bool]) throws -> Int {
    guard let index = visible.firstIndex(of: true) else { throw Block.window_missing }
    guard index == visible.lastIndex(of: true) else { throw Block.window_multiple }
    return index
  }
  static func checkInventory(target: CGWindowID, visible: [(id: CGWindowID, layer: Int)]) throws {
    guard visible.contains(where: { $0.id == target }) else { throw Block.post_window_lost }
    guard visible.count == 1 else {
      throw visible.filter({ $0.layer == 0 }).count > 1
        ? Block.post_multiple_layer_zero : Block.post_multiple_surfaces
    }
  }

  // No retry on ambiguity. A failed observation invalidates the entire sample.
  @MainActor static func verifyAfterCapture(
    _ original: Target, stream: Bool,
    snapshot: () async throws -> Target,
    pause: () async throws -> Void = { try await Task.sleep(for: .milliseconds(100)) }
  ) async throws {
    for index in 0..<(stream ? 5 : 1) {
      if index > 0 { try await pause() }
      guard try await snapshot() == original else { throw Block.binding_changed }
    }
  }

  static func needsSample(started: Bool, accepted: Int, selected: Bool) -> Bool {
    started && (accepted == 0 || (accepted == 1 && selected))
  }
  static func canConfirm(accepted: Int, changed: Bool, selected: Bool) -> Bool {
    accepted >= 2 && changed && selected
  }
  static func fresh(_ time: CMTime, from start: CMTime, to end: CMTime) -> Bool {
    Sample.timeFailure(time, start: start, end: end) == nil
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
    contentRect: NSRect(x: 0, y: 0, width: 430, height: 190),
    styleMask: [.titled, .nonactivatingPanel], backing: .buffered, defer: false)
  let label = NSTextField(wrappingLabelWithString: "")
  let advance = NSButton()
  let singleFrame = NSButton(
    checkboxWithTitle: "Use one-frame stream for this trial", target: nil, action: nil)
  var useStream = false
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
      useStream = singleFrame.state == .on
      singleFrame.isEnabled = false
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
    panel.collectionBehavior = [.moveToActiveSpace, .fullScreenAuxiliary]
    panel.isFloatingPanel = true
    label.frame = NSRect(x: 16, y: 100, width: 395, height: 78)
    label.font = .systemFont(ofSize: 15)
    label.stringValue =
      "Focus one empty Untitled plain-text document. Wait for the Escape test before typing."
    advance.frame = NSRect(x: 12, y: 15, width: 235, height: 36)
    advance.title = "Start"
    advance.bezelStyle = .rounded
    advance.isEnabled = false
    advance.target = self
    advance.action = #selector(nextStep)
    let stop = NSButton(title: "Stop", target: self, action: #selector(stop))
    stop.frame = NSRect(x: 275, y: 15, width: 135, height: 36)
    singleFrame.state = .on
    singleFrame.frame = NSRect(x: 16, y: 60, width: 395, height: 28)
    singleFrame.setAccessibilityHelp(
      "Optional. Use a separate single-window stream for each sample. No audio.")
    for control in [label, advance, stop, singleFrame] as [NSView] {
      panel.contentView?.addSubview(control)
    }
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
  func document(_ pid: Int32, frame: CGRect) throws {
    let app = AXUIElementCreateApplication(pid)
    AXUIElementSetMessagingTimeout(app, 0.25)
    var windows: CFTypeRef?
    guard AXUIElementCopyAttributeValue(app, kAXWindowsAttribute as CFString, &windows) == .success,
      let list = windows as? [AXUIElement], list.count == 1
    else { throw Block.ax_windows }
    var position: CFTypeRef?
    var size: CFTypeRef?
    var origin = CGPoint.zero
    var dimensions = CGSize.zero
    guard
      AXUIElementCopyAttributeValue(list[0], kAXPositionAttribute as CFString, &position)
        == .success,
      AXUIElementCopyAttributeValue(list[0], kAXSizeAttribute as CFString, &size) == .success,
      let position, let size, CFGetTypeID(position) == AXValueGetTypeID(),
      CFGetTypeID(size) == AXValueGetTypeID(),
      AXValueGetValue(position as! AXValue, .cgPoint, &origin),
      AXValueGetValue(size as! AXValue, .cgSize, &dimensions)
    else { throw Block.ax_bounds_unreadable }
    guard CGRect(origin: origin, size: dimensions) == frame else { throw Block.ax_bounds_mismatch }
    var children: CFTypeRef?
    guard
      AXUIElementCopyAttributeValue(list[0], kAXChildrenAttribute as CFString, &children)
        == .success,
      let elements = children as? [AXUIElement]
    else { throw Block.ax_children }
    for child in elements {
      var role: CFTypeRef?
      guard AXUIElementCopyAttributeValue(child, kAXRoleAttribute as CFString, &role) == .success,
        let name = role as? String, name != kAXSheetRole, name != kAXWindowRole
      else { throw Block.ax_sheet }
    }
    var url: CFTypeRef?
    let documentStatus = AXUIElementCopyAttributeValue(
      list[0], kAXDocumentAttribute as CFString, &url)
    guard documentStatus == .noValue && url == nil else {
      throw documentStatus == .success ? Block.ax_document_saved : Block.ax_document_unknown
    }
    var focused: CFTypeRef?
    guard
      AXUIElementCopyAttributeValue(app, kAXFocusedUIElementAttribute as CFString, &focused)
        == .success,
      let focused, CFGetTypeID(focused) == AXUIElementGetTypeID()
    else { throw Block.ax_focus }
    let editor = focused as! AXUIElement
    var owner: CFTypeRef?
    guard AXUIElementCopyAttributeValue(editor, kAXWindowAttribute as CFString, &owner) == .success,
      let owner
    else { throw Block.ax_owner_unreadable }
    guard CFEqual(owner, list[0]) else { throw Block.ax_owner_mismatch }
    var role: CFTypeRef?
    var count: CFTypeRef?
    guard AXUIElementCopyAttributeValue(editor, kAXRoleAttribute as CFString, &role) == .success,
      role as? String == kAXTextAreaRole
    else { throw Block.ax_role }
    guard
      AXUIElementCopyAttributeValue(editor, kAXNumberOfCharactersAttribute as CFString, &count)
        == .success,
      let length = count as? Int, (0...9).contains(length)
    else { throw Block.ax_length }
    guard accepted > 0 || length == 0
    else { throw Block.ax_not_empty }
    var range: CFTypeRef?
    var selection = CFRange()
    guard
      AXUIElementCopyAttributeValue(editor, kAXSelectedTextRangeAttribute as CFString, &range)
        == .success,
      let range, CFGetTypeID(range) == AXValueGetTypeID(),
      AXValueGetValue(range as! AXValue, .cfRange, &selection)
    else { throw Block.ax_range }
    selected = length == 9 && selection.location == 0 && selection.length == 9
  }

  func snapshot(afterCapture: Bool = false) async throws -> (Target, SCContentFilter) {
    let (pid, birth) = try identity()
    let content = try await SCShareableContent.excludingDesktopWindows(
      true, onScreenWindowsOnly: false)
    let windows = content.windows.filter { $0.owningApplication?.processID == pid }
    if afterCapture, let target {
      try Exercise.checkInventory(
        target: target.id,
        visible: windows.filter { $0.isOnScreen }.map { ($0.windowID, Int($0.windowLayer)) })
    }
    let w = windows[try Exercise.visibleIndex(windows.map { $0.isOnScreen })]
    guard w.windowID != 0, w.windowLayer == 0 else { throw Block.window_auxiliary }
    guard w.owningApplication?.bundleIdentifier == "com.apple.TextEdit" else {
      throw Block.window_owner
    }
    guard w.isActive, w.isOnScreen else { throw Block.window_inactive }
    guard w.title == "Untitled" || (accepted > 0 && w.title == "Untitled — Edited")
    else { throw Block.window_title }
    for other in content.windows where other.isOnScreen && other.frame.intersects(w.frame) {
      guard let owner = other.owningApplication else { throw Block.overlap_owner }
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
    if let target, target != current { throw Block.binding_changed }
    try document(pid, frame: w.frame)
    guard try identity() == (pid, birth) else { throw Block.binding_identity }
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
    guard requested == accepted, requested < 2, exercise.tested,
      Exercise.needsSample(started: exercise.started, accepted: accepted, selected: selected)
    else { throw Block.policy }
    requested += 1
    config.pixelFormat = kCVPixelFormatType_32BGRA
    let digest = try await Self.activity(filter, config, stream: useStream)
    try await Exercise.verifyAfterCapture(
      binding, stream: useStream,
      snapshot: {
        let (after, _) = try await self.snapshot(afterCapture: true)
        return after
      })
    if let previous, previous != digest { changed = true }
    previous = digest
    accepted += 1
    if accepted == 2 && !changed { throw Block.frame_unchanged }
    updatePrompt()
  }

  func updatePrompt() {
    advance.isEnabled = Exercise.canConfirm(
      accepted: accepted, changed: changed, selected: selected)
    label.stringValue =
      advance.isEnabled
      ? "Selection ready. Click Confirm completion here or press Control–Option–Command–G."
      : "Type NORTHSTAR, then press Command–A to select all nine letters. Double Escape stops Guide."
  }

  static func activity(_ filter: SCContentFilter, _ config: SCStreamConfiguration, stream: Bool)
    async throws -> SHA256.Digest
  {
    let width = config.width
    let height = config.height
    if stream {
      // The stream is scoped to one request. Only its first sample can be inspected.
      config.queueDepth = 1
      config.minimumFrameInterval = CMTime(value: 1, timescale: 1)
      return try await withCheckedThrowingContinuation { continuation in
        let request = OneFrame(width: width, height: height, reply: continuation)
        request.start(filter, config)
      }
    }
    let start = CMClockGetTime(CMClockGetHostTimeClock())
    return try await withCheckedThrowingContinuation { continuation in
      SCScreenshotManager.captureSampleBuffer(contentFilter: filter, configuration: config) {
        frame, error in
        guard let frame, error == nil else {
          continuation.resume(throwing: Block.frame_error)
          return
        }
        continuation.resume(
          with: Result { try Sample.digest(frame, start: start, width: width, height: height) })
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
      if !ready {
        label.stringValue =
          "Document ready. Press Escape twice quickly, then click Start. Wait for the typing prompt."
        ready = true
      }
      if confirming {
        guard selected && changed else { throw Block.confirmation_changed }
        finish(nil)
      }
      // While the Captain types, keep checking the binding but request no pixels.
      if Exercise.needsSample(started: started, accepted: accepted, selected: selected) {
        try await sample(binding, filter)
      } else if accepted > 0 {
        updatePrompt()
      }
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

// Both sources share the same fail-closed validation. Raw samples stay in their callback.
enum Sample {
  static func timeFailure(_ time: CMTime, start: CMTime, end: CMTime) -> Block? {
    guard time.isNumeric, start.isNumeric, end.isNumeric, start <= end,
      time.epoch == start.epoch, end.epoch == start.epoch
    else { return .frame_time_invalid }
    if time < start { return .frame_before_request }
    if time > end { return .frame_future }
    if (end - start).seconds > 1 { return .frame_timeout }
    return nil
  }
  static func checkStatus(_ attachments: [[SCStreamFrameInfo: Any]]?) throws {
    guard let attachments, attachments.count == 1 else { throw Block.frame_attachments }
    guard let code = attachments[0][.status] as? Int else { throw Block.frame_status }
    guard code == SCFrameStatus.complete.rawValue else { throw Block.frame_incomplete }
  }
  static func digest(_ frame: CMSampleBuffer, start: CMTime, width: Int, height: Int) throws
    -> SHA256.Digest
  {
    guard frame.isValid else { throw Block.frame_invalid }
    guard frame.dataReadiness == .ready else { throw Block.frame_unready }
    if let reason = timeFailure(
      frame.presentationTimeStamp, start: start, end: CMClockGetTime(CMClockGetHostTimeClock()))
    {
      throw reason
    }
    try checkStatus(
      CMSampleBufferGetSampleAttachmentsArray(frame, createIfNecessary: false)
        as? [[SCStreamFrameInfo: Any]])
    guard let pixels = frame.imageBuffer else { throw Block.frame_image }
    return try hashPixels(pixels, width: width, height: height)
  }
  static func hashPixels(_ pixels: CVPixelBuffer, width: Int, height: Int) throws -> SHA256.Digest {
    guard (1...4096).contains(width), (1...4096).contains(height),
      CVPixelBufferGetWidth(pixels) == width, CVPixelBufferGetHeight(pixels) == height
    else { throw Block.frame_dimensions }
    guard CVPixelBufferGetPixelFormatType(pixels) == kCVPixelFormatType_32BGRA else {
      throw Block.frame_format
    }
    guard CVPixelBufferLockBaseAddress(pixels, .readOnly) == kCVReturnSuccess else {
      throw Block.frame_lock
    }
    defer { CVPixelBufferUnlockBaseAddress(pixels, .readOnly) }
    guard let bytes = CVPixelBufferGetBaseAddress(pixels) else { throw Block.frame_address }
    let stride = CVPixelBufferGetBytesPerRow(pixels)
    guard stride >= width * 4, stride <= CVPixelBufferGetDataSize(pixels) / height else {
      throw Block.frame_layout
    }
    // Padding can change without a visible edit.
    var hash = SHA256()
    for row in 0..<height {
      hash.update(
        bufferPointer: UnsafeRawBufferPointer(
          start: bytes.advanced(by: row * stride), count: width * 4))
    }
    return hash.finalize()
  }
}

// Serialize callback, startup error and deadline. No frame is delivered until stop succeeds.
final class OneFrame: NSObject, SCStreamOutput, @unchecked Sendable {
  private let queue = DispatchQueue(label: "local.northstar.single-frame")
  private let width: Int, height: Int
  private var reply: CheckedContinuation<SHA256.Digest, Error>?
  private var source: SCStream?
  private var startTime = CMTime.invalid
  private var stopping = false
  private var started = false
  private var first: Result<SHA256.Digest, Error>?

  init(width: Int, height: Int, reply: CheckedContinuation<SHA256.Digest, Error>) {
    self.width = width
    self.height = height
    self.reply = reply
  }
  func start(_ filter: SCContentFilter, _ config: SCStreamConfiguration) {
    let stream = SCStream(filter: filter, configuration: config, delegate: nil)
    do { try stream.addStreamOutput(self, type: .screen, sampleHandlerQueue: queue) } catch {
      finish(.failure(Block.frame_start))
      return
    }
    source = stream
    startTime = CMClockGetTime(CMClockGetHostTimeClock())
    queue.asyncAfter(deadline: .now() + 1) { [self] in stop(.failure(Block.frame_timeout)) }
    stream.startCapture { [self] error in
      queue.async {
        guard !self.stopping else { return }
        guard error == nil else {
          self.stop(.failure(Block.frame_start))
          return
        }
        self.started = true
        if let first = self.first { self.stop(first) }
      }
    }
  }
  func stream(
    _ stream: SCStream, didOutputSampleBuffer sampleBuffer: CMSampleBuffer,
    of type: SCStreamOutputType
  ) {
    guard !stopping, first == nil, source === stream, type == .screen else { return }
    let result = Result {
      try Sample.digest(sampleBuffer, start: startTime, width: width, height: height)
    }
    first = result
    // A sample can arrive before startCapture completes. Stop after both callbacks return.
    if started { queue.async { self.stop(result) } }
  }
  private func stop(_ result: Result<SHA256.Digest, Error>) {
    guard !stopping, let source else { return }
    stopping = true
    queue.asyncAfter(deadline: .now() + 3) { [self] in finish(.failure(Block.frame_stop_timeout)) }
    source.stopCapture { [self] error in
      queue.async { self.finish(error == nil ? result : .failure(Block.frame_stop_error)) }
    }
  }
  private func finish(_ result: Result<SHA256.Digest, Error>) {
    guard let reply else { return }
    self.reply = nil
    if let source { try? source.removeStreamOutput(self, type: .screen) }
    source = nil
    reply.resume(with: result)
  }
}
