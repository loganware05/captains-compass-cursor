import CryptoKit
import Foundation

enum Fault: Error { case identity, protocolError, timeout, eof, failed, cleanup }
func require(_ ok: Bool, _ fault: Fault = .failed) throws {
  if !ok { throw fault }
}

struct Pin {
  let path: String
  let requirement: String

  static func load(_ role: String) throws -> Pin {
    let root = Bundle.main.executableURL!.deletingLastPathComponent()
    func check(_ url: URL, _ directory: Bool = false) throws {
      var info = stat()
      try require(
        url.resolvingSymlinksInPath().path == url.path && lstat(url.path, &info) == 0
          && info.st_uid == getuid() && info.st_mode & 0o077 == 0
          && (directory
            ? (info.st_mode & S_IFMT == S_IFDIR)
            : (info.st_mode & S_IFMT == S_IFREG && info.st_nlink == 1)),
        .identity)
    }
    try check(root, true)
    let file = root.appendingPathComponent("manifest")
    let binary = root.appendingPathComponent(role)
    try check(file)
    try check(binary)
    let lines = try String(contentsOf: file, encoding: .utf8).split(separator: "\n")
    let rows = lines.map { $0.split(separator: " ") }.filter { $0.first.map(String.init) == role }
    try require(lines.count == 2 && rows.count == 1 && rows[0].count == 3, .identity)
    try require(
      Set(lines.compactMap { $0.split(separator: " ").first }) == ["Supervisor", "Worker"],
      .identity)
    let hash = rows[0][2]
    try require(hash.count == 40 && hash.allSatisfy { $0.isHexDigit }, .identity)
    let actual = SHA256.hash(data: try Data(contentsOf: binary)).map { String(format: "%02x", $0) }
      .joined()
    try require(actual == rows[0][1], .identity)
    return Pin(
      path: binary.path,
      requirement: "identifier \"local.northstar.lab.\(role)\" and cdhash H\"\(hash)\"")
  }
}

func sendLine(_ fd: Int32, _ line: String) throws {
  let bytes = Array((line + "\n").utf8)
  try require(bytes.count <= 128 && write(fd, bytes, bytes.count) == bytes.count, .protocolError)
}

func receive(_ fd: Int32, ms: Int = 2000) throws -> String {
  let until = ContinuousClock.now + .milliseconds(ms)
  var bytes: [UInt8] = []
  while bytes.count < 128 {
    let left = ContinuousClock.now.duration(to: until).components
    let wait = left.seconds * 1000 + left.attoseconds / 1_000_000_000_000_000
    var event = pollfd(fd: fd, events: Int16(POLLIN), revents: 0)
    try require(wait > 0 && poll(&event, 1, Int32(wait)) == 1, .timeout)
    var byte: UInt8 = 0
    try require(read(fd, &byte, 1) == 1, .eof)
    if byte == 10 { return String(decoding: bytes, as: UTF8.self) }
    try require((32...126).contains(byte), .protocolError)
    bytes.append(byte)
  }
  throw Fault.protocolError
}

final class Child {
  private(set) var pid: Int32 = -1
  private(set) var birth: UInt64 = 0
  private var input: Int32 = -1
  private var output: Int32 = -1
  private var reaped = false
  private let token = UUID().uuidString
  private let pin: Pin
  private var sequence = 0
  private let role: String

  init(_ role: String) throws {
    self.role = role
    pin = try Pin.load("Worker")
    pid = lab_spawn(pin.path, &input, &output)
    try require(pid > 1, .identity)
    do {
      birth = verified_birth(pid, pin.path, pin.requirement)
      try require(birth > 0, .identity)
      try sendLine(input, "\(token) \(role)")
      try expect("ready")
      try require(verified_birth(pid, pin.path, pin.requirement) == birth, .identity)
    } catch {
      try dispose()
      throw error
    }
  }

  func breakInput() {
    if input >= 0 {
      close(input)
      input = -1
    }
  }
  func command(_ action: String) throws {
    try require(!reaped && verified_birth(pid, pin.path, pin.requirement) == birth, .identity)
    try sendLine(input, "\(token) \(role) \(sequence) \(action)")
  }
  func next(ms: Int = 2000) throws -> String {
    let line = try receive(output, ms: ms)
    let prefix = "\(token) \(role) \(sequence) "
    try require(line.hasPrefix(prefix), .protocolError)
    sequence += 1
    return String(line.dropFirst(prefix.count))
  }
  func expect(_ value: String) throws {
    let got = try next()
    try require(got == value, .protocolError)
  }
  func finish() throws {
    try require(!reaped)
    let status = lab_wait(pid, 1000)
    if status == 2 { throw Fault.timeout }
    reaped = true
    try require(status == 0, .failed)
    var byte: UInt8 = 0
    try require(read(output, &byte, 1) == 0, .protocolError)
  }
  func dispose() throws {
    breakInput()
    defer {
      if output >= 0 {
        close(output)
        output = -1
      }
    }
    if reaped { return }
    var status = lab_wait(pid, 100)
    if status == 2 {
      try require(birth != 0 && verified_birth(pid, pin.path, pin.requirement) == birth, .cleanup)
      try require(kill(pid, SIGKILL) == 0, .cleanup)
      status = lab_wait(pid, 1000)
    }
    try require(status == 0 || status == 1, .cleanup)
    reaped = true
  }
}

@MainActor func worker() throws {
  let supervisor = try Pin.load("Supervisor")
  let parent = getppid()
  let stamp = lab_parent(supervisor.path, supervisor.requirement)
  try require(stamp != 0, .identity)
  DispatchQueue.global().async {
    while getppid() == parent { usleep(10_000) }
    fputs("Synthetic parent lost\n", stderr)
    _exit(6)
  }
  let header = try receive(0).split(separator: " ")
  try require(header.count == 2 && UUID(uuidString: String(header[0])) != nil, .protocolError)
  let role = String(header[1])
  try require(["probe", "target", "fault", "native", "preflight"].contains(role), .protocolError)
  let prefix = "\(header[0]) \(role) "
  var seq = 0
  func emit(_ value: String) throws {
    try sendLine(1, prefix + "\(seq) " + value)
    seq += 1
  }
  func action() throws -> String {
    let line = try receive(0)
    let expected = prefix + "\(seq) "
    try require(
      line.hasPrefix(expected) && lab_parent(supervisor.path, supervisor.requirement) == stamp,
      .protocolError)
    return String(line.dropFirst(expected.count))
  }
  try emit("ready")
  let mode = try action()
  switch role {
  case "preflight":
    try require(mode == "check")
    try NativeExperiment().run({ try emit($0) }, checkOnly: true)
  case "native":
    try require(mode == "measure")
    try NativeExperiment().run { try emit($0) }
  case "probe":
    var tracker = EscapeTracker()
    try require(mode == "escape" && !tracker.recordKeyDown(keyCode: 53, isRepeat: false, nowNs: 0))
    try emit("first")
    let second = try action()
    if second == "silent" { return }
    if second == "delayed" { usleep(800_000) }
    if second == "signal" {
      raise(SIGTERM)
      throw Fault.failed
    }
    try require(
      ["escape", "delayed", "duplicate"].contains(second)
        && tracker.recordKeyDown(
          keyCode: 53, isRepeat: false, nowNs: 200_000_000)
    )
    try emit("exit-double-escape")
    if second == "duplicate" { try emit("exit-double-escape") }
  case "target":
    try emit("begin 0")
    switch mode {
    case "clean": break
    case "brief", "late", "visible":
      try emit("add 40")
      try emit(mode == "visible" ? "remove 150" : "remove 72")
    case "duplicate":
      try emit("add 40")
      try emit("add 40")
    case "gap": seq += 1
    case "replay": seq -= 1
    case "foreign":
      try sendLine(1, "wrong target 2 end 500")
      return
    case "missing": try emit("add 40")
    case "malformed": try emit("remove 72")
    case "oversize":
      let bytes = Array(repeating: UInt8(88), count: 129)
      try require(write(1, bytes, bytes.count) == bytes.count)
      return
    default: throw Fault.protocolError
    }
    try emit("end 500")
    if mode == "late" { try emit("add 501") }
    let stop = try action()
    try require(stop == "cancel")
    try emit("cancelled")
  case "fault":
    if mode == "crash" { _exit(7) }
    if mode == "blocked" {
      let admission = Admission()
      admission.arm()
      _ = admission.inspect {
        do { try emit("waiting") } catch { return .frame_error }
        while true { pause() }
      }
    }
    if mode == "no-stop" {
      try emit("waiting")
      let request = try action()
      try require(request == "cancel", .protocolError)
      while true { pause() }
    }
    throw Fault.protocolError
  default: throw Fault.protocolError
  }
}
