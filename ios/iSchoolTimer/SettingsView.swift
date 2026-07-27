import SwiftUI

struct SettingsView: View {
    @EnvironmentObject private var session: SessionStore

    var body: some View {
        NavigationStack {
            ZStack {
                AppTheme.paper.ignoresSafeArea()
                ScrollView {
                    VStack(spacing: 16) {
                        profileCard
                        syncCard
                        connectionCard
                        Button(role: .destructive) {
                            session.logout()
                        } label: {
                            Text("退出登录")
                                .fontWeight(.semibold)
                                .frame(maxWidth: .infinity)
                                .frame(height: 50)
                        }
                        .buttonStyle(.bordered)
                        .clipShape(RoundedRectangle(cornerRadius: 16))
                        .padding(.top, 8)
                    }
                    .padding(20)
                    .frame(maxWidth: 620)
                    .frame(maxWidth: .infinity)
                }
            }
            .navigationTitle("设置")
            .navigationBarTitleDisplayMode(.large)
        }
    }

    private var profileCard: some View {
        HStack(spacing: 14) {
            ZStack {
                Circle().fill(AppTheme.accent.opacity(0.12))
                Text(String((session.user?.displayName ?? session.user?.username ?? "i").prefix(1)))
                    .font(.title2.bold())
                    .foregroundStyle(AppTheme.accent)
            }
            .frame(width: 54, height: 54)

            VStack(alignment: .leading, spacing: 3) {
                Text(session.user?.displayName ?? session.user?.username ?? "iSchool 用户")
                    .font(.headline)
                Text(session.user?.username ?? "")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            Spacer()
        }
        .card()
    }

    private var syncCard: some View {
        VStack(spacing: 16) {
            HStack {
                Label("数据同步", systemImage: "arrow.triangle.2.circlepath")
                    .font(.headline)
                Spacer()
                Circle()
                    .fill(session.isOnline ? Color.green : Color.orange)
                    .frame(width: 9, height: 9)
                Text(session.isOnline ? "在线" : "离线")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }

            Divider()

            HStack {
                VStack(alignment: .leading, spacing: 4) {
                    Text("待同步记录")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    Text("\(session.pendingCount)")
                        .font(.title2.bold().monospacedDigit())
                }
                Spacer()
                Button("立即同步") {
                    Task { await session.syncPending() }
                }
                .buttonStyle(.borderedProminent)
                .tint(AppTheme.accent)
                .disabled(!session.isOnline || session.pendingCount == 0)
            }
        }
        .card()
    }

    private var connectionCard: some View {
        VStack(alignment: .leading, spacing: 10) {
            Label("服务器", systemImage: "server.rack")
                .font(.headline)
            Text(session.server)
                .font(.footnote.monospaced())
                .foregroundStyle(.secondary)
                .textSelection(.enabled)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .card()
    }
}
