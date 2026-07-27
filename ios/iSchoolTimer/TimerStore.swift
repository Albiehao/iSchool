import ActivityKit
import Foundation
import UIKit

@MainActor
final class TimerStore: ObservableObject {
    @Published private(set) var elapsedSeconds = 0
    @Published private(set) var isRunning = false
    @Published private(set) var isPaused = false

    private var timer: Timer?
    private var startedAt: Date?
    private var accumulatedSeconds = 0
    private var liveActivity: Activity<StudyActivityAttributes>?

    var formattedTime: String {
        let hours = elapsedSeconds / 3600
        let minutes = (elapsedSeconds % 3600) / 60
        let seconds = elapsedSeconds % 60
        if hours > 0 {
            return String(format: "%02d:%02d:%02d", hours, minutes, seconds)
        }
        return String(format: "%02d:%02d", minutes, seconds)
    }

    func start(subjectName: String) {
        guard !isRunning else { return }
        if !isPaused {
            accumulatedSeconds = 0
            elapsedSeconds = 0
        }
        startedAt = Date()
        isRunning = true
        isPaused = false
        startTicker()
        UIApplication.shared.isIdleTimerDisabled = true
        updateLiveActivity(subjectName: subjectName)
    }

    func pause() {
        guard isRunning else { return }
        updateElapsed()
        accumulatedSeconds = elapsedSeconds
        startedAt = nil
        isRunning = false
        isPaused = true
        stopTicker()
        UIApplication.shared.isIdleTimerDisabled = false
        updateLiveActivity()
    }

    func reset() {
        isRunning = false
        isPaused = false
        elapsedSeconds = 0
        accumulatedSeconds = 0
        startedAt = nil
        stopTicker()
        UIApplication.shared.isIdleTimerDisabled = false
        endLiveActivity()
    }

    func appDidBecomeActive() {
        if isRunning { updateElapsed() }
    }

    private func startTicker() {
        stopTicker()
        timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in
            Task { @MainActor in self?.updateElapsed() }
        }
    }

    private func updateElapsed() {
        guard let startedAt else { return }
        elapsedSeconds = accumulatedSeconds + max(0, Int(Date().timeIntervalSince(startedAt)))
    }

    private func stopTicker() {
        timer?.invalidate()
        timer = nil
    }

    private func updateLiveActivity(subjectName: String? = nil) {
        guard ActivityAuthorizationInfo().areActivitiesEnabled else { return }
        let state = StudyActivityAttributes.ContentState(
            startedAt: startedAt,
            accumulatedSeconds: accumulatedSeconds,
            isRunning: isRunning
        )
        Task {
            if let liveActivity {
                await liveActivity.update(ActivityContent(state: state, staleDate: nil))
            } else if let subjectName {
                liveActivity = try? Activity.request(
                    attributes: StudyActivityAttributes(subjectName: subjectName),
                    content: ActivityContent(state: state, staleDate: nil)
                )
            }
        }
    }

    private func endLiveActivity() {
        guard let liveActivity else { return }
        let state = StudyActivityAttributes.ContentState(
            startedAt: nil,
            accumulatedSeconds: elapsedSeconds,
            isRunning: false
        )
        Task {
            await liveActivity.end(
                ActivityContent(state: state, staleDate: nil),
                dismissalPolicy: .immediate
            )
        }
        self.liveActivity = nil
    }
}
