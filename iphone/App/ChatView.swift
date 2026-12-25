import SwiftUI

struct ChatView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    @State private var text = ""
    @FocusState private var tippt: Bool

    var body: some View {
        VStack(spacing: 0) {
            ScrollViewReader { r in
                ScrollView {
                    LazyVStack(spacing: 8) { ForEach(k.chat) { zeile($0).id($0.id) } }.padding(14)
                }
                .defaultScrollAnchor(.bottom)
                .scrollDismissesKeyboard(.interactively)
                .onChange(of: k.chat.last?.id) { _, id in withAnimation { r.scrollTo(id, anchor: .bottom) } }
            }
            HStack(spacing: 10) {
                TextField(k.verbunden ? Texte.t("Nachricht schreiben …") : Texte.t("Zum Schreiben erst verbinden"), text: $text, axis: .vertical)
                    .lineLimit(1...4).focused($tippt).accessibilityIdentifier("chattext")
                    .padding(.horizontal, 16).padding(.vertical, 11)
                    .background(f.feld, in: RoundedRectangle(cornerRadius: 22))
                    .onChange(of: text) { _, t in
                        if t.hasSuffix("\n") { senden() } else if t.count > Einst.laenge("chat") { text = String(t.prefix(Einst.laenge("chat"))) }
                    }
                Button(action: senden) { Image(systemName: "arrow.up.circle.fill").font(.system(size: 34)) }
                    .disabled(!k.verbunden || text.isEmpty).accessibilityIdentifier("chatsenden").accessibilityLabel(Texte.t("Senden"))
            }
            .padding(12).background(f.flaeche)
        }
        .overlay { if k.chat.isEmpty { Text(Texte.t("Noch keine Nachrichten")).foregroundStyle(f.gedimmt) } }
        .navigationTitle(Texte.t("Chat"))
        .onAppear { k.chatOffen = true }
        .onDisappear { k.chatOffen = false }
    }

    private func senden() {
        if k.chatSenden(text) { text = "" } else { text = text.trimmingCharacters(in: .newlines) }
    }

    @ViewBuilder private func zeile(_ n: Nachricht) -> some View {
        if n.art == .hinweis {
            Text(n.zeit + "  " + n.text).font(.footnote).foregroundStyle(f.gedimmt).frame(maxWidth: .infinity, alignment: .leading)
        } else {
            let lila = Color(hex: f.hell ? 0x8a3fb8 : 0xc792ea), privat = n.art == .privat
            VStack(alignment: .leading, spacing: 4) {
                HStack {
                    Text((privat ? Texte.t("privat · ") : "") + n.von).font(.footnote.bold()).foregroundStyle(privat ? lila : f.akzent)
                    Spacer()
                    Text(n.zeit).font(.caption).foregroundStyle(f.gedimmt)
                }
                Text(n.text).textSelection(.enabled)
            }
            .padding(11)
            .background(n.eigen ? f.markierung : f.feld, in: RoundedRectangle(cornerRadius: 14))
            .overlay { if privat { RoundedRectangle(cornerRadius: 14).strokeBorder(lila) } }
            .padding(n.eigen ? .leading : .trailing, 36)
        }
    }
}
