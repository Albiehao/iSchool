import SwiftUI

enum AppTheme {
    static let accent = Color(red: 0.79, green: 0.39, blue: 0.26)
    static let ink = Color(red: 0.12, green: 0.12, blue: 0.11)
    static let paper = Color(red: 0.98, green: 0.97, blue: 0.94)
}

struct CardModifier: ViewModifier {
    func body(content: Content) -> some View {
        content
            .padding(18)
            .background(.white.opacity(0.9), in: RoundedRectangle(cornerRadius: 22))
            .overlay {
                RoundedRectangle(cornerRadius: 22)
                    .stroke(.black.opacity(0.06))
            }
    }
}

extension View {
    func card() -> some View { modifier(CardModifier()) }
}
