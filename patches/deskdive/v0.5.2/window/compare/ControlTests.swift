import CoreGraphics
import Foundation

@MainActor private final class FakeFixture: FixtureDriver {
  enum Scenario: CaseIterable {
    case clean, parentAtExit, missingMonitor, missingReply, panelLoss, inFlightExtra, delayedInventory, stopTimeout, beforeStart, timeout, parent, focus, during, validating,
      post, teardown, duplicate, late, missing, impostor, replaced, failedCleanup, frameTimeout
  }
  let scenario: Scenario
  let binding: WindowBinding
  weak var runner: CompareRunner?
  var now = 0.0
  var calls = 0, inspections = 0, cleanups = 0, interrupts = 0, posts = 0
  var retired = 0
  var armed = false
  var observed = false
  var token: Admission?
  var delayed: CheckedContinuation<Void, Never>?

  init(_ scenario: Scenario, _ binding: WindowBinding) {
    self.scenario = scenario
    self.binding = binding
  }

  func present(_ runner: CompareRunner) throws {
    self.runner = runner
    if scenario == .missingMonitor { throw Reason.policy }
  }
  func prepare() async throws {}
  func health() throws {
    if scenario == .parentAtExit && cleanups == 1 { throw Reason.parent_lost }
    if runner?.phase == .post && scenario == .panelLoss { throw Reason.cancelled }
    if runner?.phase == .checking && scenario == .focus { throw Reason.focus }
    if runner?.phase == .capturing && scenario == .parent { throw Reason.parent_lost }
  }
  func readyForProbe() { precondition(!armed && calls == 0) }
  func retirePanel() { retired += 1 }
  func enableStart(_ enabled: Bool) { armed = enabled }
  func observe() async throws -> Observation {
    var visible: [(CGWindowID, Int)] = [(binding.id, 0)]
    if runner?.phase == .capturing {
      observed = true
      if scenario == .inFlightExtra { visible.append((99, 0)) }
      if scenario == .delayedInventory { await withCheckedContinuation { delayed = $0 } }
    }
    if runner?.phase == .post {
      posts += 1
      if scenario == .post { runner?.stop(.cancelled) }
      if scenario == .impostor && posts == 2 { visible.append((99, 0)) }
      if scenario == .replaced {
        let other = WindowBinding(pid: binding.pid, birth: binding.birth + 1, id: binding.id,
          display: binding.display, frame: binding.frame, content: binding.content,
          scale: binding.scale, width: binding.width, height: binding.height)
        return (other, InventoryTracker.classifyInventory(targetID: binding.id, visible: visible))
      }
    }
    return (binding, InventoryTracker.classifyInventory(targetID: binding.id, visible: visible))
  }
  func capture(_ method: CaptureMethod, _ admission: Admission) async -> Reason {
    calls += 1
    token = admission
    if scenario != .missing {
      for _ in 0..<1000 where !observed { await Task.yield() }
    }
    if scenario == .during {
      runner?.escape(4, repeated: false, modified: false)
      runner?.escape(4.2, repeated: false, modified: false)
    }
    if scenario == .frameTimeout { now += 1.1 }
    runner?.healthy()
    if scenario == .missingReply { return .ok }
    if scenario == .stopTimeout { return .frame_stop_timeout }
    let result = admission.inspect {
      inspections += 1
      if scenario == .validating { runner?.stop(.cancelled) }
      return .ok
    }
    delayed?.resume()
    delayed = nil
    if scenario == .duplicate { _ = admission.inspect { fatalError("duplicate inspected") } }
    return result
  }
  func interrupt() { interrupts += 1 }
  func pause() async throws { now += 0.1 }
  func cleanup() async -> Bool {
    cleanups += 1
    if scenario == .teardown { runner?.stop(.cancelled) }
    if scenario == .late { _ = token?.inspect { fatalError("late sample inspected") } }
    return scenario != .failedCleanup
  }
}

@MainActor func exerciseControls(_ binding: WindowBinding) async {
  for method in [CaptureMethod.stream, .screenshot_sample_buffer] {
    for scenario in FakeFixture.Scenario.allCases {
      let fake = FakeFixture(scenario, binding)
      let runner = CompareRunner(method, driver: fake)
      runner.begin()
      runner.start()
      for _ in 0..<1000 where runner.phase == .preparing { await Task.yield() }
      if scenario != .missingMonitor {
        precondition(runner.phase == .probe)
        runner.escape(1, repeated: false, modified: false)
        runner.escape(1.1, repeated: true, modified: false)
        runner.escape(1.2, repeated: false, modified: true)
        runner.escape(2, repeated: false, modified: false)
        runner.start()
        precondition(!fake.armed && fake.calls == 0)
        runner.escape(2.2, repeated: false, modified: false)
        precondition(fake.armed && fake.calls == 0)
        if scenario == .beforeStart { runner.stop(.cancelled) }
        if scenario == .timeout { fake.now = 60; runner.healthy() }
        runner.start()
        runner.start()
      }
      for _ in 0..<3000 where runner.summary == nil { await Task.yield() }
      guard let summary = runner.summary else { fatalError("hung: \(scenario)") }
      let skipped = [.missingMonitor, .beforeStart, .timeout, .focus].contains(scenario)
      CompareTests.expect(fake.calls == (skipped ? 0 : 1) && summary.requested == fake.calls,
        "request count \(scenario)")
      CompareTests.expect(fake.cleanups == 1 && fake.interrupts == 1 && fake.retired == 1, "cleanup \(scenario)")
      CompareTests.expect(fake.inspections <= 1, "one inspection")
      if [.during, .parent, .frameTimeout].contains(scenario) { precondition(fake.inspections == 0) }
      CompareTests.expect(summary.accepted == (scenario == .clean ? 1 : 0)
        && (summary.reason == .ok) == (scenario == .clean), "final result \(scenario)")
      if scenario == .parentAtExit || scenario == .parent {
        precondition(summary.reason == .parent_lost && summary.cleanupOutcome == .clean)
      }
      if scenario == .failedCleanup { precondition(summary.cleanupOutcome == .failed) }
      if scenario == .impostor { precondition(summary.transientSeen && fake.posts == 5) }
      if scenario == .delayedInventory { precondition(!summary.inFlightObserved) }
      if scenario == .inFlightExtra { precondition(summary.transientSeen && fake.inspections == 0) }
      if scenario == .stopTimeout { precondition(summary.frameReason == .frame_stop_timeout) }
      if scenario == .missing { precondition(summary.observationCoverage == .incomplete) }
    }
  }
  print("Consent and cancellation scenarios passed for both methods")
}
