import AppKit
import CoreMedia

@main struct Tests {
  static func main() {
    precondition(ns_textedit() == 1)
    precondition(verified_birth(getpid(), "/wrong", "wrong") == 0)
    var exercise = Exercise()
    exercise.start()
    precondition(!exercise.started)
    precondition(!exercise.escape(1))
    precondition(!exercise.escape(2))
    precondition(!exercise.tested)
    precondition(!exercise.escape(2.1))
    precondition(exercise.tested && !exercise.started)
    exercise.start()
    precondition(exercise.started)
    precondition(!exercise.escape(2.2))
    precondition(exercise.escape(2.3))
    let start = CMTime(value: 10, timescale: 10)
    let end = CMTime(value: 12, timescale: 10)
    precondition(Exercise.fresh(start, from: start, to: end))
    for time in [CMTime.invalid, .indefinite, .zero, end + end] {
      precondition(!Exercise.fresh(time, from: start, to: end))
    }
    precondition(!Exercise.fresh(end, from: start, to: end + end))
    let base = Target(pid: 1, birth: 3, id: 4, frame: .zero, scale: 2, display: 5)
    for changed in [
      Target(pid: 1, birth: 4, id: 4, frame: .zero, scale: 2, display: 5),
      Target(pid: 1, birth: 3, id: 5, frame: .zero, scale: 2, display: 5),
      Target(pid: 1, birth: 3, id: 4, frame: .zero, scale: 2, display: 6),
      Target(pid: 1, birth: 3, id: 4, frame: .zero, scale: 1, display: 5),
    ] { precondition(changed != base) }
    print("Guide policy, identity, freshness and Escape checks passed")
  }
}
