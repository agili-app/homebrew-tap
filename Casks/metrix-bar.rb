cask "metrix-bar" do
  version "0.4.7"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "bc378187aa5213b80c77155f7727409bedbe996d0dc5150e564dfebbdd1dbdd0"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.7/build-127/macos-arm64/metrix-bar-0.4.7-arm64.dmg"
    end
    on_intel do
      sha256 "2c5bb6b2dc187f757f3b7b88cf72e6b2cbc6387f0f752c8959656fcdeef736ba"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.7/build-127/macos-x86_64/metrix-bar-0.4.7-amd64.dmg"
    end

    depends_on macos: :ventura

    app "Metrix.Bar.app"

    zap trash: [
      "~/Library/Application Support/bar.metrix",
      "~/Library/Caches/bar.metrix",
      "~/Library/Preferences/bar.metrix.plist",
      "~/Library/Saved Application State/bar.metrix.savedState",
    ]
  end

  on_linux do
    on_arm do
      sha256 "7484250be10b06baf372bda2107731f1f4cd47f9452933e226b1f4b327fb2c59"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.7/build-127/linux-arm64/metrix-bar-0.4.7-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "6ebd77fcade9c7097e93af7d48fcb04f0e5e61836dd64cb9689db3afeb146fd8"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.7/build-127/linux-x86_64/metrix-bar-0.4.7-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
