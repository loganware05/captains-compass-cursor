import Foundation

func supervise() throws -> Prompt {
  _ = try Identity("Supervisor")
  let editor = try Identity("Editor")
  let token = "v1 " + UUID().uuidString
  #if PRACTICE_TEST
    let deadline = ContinuousClock.now + .seconds(2)
  #else
    let deadline = ContinuousClock.now + .seconds(60)
  #endif
  var input: Int32 = -1
  var output: Int32 = -1
  let pid = lab_spawn(editor.path, &input, &output)
  try check(pid > 1)
  var reaped = false
  var stamp: UInt64 = 0
  defer {
    close(input)
    close(output)
    if !reaped && lab_wait(pid, 150) == 2 && stamp != 0
      && verified_birth(pid, editor.path, editor.requirement) == stamp
    {
      kill(pid, SIGKILL)
      if lab_wait(pid, 1000) == 2 { _exit(4) }
    }
  }
  stamp = verified_birth(pid, editor.path, editor.requirement)
  try check(stamp != 0)
  try send(input, token)
  var state = Session()
  var outcome = Prompt.cancelled
  while !state.terminal {
    let line = try receive(output, until: deadline)
    let header = "\(token) \(state.revision) "
    guard line.hasPrefix(header), let event = Event(rawValue: String(line.dropFirst(header.count)))
    else {
      throw Refusal.invalid
    }
    try check(verified_birth(pid, editor.path, editor.requirement) == stamp)
    try check(ContinuousClock.now < deadline)
    outcome = try state.apply(event, at: state.revision)
    try send(input, header + outcome.rawValue)
  }
  let result = lab_wait(pid, 1500)
  reaped = result != 2
  try check(result == 0)
  var extra: UInt8 = 0
  try check(read(output, &extra, 1) == 0)
  return outcome
}

@main struct Supervisor {
  static func main() {
    signal(SIGPIPE, SIG_IGN)
    alarm(65)
    let parent = getppid()
    guard parent > 1 else { exit(4) }
    DispatchQueue.global().async {
      while getppid() == parent { usleep(50_000) }
      _exit(4)
    }
    do {
      let outcome = try supervise()
      print(outcome.rawValue)
    } catch Refusal.timeout { print("timeout") } catch { exit(4) }
  }
}
