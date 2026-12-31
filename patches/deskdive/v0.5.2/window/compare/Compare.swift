import AppKit
import CoreMedia
import CryptoKit
import ScreenCaptureKit

enum CaptureMethod: String, Codable {
  case stream
  case screenshot_sample_buffer
}

enum Reason: String, Codable, Error {
  case ok
  case usage, permission, policy, identity, focus, excluded, selection, geometry
  case frame_error, frame_invalid, frame_unready, frame_time_invalid, frame_before_request,
    frame_future, frame_timeout
  case attachment_absent, attachment_empty, attachment_multiple, attachment_malformed,
    attachment_bridge_failed, attachment_status_missing, attachment_status_invalid, frame_incomplete
  case frame_image, frame_dimensions, frame_format, frame_lock, frame_layout, frame_address, pattern
  case frame_start, frame_stop, frame_stop_timeout, frame_stop_error
  case duplicate_callback, late_callback, cancelled, timeout, parent_lost, teardown_failed
  case binding_changed, post_window_lost, post_multiple_layer_zero, post_multiple_surfaces,
    observation_incomplete
  case unsupported, capture
}

enum GateDecision: String, Codable {
  case inconclusive
  case reject_candidate
  case eligible_for_further_evaluation
}

enum ObservationCoverage: String, Codable {
  case complete
  case incomplete
  case unknown
}

enum CleanupOutcome: String, Codable {
  case clean
  case failed
}

struct WindowBinding: Equatable {
  let pid: Int32
  let birth: UInt64
  let id: CGWindowID
  let display: CGDirectDisplayID
  let frame: CGRect
  let content: CGRect
  let scale: CGFloat
  let width: Int
  let height: Int

  func validate() -> Bool {
    pid > 0 && birth > 0 && id != 0 && display != 0 && scale == 2
      && frame.size == CGSize(width: 480, height: 320) && content.size == frame.size
      && frame == frame.integral && width == 960 && height == 640
  }
}

struct InventoryCheckResult: Equatable {
  let reason: Reason
  let extraLayerZero: Int
  let extraOtherLayer: Int
}

// Inspects the raw Core Media sample attachments array with creation disabled.
// Distinguishes every failure mode instead of collapsing them into one error.
enum AttachmentClassifier {
  static func classify(_ rawArray: CFArray?) -> Reason {
    guard let rawArray else { return .attachment_absent }
    let count = CFArrayGetCount(rawArray)
    if count == 0 { return .attachment_empty }
    if count > 1 { return .attachment_multiple }
    guard let firstPtr = CFArrayGetValueAtIndex(rawArray, 0) else {
      return .attachment_malformed
    }
    let firstObj = Unmanaged<CFTypeRef>.fromOpaque(firstPtr).takeUnretainedValue()
    guard CFGetTypeID(firstObj) == CFDictionaryGetTypeID() else {
      return .attachment_malformed
    }
    let dict = unsafeBitCast(firstObj, to: CFDictionary.self)
    let entryCount = CFDictionaryGetCount(dict)
    if entryCount > 0 {
      let keys = UnsafeMutablePointer<UnsafeRawPointer?>.allocate(capacity: entryCount)
      let values = UnsafeMutablePointer<UnsafeRawPointer?>.allocate(capacity: entryCount)
      defer {
        keys.deallocate()
        values.deallocate()
      }
      CFDictionaryGetKeysAndValues(dict, keys, values)
      for i in 0..<entryCount {
        guard let keyPtr = keys[i] else { return .attachment_bridge_failed }
        let keyObj = Unmanaged<CFTypeRef>.fromOpaque(keyPtr).takeUnretainedValue()
        guard CFGetTypeID(keyObj) == CFStringGetTypeID() else {
          return .attachment_bridge_failed
        }
      }
    }
    guard let bridged = dict as? [SCStreamFrameInfo: Any] else {
      return .attachment_bridge_failed
    }
    guard let rawStatus = bridged[.status] else {
      return .attachment_status_missing
    }
    let statusRef = rawStatus as CFTypeRef
    // Reject booleans explicitly because NSNumber(value: false/true) bridges to 0/1.
    if CFGetTypeID(statusRef) == CFBooleanGetTypeID() {
      return .attachment_status_invalid
    }
    guard CFGetTypeID(statusRef) == CFNumberGetTypeID() else {
      return .attachment_status_invalid
    }
    let cfNumber = unsafeBitCast(statusRef, to: CFNumber.self)
    if CFNumberIsFloatType(cfNumber) {
      return .attachment_status_invalid
    }
    var statusValue: Int = -1
    guard CFNumberGetValue(cfNumber, .nsIntegerType, &statusValue) else {
      return .attachment_status_invalid
    }
    switch statusValue {
    case SCFrameStatus.complete.rawValue: return .ok
    case SCFrameStatus.idle.rawValue, SCFrameStatus.blank.rawValue,
      SCFrameStatus.suspended.rawValue, SCFrameStatus.started.rawValue,
      SCFrameStatus.stopped.rawValue:
      return .frame_incomplete
    default:
      return .attachment_status_invalid
    }
  }
}

enum SampleValidator {
  static func timeFailure(_ time: CMTime, start: CMTime, end: CMTime) -> Reason? {
    guard time.isNumeric, start.isNumeric, end.isNumeric, start <= end,
      time.epoch == start.epoch, end.epoch == start.epoch
    else { return .frame_time_invalid }
    if time < start { return .frame_before_request }
    if time > end { return .frame_future }
    if (end - start).seconds > 1 { return .frame_timeout }
    return nil
  }

  static func defaultPatternCheck(_ rgbaBytes: UnsafePointer<UInt8>, count: Int) -> Bool {
    ns_pattern(rgbaBytes, count) == 1
  }

  static func validatePixels(
    _ pixels: CVPixelBuffer,
    width: Int,
    height: Int,
    patternCheck: (UnsafePointer<UInt8>, Int) -> Bool = defaultPatternCheck
  ) -> Reason {
    guard (1...4096).contains(width), (1...4096).contains(height),
      CVPixelBufferGetWidth(pixels) == width, CVPixelBufferGetHeight(pixels) == height
    else { return .frame_dimensions }
    guard CVPixelBufferGetPixelFormatType(pixels) == kCVPixelFormatType_32BGRA else {
      return .frame_format
    }
    guard CVPixelBufferLockBaseAddress(pixels, .readOnly) == kCVReturnSuccess else {
      return .frame_lock
    }
    defer { CVPixelBufferUnlockBaseAddress(pixels, .readOnly) }
    guard let base = CVPixelBufferGetBaseAddress(pixels) else { return .frame_address }
    let stride = CVPixelBufferGetBytesPerRow(pixels)
    let dataSize = CVPixelBufferGetDataSize(pixels)
    guard stride >= width * 4, height > 0, stride <= dataSize / height else {
      return .frame_layout
    }
    let packedCount = width * height * 4
    var rgba = [UInt8](repeating: 0, count: packedCount)
    defer {
      // Wipe transient pixel copy before returning. Never persist pixels or hashes.
      rgba.withUnsafeMutableBytes { buf in
        if let addr = buf.baseAddress { memset(addr, 0, buf.count) }
      }
    }
    let src = base.assumingMemoryBound(to: UInt8.self)
    rgba.withUnsafeMutableBufferPointer { dst in
      guard let dstBase = dst.baseAddress else { return }
      for row in 0..<height {
        let rowSrc = src.advanced(by: row * stride)
        let rowDst = dstBase.advanced(by: row * width * 4)
        for col in 0..<width {
          let s = col * 4
          // Convert BGRA -> RGBA while stripping any trailing row padding bytes.
          rowDst[s] = rowSrc[s + 2]
          rowDst[s + 1] = rowSrc[s + 1]
          rowDst[s + 2] = rowSrc[s]
          rowDst[s + 3] = rowSrc[s + 3]
        }
      }
    }
    let valid = rgba.withUnsafeBufferPointer { buf -> Bool in
      guard let ptr = buf.baseAddress else { return false }
      return patternCheck(ptr, buf.count)
    }
    return valid ? .ok : .pattern
  }

  static func validateSample(
    _ frame: CMSampleBuffer,
    start: CMTime,
    end: CMTime,
    width: Int,
    height: Int,
    patternCheck: (UnsafePointer<UInt8>, Int) -> Bool = defaultPatternCheck
  ) -> Reason {
    guard frame.isValid else { return .frame_invalid }
    guard frame.dataReadiness == .ready else { return .frame_unready }
    if let reason = timeFailure(frame.presentationTimeStamp, start: start, end: end) {
      return reason
    }
    let attachmentReason = AttachmentClassifier.classify(
      CMSampleBufferGetSampleAttachmentsArray(frame, createIfNecessary: false))
    guard attachmentReason == .ok else { return attachmentReason }
    guard let pixels = frame.imageBuffer else { return .frame_image }
    return validatePixels(pixels, width: width, height: height, patternCheck: patternCheck)
  }
}

// Tracks one-shot request/callback lifecycle. A stopped, timed-out, parent-lost,
// or teardown-failed session can never report success.
struct OneShotGate: Equatable {
  enum State: Equatable {
    case idle
    case requested
    case completed(Reason)
    case stopped(Reason)
  }

  private(set) var state: State = .idle
  private(set) var requestedCount = 0
  private(set) var acceptedCount = 0
  private(set) var duplicateCallbackRejected = false
  private(set) var lateCallbackRejected = false

  mutating func beginRequest() -> Reason {
    guard state == .idle else { return .policy }
    state = .requested
    requestedCount = 1
    return .ok
  }

  mutating func stop(_ reason: Reason) {
    guard reason != .ok else { return }
    switch state {
    case .stopped:
      return
    case .idle, .requested, .completed:
      acceptedCount = 0
      state = .stopped(reason)
    }
  }

  mutating func deliverCallback(_ frameReason: Reason) -> Reason {
    switch state {
    case .idle:
      return .policy
    case .requested:
      state = .completed(frameReason)
      if frameReason == .ok {
        acceptedCount = 1
      }
      return frameReason
    case .completed:
      duplicateCallbackRejected = true
      stop(.duplicate_callback)
      return .duplicate_callback
    case .stopped:
      lateCallbackRejected = true
      return .late_callback
    }
  }

  mutating func applyPostObservation(_ reason: Reason) {
    guard reason != .ok else { return }
    acceptedCount = 0
    if case .stopped = state { return }
    if case .completed(let prior) = state, prior != .ok { return }
    state = .stopped(reason)
  }

  func finalize(teardownOK: Bool) -> Reason {
    guard teardownOK else { return .teardown_failed }
    switch state {
    case .stopped(let reason):
      return reason
    case .completed(let reason):
      return reason
    case .idle, .requested:
      return .capture
    }
  }
}

struct InventoryTracker: Equatable {
  static let expectedPostObservations = 5

  private(set) var beforeObserved = false
  private(set) var inFlightObserved = false
  private(set) var postObservationsRecorded = 0
  private(set) var hadObservationError = false
  private(set) var firstViolation: Reason?
  private(set) var transientSeen = false
  private(set) var extraLayerZeroMax = 0
  private(set) var extraOtherLayerMax = 0

  static func classifyInventory(
    targetID: CGWindowID,
    visible: [(id: CGWindowID, layer: Int)]
  ) -> InventoryCheckResult {
    guard visible.contains(where: { $0.id == targetID }) else {
      return InventoryCheckResult(reason: .post_window_lost, extraLayerZero: 0, extraOtherLayer: 0)
    }
    let extra = visible.filter { $0.id != targetID }
    let extraZero = extra.filter { $0.layer == 0 }.count
    let extraOther = extra.count - extraZero
    if extraZero > 0 {
      return InventoryCheckResult(
        reason: .post_multiple_layer_zero, extraLayerZero: extraZero, extraOtherLayer: extraOther)
    }
    if extraOther > 0 {
      return InventoryCheckResult(
        reason: .post_multiple_surfaces, extraLayerZero: 0, extraOtherLayer: extraOther)
    }
    return InventoryCheckResult(reason: .ok, extraLayerZero: 0, extraOtherLayer: 0)
  }

  mutating func recordBefore(_ check: InventoryCheckResult) {
    beforeObserved = true
    absorb(check)
  }

  mutating func recordInFlight(_ check: InventoryCheckResult) {
    inFlightObserved = true
    absorb(check)
  }

  mutating func recordPost(_ check: InventoryCheckResult) {
    postObservationsRecorded += 1
    absorb(check)
  }

  mutating func recordBindingMismatch() {
    postObservationsRecorded += 1
    if firstViolation == nil { firstViolation = .binding_changed }
  }

  mutating func recordObservationError() {
    hadObservationError = true
    if firstViolation == nil { firstViolation = .observation_incomplete }
  }

  private mutating func absorb(_ check: InventoryCheckResult) {
    if check.extraLayerZero > extraLayerZeroMax { extraLayerZeroMax = check.extraLayerZero }
    if check.extraOtherLayer > extraOtherLayerMax { extraOtherLayerMax = check.extraOtherLayer }
    if check.extraLayerZero > 0 || check.extraOtherLayer > 0 { transientSeen = true }
    if check.reason != .ok && firstViolation == nil { firstViolation = check.reason }
  }

  var coverage: ObservationCoverage {
    if !beforeObserved || hadObservationError { return .incomplete }
    if postObservationsRecorded == Self.expectedPostObservations { return .complete }
    return .incomplete
  }

  @MainActor mutating func runPostSequence(
    original: WindowBinding,
    observe: () async throws -> (WindowBinding, InventoryCheckResult),
    pause: () async throws -> Void = { try await Task.sleep(for: .milliseconds(100)) }
  ) async -> Reason {
    for index in 0..<Self.expectedPostObservations {
      if index > 0 {
        do { try await pause() } catch {
          recordObservationError()
          return .cancelled
        }
      }
      do {
        let (binding, check) = try await observe()
        if binding != original {
          recordBindingMismatch()
          return .binding_changed
        }
        recordPost(check)
        if check.reason != .ok {
          return check.reason
        }
      } catch let reason as Reason {
        recordObservationError()
        return reason
      } catch {
        recordObservationError()
        return .observation_incomplete
      }
    }
    return .ok
  }
}

// Redacted aggregate summary only: zero raw events, PIDs, window IDs, titles,
// paths, timestamps, hashes, pixels, or document data.
struct SessionSummary: Codable, Equatable {
  let method: CaptureMethod
  let reason: Reason
  let frameReason: Reason
  let requested: Int
  let accepted: Int
  let beforeObserved: Bool
  let inFlightObserved: Bool
  let postObservationsRecorded: Int
  let postObservationsExpected: Int
  let observationCoverage: ObservationCoverage
  let transientSeen: Bool
  let extraLayerZeroMax: Int
  let extraOtherLayerMax: Int
  let duplicateCallbackRejected: Bool
  let lateCallbackRejected: Bool
  let cleanupOutcome: CleanupOutcome
}

enum DecisionGate {
  static func evaluate(
    control: SessionSummary,
    controlEventTransient: Bool,
    candidate: SessionSummary,
    candidateEventTransient: Bool
  ) -> GateDecision {
    guard control.method == .stream, candidate.method == .screenshot_sample_buffer else {
      return .inconclusive
    }
    guard control.observationCoverage == .complete,
      candidate.observationCoverage == .complete,
      control.cleanupOutcome == .clean,
      candidate.cleanupOutcome == .clean
    else { return .inconclusive }
    // A useful control must reproduce the transient in event history and still refuse.
    guard controlEventTransient, control.reason == .post_multiple_layer_zero,
      control.frameReason == .ok, control.transientSeen, control.extraLayerZeroMax > 0,
      !control.duplicateCallbackRejected, !control.lateCallbackRejected,
      control.accepted == 0, [control, candidate].allSatisfy({
        $0.requested == 1 && $0.beforeObserved &&
          $0.postObservationsExpected == InventoryTracker.expectedPostObservations &&
          $0.postObservationsRecorded == InventoryTracker.expectedPostObservations
      }) else {
      return .inconclusive
    }
    if candidate.extraLayerZeroMax != 0 || candidate.extraOtherLayerMax != 0
      || candidateEventTransient || candidate.transientSeen || candidate.reason != .ok
      || candidate.frameReason != .ok || candidate.accepted != 1
      || candidate.duplicateCallbackRejected || candidate.lateCallbackRejected
    {
      return .reject_candidate
    }
    return .eligible_for_further_evaluation
  }
}

// Only the first arrival can inspect the sample or resume the continuation.
// Validation stays synchronous inside the winning callback.
final class ScreenshotReply: @unchecked Sendable {
  private let lock = NSLock()
  private var reply: CheckedContinuation<Reason, Never>?

  init(_ reply: CheckedContinuation<Reason, Never>, timeout: DispatchTimeInterval = .seconds(1)) {
    self.reply = reply
    DispatchQueue.global().asyncAfter(deadline: .now() + timeout) { [self] in
      resolve { .frame_timeout }
    }
  }

  func resolve(_ inspect: () -> Reason) {
    lock.lock()
    let pending = reply
    reply = nil
    lock.unlock()
    guard let pending else { return }
    pending.resume(returning: inspect())
  }
}

#if !COMPARE_TEST
  func allowed(_ name: String) throws {
    guard !name.utf8.contains(0) else { throw Reason.identity }
    let decision = name.withCString { ns_policy($0) }
    guard decision == 1 else { throw decision == 2 ? Reason.excluded : Reason.policy }
  }

  func handshake(_ line: String) throws -> CGWindowID {
    guard let id = UInt32(line), id != 0, String(id) == line else { throw Reason.identity }
    return id
  }

  @MainActor final class FixtureHandle {
    let child = Process()
    let input = Pipe()
    let output = Pipe()
    let url: URL
    let pin: Pin
    var id: CGWindowID = 0
    var birth: UInt64 = 0
    var pid: Int32 { child.processIdentifier }

    init(_ pin: Pin) {
      self.pin = pin
      url = Bundle.main.executableURL!.deletingLastPathComponent()
        .appendingPathComponent(pin.name + ".app/Contents/MacOS/" + pin.name)
    }

    func readLineBounded() throws -> String {
      let fd = output.fileHandleForReading.fileDescriptor
      var poller = pollfd(fd: fd, events: Int16(POLLIN), revents: 0)
      var bytes = [UInt8]()
      let deadline = ContinuousClock.now.advanced(by: .seconds(4))
      while bytes.count <= 10 && .now < deadline {
        var byte: UInt8 = 0
        guard poll(&poller, 1, 4000) == 1 && read(fd, &byte, 1) == 1 else {
          throw Reason.cancelled
        }
        if byte == 10 { return String(decoding: bytes, as: UTF8.self) }
        bytes.append(byte)
      }
      throw Reason.identity
    }

    func verifyFile() throws {
      guard url.resolvingSymlinksInPath().path == url.path else { throw Reason.identity }
      let digest = SHA256.hash(data: try Data(contentsOf: url)).map { String(format: "%02x", $0) }
        .joined()
      guard digest == pin.digest else { throw Reason.identity }
    }

    func verifyProcess() throws -> UInt64 {
      try verifyFile()
      guard child.isRunning else { throw Reason.cancelled }
      let stamp = verified_birth(pid, url.path, pin.requirement)
      guard let app = NSRunningApplication(processIdentifier: pid),
        app.bundleIdentifier == pin.bundle, stamp != 0, birth == 0 || birth == stamp
      else { throw Reason.identity }
      return stamp
    }

    func launch() throws {
      try verifyFile()
      child.executableURL = url
      child.arguments = ["clean"]
      child.standardInput = input
      child.standardOutput = output
      child.standardError = FileHandle.nullDevice
      try child.run()
      id = try handshake(readLineBounded())
      birth = try verifyProcess()
    }

    func ping() throws {
      _ = try verifyProcess()
      try input.fileHandleForWriting.write(contentsOf: Data([80]))
      guard try readLineBounded() == "K" else { throw Reason.cancelled }
    }

    func close() -> Bool {
      try? input.fileHandleForWriting.close()
      if child.isRunning {
        child.terminate()
        let deadline = ContinuousClock.now.advanced(by: .seconds(2))
        while child.isRunning && .now < deadline {
          usleep(25_000)
        }
      }
      return !child.isRunning
    }
  }

  final class StreamOnce: NSObject, SCStreamOutput, @unchecked Sendable {
    private let queue = DispatchQueue(label: "local.northstar.compare.stream")
    private let width: Int
    private let height: Int
    private var reply: CheckedContinuation<Reason, Never>?
    private var source: SCStream?
    private var startTime = CMTime.invalid
    private var started = false
    private var stopping = false
    private var first: Reason?

    init(width: Int, height: Int, reply: CheckedContinuation<Reason, Never>) {
      self.width = width
      self.height = height
      self.reply = reply
    }

    func start(_ filter: SCContentFilter, _ config: SCStreamConfiguration) {
      let stream = SCStream(filter: filter, configuration: config, delegate: nil)
      do { try stream.addStreamOutput(self, type: .screen, sampleHandlerQueue: queue) } catch {
        finish(.frame_start)
        return
      }
      source = stream
      startTime = CMClockGetTime(CMClockGetHostTimeClock())
      queue.asyncAfter(deadline: .now() + 1) { [self] in stop(.frame_timeout) }
      stream.startCapture { [self] error in
        queue.async {
          guard !self.stopping else { return }
          guard error == nil else {
            self.stop(.frame_start)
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
      let endTime = CMClockGetTime(CMClockGetHostTimeClock())
      let result = SampleValidator.validateSample(
        sampleBuffer, start: startTime, end: endTime, width: width, height: height)
      first = result
      if started { queue.async { self.stop(result) } }
    }

    private func stop(_ reason: Reason) {
      guard !stopping, let source else { return }
      stopping = true
      queue.asyncAfter(deadline: .now() + 3) { [self] in finish(.frame_stop_timeout) }
      source.stopCapture { [self] error in
        queue.async { self.finish(error == nil ? reason : .frame_stop_error) }
      }
    }

    private func finish(_ reason: Reason) {
      guard let reply else { return }
      self.reply = nil
      if let source { try? source.removeStreamOutput(self, type: .screen) }
      source = nil
      reply.resume(returning: reason)
    }
  }

  @MainActor final class CompareRunner {
    let method: CaptureMethod
    let target = FixtureHandle(targetPin)
    var gate = OneShotGate()
    var frameReason: Reason = .capture
    let deadline = ContinuousClock.now.advanced(by: .seconds(15))

    init(method: CaptureMethod) {
      self.method = method
    }

    func checkFocus() throws {
      guard let app = NSWorkspace.shared.frontmostApplication, let name = app.bundleIdentifier else {
        throw Reason.focus
      }
      if name.withCString({ ns_policy($0) }) == 2 { throw Reason.excluded }
      guard app.processIdentifier == target.pid, !app.isHidden, app.isActive else {
        throw Reason.focus
      }
      try allowed(name)
    }

    func snapshot() async throws -> (WindowBinding, SCContentFilter, InventoryCheckResult) {
      guard CGPreflightScreenCaptureAccess() else { throw Reason.permission }
      try checkFocus()
      try target.ping()
      let content = try await SCShareableContent.excludingDesktopWindows(
        true, onScreenWindowsOnly: true)
      try checkFocus()
      try target.ping()
      guard content.displays.count == 1, NSScreen.screens.count == 1 else { throw Reason.geometry }
      let display = content.displays[0]
      let screen = NSScreen.screens[0]
      let matching = content.windows.filter { $0.windowID == target.id }
      guard matching.count == 1 else { throw Reason.selection }
      let window = matching[0]
      guard let owner = window.owningApplication else { throw Reason.identity }
      try allowed(owner.bundleIdentifier)
      guard window.isOnScreen, window.isActive, window.windowLayer == 0,
        owner.processID == target.pid
      else { throw Reason.selection }
      let visibleForTarget = content.windows.filter {
        $0.isOnScreen && $0.owningApplication?.processID == target.pid
      }.map { ($0.windowID, Int($0.windowLayer)) }
      let invCheck = InventoryTracker.classifyInventory(
        targetID: target.id, visible: visibleForTarget)
      let filter = SCContentFilter(desktopIndependentWindow: window)
      let scale = CGFloat(filter.pointPixelScale)
      let binding = WindowBinding(
        pid: target.pid, birth: target.birth, id: target.id, display: display.displayID,
        frame: window.frame, content: filter.contentRect, scale: scale,
        width: Int(filter.contentRect.width * scale),
        height: Int(filter.contentRect.height * scale))
      guard display.displayID == CGMainDisplayID(), CGDisplayIsBuiltin(display.displayID) != 0,
        display.frame == screen.frame, display.frame.contains(window.frame),
        screen.backingScaleFactor == 2, display.frame.origin == .zero, filter.style == .window,
        binding.validate()
      else { throw Reason.geometry }
      return (binding, filter, invCheck)
    }

    func execute() async -> SessionSummary {
      var tracker = InventoryTracker()
      var cleanupOK = true
      do {
        guard NSUserName() == "nswindowtest", getuid() == geteuid(), getgid() == getegid() else {
          throw Reason.policy
        }
        // Fail immediately before launching anything if existing grant is unavailable.
        guard CGPreflightScreenCaptureAccess() else { throw Reason.permission }
        try allowed(target.pin.bundle)
        try target.launch()
        let bundle = target.url.deletingLastPathComponent().deletingLastPathComponent()
          .deletingLastPathComponent()
        let options = NSWorkspace.OpenConfiguration()
        options.activates = true
        options.createsNewApplicationInstance = false
        let active: Int32? = await withCheckedContinuation { cb in
          NSWorkspace.shared.openApplication(at: bundle, configuration: options) { app, _ in
            cb.resume(returning: app?.processIdentifier)
          }
        }
        guard active == target.pid else { throw Reason.identity }
        try await Task.sleep(for: .milliseconds(300))
        let (before, filter, beforeInv) = try await snapshot()
        tracker.recordBefore(beforeInv)
        if beforeInv.reason != .ok {
          gate.stop(beforeInv.reason)
        } else if .now >= deadline {
          gate.stop(.timeout)
        } else {
          let reqGate = gate.beginRequest()
          if reqGate != .ok {
            gate.stop(reqGate)
          } else {
            let config = SCStreamConfiguration()
            config.width = before.width
            config.height = before.height
            config.pixelFormat = kCVPixelFormatType_32BGRA
            config.showsCursor = false
            config.showMouseClicks = false
            config.includeChildWindows = false
            config.ignoreShadowsSingleWindow = true
            config.capturesAudio = false
            config.captureMicrophone = false
            config.shouldBeOpaque = false
            let result: Reason
            if method == .stream {
              config.queueDepth = 1
              config.minimumFrameInterval = CMTime(value: 1, timescale: 1)
              result = await withCheckedContinuation { cont in
                let streamOnce = StreamOnce(width: before.width, height: before.height, reply: cont)
                streamOnce.start(filter, config)
              }
            } else {
              let startTime = CMClockGetTime(CMClockGetHostTimeClock())
              result = await withCheckedContinuation { cont in
                let reply = ScreenshotReply(cont)
                SCScreenshotManager.captureSampleBuffer(
                  contentFilter: filter, configuration: config
                ) { sample, error in
                  reply.resolve {
                    guard let sample, error == nil else { return .frame_error }
                    return SampleValidator.validateSample(
                      sample, start: startTime, end: CMClockGetTime(CMClockGetHostTimeClock()),
                      width: before.width, height: before.height)
                  }
                }
              }
            }
            frameReason = result
            _ = gate.deliverCallback(result)
            let postReason = await tracker.runPostSequence(
              original: before,
              observe: {
                let (b, _, inv) = try await self.snapshot()
                return (b, inv)
              })
            if postReason != .ok {
              gate.applyPostObservation(postReason)
            }
          }
        }
      } catch let reason as Reason {
        gate.stop(reason)
      } catch {
        gate.stop(.capture)
      }
      cleanupOK = target.close()
      let finalReason = gate.finalize(teardownOK: cleanupOK)
      return SessionSummary(
        method: method,
        reason: finalReason,
        frameReason: frameReason,
        requested: gate.requestedCount,
        accepted: finalReason == .ok ? gate.acceptedCount : 0,
        beforeObserved: tracker.beforeObserved,
        inFlightObserved: tracker.inFlightObserved,
        postObservationsRecorded: tracker.postObservationsRecorded,
        postObservationsExpected: InventoryTracker.expectedPostObservations,
        observationCoverage: tracker.coverage,
        transientSeen: tracker.transientSeen,
        extraLayerZeroMax: tracker.extraLayerZeroMax,
        extraOtherLayerMax: tracker.extraOtherLayerMax,
        duplicateCallbackRejected: gate.duplicateCallbackRejected,
        lateCallbackRejected: gate.lateCallbackRejected,
        cleanupOutcome: cleanupOK ? .clean : .failed)
    }
  }

  @main struct CompareMain {
    @MainActor static func main() {
      let args = Array(CommandLine.arguments.dropFirst())
      guard args.count == 4, args[0] == "compare", args[1] == "--method", args[3] == "--json",
        let method = CaptureMethod(rawValue: args[2])
      else { exit(2) }
      // No live entry point until attended controls and permission scope are reviewed.
      let reason: Reason = NSUserName() == "nswindowtest" ? .unsupported : .policy
      let report = ["method": method.rawValue, "reason": reason.rawValue]
      guard let data = try? JSONEncoder().encode(report) else { exit(2) }
      FileHandle.standardOutput.write(data + Data([10]))
      exit(4)
    }
  }
#endif
