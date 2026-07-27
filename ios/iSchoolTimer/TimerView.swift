import SwiftUI

struct TimerView: View {
    @EnvironmentObject private var session: SessionStore
    @Environment(\.scenePhase) private var scenePhase
    @StateObject private var timer = TimerStore()
    @State private var selectedSubject: Subject?

    var body: some View {
        NavigationStack {
            GeometryReader { proxy in
                ZStack {
                    AppTheme.paper.ignoresSafeArea()
                    if proxy.size.width > proxy.size.height {
                        landscapeLayout
                    } else {
                        portraitLayout
                    }
                }
            }
            .navigationTitle("专注")
            .navigationBarTitleDisplayMode(.inline)
            .task {
                if selectedSubject == nil { selectedSubject = session.subjects.first }
            }
            .onChange(of: session.subjects) { _, subjects in
                if selectedSubject == nil { selectedSubject = subjects.first }
            }
            .onChange(of: scenePhase) { _, phase in
                if phase == .active { timer.appDidBecomeActive() }
            }
        }
    }

    private var portraitLayout: some View {
        VStack(spacing: 0) {
            subjectPicker
                .padding(.top, 20)
            Spacer(minLength: 24)
            timerDisplay(fontSize: 76)
            Spacer(minLength: 32)
            controls
                .padding(.bottom, 38)
        }
        .padding(.horizontal, 24)
    }

    private var landscapeLayout: some View {
        HStack(spacing: 24) {
            VStack(alignment: .leading, spacing: 24) {
                Text("专注学习")
                    .font(.system(size: 30, weight: .bold, design: .rounded))
                subjectPicker
                Spacer()
            }
            .frame(maxWidth: 320, alignment: .leading)

            Divider().padding(.vertical, 18)

            VStack(spacing: 20) {
                Spacer()
                timerDisplay(fontSize: 68)
                controls
                Spacer()
            }
            .frame(maxWidth: .infinity)
        }
        .padding(.horizontal, 32)
        .padding(.vertical, 18)
    }

    private var subjectPicker: some View {
        Menu {
            ForEach(session.subjects) { subject in
                Button {
                    selectedSubject = subject
                } label: {
                    if selectedSubject == subject {
                        Label(subject.name, systemImage: "checkmark")
                    } else {
                        Text(subject.name)
                    }
                }
            }
        } label: {
            HStack(spacing: 12) {
                VStack(alignment: .leading, spacing: 3) {
                    Text("学习科目")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    Text(selectedSubject?.name ?? "选择科目")
                        .font(.headline)
                        .foregroundStyle(AppTheme.ink)
                        .lineLimit(1)
                }
                Spacer()
                Image(systemName: "chevron.up.chevron.down")
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(.secondary)
            }
            .padding(.horizontal, 18)
            .frame(height: 68)
            .background(.white, in: RoundedRectangle(cornerRadius: 18))
            .overlay {
                RoundedRectangle(cornerRadius: 18)
                    .stroke(.black.opacity(0.06))
            }
        }
        .disabled(timer.isRunning || timer.isPaused)
    }

    private func timerDisplay(fontSize: CGFloat) -> some View {
        VStack(spacing: 12) {
            Text(timer.formattedTime)
                .font(.system(size: fontSize, weight: .medium, design: .rounded))
                .monospacedDigit()
                .foregroundStyle(AppTheme.ink)
            Text(timer.isRunning ? "正在专注" : timer.isPaused ? "已暂停" : "准备开始")
                .font(.subheadline)
                .foregroundStyle(.secondary)
        }
        .accessibilityElement(children: .combine)
    }

    private var controls: some View {
        VStack(spacing: 16) {
            if !timer.isRunning && !timer.isPaused {
                Button {
                    guard let subject = selectedSubject else { return }
                    timer.start(subjectName: subject.name)
                } label: {
                    Label("开始计时", systemImage: "play.fill")
                        .font(.headline)
                        .frame(maxWidth: 240)
                        .frame(height: 54)
                }
                .buttonStyle(.borderedProminent)
                .tint(AppTheme.accent)
                .clipShape(Capsule())
                .disabled(selectedSubject == nil)
            } else {
                HStack(spacing: 14) {
                    Button {
                        if timer.isRunning {
                            timer.pause()
                        } else if let subject = selectedSubject {
                            timer.start(subjectName: subject.name)
                        }
                    } label: {
                        Label(
                            timer.isRunning ? "暂停" : "继续",
                            systemImage: timer.isRunning ? "pause.fill" : "play.fill"
                        )
                        .frame(minWidth: 92)
                        .frame(height: 46)
                    }
                    .buttonStyle(.bordered)
                    .clipShape(Capsule())

                    Button {
                        saveQuietly()
                    } label: {
                        Label("完成", systemImage: "checkmark")
                            .frame(minWidth: 92)
                            .frame(height: 46)
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(AppTheme.accent)
                    .clipShape(Capsule())
                    .disabled(timer.elapsedSeconds < 1)
                }

                Button("放弃本次计时", role: .destructive) {
                    timer.reset()
                }
                .font(.footnote)
            }
        }
    }

    private func saveQuietly() {
        guard let subject = selectedSubject else { return }
        timer.pause()
        let seconds = timer.elapsedSeconds
        timer.reset()
        Task { await session.saveFocus(subject: subject, seconds: seconds) }
    }
}
