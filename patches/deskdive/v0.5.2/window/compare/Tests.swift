import AppKit
import CoreMedia
import Foundation
import ScreenCaptureKit

#if !SYNTHETIC_LAB
@main
#endif
struct CompareTests {
  static func expect(_ condition: Bool, _ message: String) {
    guard condition else {
      fputs("FAIL: \(message)\n", stderr)
      exit(1)
    }
  }

  static func makeCFArray(_ items: [Any]) -> CFArray {
    items as CFArray
  }

  static func makePixels(
    width: Int = 960, height: Int = 640, format: OSType = kCVPixelFormatType_32BGRA,
    extraBytesPerRow: Int = 0
  ) -> CVPixelBuffer {
    var buffer: CVPixelBuffer?
    var attrs: [String: Any] = [:]
    if extraBytesPerRow > 0 {
      attrs[kCVPixelBufferBytesPerRowAlignmentKey as String] = 512
    }
    let status = CVPixelBufferCreate(
      nil, width, height, format, attrs.isEmpty ? nil : attrs as CFDictionary, &buffer)
    expect(status == kCVReturnSuccess && buffer != nil, "CVPixelBufferCreate failed")
    return buffer!
  }

  static func paintQuadrantsBGRA(_ buffer: CVPixelBuffer, paddingByte: UInt8) {
    let width = CVPixelBufferGetWidth(buffer)
    let height = CVPixelBufferGetHeight(buffer)
    expect(CVPixelBufferLockBaseAddress(buffer, []) == kCVReturnSuccess, "lock failed")
    defer { CVPixelBufferUnlockBaseAddress(buffer, []) }
    let stride = CVPixelBufferGetBytesPerRow(buffer)
    let base = CVPixelBufferGetBaseAddress(buffer)!.assumingMemoryBound(to: UInt8.self)
    for row in 0..<height {
      let rowPtr = base.advanced(by: row * stride)
      let bottom = row >= height / 2
      for col in 0..<width {
        let right = col >= width / 2
        let (r, g, b): (UInt8, UInt8, UInt8) =
          switch (bottom, right) {
          case (false, false): (255, 0, 0)
          case (false, true): (0, 255, 0)
          case (true, false): (0, 0, 255)
          case (true, true): (255, 255, 255)
          }
        let p = col * 4
        rowPtr[p] = b
        rowPtr[p + 1] = g
        rowPtr[p + 2] = r
        rowPtr[p + 3] = 255
      }
      if stride > width * 4 {
        memset(rowPtr.advanced(by: width * 4), Int32(paddingByte), stride - width * 4)
      }
    }
  }

  static func makeSample(buffer: CVPixelBuffer, pts: CMTime) -> CMSampleBuffer {
    var description: CMVideoFormatDescription?
    expect(
      CMVideoFormatDescriptionCreateForImageBuffer(
        allocator: nil, imageBuffer: buffer, formatDescriptionOut: &description) == noErr,
      "format description failed")
    var timing = CMSampleTimingInfo(
      duration: .invalid, presentationTimeStamp: pts, decodeTimeStamp: .invalid)
    var sample: CMSampleBuffer?
    expect(
      CMSampleBufferCreateReadyWithImageBuffer(
        allocator: nil, imageBuffer: buffer, formatDescription: description!,
        sampleTiming: &timing, sampleBufferOut: &sample) == noErr && sample != nil,
      "CMSampleBufferCreateReadyWithImageBuffer failed")
    return sample!
  }

  static func setCompleteStatus(_ sample: CMSampleBuffer, rawValue: Any) {
    let arr =
      CMSampleBufferGetSampleAttachmentsArray(sample, createIfNecessary: true)! as NSArray
    let dict = arr[0] as! NSMutableDictionary
    dict[SCStreamFrameInfo.status.rawValue] = rawValue
  }

  @MainActor static func main() async {
    // 1. Metadata classifier: all 9 distinct cases + boolean/float NSNumber traps.
    expect(AttachmentClassifier.classify(nil) == .attachment_absent, "nil -> attachment_absent")
    expect(
      AttachmentClassifier.classify(makeCFArray([])) == .attachment_empty,
      "[] -> attachment_empty")
    expect(
      AttachmentClassifier.classify(makeCFArray([NSDictionary(), NSDictionary()]))
        == .attachment_multiple, "2 dicts -> attachment_multiple")
    expect(
      AttachmentClassifier.classify(makeCFArray(["not-a-dict"])) == .attachment_malformed,
      "string elem -> attachment_malformed")
    expect(
      AttachmentClassifier.classify(makeCFArray([NSNumber(value: 42)])) == .attachment_malformed,
      "number elem -> attachment_malformed")
    let nonStringKeyDict = NSMutableDictionary()
    nonStringKeyDict[NSNumber(value: 7)] = "bad"
    expect(
      AttachmentClassifier.classify(makeCFArray([nonStringKeyDict])) == .attachment_bridge_failed,
      "non-string key -> attachment_bridge_failed")
    let emptyDict = NSDictionary()
    expect(
      AttachmentClassifier.classify(makeCFArray([emptyDict])) == .attachment_status_missing,
      "empty dict -> attachment_status_missing")
    expect(
      AttachmentClassifier.classify(
        makeCFArray([[SCStreamFrameInfo.status.rawValue: "0"] as NSDictionary]))
        == .attachment_status_invalid, "string status -> attachment_status_invalid")
    expect(
      AttachmentClassifier.classify(
        makeCFArray([[SCStreamFrameInfo.status.rawValue: kCFBooleanFalse!] as NSDictionary]))
        == .attachment_status_invalid, "bool false (0 trap!) -> attachment_status_invalid")
    expect(
      AttachmentClassifier.classify(
        makeCFArray([[SCStreamFrameInfo.status.rawValue: kCFBooleanTrue!] as NSDictionary]))
        == .attachment_status_invalid, "bool true (1 trap!) -> attachment_status_invalid")
    expect(
      AttachmentClassifier.classify(
        makeCFArray([[SCStreamFrameInfo.status.rawValue: NSNumber(value: 0.0)] as NSDictionary]))
        == .attachment_status_invalid, "float 0.0 (0 trap!) -> attachment_status_invalid")
    expect(
      AttachmentClassifier.classify(
        makeCFArray([[SCStreamFrameInfo.status.rawValue: NSNumber(value: 0.5)] as NSDictionary]))
        == .attachment_status_invalid, "float 0.5 (0 trap!) -> attachment_status_invalid")
    expect(
      AttachmentClassifier.classify(
        makeCFArray([[SCStreamFrameInfo.status.rawValue: NSNumber(value: 99)] as NSDictionary]))
        == .attachment_status_invalid, "out-of-range status -> attachment_status_invalid")
    for incomplete in [
      SCFrameStatus.idle, .blank, .suspended, .started, .stopped,
    ] {
      expect(
        AttachmentClassifier.classify(
          makeCFArray([
            [SCStreamFrameInfo.status.rawValue: NSNumber(value: incomplete.rawValue)]
              as NSDictionary
          ])) == .frame_incomplete, "status \(incomplete) -> frame_incomplete")
    }
    expect(
      AttachmentClassifier.classify(
        makeCFArray([
          [SCStreamFrameInfo.status.rawValue: NSNumber(value: SCFrameStatus.complete.rawValue)]
            as NSDictionary
        ])) == .ok, "complete status -> ok")

    // 2. Timing validation: valid, invalid, indefinite, epoch mismatch, stale, future, timeout.
    let start = CMTime(value: 100, timescale: 100)
    let mid = CMTime(value: 110, timescale: 100)
    let end = CMTime(value: 120, timescale: 100)
    let tooLateEnd = CMTime(value: 250, timescale: 100)
    let otherEpoch = CMTime(value: 110, timescale: 100, flags: .valid, epoch: 2)
    expect(SampleValidator.timeFailure(mid, start: start, end: end) == nil, "valid time")
    expect(
      SampleValidator.timeFailure(.invalid, start: start, end: end) == .frame_time_invalid,
      "invalid pts")
    expect(
      SampleValidator.timeFailure(.indefinite, start: start, end: end) == .frame_time_invalid,
      "indefinite pts")
    expect(
      SampleValidator.timeFailure(otherEpoch, start: start, end: end) == .frame_time_invalid,
      "epoch mismatch")
    expect(
      SampleValidator.timeFailure(mid, start: end, end: start) == .frame_time_invalid,
      "inverted interval")
    expect(
      SampleValidator.timeFailure(.zero, start: start, end: end) == .frame_before_request,
      "stale before start")
    expect(
      SampleValidator.timeFailure(CMTime(value: 130, timescale: 100), start: start, end: end)
        == .frame_future, "future after end")
    expect(
      SampleValidator.timeFailure(mid, start: start, end: tooLateEnd) == .frame_timeout,
      ">1s request interval")

    // 3. Full SampleValidator with real 960x640 BGRA buffer and real Rust ns_pattern.
    let pixels = makePixels(extraBytesPerRow: 64)
    expect(CVPixelBufferGetBytesPerRow(pixels) > 960 * 4, "real row padding")
    paintQuadrantsBGRA(pixels, paddingByte: 0)
    let now = CMClockGetTime(CMClockGetHostTimeClock())
    let sampleNoAttach = makeSample(buffer: pixels, pts: now)
    expect(
      SampleValidator.validateSample(sampleNoAttach, start: now, end: now, width: 960, height: 640)
        == .attachment_absent, "missing attachments on real CMSampleBuffer")

    let sampleOk = makeSample(buffer: pixels, pts: now)
    setCompleteStatus(sampleOk, rawValue: SCFrameStatus.complete.rawValue)
    expect(
      SampleValidator.validateSample(sampleOk, start: now, end: now, width: 960, height: 640)
        == .ok, "valid 960x640 BGRA quadrants pass ns_pattern")

    // Row padding bytes must never cause false failure or pass.
    paintQuadrantsBGRA(pixels, paddingByte: 0xAA)
    expect(
      SampleValidator.validateSample(sampleOk, start: now, end: now, width: 960, height: 640)
        == .ok, "padding variation ignored")

    // Wrong format and wrong dimensions rejected.
    let argb = makePixels(width: 7, height: 4, format: kCVPixelFormatType_32ARGB)
    expect(
      SampleValidator.validatePixels(argb, width: 7, height: 4) == .frame_format,
      "ARGB rejected")
    expect(
      SampleValidator.validatePixels(pixels, width: 800, height: 640) == .frame_dimensions,
      "wrong width rejected")

    // Corrupt top-left pixel fails ns_pattern.
    expect(CVPixelBufferLockBaseAddress(pixels, []) == kCVReturnSuccess, "lock corrupt")
    let corruptBase = CVPixelBufferGetBaseAddress(pixels)!.assumingMemoryBound(to: UInt8.self)
    corruptBase[0] = 255  // B
    corruptBase[1] = 255  // G
    corruptBase[2] = 0  // R (cyan instead of red)
    CVPixelBufferUnlockBaseAddress(pixels, [])
    expect(
      SampleValidator.validateSample(sampleOk, start: now, end: now, width: 960, height: 640)
        == .pattern, "corrupted quadrant rejected by ns_pattern")

    // Invalidated CMSampleBuffer rejected.
    CMSampleBufferInvalidate(sampleOk)
    expect(
      SampleValidator.validateSample(sampleOk, start: now, end: now, width: 960, height: 640)
        == .frame_invalid, "invalidated sample rejected")

    // 4. OneShotGate: duplicate, late, cancel, timeout, parent loss, teardown failure.
    var g1 = OneShotGate()
    expect(g1.beginRequest() == .ok, "beginRequest")
    expect(g1.beginRequest() == .policy, "second request rejected")
    expect(g1.deliverCallback(.ok) == .ok, "first callback ok")
    expect(g1.finalize(teardownOK: true) == .ok, "clean finalize")
    expect(g1.deliverCallback(.ok) == .duplicate_callback, "duplicate callback rejected")
    expect(g1.duplicateCallbackRejected, "duplicate flag recorded")
    expect(g1.finalize(teardownOK: true) == .duplicate_callback && g1.acceptedCount == 0,
      "duplicate invalidates session")
    expect(g1.finalize(teardownOK: false) == .teardown_failed, "teardown failure overrides ok")

    var timed = OneShotGate()
    expect(timed.beginRequest() == .ok, "stop timeout request")
    _ = timed.deliverCallback(.frame_stop_timeout)
    timed.applyPostObservation(.post_multiple_layer_zero)
    expect(timed.finalize(teardownOK: true) == .frame_stop_timeout, "retain stop timeout")

    var late: ScreenshotReply?
    let timeout: Reason = await withCheckedContinuation { continuation in
      late = ScreenshotReply(continuation, timeout: .milliseconds(10))
    }
    expect(timeout == .frame_timeout, "missing screenshot callback")
    late?.resolve { fatalError("late sample inspected") }
    let first: Reason = await withCheckedContinuation { continuation in
      let reply = ScreenshotReply(continuation)
      reply.resolve { .ok }
      reply.resolve { fatalError("duplicate inspected") }
    }
    expect(first == .ok, "first reply wins")

    for stopReason in [Reason.cancelled, .timeout, .parent_lost] {
      var g = OneShotGate()
      expect(g.beginRequest() == .ok, "beginRequest \(stopReason)")
      g.stop(stopReason)
      expect(g.deliverCallback(.ok) == .late_callback, "late callback after \(stopReason)")
      expect(g.lateCallbackRejected, "late flag recorded")
      expect(g.acceptedCount == 0, "stopped session accepts 0")
      expect(g.finalize(teardownOK: true) == stopReason, "stopped session never reports ok")
    }

    // Cancel after callback still invalidates acceptance and never reports ok.
    var gAfter = OneShotGate()
    expect(gAfter.beginRequest() == .ok, "beginRequest after")
    expect(gAfter.deliverCallback(.ok) == .ok, "callback ok before cancel")
    gAfter.stop(.cancelled)
    expect(gAfter.acceptedCount == 0, "accepted reset on cancel")
    expect(gAfter.finalize(teardownOK: true) == .cancelled, "cancel after callback fails")

    // 5. InventoryTracker: matching-size impostor vanishing before next poll, target replacement.
    let baseBinding = WindowBinding(
      pid: 100, birth: 200, id: 42, display: 1,
      frame: CGRect(x: 10, y: 10, width: 480, height: 320),
      content: CGRect(x: 0, y: 0, width: 480, height: 320),
      scale: 2, width: 960, height: 640)
    expect(baseBinding.validate(), "baseBinding valid")

    for impostorSlot in 0..<InventoryTracker.expectedPostObservations {
      var tracker = InventoryTracker()
      tracker.recordInFlight(InventoryTracker.classifyInventory(targetID: 42, visible: [(42, 0)]))
      tracker.recordBefore(
        InventoryTracker.classifyInventory(targetID: 42, visible: [(42, 0)]))
      var call = 0
      let res = await tracker.runPostSequence(
        original: baseBinding,
        observe: {
          defer { call += 1 }
          // Impostor appears ONLY on `impostorSlot` and vanishes on every other poll.
          let list: [(CGWindowID, Int)] = call == impostorSlot ? [(42, 0), (99, 0)] : [(42, 0)]
          return (baseBinding, InventoryTracker.classifyInventory(targetID: 42, visible: list))
        },
        pause: {})
      expect(res == .post_multiple_layer_zero, "impostor caught at slot \(impostorSlot)")
      expect(tracker.transientSeen, "transientSeen true at slot \(impostorSlot)")
      expect(tracker.extraLayerZeroMax == 1, "extraLayerZeroMax == 1")
      let expectedCoverage: ObservationCoverage =
        impostorSlot == InventoryTracker.expectedPostObservations - 1 ? .complete : .incomplete
      expect(tracker.coverage == expectedCoverage, "coverage tracks incomplete early stop honestly")
    }

    // Target replacement caught immediately.
    var replaceTracker = InventoryTracker()
    replaceTracker.recordBefore(
      InventoryTracker.classifyInventory(targetID: 42, visible: [(42, 0)]))
    let replaced = WindowBinding(
      pid: 100, birth: 200, id: 43, display: 1, frame: baseBinding.frame,
      content: baseBinding.content, scale: 2, width: 960, height: 640)
    let replaceReason = await replaceTracker.runPostSequence(
      original: baseBinding,
      observe: { (replaced, InventoryTracker.classifyInventory(targetID: 43, visible: [(43, 0)])) },
      pause: {})
    expect(replaceReason == .binding_changed, "target replacement caught")

    // Missing observation recorded as incomplete (never assumed clean).
    var missingTracker = InventoryTracker()
    expect(missingTracker.coverage == .incomplete, "unobserved tracker is incomplete")
    missingTracker.recordBefore(
      InventoryTracker.classifyInventory(targetID: 42, visible: [(42, 0)]))
    let errReason = await missingTracker.runPostSequence(
      original: baseBinding,
      observe: { throw Reason.observation_incomplete },
      pause: {})
    expect(errReason == .observation_incomplete, "observation error propagated")
    expect(missingTracker.coverage == .incomplete, "observation error keeps coverage incomplete")

    // 6. DecisionGate: inconclusive, reject_candidate, eligible_for_further_evaluation.
    func summary(
      method: CaptureMethod, reason: Reason, frameReason: Reason, accepted: Int,
      coverage: ObservationCoverage = .complete, transient: Bool = false,
      cleanup: CleanupOutcome = .clean
    ) -> SessionSummary {
      SessionSummary(
        method: method, reason: reason, frameReason: frameReason, requested: 1,
        accepted: accepted, beforeObserved: true, inFlightObserved: true,
        postObservationsRecorded: coverage == .complete ? 5 : 1,
        postObservationsExpected: 5, observationCoverage: coverage,
        transientSeen: transient, extraLayerZeroMax: transient ? 1 : 0,
        extraOtherLayerMax: 0, duplicateCallbackRejected: false,
        lateCallbackRejected: false, cleanupOutcome: cleanup)
    }

    let goodControl = summary(
      method: .stream, reason: .post_multiple_layer_zero, frameReason: .ok, accepted: 0,
      transient: true)
    let nonReproControl = summary(method: .stream, reason: .ok, frameReason: .ok, accepted: 1)
    let cleanCandidate = summary(
      method: .screenshot_sample_buffer, reason: .ok, frameReason: .ok, accepted: 1)
    let dirtyCandidate = summary(
      method: .screenshot_sample_buffer, reason: .attachment_absent, frameReason: .attachment_absent,
      accepted: 0)
    let incompleteCandidate = summary(
      method: .screenshot_sample_buffer, reason: .ok, frameReason: .ok, accepted: 1,
      coverage: .incomplete)
    let badCleanupControl = summary(
      method: .stream, reason: .post_multiple_layer_zero, frameReason: .ok, accepted: 0,
      transient: true, cleanup: .failed)

    expect(
      DecisionGate.evaluate(
        control: nonReproControl, controlEventTransient: false,
        candidate: cleanCandidate, candidateEventTransient: false) == .inconclusive,
      "non-reproducing control -> inconclusive")
    expect(
      DecisionGate.evaluate(
        control: goodControl, controlEventTransient: true,
        candidate: incompleteCandidate, candidateEventTransient: false) == .inconclusive,
      "incomplete coverage -> inconclusive")
    expect(
      DecisionGate.evaluate(
        control: badCleanupControl, controlEventTransient: true,
        candidate: cleanCandidate, candidateEventTransient: false) == .inconclusive,
      "failed cleanup -> inconclusive")
    expect(
      DecisionGate.evaluate(
        control: goodControl, controlEventTransient: true,
        candidate: dirtyCandidate, candidateEventTransient: false) == .reject_candidate,
      "attachment_absent candidate -> reject_candidate")
    expect(
      DecisionGate.evaluate(
        control: goodControl, controlEventTransient: true,
        candidate: cleanCandidate, candidateEventTransient: true) == .reject_candidate,
      "event transient on candidate -> reject_candidate")
    expect(
      DecisionGate.evaluate(
        control: goodControl, controlEventTransient: true,
        candidate: cleanCandidate, candidateEventTransient: false)
        == .eligible_for_further_evaluation,
      "reproduced control + clean candidate -> eligible_for_further_evaluation")

    // Verify no secret/raw identifiers in encoded SessionSummary JSON keys.
    let encoded = try! JSONEncoder().encode(cleanCandidate)
    let jsonObj = try! JSONSerialization.jsonObject(with: encoded) as! [String: Any]
    let forbiddenKeys = ["pid", "windowID", "title", "path", "timestamp", "hash", "pixels", "text"]
    for key in forbiddenKeys {
      expect(jsonObj[key] == nil, "forbidden key \(key) absent")
    }

    expect(DecisionGate.evaluate(control: goodControl, controlEventTransient: true,
      candidate: cleanCandidate, candidateEventTransient: nil) == .inconclusive, "unknown event coverage")
    await exerciseControls(baseBinding)
    print("Fixture comparison metadata, sample, lifecycle, inventory and gate checks passed")
  }
}
