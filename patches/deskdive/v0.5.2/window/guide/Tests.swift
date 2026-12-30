import AppKit
import CoreMedia
import CryptoKit
import ScreenCaptureKit

@main struct Tests {
  static func rejected(_ expected: Block, _ check: () throws -> Void) {
    do {
      try check()
      fatalError("expected refusal")
    } catch let error as Block { precondition(error == expected) } catch {
      fatalError("unexpected error")
    }
  }
  @MainActor static func main() async throws {
    precondition(ns_textedit() == 1)
    precondition(verified_birth(getpid(), "/wrong", "wrong") == 0)
    for n in 0...2 {
      for changed in [true, false] {
        for selected in [true, false] {
          precondition(
            Exercise.canConfirm(accepted: n, changed: changed, selected: selected)
              == (n == 2 && changed && selected))
        }
      }
    }
    for flags in [[], [false], [true, true], [false, true, false, true]] {
      precondition((try? Exercise.visibleIndex(flags)) == nil)
    }
    precondition((try? Exercise.visibleIndex([false, true, false])) == 1)
    precondition((try? Exercise.visibleIndex([true])) == 0)
    for selected in [true, false] {
      precondition(!Exercise.needsSample(started: false, accepted: 0, selected: selected))
      precondition(Exercise.needsSample(started: true, accepted: 0, selected: selected))
      precondition(Exercise.needsSample(started: true, accepted: 1, selected: selected) == selected)
      precondition(!Exercise.needsSample(started: true, accepted: 2, selected: selected))
    }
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
    precondition(Sample.timeFailure(.invalid, start: start, end: end) == .frame_time_invalid)
    precondition(Sample.timeFailure(.zero, start: start, end: end) == .frame_before_request)
    precondition(Sample.timeFailure(end + end, start: start, end: end) == .frame_future)
    precondition(Sample.timeFailure(end, start: start, end: end + end) == .frame_timeout)
    rejected(.frame_attachments) { try Sample.checkStatus(nil) }
    rejected(.frame_attachments) { try Sample.checkStatus([[:], [:]]) }
    rejected(.frame_status) { try Sample.checkStatus([[:]]) }
    rejected(.frame_incomplete) { try Sample.checkStatus([[.status: SCFrameStatus.idle.rawValue]]) }
    try Sample.checkStatus([[.status: NSNumber(value: SCFrameStatus.complete.rawValue)]])
    func makePixels(_ format: OSType) -> CVPixelBuffer {
      var buffer: CVPixelBuffer?
      precondition(CVPixelBufferCreate(nil, 7, 4, format, nil, &buffer) == kCVReturnSuccess)
      return buffer!
    }
    let pixels = makePixels(kCVPixelFormatType_32BGRA)
    rejected(.frame_dimensions) { _ = try Sample.hashPixels(pixels, width: 8, height: 4) }
    rejected(.frame_format) {
      _ = try Sample.hashPixels(makePixels(kCVPixelFormatType_32ARGB), width: 7, height: 4)
    }
    func paint(_ value: Int32, padding: Int32) {
      precondition(CVPixelBufferLockBaseAddress(pixels, []) == kCVReturnSuccess)
      let stride = CVPixelBufferGetBytesPerRow(pixels)
      let bytes = CVPixelBufferGetBaseAddress(pixels)!
      for row in 0..<4 {
        memset(bytes.advanced(by: row * stride), value, 28)
        memset(bytes.advanced(by: row * stride + 28), padding, stride - 28)
      }
      CVPixelBufferUnlockBaseAddress(pixels, [])
    }
    paint(0, padding: 0)
    let first = try Sample.hashPixels(pixels, width: 7, height: 4)
    paint(0, padding: 42)
    let padded = try Sample.hashPixels(pixels, width: 7, height: 4)
    paint(1, padding: 42)
    let edited = try Sample.hashPixels(pixels, width: 7, height: 4)
    precondition(first == padded && first != edited)
    var description: CMVideoFormatDescription?
    precondition(
      CMVideoFormatDescriptionCreateForImageBuffer(
        allocator: nil, imageBuffer: pixels, formatDescriptionOut: &description) == noErr)
    let now = CMClockGetTime(CMClockGetHostTimeClock())
    var timing = CMSampleTimingInfo(
      duration: .invalid, presentationTimeStamp: now, decodeTimeStamp: .invalid)
    var sample: CMSampleBuffer?
    precondition(
      CMSampleBufferCreateReadyWithImageBuffer(
        allocator: nil, imageBuffer: pixels, formatDescription: description!, sampleTiming: &timing,
        sampleBufferOut: &sample) == noErr)
    rejected(.frame_attachments) { _ = try Sample.digest(sample!, start: now, width: 7, height: 4) }
    let attachments =
      CMSampleBufferGetSampleAttachmentsArray(sample!, createIfNecessary: true)! as NSArray
    (attachments[0] as! NSMutableDictionary)[SCStreamFrameInfo.status.rawValue] =
      SCFrameStatus.complete.rawValue
    let valid = try Sample.digest(sample!, start: now, width: 7, height: 4)
    precondition(valid == edited)
    CMSampleBufferInvalidate(sample!)
    rejected(.frame_invalid) { _ = try Sample.digest(sample!, start: now, width: 7, height: 4) }
    let base = Target(pid: 1, birth: 3, id: 4, frame: .zero, scale: 2, display: 5)
    for changed in [
      Target(pid: 1, birth: 4, id: 4, frame: .zero, scale: 2, display: 5),
      Target(pid: 1, birth: 3, id: 5, frame: .zero, scale: 2, display: 5),
      Target(pid: 1, birth: 3, id: 4, frame: .zero, scale: 2, display: 6),
      Target(pid: 1, birth: 3, id: 4, frame: .zero, scale: 1, display: 5),
    ] { precondition(changed != base) }
    try Exercise.checkInventory(target: 4, visible: [(4, 0)])
    rejected(.post_window_lost) { try Exercise.checkInventory(target: 4, visible: [(5, 0)]) }
    rejected(.post_multiple_layer_zero) {
      try Exercise.checkInventory(target: 4, visible: [(4, 0), (5, 0)])
    }
    for index in 0..<5 {
      var calls = 0
      var pauses = 0
      do {
        try await Exercise.verifyAfterCapture(
          base, stream: true,
          snapshot: {
            defer { calls += 1 }
            let visible: [(CGWindowID, Int)] = calls == index ? [(4, 0), (5, 8)] : [(4, 0)]
            try Exercise.checkInventory(target: 4, visible: visible)
            return base
          }, pause: { pauses += 1 })
        fatalError("transient surface accepted")
      } catch Block.post_multiple_surfaces {
        precondition(calls == index + 1 && pauses == index)
      }
    }
    for stream in [true, false] {
      var calls = 0
      var pauses = 0
      try await Exercise.verifyAfterCapture(
        base, stream: stream,
        snapshot: {
          calls += 1
          return base
        }, pause: { pauses += 1 })
      precondition(calls == (stream ? 5 : 1) && pauses == calls - 1)
    }
    do {
      try await Exercise.verifyAfterCapture(
        base, stream: true,
        snapshot: {
          Target(pid: 1, birth: 3, id: 8, frame: .zero, scale: 2, display: 5)
        }, pause: {})
      fatalError("replaced target accepted")
    } catch Block.binding_changed {}
    print("Guide policy, identity, freshness and Escape checks passed")
  }
}
