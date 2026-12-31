import CoreMedia
import Foundation
import ScreenCaptureKit

// Protocol-side reconstruction. The test oracle below never supplies the
// expected verdict to the driver.
struct Timeline {
  var start: Int?
  var end: Int?
  static func read(_ child: Child) throws -> Timeline {
    try child.expect("begin 0")
    var timeline = Timeline()
    let event = try child.next()
    if event != "end 500" {
      func tick(_ value: String, _ verb: String) throws -> Int {
        let fields = value.split(separator: " ")
        guard fields.count == 2, fields[0] == verb, let n = Int(fields[1]),
          (1..<500).contains(n), value == "\(verb) \(n)"
        else { throw Fault.protocolError }
        return n
      }
      let start = try tick(event, "add")
      let end = try tick(child.next(), "remove")
      try require(end > start, .protocolError)
      timeline.start = start
      timeline.end = end
      try child.expect("end 500")
    }
    return timeline
  }
  func visible(_ tick: Int) -> Bool {
    guard let start, let end else { return false }
    return (start..<end).contains(tick)
  }
}

@MainActor final class LabDriver: FixtureDriver {
  let mode: String
  let probeMode: String
  var now = 0.0
  weak var runner: CompareRunner?
  var child: Child?
  var timeline = Timeline()
  var poll = 0
  var inFlight = false
  var acknowledged = false
  var cleaned = false
  var inspected = false
  var armed = false
  var failure: Fault?

  init(_ mode: String, probe: String) {
    self.mode = mode
    probeMode = probe
  }
  func present(_ runner: CompareRunner) throws { self.runner = runner }
  func prepare() async throws {
    child = try Child("probe")
    try child!.command("escape")
    try child!.expect("first")
  }
  func second() throws {
    guard let child else { throw Fault.failed }
    if probeMode == "eof" { child.breakInput() } else { try child.command(probeMode) }
  }
  func confirm() throws {
    guard let child else { throw Fault.failed }
    let ack = try child.next(ms: 500)
    try require(ack == "exit-double-escape", .protocolError)
    try child.finish()
    acknowledged = true
  }
  func replaceExitedProbe() async throws {
    if !acknowledged { try confirm() }
    try child?.dispose()
    child = nil
    child = try Child("target")
  }
  func health() throws {}
  func readyForProbe() {}
  func retirePanel() {}
  func enableStart(_ enabled: Bool) { armed = enabled }
  func observe() async throws -> Observation {
    guard let child else { throw Fault.failed }
    if runner?.phase == .capturing { inFlight = true }
    let id = UInt32(child.pid)
    let rect = CGRect(x: 0, y: 0, width: 480, height: 320)
    let binding = WindowBinding(
      pid: child.pid, birth: child.birth, id: id, display: 1,
      frame: rect, content: rect, scale: 2, width: 960, height: 640)
    var visible = [(id, 0)]
    if runner?.phase == .post {
      if timeline.visible(poll) { visible.append((id + 1, 0)) }
      poll += 100
    }
    return (binding, InventoryTracker.classifyInventory(targetID: id, visible: visible))
  }
  func capture(_ method: CaptureMethod, _ admission: Admission) async -> Reason {
    guard let child else { return .identity }
    do {
      try child.command(mode)
      timeline = try Timeline.read(child)
      for _ in 0..<1000 where !inFlight { await Task.yield() }
      let pixels = CompareTests.makePixels()
      CompareTests.paintQuadrantsBGRA(pixels, paddingByte: 0)
      let time = CMTime(value: 1, timescale: 1)
      let sample = CompareTests.makeSample(buffer: pixels, pts: time)
      CompareTests.setCompleteStatus(sample, rawValue: SCFrameStatus.complete.rawValue)
      return admission.inspect {
        inspected = true
        let result = SampleValidator.validateSample(
          sample, start: time, end: time, width: 960, height: 640)
        if result != .ok { return result }
        return timeline.start == nil ? .ok : .post_multiple_layer_zero
      }
    } catch {
      failure = error as? Fault ?? .failed
      return .observation_incomplete
    }
  }
  func interrupt() {}
  func pause() async throws { now += 0.1 }
  func cleanup() async -> Bool {
    guard let child else { return false }
    var ok = false
    do {
      if acknowledged && failure == nil {
        try child.command("cancel")
        try child.expect("cancelled")
        try child.finish()
        ok = true
      }
    } catch { failure = error as? Fault ?? .failed }
    do {
      try child.dispose()
      cleaned = true
    } catch { return false }
    return ok
  }
}

@MainActor func trial(_ method: CaptureMethod, _ mode: String, probe: String = "escape")
  async throws
{
  let driver = LabDriver(mode, probe: probe)
  let runner = CompareRunner(method, driver: driver)
  runner.begin()
  func wait(_ phase: CompareRunner.Phase) async throws {
    let limit = ContinuousClock.now + .seconds(5)
    while runner.phase != phase && runner.phase != .done && .now < limit {
      try await Task.sleep(for: .milliseconds(1))
    }
    try require(runner.phase == phase || runner.phase == .done)
  }
  defer { if !driver.cleaned { try? driver.child?.dispose() } }
  try await wait(.probe)
  try require(runner.phase == .probe)
  runner.escape(0.1, repeated: false, modified: false, global: true)
  try driver.second()
  if method == .stream && probe == "escape" { try driver.confirm() }
  runner.escape(0.3, repeated: false, modified: false, global: true)
  try await wait(.armed)
  if probe == "escape" {
    try require(driver.armed && driver.acknowledged)
    driver.now = 1
    runner.start(at: 1)
  }
  try await wait(.done)
  guard let result = runner.summary else { throw Fault.failed }
  try require(driver.cleaned)
  if probe != "escape" {
    try require(result.requested == 0 && !driver.acknowledged && !driver.armed)
    return
  }
  try require(result.requested == 1)
  switch mode {
  case "clean", "brief", "visible":
    try require(
      driver.poll == 500 && driver.inspected && result.cleanupOutcome == .clean
        && result.observationCoverage == .complete)
    try require(result.accepted == (mode == "clean" ? 1 : 0))
    try require(result.reason == (mode == "clean" ? .ok : .post_multiple_layer_zero))
    try require(result.transientSeen == (mode == "visible"))
    if mode == "brief" { try require(driver.timeline.start == 40 && driver.timeline.end == 72) }
  default:
    try require(result.accepted == 0 && driver.failure == .protocolError)
  }
}

func faults() throws {
  for fault in ["blocked", "no-stop", "crash"] {
    let child = try Child("fault")
    do {
      try child.command(fault)
      if fault != "crash" {
        try child.expect("waiting")
        try child.command("cancel")
      }
      do {
        _ = try child.next(ms: 200)
        throw Fault.failed
      } catch let error as Fault { try require(error == (fault == "crash" ? .eof : .timeout)) }
    } catch {
      try child.dispose()
      throw error
    }
    try child.dispose()
  }
}

@main struct Lab {
  @MainActor static func main() {
    if Bundle.main.executableURL?.lastPathComponent == "Worker" {
      signal(SIGPIPE, SIG_IGN)
      alarm(60)
      do {
        _ = try Pin.load("Worker")
        try worker()
        return
      } catch { exit(4) }
    }
    Task { await supervise(); exit(0) }
    dispatchMain()
  }

  @MainActor static func supervise() async {
    signal(SIGPIPE, SIG_IGN)
    alarm(60)
    do {
      let role = Bundle.main.executableURL!.lastPathComponent
      _ = try Pin.load(role)
      try require(role == "Supervisor", .identity)
      if CommandLine.arguments.dropFirst() == ["check"] {
        try Coverage.selfTest()
        let child = try Child("preflight")
        do {
          try child.command("check")
          try child.expect("eligible")
          try child.finish()
          try child.dispose()
        } catch { try child.dispose(); throw error }
        print("Native scoring and session checks passed without windows")
        return
      }
      if CommandLine.arguments.dropFirst() == ["native"] {
        try Coverage.selfTest()
        try runNative()
        return
      }
      if CommandLine.arguments.dropFirst() == ["parent-loss"] {
        let child = try Child("fault")
        try child.command("blocked")
        try child.expect("waiting")
        _exit(0)
      }
      try require(CommandLine.arguments.count == 1)
      try faults()
      print("Synthetic process faults passed (3 cases)")
      for method in [CaptureMethod.stream, .screenshot_sample_buffer] {
        for probe in ["silent", "signal", "eof", "delayed", "duplicate"] {
          try await trial(method, "clean", probe: probe)
        }
        for mode in [
          "clean", "brief", "visible", "gap", "duplicate", "replay", "foreign", "missing",
          "malformed", "late", "oversize",
        ] {
          try await trial(method, mode)
        }
        print("Synthetic \(method.rawValue) passed (5 probe refusals, 11 timelines)")
      }
    } catch let fault as Fault {
      if Bundle.main.executableURL?.lastPathComponent == "Supervisor" {
        fputs("Synthetic refusal: \(fault)\n", stderr)
      }
      exit(4)
    } catch { exit(5) }
  }
}
