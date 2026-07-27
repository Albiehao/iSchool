# iSchool Timer for iOS

原生 SwiftUI 学习计时器，连接自托管的 iSchool 服务器。

## 功能

- 输入服务器地址、账号和密码完成绑定
- Keychain 持久保存登录状态，Token 过期后自动重新认证
- 拉取 iSchool 科目并按科目计时
- 纯数字正计时、横屏分栏布局、锁屏 Live Activity 与灵动岛
- 展示今日与近 7 天学习数据
- 断网时将记录原子写入本地队列，恢复联网后自动批量同步
- 每条记录携带唯一 ID，服务端幂等处理，重试不会重复累计

## 运行

1. 安装 Xcode 26 或更高版本。
2. 打开 `iSchoolTimer.xcodeproj`。
3. Release 保持无签名，用于生成由使用者自行签名的 IPA。
4. 自己的 iPhone 真机调试使用 Debug：在 Xcode 登录 Apple ID，并在
   `Signing & Capabilities` 中选择免费的 `(Personal Team)`。
5. Personal Team 仅用于个人设备调试，描述文件约 7 天后需重新构建安装。

未签名 Release IPA 位于 `ios/dist/iSchoolTimer-unsigned.ipa`（构建产物不会提交到 Git）。

默认服务器地址为 `http://192.168.1.180:8080`，登录页可以改成任意可访问的 iSchool 地址。真机访问局域网服务器时，请确保手机与服务器在同一网络。
