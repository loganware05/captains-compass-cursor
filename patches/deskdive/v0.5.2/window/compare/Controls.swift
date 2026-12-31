import Foundation

// Frame callbacks arrive off the main actor. Admission closes before validation,
// so an inventory finishing during validation cannot count as in-flight.
final class Admission: @unchecked Sendable {
  private let lock = NSLock()
  private var closed = false
  private var delivered = false
  private var duplicate = false
  private var late = false
  private var deadline = ContinuousClock.now

  func arm() { lock.withLock { deadline = .now + .seconds(1) } }
  var received: Bool { lock.withLock { delivered } }
  var pending: Bool { lock.withLock { !closed && !delivered && .now < deadline } }
  func close() { lock.withLock { closed = true } }
  func inspect(_ validate: () -> Reason) -> Reason {
    let refusal: Reason? = lock.withLock {
      if closed { late = true; return .late_callback }
      if delivered { duplicate = true; return .duplicate_callback }
      if .now >= deadline { late = true; return .frame_timeout }
      delivered = true
      return nil
    }
    if let refusal { return refusal }
    let result = validate()
    return lock.withLock { closed ? .cancelled : result }
  }
  func seal() -> (duplicate: Bool, late: Bool) {
    lock.withLock { closed = true; return (duplicate, late) }
  }
}

typealias Observation = (WindowBinding, InventoryCheckResult)

@MainActor protocol FixtureDriver: AnyObject {
  var now: TimeInterval { get }
  func present(_ runner: CompareRunner) throws
  func prepare() async throws
  func health() throws
  func replaceExitedProbe() async throws
  func readyForProbe()
  func retirePanel()
  func enableStart(_ enabled: Bool)
  func observe() async throws -> Observation
  func capture(_ method: CaptureMethod, _ admission: Admission) async -> Reason
  func interrupt()
  func pause() async throws
  func cleanup() async -> Bool
}

@MainActor final class CompareRunner {
  enum Phase { case idle, preparing, probe, replacing, armed, checking, capturing, post, closing, done }
  let method: CaptureMethod
  let driver: FixtureDriver
  private(set) var phase = Phase.idle
  private(set) var summary: SessionSummary?
  private var gate = OneShotGate()
  private var tracker = InventoryTracker()
  private var binding: WindowBinding?
  private var lastEscape: TimeInterval?
  private var armedAt: TimeInterval = .infinity
  private var probeStart: TimeInterval = 0
  private var deadline: TimeInterval = 0
  private var frameDeadline: TimeInterval = 0
  private var frame: Reason = .capture
  private let admission = Admission()
  private var work: Task<Void, Never>?
  private var inventory: Task<Void, Never>?

  init(_ method: CaptureMethod, driver: FixtureDriver) {
    self.method = method
    self.driver = driver
  }

  func begin() {
    guard phase == .idle else { return }
    phase = .preparing
    deadline = driver.now + 40
    do { try driver.present(self) } catch { stop(.policy); return }
    guard phase == .preparing else { return }
    work = Task {
      do {
        try Task.checkCancellation()
        try await driver.prepare()
        try Task.checkCancellation()
        let (target, check) = try await driver.observe()
        guard phase == .preparing, healthy() else { return }
        guard target.validate(), check.reason == .ok else { stop(.selection); return }
        binding = target
        lastEscape = nil
        probeStart = driver.now
        phase = .probe
        driver.readyForProbe()
      } catch { stop(error as? Reason ?? .cancelled) }
    }
  }

  @discardableResult func healthy() -> Bool {
    guard phase != .done, phase != .idle else { return false }
    do {
      guard driver.now < deadline else { throw Reason.timeout }
      if phase == .capturing && !admission.received && driver.now >= frameDeadline {
        throw Reason.frame_timeout
      }
      try driver.health()
      return true
    } catch { stop(error as? Reason ?? .policy); return false }
  }

  func escape(_ time: TimeInterval, repeated: Bool, modified: Bool, global: Bool) {
    if phase == .probe && (!global || time < probeStart) { return }
    guard !repeated, !modified, healthy() else { return }
    guard let previous = lastEscape, time > previous, time - previous <= 0.35 else {
      lastEscape = time
      return
    }
    lastEscape = nil
    if phase == .probe {
      guard let probe = binding else { stop(.identity); return }
      phase = .replacing
      work = Task {
        do {
          try Task.checkCancellation()
          try await driver.replaceExitedProbe()
          try Task.checkCancellation()
          let (fresh, check) = try await driver.observe()
          guard phase == .replacing, healthy() else { return }
          guard fresh.validate(), fresh.pid != probe.pid, fresh.id != probe.id,
            check.reason == .ok else { throw Reason.identity }
          binding = fresh
          lastEscape = nil
          phase = .armed
          driver.enableStart(true)
          armedAt = driver.now
        } catch { stop(error as? Reason ?? .cancelled) }
      }
    } else { stop(.cancelled) }
  }

  func start(at timestamp: TimeInterval) {
    guard phase == .armed, timestamp > armedAt, timestamp <= driver.now, healthy() else { return }
    phase = .checking
    lastEscape = nil
    driver.enableStart(false)
    work = Task {
      do {
        try Task.checkCancellation()
        let (current, check) = try await driver.observe()
        guard phase == .checking, healthy() else { return }
        guard current == binding else { throw Reason.binding_changed }
        tracker.recordBefore(check)
        guard check.reason == .ok else { throw check.reason }
        guard gate.beginRequest() == .ok else { throw Reason.policy }
        phase = .capturing
        frameDeadline = driver.now + 1
        admission.arm()
        inventory = Task { await observeDuringRequest() }
        frame = await driver.capture(method, admission)
        guard phase == .capturing, healthy() else { return }
        guard frame != .frame_stop_error && frame != .frame_stop_timeout else {
          stop(frame)
          return
        }
        guard frame != .ok || admission.received else { throw Reason.frame_error }
        phase = .post
        _ = gate.deliverCallback(frame)
        for index in 0..<InventoryTracker.expectedPostObservations {
          if index > 0 { try await driver.pause() }
          guard phase == .post, healthy() else { return }
          let (observed, result) = try await driver.observe()
          guard phase == .post, healthy() else { return }
          guard observed == binding else { throw Reason.binding_changed }
          tracker.recordPost(result)
          if result.reason != .ok {
            gate.applyPostObservation(result.reason)
            // Keep observing after refusal only while the pinned target is intact.
            if result.reason != .post_multiple_layer_zero { throw result.reason }
          }
        }
        // A pending observation cannot prolong capture. Reconcile its result
        // after the immediate and delayed checks, bounded by the session timer.
        await inventory?.value
        guard phase == .post, healthy() else { return }
        if tracker.coverage != .complete { gate.applyPostObservation(.observation_incomplete) }
        finish()
      } catch { stop(error as? Reason ?? .observation_incomplete) }
    }
  }

  private func observeDuringRequest() async {
    guard phase == .capturing, admission.pending else { return }
    do {
      let (target, result) = try await driver.observe()
      guard phase == .capturing || phase == .post else { return }
      guard target == binding else { throw Reason.binding_changed }
      if phase == .capturing && admission.pending {
        tracker.recordInFlight(result)
      } else {
        tracker.recordLate(result)
      }
      if result.reason != .ok { stop(result.reason) }
    } catch {
      if phase == .capturing || phase == .post { stop(error as? Reason ?? .observation_incomplete) }
    }
  }

  func stop(_ reason: Reason) {
    guard phase != .done, reason != .ok else { return }
    gate.stop(reason)
    finish()
  }

  private func finish() {
    guard phase != .closing, phase != .done else { return }
    phase = .closing
    admission.close()
    inventory?.cancel()
    work?.cancel()
    driver.interrupt()
    Task {
      let clean = await driver.cleanup()
      // Make the final health check and retire monitors in the same actor turn.
      healthy()
      driver.retirePanel()
      let flags = admission.seal()
      if flags.duplicate { gate.stop(.duplicate_callback) }
      if flags.late { gate.stop(.late_callback) }
      let reason = gate.finalize(teardownOK: clean)
      summary = SessionSummary(
        method: method, reason: reason, frameReason: frame, requested: gate.requestedCount,
        accepted: reason == .ok ? gate.acceptedCount : 0,
        beforeObserved: tracker.beforeObserved, inFlightObserved: tracker.inFlightObserved,
        postObservationsRecorded: tracker.postObservationsRecorded,
        postObservationsExpected: InventoryTracker.expectedPostObservations,
        observationCoverage: tracker.coverage, transientSeen: tracker.transientSeen,
        extraLayerZeroMax: tracker.extraLayerZeroMax, extraOtherLayerMax: tracker.extraOtherLayerMax,
        duplicateCallbackRejected: flags.duplicate, lateCallbackRejected: flags.late,
        cleanupOutcome: clean ? .clean : .failed)
      phase = .done
      work = nil
      inventory = nil
    }
  }
}

// Independent of the sample queue and the main actor. Only confirmed shutdown
// disarms the deadline. The production action exits this diagnostic process only.
final class ShutdownDeadline: @unchecked Sendable {
  private let lock = NSLock()
  private var resolved = false

  init(after interval: DispatchTimeInterval, expire: @escaping @Sendable () -> Void) {
    DispatchQueue.global(qos: .userInitiated).asyncAfter(deadline: .now() + interval) { [self] in
      if claim() { expire() }
    }
  }

  private func claim() -> Bool {
    lock.withLock {
      if resolved { return false }
      resolved = true
      return true
    }
  }

  @discardableResult func confirm() -> Bool { claim() }
}
