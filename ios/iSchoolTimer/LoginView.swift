import SwiftUI

struct LoginView: View {
    @EnvironmentObject private var session: SessionStore
    @State private var server = "http://192.168.1.180:8080"
    @State private var username = ""
    @State private var password = ""
    @State private var isLoading = false

    var body: some View {
        ZStack {
            AppTheme.paper.ignoresSafeArea()
            ScrollView {
                VStack(alignment: .leading, spacing: 28) {
                    VStack(alignment: .leading, spacing: 8) {
                        Image(systemName: "timer.circle.fill")
                            .font(.system(size: 52))
                            .foregroundStyle(AppTheme.accent)
                        Text("iSchool 计时")
                            .font(.largeTitle.bold())
                        Text("连接你的学习服务器，专注记录会在设备与网页之间同步。")
                            .foregroundStyle(.secondary)
                    }

                    VStack(spacing: 16) {
                        TextField("服务器地址", text: $server)
                            .textInputAutocapitalization(.never)
                            .keyboardType(.URL)
                            .textContentType(.URL)
                        TextField("账号", text: $username)
                            .textInputAutocapitalization(.never)
                            .textContentType(.username)
                        SecureField("密码", text: $password)
                            .textContentType(.password)
                    }
                    .textFieldStyle(.roundedBorder)
                    .card()

                    Button {
                        Task {
                            isLoading = true
                            await session.login(
                                server: server,
                                username: username,
                                password: password
                            )
                            isLoading = false
                        }
                    } label: {
                        HStack {
                            if isLoading { ProgressView().tint(.white) }
                            Text(isLoading ? "正在连接…" : "登录并绑定")
                                .fontWeight(.semibold)
                        }
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 14)
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(AppTheme.accent)
                    .disabled(isLoading || server.isEmpty || username.isEmpty || password.isEmpty)

                    Label("登录信息保存在系统 Keychain；断网时计时仍可使用。", systemImage: "lock.shield")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                }
                .padding(26)
                .frame(maxWidth: 560)
            }
        }
        .onAppear { server = session.server }
    }
}
