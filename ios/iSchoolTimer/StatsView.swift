import Charts
import SwiftUI

struct StatsView: View {
    @EnvironmentObject private var session: SessionStore
    @State private var rangeDays = 14

    private let subjectColors: [Color] = [
        Color(red: 0.21, green: 0.33, blue: 0.28),
        Color(red: 0.74, green: 0.44, blue: 0.31),
        Color(red: 0.85, green: 0.64, blue: 0.37),
        Color(red: 0.46, green: 0.58, blue: 0.50),
        Color(red: 0.55, green: 0.44, blue: 0.38),
        Color(red: 0.72, green: 0.65, blue: 0.55)
    ]

    var body: some View {
        NavigationStack {
            ZStack {
                AppTheme.paper.ignoresSafeArea()
                ScrollView {
                    if let analytics = session.analytics {
                        content(analytics)
                    } else {
                        ProgressView("正在读取学习数据")
                            .frame(maxWidth: .infinity)
                            .padding(.top, 100)
                    }
                }
                .refreshable { await session.loadAnalytics(days: rangeDays) }
            }
            .navigationTitle("学习数据")
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Picker("统计周期", selection: $rangeDays) {
                        Text("7 天").tag(7)
                        Text("14 天").tag(14)
                        Text("30 天").tag(30)
                    }
                    .pickerStyle(.menu)
                }
            }
            .task(id: rangeDays) {
                await session.loadAnalytics(days: rangeDays)
            }
        }
    }

    private func content(_ analytics: LearningAnalytics) -> some View {
        VStack(spacing: 16) {
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 145), spacing: 12)], spacing: 12) {
                metric(
                    "有效学习",
                    value: duration(analytics.summary.studyMinutes),
                    detail: "\(analytics.summary.activeDays) 个活跃日",
                    icon: "clock"
                )
                metric(
                    "连续学习",
                    value: "\(analytics.summary.streakDays) 天",
                    detail: "保持节奏",
                    icon: "flame"
                )
                metric(
                    "任务完成率",
                    value: percent(analytics.summary.completionRate),
                    detail: "\(analytics.summary.tasksCompleted) / \(analytics.summary.tasksTotal) 项",
                    icon: "checkmark.circle"
                )
                metric(
                    "按时完成率",
                    value: optionalPercent(analytics.summary.onTimeRate),
                    detail: "已完成任务",
                    icon: "calendar.badge.checkmark"
                )
            }

            dailyRhythm(analytics.daily)
            subjectInvestment(analytics.subjects)
            planSummary(analytics.summary)

            if session.pendingCount > 0 {
                Label(
                    "\(session.pendingCount) 条离线记录等待同步",
                    systemImage: "arrow.triangle.2.circlepath"
                )
                .foregroundStyle(.orange)
                .frame(maxWidth: .infinity, alignment: .leading)
                .card()
            }
        }
        .padding(20)
    }

    private func metric(
        _ title: String,
        value: String,
        detail: String,
        icon: String
    ) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Label(title, systemImage: icon)
                .font(.caption)
                .foregroundStyle(.secondary)
            Text(value)
                .font(.title2.bold())
                .foregroundStyle(AppTheme.ink)
            Text(detail)
                .font(.caption)
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, minHeight: 94, alignment: .leading)
        .card()
    }

    private func dailyRhythm(_ days: [AnalyticsDay]) -> some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("每日学习节奏")
                .font(.headline)
            Chart(days) { day in
                BarMark(
                    x: .value("日期", shortDate(day.date)),
                    y: .value("分钟", day.studyMinutes)
                )
                .foregroundStyle(AppTheme.accent.gradient)
                .cornerRadius(4)
            }
            .chartYAxisLabel("分钟")
            .frame(height: 210)
        }
        .card()
    }

    private func subjectInvestment(_ subjects: [SubjectInvestment]) -> some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("学科投入")
                .font(.headline)

            if subjects.isEmpty {
                ContentUnavailableView(
                    "暂无学科投入",
                    systemImage: "chart.pie",
                    description: Text("完成一次学习计时后会显示分布")
                )
                .frame(maxWidth: .infinity, minHeight: 180)
            } else {
                Chart(subjects) { subject in
                    SectorMark(
                        angle: .value("分钟", subject.minutes),
                        innerRadius: .ratio(0.56),
                        angularInset: 1.5
                    )
                    .cornerRadius(4)
                    .foregroundStyle(by: .value("学科", subject.subjectName))
                }
                .chartForegroundStyleScale(
                    domain: subjects.map(\.subjectName),
                    range: subjects.indices.map { subjectColors[$0 % subjectColors.count] }
                )
                .chartLegend(.hidden)
                .frame(height: 230)

                VStack(spacing: 10) {
                    ForEach(Array(subjects.enumerated()), id: \.element.id) { index, subject in
                        HStack(spacing: 10) {
                            Circle()
                                .fill(subjectColors[index % subjectColors.count])
                                .frame(width: 9, height: 9)
                            Text(subject.subjectName)
                                .lineLimit(1)
                            Spacer()
                            Text("\(subject.minutes) 分钟")
                                .foregroundStyle(.secondary)
                            Text(percent(subject.percentage))
                                .font(.subheadline.monospacedDigit())
                                .frame(width: 52, alignment: .trailing)
                        }
                        .font(.subheadline)
                    }
                }
            }
        }
        .card()
    }

    private func planSummary(_ summary: AnalyticsSummary) -> some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("计划与进度")
                .font(.headline)
            dataRow("计划时长", value: duration(summary.plannedMinutes))
            dataRow("任务实际用时", value: duration(summary.reportedTaskMinutes))
            dataRow("预估准确率", value: optionalPercent(summary.estimateAccuracy))
            dataRow(
                "章节进度",
                value: summary.totalChapters > 0
                    ? "\(summary.completedChapters) / \(summary.totalChapters)"
                    : "暂无数据"
            )
        }
        .card()
    }

    private func dataRow(_ title: String, value: String) -> some View {
        HStack {
            Text(title).foregroundStyle(.secondary)
            Spacer()
            Text(value).fontWeight(.semibold)
        }
        .font(.subheadline)
    }

    private func duration(_ minutes: Int) -> String {
        let hours = minutes / 60
        let remainder = minutes % 60
        if hours > 0 { return remainder > 0 ? "\(hours) 小时 \(remainder) 分" : "\(hours) 小时" }
        return "\(minutes) 分钟"
    }

    private func percent(_ value: Double) -> String {
        "\(Int(value.rounded()))%"
    }

    private func optionalPercent(_ value: Double?) -> String {
        value.map(percent) ?? "暂无数据"
    }

    private func shortDate(_ value: String) -> String {
        String(value.suffix(5)).replacingOccurrences(of: "-", with: "/")
    }
}
