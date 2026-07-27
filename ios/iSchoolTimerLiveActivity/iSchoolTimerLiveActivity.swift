import ActivityKit
import SwiftUI
import WidgetKit

@main
struct iSchoolTimerLiveActivityBundle: WidgetBundle {
    var body: some Widget {
        StudyTimerLiveActivity()
    }
}

struct StudyTimerLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: StudyActivityAttributes.self) { context in
            HStack(spacing: 14) {
                Image(systemName: context.state.isRunning ? "timer" : "pause.fill")
                    .font(.title3)
                    .foregroundStyle(.orange)
                VStack(alignment: .leading, spacing: 3) {
                    Text(context.attributes.subjectName)
                        .font(.headline)
                        .lineLimit(1)
                    activityTime(context.state)
                        .font(.title2.monospacedDigit().weight(.semibold))
                }
                Spacer()
                Text(context.state.isRunning ? "专注中" : "已暂停")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            .padding(.horizontal, 4)
            .activityBackgroundTint(Color(red: 0.10, green: 0.10, blue: 0.09))
            .activitySystemActionForegroundColor(.white)
        } dynamicIsland: { context in
            DynamicIsland {
                DynamicIslandExpandedRegion(.leading) {
                    Image(systemName: context.state.isRunning ? "timer" : "pause.fill")
                        .foregroundStyle(.orange)
                }
                DynamicIslandExpandedRegion(.center) {
                    Text(context.attributes.subjectName)
                        .font(.headline)
                        .lineLimit(1)
                }
                DynamicIslandExpandedRegion(.trailing) {
                    activityTime(context.state)
                        .monospacedDigit()
                }
                DynamicIslandExpandedRegion(.bottom) {
                    Text(context.state.isRunning ? "正在专注学习" : "计时已暂停")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            } compactLeading: {
                Image(systemName: context.state.isRunning ? "timer" : "pause.fill")
                    .foregroundStyle(.orange)
            } compactTrailing: {
                activityTime(context.state)
                    .font(.caption2.monospacedDigit())
            } minimal: {
                Image(systemName: "timer")
                    .foregroundStyle(.orange)
            }
            .keylineTint(.orange)
        }
    }

    @ViewBuilder
    private func activityTime(_ state: StudyActivityAttributes.ContentState) -> some View {
        if state.isRunning, let startedAt = state.startedAt {
            Text(
                timerInterval: startedAt.addingTimeInterval(TimeInterval(-state.accumulatedSeconds))...Date.distantFuture,
                countsDown: false
            )
        } else {
            Text(format(state.accumulatedSeconds))
        }
    }

    private func format(_ seconds: Int) -> String {
        let hours = seconds / 3600
        let minutes = (seconds % 3600) / 60
        let remaining = seconds % 60
        return hours > 0
            ? String(format: "%02d:%02d:%02d", hours, minutes, remaining)
            : String(format: "%02d:%02d", minutes, remaining)
    }
}
